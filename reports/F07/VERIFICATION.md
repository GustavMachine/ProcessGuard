# ProcessGuard V0.7 verification

The checks below use the official BPI Challenge 2019 download. The [preliminary release audit](ACCEPTANCE.md) records the starting state. This report records the subsequent release checks.

| Area | Evidence |
|---|---|
| Source | The conference archive SHA-256 is `43edc7abe7b53c75f53f91b6720ba20878de8a3216b5202ae22a0442b92e9c9a`. The inflated XES MD5 is `4eb909242351193a61e1c15b9c3cc814`. DOI metadata lists CC BY 4.0. |
| F00–F01 | 251,734 traces with unique case IDs, 1,595,923 events, 76,349 purchasing documents and 42 activities. The four published counts match. SQLite rows, source SHA-256 and foreign keys reconcile. |
| F02 | 11,973 variants and 498 distinct directly-follows transitions. Variant counts sum to 251,734. Transition counts sum to 1,344,189. The log contains 233,463 adjacent timestamp ties and 132,748 repeated event-attribute signatures, retained in staging. |
| F03 | Every item reconciles to its case evidence and one disposition. The four raw categories match the published challenge analysis. All 172,342 exact-value candidate pairs remain unverified. |
| F04 | 88,025 eligible items reconcile to the rule profiles. An independent grouped-score calculation agrees with all 12 sensitivity scenarios. Each policy selects 100 cases and leaves 87,925 pending at the base capacity. |
| F05 | The public payload matches F00 and F02–F04 aggregates and contains no case IDs, selection positions or event-position evidence. Anonymous Edge checks covered all eight sections, four source counts, search, the capacity control and a 390 px viewport. The downloaded JavaScript payload matched the local export SHA-256. |
| F06 CSV and Excel | Five release CSVs match the local exports byte for byte. The original three-sheet control workbook was populated and recalculated. All five original formulas and their saved values were verified, including a change-and-restore check. |
| F06 Power BI | The programmatic six-page PBIP opened in Power BI Desktop. Power BI MCP refreshed five import tables and maintained measure descriptions. All six pages rendered. The standalone PBIX was saved, reopened and checked with 60 DAX values covering headline metrics, three zero deltas, policy rows, category filter isolation and review profiles. |
| Fixture regression | The 45-test Python suite passed on Windows under pytest and unittest. The Windows staging publication remains exclusive. |
| F07 public release | The GitHub repository and Pages dashboard were both accessible anonymously. [Repository](https://github.com/GustavMachine/ProcessGuard) · [Dashboard](https://gustavmachine.github.io/ProcessGuard/) · [Fixture CI](https://github.com/GustavMachine/ProcessGuard/actions/workflows/f00.yml) |

## Observed results

| Disposition | Items |
|---|---:|
| Review | 679 |
| Indeterminate | 87,346 |
| No flag observed | 163,709 |
| Total | 251,734 |

| Base policy | Selected | Pending | Assumed utility |
|---|---:|---:|---:|
| Source order | 100 | 87,925 | 109 |
| Review-first | 100 | 87,925 | 901 |
| Weighted top-k | 100 | 87,925 | 1,100 |

The unit is a purchase-order item. The source uses four matching categories. The controls check for observable prerequisites, with separate treatment for invoice-first flows, two-way matching and consignment. An observed prior event cannot establish that it belongs to the cleared invoice. The exact-value pairing heuristic does not establish document identity, partial allocations, invoice-to-order value reconciliation, eligibility for payment, or financial impact. There are no ground-truth violation labels or business acceptance sign-off in this release.

The original challenge asked for category-specific process models, matched-event throughput and document-level deviations. ProcessGuard covers descriptive sequences and elapsed intervals, item-level triage, and a static review-capacity simulation. The event log excludes the approval workflow. Its timestamps span 1948 to 2020, including outliers. Source-order intervals, reversals, repeated activity labels and missing clearance are interpreted within these limits. [Original challenge brief](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/) · [Winning 2019 challenge report](https://icpmconference.org/2019/wp-content/uploads/sites/6/2019/07/BPI-Challenge-Submission-6.pdf)

Source attribution: Boudewijn van Dongen (2019), *BPI Challenge 2019*, 4TU.ResearchData. The workbook, CSVs, model and dashboard contain ProcessGuard derivatives of the log. [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) · [DOI metadata](https://api.datacite.org/dois/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
