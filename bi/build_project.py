"""Build the portable PBIP snapshot from the reconciled F06 exports."""

import argparse
import csv
import json
from pathlib import Path

BI = Path(__file__).resolve().parent
FABRIC = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT = "item/report/definition/"
TABLES = ("summary", "categories", "rules", "profiles", "policies")
MEASURES = {
    "Category Cases": ("categories", "SUM('categories'[cases])"),
    "Profile Cases": ("profiles", "[Eligible Cases]"),
    "Disposition Cases": (
        "summary",
        """CALCULATE(SUM('summary'[value]), KEEPFILTERS('summary'[metric] IN {"review", "indeterminate", "no_flag_observed"}))""",
    ),
}
DESCRIPTIONS = {
    "Review Cases": "Purchase-order items with at least one review signal. This count supports triage.",
    "Rule Occurrences": "Rule hits across purchase-order items. A single item can contribute several occurrences.",
    "Assumed Utility": "Weighted score under the review simulator assumptions. Evaluated for one policy at a time.",
}


def dump(root, path, value):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def schema(path, schema_version, **fields):
    return {"$schema": f"{FABRIC}{path}/{schema_version}/schema.json", **fields}


def build_model(root, data):
    measures = dict(MEASURES)
    for line in (BI / "measures.dax").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("//"):
            continue
        name, expression = line.split(" = ", 1)
        home = next((table for table in TABLES if f"'{table}'[" in expression), "summary")
        if home == "policies":
            expression = f"IF(HASONEVALUE('policies'[policy]), {expression})"
        measures[name] = (home, expression)
    tables = []
    for table in TABLES:
        path = data / f"{table}.csv"
        content = path.read_text(encoding="utf-8")
        headers = next(csv.reader(content.splitlines()))
        query = (BI / "queries" / f"{table}.m").read_text(encoding="utf-8")
        # The embedded snapshot refreshes without an absolute path or credentials.
        literal = '"' + content.replace('"', '""').replace('\n', '#(lf)') + '"'
        query = query.replace(f'File.Contents(DataFolder & "/{table}.csv")', f"Text.ToBinary({literal})")
        tables.append({
            "name": table,
            "columns": [
                {"name": column, "sourceColumn": column, "summarizeBy": "none",
                 "dataType": "string" if f'{{"{column}", type text}}' in query else "int64"}
                for column in headers
            ],
            "partitions": [{"name": table, "mode": "import", "source": {"type": "m", "expression": query.splitlines()}}],
            "measures": [
                {"name": name, "expression": expression, "formatString": "0.00%" if name == "Review Share" else "#,0",
                 **({"description": DESCRIPTIONS[name]} if name in DESCRIPTIONS else {})}
                for name, (home, expression) in measures.items() if home == table
            ],
        })
    model = root / "ProcessGuard.SemanticModel"
    dump(model, "definition.pbism", {"version": "4.0", "settings": {"qnaEnabled": False}})
    dump(model, "model.bim", {
        "name": "ProcessGuard", "compatibilityLevel": 1601,
        "model": {"culture": "en-US", "sourceQueryCulture": "en-US",
                  "defaultPowerBIDataSourceVersion": "powerBI_V3", "tables": tables},
    })
    return measures


def field(table, name, kind="Column", label=None):
    return {
        "field": {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}", "nativeQueryRef": label or name, "active": True,
        **({"displayName": label} if label else {}),
    }


def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


def visual(page, name, kind, bounds, roles=None, title=None, objects=None):
    x, y, width, height = bounds
    body = {"visualType": kind, "drillFilterOtherVisuals": True}
    if roles:
        body["query"] = {"queryState": {role: {"projections": fields} for role, fields in roles.items()}}
    if title:
        body["visualContainerObjects"] = {"title": [{"properties": {
            "show": literal("true"), "text": literal("'" + title.replace("'", "''") + "'"),
        }}]}
    if objects:
        body["objects"] = objects
    dump(page, f"visuals/{name}/visual.json", schema(
        REPORT + "visualContainer", "2.7.0", name=name,
        position={"x": x, "y": y, "width": width, "height": height, "z": y * 100 + x, "tabOrder": y * 100 + x},
        visual=body,
    ))


def textbox(page, name, bounds, text, size):
    visual(page, name, "textbox", bounds, objects={"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": text, "textStyle": {"fontFamily": "Segoe UI", "fontSize": f"{size}pt", "color": "#16334A"}}]},
    ]}}]})


def build_report(root, data, measures):
    report = root / "ProcessGuard.Report"
    dump(root, "ProcessGuard.pbip", schema("pbip/pbipProperties", "1.0.0",
         version="1.0", artifacts=[{"report": {"path": report.name}}]))
    dump(report, "definition.pbir", schema("item/report/definitionProperties", "2.0.0",
         version="4.0", datasetReference={"byPath": {"path": "../ProcessGuard.SemanticModel"}}))
    dump(report, "definition/version.json", schema(REPORT + "versionMetadata", "1.0.0", version="2.0.0"))
    dump(report, "definition/report.json", schema(REPORT + "report", "3.4.0",
         themeCollection={"baseTheme": {"name": "CY24SU06", "type": "SharedResources",
         "reportVersionAtImport": {"visual": "1.8.91", "report": "2.0.91", "page": "1.3.91"}}},
         resourcePackages=[{"name": "SharedResources", "type": "SharedResources", "items": [
             {"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"},
         ]}]))
    pages = report / "definition/pages"
    specs = {
        "Overview": ("Executive overview", "BPI Challenge 2019 · One case per purchase-order item · Review signals for triage"),
        "Categories": ("Category mix", "Purchase-order items by source matching category"),
        "Rules": ("Rule inventory", "Occurrences count rule hits. An item can contribute multiple hits."),
        "Profiles": ("Review profiles", "Eligible items grouped by distinct review and uncertainty rule counts"),
        "Policies": ("Policy comparison", "Capacity 100 · Equal review effort · Assumed utility weights 5 and 1"),
        "Quality": ("Data quality", "Reconciliation deltas should be zero. External business review remains open."),
    }
    dump(pages, "pages.json", schema(REPORT + "pagesMetadata", "1.1.0",
         pageOrder=list(specs), activePageName="Overview"))
    for name, (title, subtitle) in specs.items():
        page = pages / name
        dump(page, "page.json", schema(REPORT + "page", "2.0.0", name=name, displayName=title,
             displayOption="FitToPage", width=1280, height=700))
        textbox(page, "heading", (32, 18, 1216, 54), title, 26)
        textbox(page, "scope", (32, 76, 1216, 42), subtitle, 13)
        textbox(page, "source", (32, 642, 1216, 42),
                "B.F. van Dongen · BPI Challenge 2019 · 4TU.ResearchData · CC BY 4.0 · ProcessGuard aggregates", 11)

    def metric(name):
        return field(measures[name][0], name, "Measure")

    def cards(page, *names):
        for index, name in enumerate(names):
            visual(pages / page, f"card{index}", "card", (32 + index * 406, 132, 380, 128),
                   {"Values": [metric(name)]}, objects={"labels": [{"properties": {
                       "labelDisplayUnits": literal("1D"),
                   }}]})

    def bar(page, category, value, title, bounds=(32, 132, 1216, 488)):
        visual(pages / page, "bar", "clusteredBarChart", bounds,
               {"Category": [category], "Y": [metric(value)]}, title)

    cards("Overview", "Observed Cases", "Observed Events", "Review Share")
    bar("Overview", field("summary", "metric", label="Disposition"), "Disposition Cases",
        "Item dispositions", (32, 276, 1216, 344))
    bar("Categories", field("categories", "category", label="Matching category"), "Category Cases", "Items by category")
    bar("Rules", field("rules", "rule", label="Rule"), "Rule Occurrences", "Review and uncertainty rule occurrences")
    visual(pages / "Profiles", "matrix", "pivotTable", (32, 132, 1216, 488), {
        "Rows": [field("profiles", "review_rules", label="Review rules")],
        "Columns": [field("profiles", "uncertain_rules", label="Uncertainty rules")],
        "Values": [metric("Profile Cases")],
    }, "Eligible items by rule profile")
    policy = field("policies", "policy", label="Policy")
    bar("Policies", policy, "Assumed Utility", "Assumed utility by policy", (32, 132, 1216, 270))
    visual(pages / "Policies", "comparison", "tableEx", (32, 422, 1216, 190),
           {"Values": [policy, metric("Selected Cases"), metric("Pending Cases"), metric("Assumed Utility")]},
           "Selected and pending items")
    cards("Quality", "Disposition Delta", "Category Delta", "Eligible Delta")
    manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
    textbox(pages / "Quality", "checksum", (32, 298, 1216, 62), f"Source SHA-256  {manifest['source_sha256']}", 13)
    textbox(pages / "Quality", "limitations", (32, 378, 1216, 105),
            "Review signals indicate items to investigate. Document-level matching and financial reconciliation remain unresolved. "
            "The policy comparison models queue selection under assumed utility and equal effort.", 15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=BI / "data")
    parser.add_argument("--output", type=Path, default=BI)
    args = parser.parse_args()
    build_report(args.output, args.data, build_model(args.output, args.data))
