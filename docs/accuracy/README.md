# AEGIS flood model — accuracy charts

Charts of the **measured** accuracy of `backend/agents/prediction.py`, generated
from the numbers in [`backend/validation/RESULTS.md`](../../backend/validation/RESULTS.md).
Nothing here is invented, smoothed, or cherry-picked: the figures are chosen to
show where the model fails.

```bash
cd backend && .venv/bin/python validation/accuracy_charts.py
# regenerates every PNG in this folder
```

`matplotlib` is a **dev-only** dependency — the server never imports it, so it is
not in `requirements.txt`.

---

## The one-line summary

**High precision, low recall, no threshold.** The model will usually put
*historically flood-prone* places near the top. It cannot tell you which
specific zones will flood in a given event, and it does not reliably
distinguish a flood from a quiet month.

| Chart | What it shows |
|---|---|
| [`00_summary_card.png`](00_summary_card.png) | All three headline metrics plus the licence/limits table |
| [`01_precision_vs_recall.png`](01_precision_vs_recall.png) | Per event: precision looks excellent, recall is ~0.2 |
| [`02_static_ranking_failure.png`](02_static_ranking_failure.png) | The structural problem — the ranking barely changes with conditions |
| [`03_spatial_lift.png`](03_spatial_lift.png) | Why per-zone forcing beats reweighting |
| [`04_tuning_ceiling.png`](04_tuning_ceiling.png) | Why the in-sample weight tuning was deliberately **not** shipped |
| [`05_spearman.png`](05_spearman.png) | Rank correlation is weak in every event |

---

## Measured results (Bangladesh stations, shipped weights)

Validation set: 7 flood events from 20,544 monthly records across 33 real
climate stations (1948–2013). `precision@5` / `recall@5` / Spearman ρ of the
predicted top-5 against the recorded `Flood?` label.

| event | zones | flooded | precision@5 | recall@5 | ρ |
|---|---:|---:|---:|---:|---:|
| 1998-07 | 32 | 29 | 1.000 | 0.172 | 0.168 |
| 2004-09 | 32 | 28 | 0.800 | 0.143 | 0.276 |
| 2011-08 | 33 | 30 | 1.000 | 0.167 | 0.421 |
| 1997-06 | 32 | 9 | 0.600 | 0.333 | 0.335 |
| 2005-08 | 32 | 19 | 1.000 | 0.263 | 0.541 |
| 1956-06 | 16 | 14 | 1.000 | 0.357 | 0.205 |
| 2009-10 *(dry control)* | 33 | 1 | **0.000** | 0.000 | 0.056 |
| **mean** | | | **0.771** | **0.205** | **0.286** |

### Read the numbers this way

- **The 1.000 precisions are near-trivial.** In 1998-07, 2011-08 and 2005-08,
  29–30 of 33 stations flooded. Almost any plausible pick is a "hit."
- **Recall is the honest headline: 0.205.** The model surfaces roughly one in
  five of the zones that actually flooded.
- **The dry control is the most damaging result: precision 0.000.** With 1 of 33
  stations flooded, the model still ranked five zones as at-risk as confidently
  as in a real flood. There is no flood/no-flood threshold in the function.
- **The ranking is largely static.** The same five stations occupy the top in
  six of seven events, because the shipped function applies *one* rainfall and
  *one* river level uniformly across zones — so ranking is decided by terrain
  and historical risk, not by conditions.

### Two documented improvements, one deliberately not taken

- **Per-zone forcing** (feeding each zone its own rainfall/river value): mean
  precision 0.771 → 0.829, mean ρ 0.286 → 0.394. **Not implemented** — it
  changes the input contract, and the dry control stays at 0.000 regardless, so
  it does not fix the missing threshold.
- **Weight tuning** (raising historical weight to ~0.4–0.5): +0.03 precision,
  +0.14 recall — but **in-sample/overfit** on these same 7 events. Deliberately
  not shipped; shipped weights were kept and the limitation documented instead.

### Kerala 2018 (secondary case study)

14 districts, real CWC/IMD rainfall. **The model mis-ranked the two worst-hit
districts**: Idukki (highest rainfall in the state) ranked 6th and Wayanad
catastrophic landslides) ranked 14th of 14 — because the elevation factor
`1/(1+elev/10)` actively punishes high terrain and cannot see highland or
reservoir-driven flooding.

---

## What these charts license you to claim

**Safe:**
- "The prediction is an explainable, deterministic, reproducible ranking of
  *historically flood-prone* zones."
- "It was backtested against real historical flood records, and the failure
  modes are published."

**Not safe — do not say these:**
- "AEGIS predicts which zones will flood." (recall 0.21)
- "AEGIS detects flood conditions." (control event precision 0.00)
- "Probabilities are calibrated." (the formula floors at 0.315; see
  `LIMITATIONS.md` §3)
- "Validated for highland, coastal-surge, or dam-release flooding." (none of
  these are modelled)

These caveats are not new — they are the same ones in
[`LIMITATIONS.md`](../../LIMITATIONS.md) §2–§3, and this folder exists to make
them visible at a glance rather than buried in prose.

## Provenance

- **Bangladesh:** Gauhar, Das & Moury (2021), *Prediction of Flood in Bangladesh
  using k-Nearest Neighbors Algorithm*, IEEE ICREST 2021, pp. 357–361 —
  github.com/n-gauhar/Flood-prediction. No license file (default copyright);
  local use with citation.
- **Kerala:** India Flood Inventory v4 (Saharia et al. 2021, *Natural Hazards*,
  DOI 10.1007/s11069-021-04698-6); Zenodo 10.5281/zenodo.16994648, **CC-BY-NC 4.0**
  — non-commercial use only.
- **Rainfall (Kerala):** CWC *Study Report: Kerala Floods of August 2018*, Table 3.

Full detail, including field-mapping assumptions and the river-stage proxy, is
in [`RESULTS.md`](../../backend/validation/RESULTS.md) §1–§2.
