"""Offline feasibility counts from one site's original and optionally forwarded Security events."""
import argparse
import codecs
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

COLUMNS = ("Computer", "Channel", "EventRecordID", "SystemTime", "EventID", "Status",
           "PreAuthType", "CertIssuerName", "CertSerialNumber", "CertThumbprint", "RequestId", "SerialNumber")
TYPES = (15, 16, 17)
TARGETS = (4768, 4886, 4887)


def number(value):
    value = value.lower().strip()
    if re.fullmatch(r"0x[0-9a-f]+|[0-9]+", value):
        return int(value, 16 if value.startswith("0x") else 10)
    return None


def present(value):
    return value.strip().casefold() not in {"", "-", "null", "n/a", "(null)", "unknown"}


def hex_id(value, width=None):
    value = re.sub(r"[\s:]", "", value).lower().removeprefix("0x")
    if re.fullmatch(r"[0-9a-f]+", value) and (width is None or len(value) == width):
        return value if width else format(int(value, 16), "x")
    return ""


def xml_rows(stream):
    # Allow a single Event, an Events container, or concatenated publisher records.
    parser = ET.XMLPullParser(events=("start", "end"))
    parser.feed("<Envelope>")
    stack = []
    first = True
    tail = ""
    for chunk in iter(lambda: stream.read(65536), ""):
        if first:
            chunk = re.sub(r"^\s*<\?xml\s[^?]*\?>", "", chunk, count=1)
            first = False
        if re.search(r"<!DOCTYPE|<!ENTITY", tail + chunk, re.I):
            raise ValueError("XML declarations are restricted")
        tail = chunk[-12:]
        parser.feed(chunk)
        for action, element in parser.read_events():
            tag = element.tag.rsplit("}", 1)[-1]
            if action == "start":
                if not stack or stack[-1].tag.rsplit("}", 1)[-1] in {"Envelope", "Events"}:
                    if tag not in ({"Envelope"} if not stack else {"Events", "Event"} if len(stack) == 1 else {"Event"}):
                        raise ValueError("Expected Windows Event XML")
                stack.append(element)
                continue
            if tag == "Event":
                sy = element.find("{*}System")
                if sy is None:
                    raise ValueError("Missing System fields")
                row = {k: sy.findtext("{*}" + k) or "" for k in COLUMNS[:5]}
                stamp = sy.find("{*}TimeCreated")
                row["SystemTime"] = stamp.get("SystemTime", "") if stamp is not None else ""
                for data in element.findall("{*}EventData/{*}Data"):
                    field = data.get("Name")
                    if field in COLUMNS[5:]:
                        if field in row:
                            raise ValueError("Duplicate projected field")
                        row[field] = data.text or ""
                yield row
                stack[-2].remove(element)
                element.clear()
            stack.pop()
    parser.feed("</Envelope>")
    parser.close()


def read_files(paths):
    rows = {}
    duplicates = 0
    for path in paths:
        with path.open("rb") as raw:
            enc = "utf-16" if raw.peek(2)[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) else "utf-8-sig"
            stream = io.TextIOWrapper(raw, encoding=enc, newline="")
            if path.suffix.lower() == ".csv":
                source = csv.DictReader(stream, strict=True)
                if source.fieldnames not in (list(COLUMNS), list(COLUMNS[:-1])):
                    raise ValueError("Use the exact screen_columns.csv header")
            else:
                source = xml_rows(stream)
            for row in source:
                if None in row or None in row.values():
                    raise ValueError("Incorrect column count")
                eid = number(row["EventID"])
                if eid is None or row["Channel"].strip().lower() != "security":
                    raise ValueError("Use Security events with numeric EventID")
                if eid not in TARGETS:
                    continue
                host, slot = row["Computer"].strip().casefold(), number(row["EventRecordID"])
                if not present(host) or slot is None or not present(row["SystemTime"]):
                    raise ValueError("Missing original source event key or timestamp")
                key = (host, slot)
                record = (eid, row["SystemTime"].strip(), *(row.get(k, "").strip() for k in COLUMNS[5:]))
                # An older CSV projection gives no information about an issuance serial.
                if eid == 4887 and path.suffix.lower() == ".csv" and "SerialNumber" not in row:
                    record = (*record[:-1], None)
                if key in rows:
                    if rows[key] != record:
                        raise ValueError("Different payloads at one source slot. Separate epochs or correct the export")
                    duplicates += 1
                rows[key] = record
    if not rows:
        raise ValueError("No targeted records. Check format, event scope and collection coverage")
    return rows, duplicates


def identifiers(record):
    issuer, serial, thumb = record[4:7]
    return (issuer.casefold() if present(issuer) else "", hex_id(serial), hex_id(thumb, 40))


def signal(record):
    return record[0] == 4768 and number(record[2]) == 0 and number(record[3]) in TYPES


def summarize(rows, duplicates):
    out = Counter(dict.fromkeys((
        "events_4768", "events_4886", "events_4887", "issuances_with_request_id",
        "issuances_with_serial", "issuances_with_request_and_serial", "issuances_serial_unobserved",
        "unknown_status_4768", "failed_4768", "successful_other_preauth", "other_success_with_cert_fields",
        "screen_successes", "type_15", "type_16", "type_17", "complete_triple", "missing_or_invalid_issuer",
        "missing_or_invalid_serial", "missing_or_invalid_thumbprint", "issuer_serial_only",
        "thumbprint_only", "neither_direct_key", "distinct_thumbprints", "repeated_thumbprints",
        "uses_after_first_by_thumbprint"), 0))
    out["duplicate_projections"] = duplicates
    prints = Counter()
    for record in rows.values():
        eid, _, status, preauth, issuer, serial, thumb, request, native = record
        out[f"events_{eid}"] += 1
        if eid == 4887:
            out["issuances_with_request_id"] += present(request)
            out["issuances_serial_unobserved"] += native is None
            valid = bool(native and hex_id(native))
            out["issuances_with_serial"] += valid
            out["issuances_with_request_and_serial"] += valid and present(request)
        if eid != 4768:
            continue
        if number(status) is None:
            out["unknown_status_4768"] += 1
        elif number(status):
            out["failed_4768"] += 1
        elif not signal(record):
            out["successful_other_preauth"] += 1
            out["other_success_with_cert_fields"] += any(map(present, (issuer, serial, thumb)))
        else:
            out["screen_successes"] += 1
            out[f"type_{number(preauth)}"] += 1
            i, s, t = identifiers(record)
            out["missing_or_invalid_issuer"] += not i
            out["missing_or_invalid_serial"] += not s
            out["missing_or_invalid_thumbprint"] += not t
            if t:
                prints[t] += 1
            out[("complete_triple" if t else "issuer_serial_only") if i and s else
                ("thumbprint_only" if t else "neither_direct_key")] += 1
    out["distinct_thumbprints"] = len(prints)
    out["repeated_thumbprints"] = sum(n > 1 for n in prints.values())
    out["uses_after_first_by_thumbprint"] = sum(prints.values()) - len(prints)
    return dict(out)


def compare(original, forwarded):
    out = Counter(dict.fromkeys(("source_screen_successes", "absent_in_forwarded", "in_both",
        "status_or_preauth_changed", "source_with_direct_key", "lost_all_direct_keys_in_matched",
        "lost_some_identifier_in_matched", "changed_nonempty_identifier", "forwarded_only_screen_successes",
        "source_issuances", "issuances_absent_in_forwarded", "issuances_lost_request_id",
        "issuances_comparable_with_source_serial", "issuances_lost_serial", "issuances_changed_serial",
        "issuances_serial_unobserved_in_pair"), 0))
    for k in original.keys() & forwarded.keys():
        if original[k][:2] != forwarded[k][:2]:
            raise ValueError("Incompatible original event identity. Check source clocks, projections and log epochs")
    for k, row in original.items():
        other = forwarded.get(k)
        if row[0] == 4887:
            out["source_issuances"] += 1
            out["issuances_absent_in_forwarded"] += other is None
            out["issuances_lost_request_id"] += bool(other and present(row[7]) and not present(other[7]))
            if other is not None:
                if row[8] is None or other[8] is None:
                    out["issuances_serial_unobserved_in_pair"] += 1
                elif original_serial := hex_id(row[8]):
                    out["issuances_comparable_with_source_serial"] += 1
                    retained = hex_id(other[8])
                    out["issuances_lost_serial"] += not retained
                    out["issuances_changed_serial"] += bool(retained and retained != original_serial)
        if not signal(row):
            continue
        out["source_screen_successes"] += 1
        if not other:
            out["absent_in_forwarded"] += 1
            continue
        out["in_both"] += 1
        out["status_or_preauth_changed"] += tuple(map(number, row[2:4])) != tuple(map(number, other[2:4]))
        before, after = identifiers(row), identifiers(other)
        usable = bool(before[2] or (before[0] and before[1]))
        out["source_with_direct_key"] += usable
        out["lost_all_direct_keys_in_matched"] += usable and not (after[2] or (after[0] and after[1]))
        out["lost_some_identifier_in_matched"] += any(a and not b for a, b in zip(before, after))
        out["changed_nonempty_identifier"] += any(a and b and a != b for a, b in zip(before, after))
    out["forwarded_only_screen_successes"] = sum(signal(forwarded[k]) for k in forwarded.keys() - original.keys())
    return dict(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", nargs="+", type=Path)
    parser.add_argument("--forwarded", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        source = read_files(args.original)
        result = {"original": summarize(*source)}
        if args.forwarded:
            copy = read_files(args.forwarded)
            result.update(forwarded=summarize(*copy), paired=compare(source[0], copy[0]))
    except (ValueError, OSError, ET.ParseError, csv.Error, KeyError) as error:
        # No raw parser traceback, line contents or local paths in shared results.
        parser.exit(2, (str(error) if type(error) is ValueError else "Check input files and encoding") + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
