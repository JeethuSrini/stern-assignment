#!/usr/bin/env python3
"""
Task 4 — AlphaGenome AI agent (OpenAI-orchestrated, REAL AlphaGenome predictions).

An OpenAI function-calling agent whose TOOLS wrap (a) Ensembl variant lookup and
(b) Google DeepMind's AlphaGenome variant-effect API (SDK v0.6.1). You hand it the
Mendelian-randomization / lifetime-cannabis-use (LCU) prompt; it orchestrates the
seven requested steps, saves regulatory plots, and writes the answer to
task4_output/.

NO FABRICATION: the language model only ever *summarizes* the real values returned
by the tools. Every coordinate, score, tissue rank, gene effect, and regulatory
call comes from an actual API response. Numbers are computed here in Python from
the live AlphaGenome output; the LLM is given those numbers and asked to explain
them — it is explicitly forbidden from inventing any.

RUN (with the venv that has alphagenome + openai installed):
    cd /Users/jeethu_srini/Documents/Stern
    set -a && source secrets.env && set +a
    ./Paper2Agent/AlphaGenome_Agent/alphagenome-env/bin/python alphagenome_agent.py
"""
import os
import sys
import json
import datetime

import numpy as np
import pandas as pd
import requests

from alphagenome.data import genome
from alphagenome.models import dna_client, variant_scorers
from alphagenome.visualization import plot_components
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "task4_output")
PLOTDIR = os.path.join(OUTDIR, "plots")
MODEL_LLM = os.environ.get("AGENT_LLM", "gpt-4o")

# Windows: predict for plots/peak-overlap (kept moderate for memory), score for
# quantitative gene/tissue effects (lightweight, larger cis window).
W_PREDICT = 131_072      # 128 kb
W_SCORE = 524_288        # 512 kb (AlphaGenome max context is 1 Mb)

PROMPT = """I'm doing Mendelian randomization with rs11174281 as an instrument for lifetime cannabis use (LCU), identified in a within-family GWAS. Please use AlphaGenome to:
1. Look up rs11174281's chromosome, position, and alleles (build GRCh38 if possible — confirm which build you're using)
2. Run variant effect prediction for both alleles across all available modalities
3. For RNA-seq specifically, rank tissues by predicted effect magnitude — I'm especially interested in brain tissues (cortex, hippocampus, striatum, etc.) since LCU is a neurobehavioral trait
4. Identify which gene(s) within the prediction window show the largest expression changes, and report direction (up or down) for the LCU-risk allele
5. Check whether the variant overlaps a predicted regulatory element (DNase peak, enhancer mark) in brain tissues
6. Save plots of the regulatory landscape around the variant
7. Summarize: what is AlphaGenome's best guess about the gene and mechanism through which this variant exerts its effect?"""

BRAIN_KEYWORDS = ["brain", "cortex", "cortical", "frontal", "hippocamp", "striat",
                  "caudate", "putamen", "accumbens", "cerebell", "amygdal", "nigra",
                  "cingulate", "neuron", "glia", "astrocyte", "oligodendrocyte",
                  "spinal", "hypothalam", "substantia", "tibial nerve"]
ENHANCER_MARKS = {"H3K27ac", "H3K4me1", "H3K4me3", "H3K9ac", "H3K4me2"}


def is_brain(s) -> bool:
    s = str(s).lower()
    return any(k in s for k in BRAIN_KEYWORDS)


# ---------------------------------------------------------------------------
# TOOL 1 — variant coordinates from Ensembl (GRCh38). No key required.
# ---------------------------------------------------------------------------
def tool_lookup_variant(rsid: str) -> dict:
    r = requests.get(f"https://rest.ensembl.org/variation/human/{rsid}",
                     params={"content-type": "application/json"}, timeout=30)
    r.raise_for_status()
    d = r.json()
    grch38 = next((m for m in d.get("mappings", [])
                   if m.get("assembly_name") == "GRCh38"), None)
    if not grch38:
        return {"error": f"No GRCh38 mapping found for {rsid}"}
    alleles = grch38["allele_string"]
    ref, *alts = alleles.split("/")
    return {
        "rsid": rsid, "build": "GRCh38",
        "chromosome": f"chr{grch38['seq_region_name']}",
        "position": int(grch38["start"]),
        "allele_string": alleles, "reference_allele": ref,
        "alternate_alleles": alts,
        "is_multiallelic": len(alts) > 1,
        "most_severe_consequence": d.get("most_severe_consequence"),
        "minor_allele_frequency": d.get("MAF"),
        "ancestral_allele": d.get("ancestral_allele"),
    }


# ---------------------------------------------------------------------------
# helpers to summarize a tidy variant-score dataframe
# ---------------------------------------------------------------------------
def _best_per_group(df: pd.DataFrame, key: str, n: int) -> list:
    """For each group, keep the row with the largest |raw_score|; return top n."""
    if df.empty:
        return []
    idx = df.groupby(key)["raw_score"].apply(lambda s: s.abs().idxmax())
    best = df.loc[idx.values].copy()
    best["abs"] = best["raw_score"].abs()
    best = best.sort_values("abs", ascending=False).head(n)
    out = []
    for _, r in best.iterrows():
        out.append({
            key: r[key],
            "gene_name": (None if pd.isna(r.get("gene_name")) else r.get("gene_name")),
            "raw_score_log2FC": round(float(r["raw_score"]), 4),
            "direction_for_ALT_allele": "up" if r["raw_score"] > 0 else "down",
            "quantile_score": (None if pd.isna(r.get("quantile_score"))
                               else round(float(r["quantile_score"]), 4)),
        })
    return out


# ---------------------------------------------------------------------------
# TOOL 2 — AlphaGenome variant-effect prediction + scoring (REAL API).
# ---------------------------------------------------------------------------
def tool_alphagenome_analyze(rsid: str, alternate_base: str = "A") -> dict:
    api_key = os.environ.get("ALPHAGENOME_API_KEY")
    if not api_key:
        return {"error": "ALPHAGENOME_API_KEY not set — no results fabricated."}

    # AUTHORITATIVE coordinates: derive from the rsID via Ensembl ourselves so the
    # LLM cannot inject wrong numbers. (Earlier the model hallucinated coords.)
    look = tool_lookup_variant(rsid)
    if "error" in look:
        return {"error": f"variant lookup failed: {look['error']}"}
    chromosome = look["chromosome"]
    position = int(look["position"])
    reference_base = look["reference_allele"]
    alts = look["alternate_alleles"]
    if alternate_base not in alts:
        alternate_base = alts[0]

    os.makedirs(PLOTDIR, exist_ok=True)
    model = dna_client.create(api_key)
    variant = genome.Variant(chromosome=chromosome, position=int(position),
                             reference_bases=reference_base,
                             alternate_bases=alternate_base)

    result = {
        "build": "GRCh38 (Ensembl coords) — AlphaGenome predicts on GRCh38",
        "rsid": rsid,
        "variant_analyzed": f"{chromosome}:{position} {reference_base}>{alternate_base}",
        "all_alternate_alleles": alts,
        "other_alternate_not_analyzed": [a for a in alts if a != alternate_base],
        "risk_allele_note": (
            f"Effects are log2 fold-change of the ALT allele ({alternate_base}) "
            f"relative to REF ({reference_base}). The prompt did not state which "
            f"allele is the LCU-risk allele; if {alternate_base} is the risk allele, "
            f"directions are as reported, otherwise invert."),
    }

    # ---- score_variant @ 512 kb across ALL recommended scorers (all modalities) ----
    start_s = int(position) - W_SCORE // 2
    iv_s = genome.Interval(chromosome, start_s, start_s + W_SCORE)
    scorers = list(variant_scorers.RECOMMENDED_VARIANT_SCORERS.values())
    scores = model.score_variant(interval=iv_s, variant=variant, variant_scorers=scorers)
    tidy = variant_scorers.tidy_scores(scores)
    result["scored_window"] = f"{chromosome}:{start_s}-{start_s + W_SCORE} (512 kb)"
    result["n_score_rows"] = int(len(tidy))

    # Step 2 — per-modality summary (across all available modalities)
    modality_summary = []
    for ot, sub in tidy.groupby("output_type"):
        a = sub["raw_score"].abs()
        top = sub.loc[a.idxmax()]
        modality_summary.append({
            "modality": ot,
            "n_tracks_scored": int(len(sub)),
            "max_abs_effect_log2FC": round(float(a.max()), 4),
            "top_track_biosample": (None if pd.isna(top.get("biosample_name"))
                                    else top.get("biosample_name")),
            "top_gene": (None if pd.isna(top.get("gene_name")) else top.get("gene_name")),
        })
    result["modalities_summary"] = sorted(modality_summary,
                                          key=lambda x: -x["max_abs_effect_log2FC"])

    rna = tidy[tidy.output_type == "RNA_SEQ"].copy()

    # Step 4 — genes with largest expression change (+ direction)
    result["top_gene_expression_changes"] = _best_per_group(rna, "gene_name", 8)

    # Step 3 — RNA-seq tissue ranking (all + brain)
    result["rnaseq_top_tissues_all"] = _best_per_group(rna, "biosample_name", 12)
    brain_rna = rna[rna.biosample_name.map(is_brain)]
    result["rnaseq_top_brain_tissues"] = _best_per_group(brain_rna, "biosample_name", 12)

    # Step 5 — regulatory overlap in brain (DNase + enhancer histone marks)
    reg = {}
    dn = tidy[(tidy.output_type == "DNASE") & (tidy.biosample_name.map(is_brain))]
    reg["DNASE_brain_top_effects"] = _best_per_group(dn, "biosample_name", 6)
    hist = tidy[(tidy.output_type == "CHIP_HISTONE") & (tidy.biosample_name.map(is_brain))]
    hist_enh = hist[hist.histone_mark.isin(ENHANCER_MARKS)].copy()
    enh_rows = []
    if not hist_enh.empty:
        hist_enh["abs"] = hist_enh["raw_score"].abs()
        for _, r in hist_enh.sort_values("abs", ascending=False).head(8).iterrows():
            enh_rows.append({
                "biosample_name": r["biosample_name"],
                "histone_mark": r["histone_mark"],
                "raw_score": round(float(r["raw_score"]), 3),
                "direction_for_ALT_allele": "up" if r["raw_score"] > 0 else "down",
                "quantile_score": (None if pd.isna(r.get("quantile_score"))
                                   else round(float(r["quantile_score"]), 4)),
            })
    reg["enhancer_marks_brain_top_effects"] = enh_rows

    # ---- predict_variant @ 128 kb for peak-overlap (REF signal AT the variant) + plots ----
    start_p = int(position) - W_PREDICT // 2
    iv_p = genome.Interval(chromosome, start_p, start_p + W_PREDICT)
    out = model.predict_variant(
        interval=iv_p, variant=variant,
        requested_outputs=[dna_client.OutputType.RNA_SEQ,
                           dna_client.OutputType.DNASE,
                           dna_client.OutputType.CHIP_HISTONE],
        ontology_terms=None)

    def _center_bin(vals):
        """Map the variant position to the right bin for THIS track (tracks come at
        different resolutions, e.g. RNA-seq 1 bp vs histone-ChIP binned)."""
        n = vals.shape[0]
        cb = int(round((position - start_p) / W_PREDICT * n))
        return max(0, min(cb, n - 1))

    def ref_signal_at_variant(track, brain_only=True, mark_filter=None):
        md = track.metadata
        vals = np.asarray(track.values)
        cb = _center_bin(vals)
        idx = list(range(len(md)))
        if brain_only:
            idx = [i for i in idx if is_brain(md.iloc[i].get("biosample_name", ""))]
        if mark_filter is not None and "histone_mark" in md.columns:
            idx = [i for i in idx if str(md.iloc[i].get("histone_mark")) in mark_filter]
        if not idx:
            return None, 0
        return float(vals[cb, idx].max()), len(idx)

    dnase_sig, n_dnase = ref_signal_at_variant(out.reference.dnase)
    reg["brain_DNase_REF_signal_at_variant"] = dnase_sig
    reg["n_brain_DNase_tracks"] = n_dnase
    enh_sig, n_enh = ref_signal_at_variant(out.reference.chip_histone, mark_filter=ENHANCER_MARKS)
    reg["brain_enhancer_REF_signal_at_variant"] = enh_sig
    reg["n_brain_enhancer_tracks"] = n_enh
    reg["overlaps_brain_regulatory_element"] = bool(
        (dnase_sig or 0) > 0.05 or (enh_sig or 0) > 0.5 or len(enh_rows) > 0)
    result["regulatory_overlap_brain"] = reg

    # Step 6 — plots: top brain tracks (<=5) per modality, REF vs ALT overlaid
    plots = []

    def make_plot(ref_track, alt_track, label, mark_filter=None):
        try:
            md = ref_track.metadata
            vals = np.asarray(ref_track.values)
            cb = _center_bin(vals)
            idx = [i for i in range(len(md))
                   if is_brain(md.iloc[i].get("biosample_name", ""))]
            if mark_filter is not None and "histone_mark" in md.columns:
                idx = [i for i in idx if str(md.iloc[i].get("histone_mark")) in mark_filter]
            if not idx:
                return
            # top 5 brain tracks by REF signal at variant
            idx = sorted(idx, key=lambda i: -float(vals[cb, i]))[:5]
            idx_arr = np.array(idx)
            ref_sel = ref_track.select_tracks_by_index(idx_arr)
            alt_sel = alt_track.select_tracks_by_index(idx_arr)
            fig = plot_components.plot(
                [plot_components.OverlaidTracks(
                    tdata={"REF": ref_sel, "ALT": alt_sel},
                    colors={"REF": "#555555", "ALT": "#c0392b"})],
                interval=iv_p,
                annotations=[plot_components.VariantAnnotation([variant])])
            fig.suptitle(f"{label}: regulatory landscape around {result['variant_analyzed']} (brain tracks)",
                         fontsize=9)
            path = os.path.join(PLOTDIR, f"regulatory_{label}.png")
            fig.savefig(path, dpi=130, bbox_inches="tight")
            plt.close(fig)
            plots.append(os.path.relpath(path, HERE))
        except Exception as e:  # noqa: BLE001
            result.setdefault("plot_errors", []).append(f"{label}: {e}")

    make_plot(out.reference.rna_seq, out.alternate.rna_seq, "RNA_seq")
    make_plot(out.reference.dnase, out.alternate.dnase, "DNase")
    make_plot(out.reference.chip_histone, out.alternate.chip_histone,
              "Enhancer_H3K27ac_H3K4me1", mark_filter=ENHANCER_MARKS)
    result["saved_plots"] = plots
    return result


# ---------------------------------------------------------------------------
# Agent loop (OpenAI function calling).
# ---------------------------------------------------------------------------
TOOLS = [
    {"type": "function", "function": {
        "name": "lookup_variant",
        "description": "Look up a dbSNP rsID's GRCh38 chromosome, position and alleles via Ensembl.",
        "parameters": {"type": "object", "properties": {
            "rsid": {"type": "string"}}, "required": ["rsid"]}}},
    {"type": "function", "function": {
        "name": "alphagenome_analyze",
        "description": ("Run REAL AlphaGenome variant-effect prediction + scoring across all "
                        "modalities. Returns per-modality effect summary, RNA-seq tissue ranking "
                        "(brain highlighted), top gene expression changes with direction, brain "
                        "regulatory overlap (DNase + enhancer marks), and saved plot paths."),
        "parameters": {"type": "object", "properties": {
            "rsid": {"type": "string", "description": "dbSNP rsID; coordinates are derived authoritatively from this, not from the model."},
            "alternate_base": {"type": "string", "description": "which ALT allele to score (default 'A')"}},
            "required": ["rsid"]}}},
]
DISPATCH = {"lookup_variant": tool_lookup_variant,
            "alphagenome_analyze": tool_alphagenome_analyze}


def run_agent():
    from openai import OpenAI
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("OPENAI_API_KEY not set (source secrets.env).")
    client = OpenAI()

    system = (
        "You are a careful statistical-genetics agent that uses AlphaGenome (Avsec et al., "
        "Nature 2025) to interpret a non-coding variant for a Mendelian-randomization study. "
        "Use the tools to answer EVERY numbered step in the user's prompt. "
        "CRITICAL RULES: (1) Never invent coordinates, scores, tissues, genes, or regulatory "
        "calls — only report values returned by the tools. (2) First call lookup_variant(rsid='rs11174281'), "
        "then call alphagenome_analyze(rsid='rs11174281', alternate_base='A'). The analyze tool "
        "derives coordinates from the rsID itself; the variant is tri-allelic C/A/T, and the tool "
        "reports which other alternate (T) was not analyzed — mention it. (3) Effects returned are log2 fold-change of "
        "the ALT allele vs REF; the LCU-risk allele is not specified, so state direction relative "
        "to the ALT (A) allele and flag this assumption. (4) For step 6, list the saved plot file "
        "paths returned by the tool. (5) End with a clearly-labelled step-7 mechanistic summary "
        "describing AlphaGenome's best-guess gene and mechanism — framed as a model PREDICTION / "
        "hypothesis, not ground truth, and note caveats relevant to MR (e.g. that a regulatory "
        "effect supports but does not prove the instrument acts via that gene). "
        "Write the final answer in clean Markdown with one section per numbered step.")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": PROMPT}]

    for _ in range(10):
        resp = client.chat.completions.create(
            model=MODEL_LLM, messages=messages, tools=TOOLS, temperature=0)
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))
        if not msg.tool_calls:
            break
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments or "{}")
            sys.stderr.write(f"  -> tool {tc.function.name}({args})\n")
            try:
                out = DISPATCH[tc.function.name](**args)
            except Exception as e:  # noqa: BLE001
                out = {"error": f"{type(e).__name__}: {e}"}
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(out, default=str)[:14000]})

    final = ""
    for m in reversed(messages):
        content = m.get("content") if isinstance(m, dict) else None
        if m.get("role") == "assistant" and content:
            final = content if isinstance(content, str) else json.dumps(content)
            break

    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "alphagenome_agent_answer.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# AlphaGenome agent — rs11174281 (LCU instrument) analysis\n\n")
        fh.write(f"_Generated {datetime.datetime.now().isoformat(timespec='seconds')} "
                 f"using the real AlphaGenome API (SDK {getattr(__import__('alphagenome'),'__version__','?')}) "
                 f"orchestrated by an OpenAI function-calling agent ({MODEL_LLM})._\n\n")
        fh.write("## Prompt\n\n```\n" + PROMPT + "\n```\n\n## Agent answer\n\n" + (final or "(no text)"))
    with open(os.path.join(OUTDIR, "agent_transcript.json"), "w", encoding="utf-8") as fh:
        json.dump(messages, fh, indent=2, default=str)
    print(f"\nSaved answer  -> {path}")
    print(f"Transcript    -> {os.path.join(OUTDIR, 'agent_transcript.json')}")
    print(f"Plots         -> {PLOTDIR}")


if __name__ == "__main__":
    run_agent()
