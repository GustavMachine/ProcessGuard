# Análisis de compras, facturación y mejora de procesos

Este proyecto explora cómo revisar grandes volúmenes de registros de compras y facturación para detectar casos que merecen una revisión adicional. Utilicé el registro real BPI Challenge 2019 y preparé controles, reportes y una comparación de estrategias de revisión.

**[Ver demostración interactiva](https://gustavmachine.github.io/ProcessGuard/)** · [English / original technical documentation](README.en.md)

## Resultados y alcance

El análisis abarca 251.734 partidas de compra y 1.595.923 eventos. Se identificaron 679 partidas con señales de revisión; estas señales no prueban errores ni fraude. La conciliación financiera completa sigue pendiente.

## Herramientas utilizadas

Python, SQLite, Excel, Power BI.

## Documentación técnica

A continuación se conserva la documentación original, con sus instrucciones, resultados y limitaciones.

## ProcessGuard V0.7

Purchase-to-pay process intelligence from the BPI Challenge 2019 event log. ProcessGuard preserves source event order, applies item-level review rules, and compares review queues under a fixed capacity.

[Interactive dashboard](https://gustavmachine.github.io/ProcessGuard/) · [Verification report](reports/F07/VERIFICATION.md) · [Excel control workbook](excel/ProcessGuard_Control.xlsx) · [Power BI report (PBIX)](bi/ProcessGuard.pbix) · [Power BI project (PBIP)](bi/ProcessGuard.pbip) · [Aggregate CSV tables](bi/data/)

## Findings

| Observed or derived measure | Result |
|---|---:|
| Purchase-order items | 251,734 |
| Purchase documents | 76,349 |
| Events across 42 activities | 1,595,923 |
| Distinct source-order variants | 11,973 |
| Items with a review signal | 679 |
| Indeterminate items | 87,346 |
| Items with no flag observed | 163,709 |

At capacity 100, source order scored 109, review-first scored 901, and weighted top-k scored 1,100. These are assumed utility scores with weights 5 and 1 and one review slot per item. Source order follows the archive. The scenario does not model queue arrivals, service durations, actual risk probabilities, or realized savings.

## Method

- F00 audits the original XES and reconciles the published counts. F01 stages every trace and event in SQLite with source positions. Apparent duplicate events remain available for analysis.
- F02 computes variants, directly-follows transitions, timestamp quality and observed elapsed intervals. Elapsed gaps describe recorded activity timestamps. Case spans include partial traces and date outliers.
- F03 checks category-specific prerequisites for recorded invoice activities and clearance. It treats tied prerequisites, missing evidence and unresolved adjustments as uncertainty where applicable. Review signals support triage. A case with no flag has no conformance certification.
- F04 compares source order, review-first and exact top-k selection under additive nonnegative utility and equal review effort. This is a static policy comparison.
- F05–F07 provide the public dashboard, aggregate CSV tables, workbook, Power BI project and release evidence. Document-level matching, partial allocation and financial reconciliation remain unresolved.

## Reproduce the analysis

Run from the repository root with Python 3.12. Staging and downstream exports require fresh output paths.

```sh
python -m unittest discover -s tests -v
python download.py
python audit_f00.py data/raw/log_IEEE.xes.gz
python warehouse.py data/raw/log_IEEE.xes.gz data/processed/staging.db
python process_metrics.py data/processed/staging.db reports/F02/diagnostics.json
python compliance.py data/processed/staging.db reports/F03
python optimize.py reports/F03/cases.jsonl reports/F04/policies.json
python export_bi.py --allow-local-derived-data
python dashboard.py --allow-local-derived-data --output docs/local-data.js
python bi/build_project.py --data data/processed/bi
```

GitHub Actions runs fixture tests on source pushes. Its manually dispatched audit job reproduces the real-data pipeline. The public snapshot contains aggregate tables and dashboard data. The archive, staging database and case-level evidence stay local.

## Source and attribution

Boudewijn van Dongen (2019), *BPI Challenge 2019*, 4TU.ResearchData. ProcessGuard parses the event log and produces derived aggregates, review labels and policy simulations. [Dataset and DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Original challenge brief](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/)
