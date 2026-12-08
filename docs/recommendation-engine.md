# The recommendation engine

`backend/app/services/engine.py` is a pure module: it takes a body profile and
a list of chart rows, and returns a recommendation payload. No database access,
no I/O, no randomness. The same inputs always produce the same output, which is
what makes the result explainable and testable.

## 1. Ease

For each dimension the engine computes **ease** — how much room the finished
garment leaves over the body:

```
chest ease    = garment chest circumference − body chest circumference
shoulder ease = garment shoulder width − body shoulder width
waist ease    = garment waist circumference − body waist circumference
length delta  = garment body length − expected body length for your height
```

Positive chest ease is normal. Zero or negative ease means the fabric must
stretch to close — which is what "skinny" means.

## 2. Tolerance bands

Every fit type has a band per dimension. These are **configurable heuristics**,
not universal fashion standards — brands label cuts inconsistently, which is the
problem the product exists to solve.

| Fit | Chest ease (cm) | Waist ease (cm) | Shoulder ease (cm) |
|---|---|---|---|
| Skinny | 0 – 3 – 7 | −2 – 1 – 4 | −1.5 – 0 – 1.5 |
| Slim | 3 – 6 – 10 | 0 – 3 – 7 | −1 – 0.5 – 2.5 |
| Athletic | 7 – 11 – 16 | −2 – 1 – 5 | 1 – 2.5 – 5 |
| Regular | 9 – 13 – 18 | 3 – 7 – 12 | 1 – 2.5 – 4.5 |
| Straight | 10 – 14 – 19 | 4 – 8 – 13 | 1 – 3 – 5 |
| Relaxed | 15 – 20 – 26 | 9 – 14 – 20 | 3 – 5 – 7.5 |
| Boxy | 17 – 22 – 28 | 10 – 15 – 21 | 4 – 6.5 – 9 |
| Oversized | 22 – 28 – 36 | 15 – 21 – 28 | 6 – 9 – 12 |

*(lo – ideal – hi.)* Heavier categories shift the whole band: hoodies add 5 cm of
chest ease, sweatshirts 4, casual shirts 1, formal shirts −1.

## 3. Scoring a dimension

```
inside the band:  1.0 − 0.12 × |ease − ideal| / half_width      → 1.00 … 0.88
outside the band: 0.88 × exp(−distance² / (2σ²))                → 0.88 … 0.00
```

σ is the band width × 0.62 (minimum 2.5 cm). The Gaussian decay means one
centimetre outside the band is barely penalised, while twelve centimetres outside
scores near zero — and the curve is smooth, so adjacent sizes rank sensibly
instead of falling off a cliff.

Worked chest example: Regular Fit, band 9–18 cm, ideal 13. A garment with
9.5 cm of chest ease scores
`1 − 0.12 × |9.5 − 13| / 5 = 0.916`. The same garment at 30 cm of ease scores
`0.88 × exp(−(30−18)² / (2 × 5.58²)) = 0.088`.

## 4. Weighted score

| Dimension | T-shirts | Casual shirts | Formal shirts | Hoodies | Sweatshirts |
|---|---|---|---|---|---|
| Chest | 35% | 30% | 30% | 34% | 34% |
| Shoulder | 25% | 25% | 28% | 20% | 22% |
| Waist | 15% | 20% | 22% | 11% | 11% |
| Length | 15% | 15% | 12% | 20% | 18% |
| Fit preference | 10% | 10% | 8% | 15% | 15% |

```
score = Σ (dimension_score × weight) / Σ (weight of dimensions with data)
```

Weights are normalised over the dimensions that could actually be computed, so a
missing waist measurement does not silently become a zero. The response reports
`applied_weight` per dimension so the redistribution is visible.

**Fit preference** scores the garment's declared fit against the one the user
asked for: identical 1.0, adjacent 0.62 (e.g. regular ↔ relaxed), two steps 0.34
(regular ↔ slim), further 0.14.

**Length** compares the garment length with `height × category factor` plus a
per-fit offset (t-shirt 0.405 × height; hoodie 0.445). It is a target, not a
measurement the user supplies — documented as a heuristic.

## 5. Confidence

```python
balance  = sqrt(coverage × profile_completeness)
quality  = 0.5 × data_quality_factor + 0.5 × balance
raw      = 100 × (0.62 × score + 0.38 × quality) × (0.75 + 0.25 × profile_completeness)
ceiling  = {"verified": 98, "illustrative_sample": 88, "unavailable": 65}
confidence = clamp(raw, 15, ceiling)
```

- `coverage` — share of the weighted dimensions actually scored.
- `profile_completeness` — how much of chest / shoulder / waist / height is filled in.
- `data_quality_factor` — verified 1.0, illustrative sample 0.82.

A perfect chest match on a profile with only a chest measurement lands around
70%. Complete data against verified rows can reach 98%. **Sample data can never
exceed 88%** — the numbers themselves are unverified, so the answer cannot
pretend otherwise. The label is `high` (≥80), `moderate` (≥60) or `low`.

## 6. Reference-size nudge

If the user saved "H&M, T-shirt, size M, comfortable", any candidate with size M
gets up to +0.03 on its final score, with a sentence in the explanation. The
bonus is capped so it can never overturn a clearly better measurement match.

## 7. Ranking, alternatives and explanations

Candidates are ranked by score, then by data quality, then by smallest chest
difference. The response contains:

- `recommended_size` / `recommended_fit` — the winner.
- `alternatives` — the size immediately below and above, labelled *Tighter
  appearance* / *Looser appearance*, with their scores.
- `second_best` — the next best distinct size.
- `size_ladder` — every row scored, for transparency.
- `measurements` — body value, garment value, difference and target band per
  dimension.
- `components` — the weight and score of each dimension.
- `explanation` / `explanation_lines` — sentences generated from those numbers.

None of the sentences are hardcoded per size; they are assembled from the computed
eases, bands and data-quality flags.

## 8. Estimating a body from a worn size

`estimate_body_from_chart()` inverts the ease model: given a size the user wears
at a known brand, it subtracts that fit's ideal ease from the garment
measurements to estimate the body. Used only by *Compare My Size* when the
profile is empty, always flagged `measurements_estimated: true`, and confidence
falls because height (and therefore length scoring) is unknown.

## Changing the model

Edit `app/services/fit_reference.py`. Every constant is named, commented and
covered by tests in `backend/tests/test_engine.py`. If you change a band or a
weight, add a test that demonstrates the new behaviour — and remember that the
numbers are heuristics, so document them as such in the UI copy.
