"""Validate the partner screen on saved controls. No network access or raw outputs."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "2026-11-29/independent_validation"))
import field_screen as fs

PUBLIC = ROOT / "manuscript/release/2026-11-14/public_live"
RAW = ROOT / "thesis_research/data/lineage_live/2026-11-10"
SPLUNK = "eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f"


def check(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("Input digest mismatch")
    return data


def leaf(row):
    key = (row["Issued Request ID"].strip(), fs.hex_id(row["Serial Number"]),
           fs.hex_id(row["Certificate Hash"], 40))
    if not all(key):
        raise ValueError("Invalid CA association")
    return key


def controls(splunk):
    check(splunk, SPLUNK)
    output = {"splunk": fs.summarize(*fs.read_files([splunk])), "splunk_sha256": SPLUNK}
    manifest = json.loads((PUBLIC / "MANIFEST.json").read_bytes())
    groups = defaultdict(list)
    for case in json.loads(check(PUBLIC / "cases.json", manifest["cases.json"])):
        name = case + "/evidence.json"
        item = json.loads(check(PUBLIC / name, manifest[name]))
        groups[item["cohort"]].append((RAW / case, item))
    if sum(map(len, groups.values())) != 72:
        raise ValueError("Unexpected roster size")
    total = defaultdict(Counter)
    cohorts = {}
    for cohort, entries in sorted(groups.items()):
        xml, snapshots, projected = {}, {}, []
        for folder, item in entries:
            provenance = item["source_provenance"]["selected_source_sha256"]
            key = provenance["events.xml"]
            check(folder / "events.xml", key)
            xml[key] = folder / "events.xml"
            path = folder / "99_ca_bridge.json"
            if path.exists() != (path.name in provenance):
                raise ValueError("Original CA export provenance changed")
            if path.exists():
                text = json.loads(check(path, provenance[path.name]))["stdout"]
                snapshots[folder] = {leaf(row) for row in csv.DictReader(io.StringIO(text))}
            for event in item["events"]:
                if event["event_id"] in fs.TARGETS:
                    projected.append(dict(Computer=event["computer"], Channel="Security",
                                         EventRecordID=event["record_id"], SystemTime=event["recorded_time"],
                                         EventID=event["event_id"], **event["fields"]))
        capture = fs.read_files(xml.values())
        with TemporaryDirectory() as tmp:
            copy = Path(tmp) / "projection.csv"
            with copy.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fs.COLUMNS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(projected)
            release = fs.read_files([copy])
        coverage = Counter(dict.fromkeys(("successful_uses", "in_own_capture", "only_in_another_trial_export",
            "absent_from_all_original_cohort_exports", "in_final_selected_record"), 0))
        # This upper bound allows future snapshots. Never use it as a first-stage prediction.
        inventory = set().union(*snapshots.values())
        for folder, item in entries:
            if item["reported_outcome"] == "certificate_authentication_rejected":
                continue
            if len(item["ca_rows"]) != 1:
                raise ValueError("Unexpected final CA table")
            key = leaf(item["ca_rows"][0])
            coverage["successful_uses"] += 1
            coverage["in_final_selected_record"] += 1
            if key in snapshots.get(folder, set()):
                coverage["in_own_capture"] += 1
            elif key in inventory:
                coverage["only_in_another_trial_export"] += 1
            else:
                coverage["absent_from_all_original_cohort_exports"] += 1
        row = dict(source=fs.summarize(*capture), projection=fs.summarize(*release),
                   paired=fs.compare(capture[0], release[0]), coverage=coverage,
                   inventory={"distinct_xml": len(xml), "roster_paths": len(entries),
                              "paths_with_original_ca_export": len(snapshots)})
        if row["source"]["screen_successes"] != coverage["successful_uses"]:
            raise ValueError("Screen and roster disagree")
        for k, counts in row.items():
            total[k].update(counts)
        cohorts[cohort] = row
    output.update(lab_by_cohort=cohorts, lab_sums=total)
    return output


if __name__ == "__main__":
    print(json.dumps(controls(Path(sys.argv[1])), indent=2, sort_keys=True))
