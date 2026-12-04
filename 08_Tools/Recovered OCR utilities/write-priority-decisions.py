import json
from pathlib import Path
work = Path("work/priority-sheets")
folder = Path("outputs/ocr/review")
ids = json.loads((work / "ids.json").read_text())
records = {}
rechecks = {
    33: "Figure 4.24 compares total national carbon emissions and emissions per person. This Caribbean callout belongs to the total-emissions panel, with examples including Haiti and Jamaica.",
    34: "The full Figure 4.24 shows these small African callouts in the emissions-per-person panel. Visible examples include Zambia, Comoros, Mozambique and São Tomé and Príncipe.",
    36: "The world vegetable row of Figure 7.23 shows production as 11,59,179 in thousands of metric tonnes, and productivity as 19.7 metric tonnes per hectare. The graphic states 2012–13 data, while the Thai caption says 2015.",
    67: "Figure 3.6 shows daylight durations at 10° latitude intervals. This crop is part of the December solstice illustration and includes 18 h 27 min, 16 h 18 min, 14 h 52 min, and 13 h 56 min.",
    68: "The lines with the label SUN are part of Figure 3.6, which compares the two solstices and the equinoxes. The visible durations beside the December globe include 13 h 56 min and 14 h 52 min.",
    70: "In Figure 3.50, the Japan label gives a daily average of hourly values for suspended particulate matter and says it shall not exceed 100 μg/m³. This is a historical figure annotation.",
    170: "Figure 1.11 annotates its reference line as a global replacement fertility rate of 2.3 in 2015. The separate textbook note below uses 2.1 as a general benchmark.",
    171: "The full Figure 6.3 identifies the fragment as the 3-digit column group in an illustrative random-number table. The table also has 2-, 4-, and 5-digit groups.",
}
for line in (work / "decisions.txt").read_text(encoding="utf-8-sig").splitlines():
    number, status, note = line.split("|", 2)
    index = int(number)
    region = ids[index - 1]
    if index in rechecks:
        status, note = "verified", rechecks[index]
    assert region not in records and status in {"verified", "source detail"}, (region, status)
    records[region] = {"status": status, "note": note}
checks = json.loads((folder / "scan-checks.json").read_text(encoding="utf-8-sig"))
for check in checks:
    if "region" in check:
        assert check["region"] not in records
        records[check["region"]] = {"status": "verified", "note": check["reading"] + ". " + check["finding"]}
data = json.loads((folder / "regions.json").read_text(encoding="utf-8"))
expected = {region["id"] for page in data["pages"] for region in page["regions"] if region.get("first_pass")}
assert len(expected) == 202 and expected == records.keys()
ordered = {key: records[key] for key in sorted(records)}
(folder / "priority-decisions.json").write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print({status: sum(r["status"] == status for r in ordered.values()) for status in ("verified", "source detail")})
