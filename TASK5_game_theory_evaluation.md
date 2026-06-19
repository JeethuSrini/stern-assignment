# Task 5 — Evaluating the Game-Theory Model in *Sustainability and Competition on Amazon*

Paper: Feng, Liu, Zhang & Srinivasan, "Sustainability and Competition on Amazon," SSRN Working
Paper No. 4958107 (the Climate Pledge Friendly / CPF badge paper). I worked from the full SSRN PDF.

**Question I'm answering:** can the model *simultaneously* explain all four empirical findings below,
and if not, what would I change?

1. The CPF badge increases demand/sales.
2. The CPF badge increases price.
3. The platform prefers *selective* badging (badge only a fraction of sellers).
4. The CPF badge decreases market concentration (lower HHI).

---

## 1. How I read the model

Three-stage game, two sellers A and B, two substitutable products, zero marginal cost, fixed
commission `r`. Product A is the "clean" one (sustainability `f_A ∈ (0.5, 1)`), B is "dirty"
(`f_B ∈ (0, 0.5)`). **Stage 1:** the marketplace picks a badge threshold `I0`, which for two products
collapses to three regimes — `I0 = 1` (no one badged; the pre-policy baseline, "situation 1"),
`I0 = 0.5` (only the clean product A is badged; "situation 2"), and `I0 = 0` (both badged;
"situation 3"). **Stage 2:** sellers set `p_A`, `p_B` simultaneously. **Stage 3:** consumers buy.
They solve by backward induction for the subgame-perfect equilibrium.

Demand is the standard Singh–Vives (1984) linear-quadratic system, with `β` for diminishing marginal
utility and `z ∈ (0,1)` the substitutability between A and B (bigger `z` = more similar). Two
segments: green (size `k`) and non-green (size `1 − k`). The two primitives that do basically all the
work are `α_{j0}` — baseline utility from a product's *non*-sustainability features — and `ρ_0` —
baseline utility from sustainability.

The assumption I want to flag up front, because everything hinges on it, is that **green consumers
buy *only* badged products** (the `ρ_i G_j` term plus the rule that they refrain entirely if a product
is unbadged). It's clean, but it's the lever behind almost every comparative static below.

## 2. Which findings the model produces, and how

Mapping the lemmas/propositions to the four findings:

- **Finding 2 (higher prices) — solid.** From Lemmas 1–3, badging pulls in the green segment and
  equilibrium prices rise relative to no-badge. The price gaps are explicit and unconditional in
  sign: `p_A*(2) − p_A*(1) = z²kρ_0/(…) > 0`, etc. This is the most robust of the four — it doesn't
  need a knife-edge parameter region.

- **Finding 1 (higher demand) — conditional (Propositions 1 and 2).** Higher prices repel some
  non-green buyers, so total demand only rises if the green inflow more than offsets that. Prop 1
  (situation 2 vs 1) needs `(2 − z²)α_A0 > z·α_B0 + (1 − z²)ρ_0`; Prop 2 (situation 3 vs 1) needs the
  non-sustainability baselines to sit well above `ρ_0` (their example uses `α_A0 = α_B0 = 4ρ_0`). So
  demand goes up on a region, not everywhere.

- **Finding 3 (selective badging optimal) — Proposition 3.** Situation 2 (badge only A) maximizes
  profit for the platform *and* both sellers when three conditions hold together:
  (1) `(2 − z²)·α_A0 > z·α_B0 + (1 − z²)·ρ_0`;
  (2) `α_A0 − α_B0` lies in a small **negative** band — the **badged** product A is *slightly weaker*
  on non-sustainability features than the unbadged B (their z = 0.8 example pins it to
  `α_B0 − 0.44 < α_A0 < α_B0 − 0.10`);
  (3) `0.67 < z < 0.89`.

- **Finding 4 (lower HHI).** Concentration is `HHI = MS_A² + (1 − MS_A)² ≥ 0.25`, U-shaped and
  minimized at `MS_A = 0.5`, so "less concentrated" just means "shares closer to equal." The paper
  gets this two different ways:
  - **Proposition 4** (situation 2 vs 1): the decrease requires the **badged** product's baseline to
    be *much larger* than the unbadged one's, `α_A0 ≫ α_B0` (numeric example `α_A0 = 64`, `α_B0 = 8`).
  - **Proposition 5** (situation 3 vs 1): when *both* products are badged, the green inflow is added
    *symmetrically*, so the share gap mechanically shrinks; the sufficient condition is just the same
    "non-sustainability baselines ≫ `ρ_0`" used for demand.

So each finding individually lives in the model. The real question is whether they share an address.

## 3. The core problem: findings 3 and 4 want incompatible worlds

Two ways to see it.

**(a) Within the selective regime, the conditions contradict each other.** Findings 3 and 4 are both
statements about situation 2 (selective badging), and they impose *opposite* requirements on the same
primitive, the gap `α_A0 − α_B0`:

- **Prop 3 (selective badging is the platform's optimum)** needs `α_A0 − α_B0 < 0` — the badged
  product is *slightly weaker* than its rival.
- **Prop 4 (selective badging lowers concentration)** needs `α_A0 ≫ α_B0` — the badged product is
  *much stronger*.

You can't have `α_A0` simultaneously a hair below `α_B0` and far above it. So under one fixed
parameterization the model delivers **{1, 2, 3}** *or* **{1, 2, 4}**, but **not all four at once** in
the regime the empirics actually emphasize. That's my headline answer: **no, not jointly — at least
not in the two-product model as written.**

**(b) The "clean" concentration result lives in the wrong regime.** Proposition 5 *does* give a robust,
symmetric concentration drop — but only when **both** products are badged (situation 3). That's the
*opposite* of finding 3, which says the optimum is *selective*. So you can route to {1, 2, 4} via
Prop 5, but then badging is no longer selective and you lose finding 3. The model is essentially
forced to choose: be selective (situation 2, Prop 3) and give up a clean concentration story, or
badge everyone (situation 3, Prop 5) and give up selectivity.

What's reassuring about this read is that **the paper's own empirics hedge in the same direction.**
In Section 6.3 they note the badge "might *also* increase market concentration, as the demand effect
is strongest for large brands," and that small brands benefit more than medium ones — i.e., the net
HHI effect they estimate is negative (Table 7: coefficient ≈ −324, p ≈ 0.002), but the *mechanism* is
genuinely mixed. The model's inability to pin findings 3 and 4 to one parameter region is, I think, a
theoretical reflection of that same empirical ambiguity, not just an artifact.

Two smaller things I noticed:

- **Condition (3) wording.** Prop 3 glosses `0.67 < z < 0.89` as "product differentiation between the
  two sellers is sufficiently *high*." But `z` is *similarity* (the paper says larger `z` = more
  similar), so a high-`z` window reads to me as *low* differentiation — the reverse of the verbal
  description. Probably loose wording, but it genuinely confused me on a first pass.
- **Discreteness of `I0`.** With two products, "selective" can only mean "badge one of two," and
  `I0 ∈ {0, 0.5, 1}`. The empirical fact is a *continuous* penetration (≈35%), so the model is
  matching a continuous outcome with a three-point grid. It's suggestive rather than tight, and it's
  why finding 3 ("around 50%") is really "the middle of three points" rather than a derived fraction.

## 4. Modifications that would let all four hold together

Roughly in order of how much I think each buys you:

1. **Drop the "green buys only badged" knife-edge.** Let green consumers have an *elevated but finite*
   premium for badged goods while still able to buy unbadged ones at lower utility. The all-or-nothing
   rule is what makes the badged product's share swing so violently, which is exactly what couples
   findings 3 and 4 to the sign of `α_A0 − α_B0`. Softening it decouples "who is profitable to badge"
   from "what badging does to shares" — the single change most likely to let 3 and 4 coexist.

2. **Reframe the badge as *information / uncertainty reduction*, not a pure utility shifter.** Right
   now the badge adds expected utility (`ρ_i G_j`). If instead it *reduces the variance* of perceived
   sustainability value (a disclosure story), the biggest gain accrues to the product consumers were
   most unsure about — plausibly the smaller, less-known brand. That yields higher demand, a price
   premium, *and* share equalization through one mechanism that actually matches the "helps the
   underdog" empirical narrative, instead of Prop 4's "badge the dominant brand."

3. **Go from two products to a continuum of sellers with heterogeneous `f_j`, and let `I0` be
   continuous.** Then the badged *fraction* is genuinely endogenous: the platform's optimum can be an
   interior fraction (finding 3, and now a real prediction of ~35–50% rather than "the middle point"),
   while concentration is computed over the whole distribution (finding 4). More work, but it's what
   turns the empirical 35% from a coincidence into a test.

4. **Re-derive concentration under Prop 3's region instead of a separate one.** Intuitively, if you
   badge the *cleaner-but-slightly-weaker* product A (`α_A0 < α_B0`, as Prop 3 wants) and the green
   inflow lifts A's share toward ½, concentration should fall — which is finding 4, obtained in the
   *same* world as finding 3. The paper instead proves finding 4 under the opposite ordering
   (`α_A0 ≫ α_B0`). I'd want to see whether a *necessary* (not just the stated *sufficient*) condition
   for `|MS_A(2) − ½| < |MS_A(1) − ½|` can be satisfied inside Prop 3's band; if so, all four reconcile
   without changing the model at all, just the proposition.

5. **(Secondary) Endogenize `r` or allow entry.** Holding commission fixed is fine for tractability,
   but if lower concentration invites small-brand entry or a commission response, that feedback could
   stabilize all four jointly. I'd treat this as a robustness extension, not the core fix.

## 5. Bottom line

The model cleanly explains the price and demand findings, and it can explain *either* selective
badging being optimal (Prop 3) *or* the badge reducing concentration (Props 4/5) — but not both at
once. In the selective regime the two findings demand contradictory orderings of `α_A0` vs `α_B0`
(slightly below vs far above), and the one robust concentration result (Prop 5) only holds when
*everyone* is badged, which kills selectivity. The single most effective fix is to relax the "green
consumers buy only badged products" assumption — ideally recasting the badge as variance/uncertainty
reduction — because that breaks the rigid link between *which* product is worth badging and *what*
badging does to market shares, which is the knot currently keeping findings 3 and 4 apart.

---

*Caveats: I'm confident about the qualitative contradiction (the sign of `α_A0 − α_B0` required by
Prop 3 vs Prop 4) since both are stated explicitly in the paper. I was less able to fully re-derive
the exact bounds in the HHI comparisons (Eqs. 42–44) by hand from the PDF, so for those I'm relying on
the paper's stated sufficient conditions and numerical examples rather than an independent derivation —
if I had more time I'd reproduce the `|MS_A − ½|` algebra symbolically to check whether Prop 3's region
can be made compatible with a concentration decrease, which is the crux of modification #4.*
