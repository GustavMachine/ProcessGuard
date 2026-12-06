# ProcessGuard Power BI

Open [ProcessGuard.pbix](ProcessGuard.pbix) in Power BI Desktop to view the populated report. For source-controlled editing, open [ProcessGuard.pbip](ProcessGuard.pbip) and select **Refresh** to load the embedded aggregate snapshot. The six report pages cover the overview, item categories, rule occurrences, review profiles, policy comparison and data quality.

The semantic model keeps five aggregate tables disconnected because they have different grains. Policy measures require a single policy in their filter context. The model embeds the published CSV contents using the existing Power Query definitions. [CSV tables and manifest](data/)

To rebuild after regenerating the aggregate exports, run `python bi/build_project.py --data data/processed/bi` from the repository root. The original [Power Query definitions](queries/) also support a local folder parameter for manual CSV refresh. The 14 original DAX measures are documented in [measures.dax](measures.dax). The PBIP adds three presentation measures and applies a single-policy guard to the three policy measures.

The output supports operational triage. Document-level matching and financial reconciliation remain unresolved. [Verification report](../reports/F07/VERIFICATION.md)
