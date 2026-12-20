"""Screen the unlabelled Windows log streams of the eight published SL300 variants."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryFile
from zipfile import ZipFile

from fetch_sources import ARCHIVES, part_name

CERT = ("CertIssuerName", "CertSerialNumber", "CertThumbprint")
FIELDS = ("PreAuthType", *CERT)
NAMES = ("lines", "security", "events_4768", "events_4886", "events_4887",
         "successful_4768", "unknown_status", "failed_4768", "successful_type2",
         "successful_type15_16_17", "any_certificate_value", "success_with_certificate_value",
         "unavailable_grouping_fields", "success_domain_user_seconds", "multiple_record_groups",
         "records_in_multiple_record_groups", "repeated_target_record_ids")


def present(value):
    return value is not None and str(value).strip().lower() not in ("", "-", "null", "(null)", "n/a")


def number(value):
    value = str(value).strip().lower()
    return int(value, 16 if value.startswith("0x") else 10) if re.fullmatch(r"0x[0-9a-f]+|[0-9]+", value) else None


def summarize(lines):
    counts = Counter(dict.fromkeys(NAMES, 0))
    frequency, groups, seen = Counter(), Counter(), set()
    present_keys = Counter(dict.fromkeys(FIELDS, 0))
    for raw in lines:
        row = json.loads(raw)
        counts["lines"] += 1
        win = row.get("winlog", {})
        if win.get("channel", "").casefold() != "security":
            continue
        counts["security"] += 1
        code = str(win.get("event_id", row.get("event", {}).get("code")))
        if code not in ("4768", "4886", "4887"):
            continue
        if str(row.get("event", {}).get("code", code)) != code:
            raise ValueError("Windows and normalized event codes differ")
        counts["events_"+code] += 1
        key = (win["computer_name"], win["record_id"])
        counts["repeated_target_record_ids"] += key in seen
        seen.add(key)
        if code != "4768":
            continue
        data = win.get("event_data", {})
        present_keys.update(k for k in FIELDS if k in data)
        has_cert = any(present(data.get(k)) for k in CERT)
        status, kind = number(data.get("Status")), number(data.get("PreAuthType"))
        frequency[f"{status}/{kind}"] += 1
        counts["any_certificate_value"] += has_cert
        if status is None:
            counts["unknown_status"] += 1
        elif status != 0:
            counts["failed_4768"] += 1
        else:
            counts["successful_4768"] += 1
            counts["successful_type2"] += kind == 2
            counts["successful_type15_16_17"] += kind in (15, 16, 17)
            counts["success_with_certificate_value"] += has_cert
            stamp = row.get("@timestamp", "")
            if (all(present(data.get(k)) for k in ("TargetDomainName", "TargetUserName")) and
                    re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z", stamp)):
                groups[data["TargetDomainName"], data["TargetUserName"], stamp[:19]] += 1
            else:
                counts["unavailable_grouping_fields"] += 1
    counts["success_domain_user_seconds"] = len(groups)
    counts["multiple_record_groups"] = sum(n > 1 for n in groups.values())
    counts["records_in_multiple_record_groups"] = sum(n for n in groups.values() if n > 1)
    return dict(counts=counts, field_keys_4768=present_keys, status_and_preauth=frequency)


def read_member(folder, name, member, info, processor):
    archive = ARCHIVES[name]
    tail = (folder / (name+".tail")).read_bytes()
    if sha256(tail).hexdigest() != archive["tail_sha256"]:
        raise ValueError("Archive directory changed")
    part = (folder / part_name(member)).read_bytes()
    if len(part) != info["compressed"]+1024 or sha256(part).hexdigest() != info["range_sha256"]:
        raise ValueError("Invalid log range")
    # A sparse file preserves ZIP64 offsets. Only this named member is opened.
    with TemporaryFile() as f:
        f.seek(info["offset"])
        f.write(part)
        f.seek(archive["size"]-len(tail))
        f.write(tail)
        with ZipFile(f) as z:
            entry = z.getinfo(member)
            if (entry.header_offset, entry.compress_size, entry.file_size, f"{entry.CRC:08x}") != (
                    info["offset"], info["compressed"], info["uncompressed"], info["crc32"]):
                raise ValueError("Unexpected member metadata")
            with z.open(entry) as stream:
                # Consuming through EOF checks the member's CRC. Keep a digest of the actual log too.
                h = sha256()
                def lines():
                    for raw in stream:
                        h.update(raw)
                        yield raw
                result = processor(lines())
                if stream.read(1):
                    raise ValueError("Member was not fully consumed")
    return result, h.hexdigest()


def one_member(task):
    folder, name, member = task
    result, digest = read_member(folder, name, member, ARCHIVES[name]["members"][member], summarize)
    return member, dict(result, uncompressed_sha256=digest)


def run(folder, workers):
    tasks = [(folder, name, member) for name, archive in ARCHIVES.items() for member in archive["members"]]
    if len(tasks) != 48 or len(ARCHIVES) != 8:
        raise ValueError("Unexpected SL300 coverage")
    with ProcessPoolExecutor(max_workers=workers) as executor:
        by_file = dict(executor.map(one_member, tasks))
    by_period = {}
    for period in ("attack_day", "benign_days", "all"):
        series = {k: Counter() for k in ("counts", "field_keys_4768", "status_and_preauth")}
        for filename, row in by_file.items():
            if period == "all" or f"/{period}/" in filename:
                for k in series:
                    series[k].update(row[k])
        by_period[period] = series
    return dict(variants=len(ARCHIVES), files=len(tasks), by_period=by_period, by_file=by_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    print(json.dumps(run(args.cache, args.workers), sort_keys=True, indent=2))
