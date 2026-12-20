"""One full LANL WLS day. Count authentication records and screen the released fields."""
import argparse
import bz2
from collections import Counter, defaultdict
import json
from pathlib import Path

from fetch_sources import DAY_SHA, file_hash

FIELDS = ("PreAuthType", "CertIssuerName", "CertSerialNumber", "CertThumbprint")
TARGETS = (4768, 4886, 4887)


def summarize(lines):
    fields, status, shapes = Counter(), Counter(), Counter()
    grouped, sources = Counter(), defaultdict(set)
    # Count distinct field vectors within the released domain, account and time.
    # Preserve missing keys separately from present keys with a null value.
    vectors = set()
    reduced = Counter()
    counts = Counter(dict.fromkeys(("records", "4768", "4886", "4887", "success_with_grouping_fields"), 0))
    for raw in lines:
        counts["records"] += 1
        # Each targeted numeric EventID has its decimal digits in the JSON line.
        if not (b"4768" in raw or b"4886" in raw or b"4887" in raw):
            continue
        row = json.loads(raw)
        eid = int(row["EventID"])
        if eid not in TARGETS:
            continue
        counts[str(eid)] += 1
        if eid != 4768:
            continue
        fields.update(row.keys())
        shapes[",".join(sorted(row))] += 1
        outcome = str(row.get("Status", "unknown")).strip().lower()
        status[outcome] += 1
        if outcome not in {"0", "0x0", "0x00000000"}:
            continue
        if not all(row.get(k) for k in ("DomainName", "UserName")) or row.get("Time") is None:
            continue
        counts["success_with_grouping_fields"] += 1
        key = (row["DomainName"], row["UserName"], row["Time"])
        grouped[key] += 1
        vector = (key, tuple(sorted((k, v) for k, v in row.items()
                                   if k not in ("DomainName", "UserName", "Time"))))
        if vector not in vectors:
            vectors.add(vector)
            reduced[key] += 1
        if row.get("Source"):
            sources[key].add(row["Source"])
    counts["distinct_domain_user_seconds"] = len(grouped)
    counts["multiple_record_groups"] = sum(n > 1 for n in grouped.values())
    counts["records_in_multiple_record_groups"] = sum(n for n in grouped.values() if n > 1)
    counts["multiple_source_groups"] = sum(len(s) > 1 for s in sources.values())
    counts["records_in_multiple_source_groups"] = sum(grouped[k] for k, s in sources.items() if len(s) > 1)
    check = {
        "distinct_released_vectors": len(vectors),
        "rows_collapsed": sum(grouped.values()) - len(vectors),
        "multiple_vector_groups": sum(n > 1 for n in reduced.values()),
        "vectors_in_multiple_vector_groups": sum(n for n in reduced.values() if n > 1),
        "original_rows_in_multiple_vector_groups": sum(grouped[k] for k, n in reduced.items() if n > 1),
        "repeated_groups_with_one_vector": sum(grouped[k] > 1 and n == 1 for k, n in reduced.items()),
    }
    return dict(counts=counts, projection_sensitivity=check,
                fields_4768=fields, status_4768=status, schemas_4768=shapes,
                certificate_field_presence_4768={k: fields[k] for k in FIELDS})


def run(path):
    if file_hash(path) != DAY_SHA:
        raise ValueError("Wrong LANL day or changed input")
    with bz2.open(path, "rb") as source:
        result = summarize(source)
    return {"day": "01", "compressed_sha256": DAY_SHA, **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=Path)
    print(json.dumps(run(parser.parse_args().day), sort_keys=True, indent=2))
