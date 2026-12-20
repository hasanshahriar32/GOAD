"""Match two public renderings of a ticket event. Keep the Windows record ID out of the join."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import json
from pathlib import Path
import re

from fetch_sources import ARCHIVES, HERE
from sl300_screen import number, present, read_member

KEYS = ("second", "millisecond", "second_ip", "millisecond_ip",
        "second_ip_port", "millisecond_ip_port")
METRICS = ("queries", "correct", "wrong", "ambiguous", "no_match", "missing_query_fields",
           "retained", "candidate_pairs", "missing_copy_fields", "wrong_without_counterpart")


@dataclass(frozen=True)
class Fields:
    domain: str
    user: str
    stamp: str
    address: str
    port: str

    def features(self, mode):
        stamp = self.stamp[:19] if mode.startswith("second") else self.stamp
        key = (self.domain, self.user, stamp)
        if "_ip" in mode:
            key += (self.address,)
        if "_port" in mode:
            key += (self.port,)
        return key if all(present(v) for v in key) else None


def extract(lines, *, labelled=False):
    tickets, positions, unreadable = {}, {}, set()
    stats = Counter(dict.fromkeys(("winlog_4768", "channel", "code", "status_or_kind", "stamp",
                                    "bad_id", "duplicate_rows"), 0))
    repeated = set()
    count = 0
    for count, raw in enumerate(lines, 1):
        if not labelled and b"4768" not in raw:
            continue
        try:
            row = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            if not labelled:
                raise
            # Do not repair, infer a code or assign an identity to an invalid line.
            unreadable.add(count)
            continue
        w = row.get("winlog") or {}
        if not isinstance(w, dict) or str(w.get("event_id")) != "4768":
            continue
        stats["winlog_4768"] += 1
        normalized = row.get("event") or {}
        code = normalized.get("code") if isinstance(normalized, dict) else None
        data = w.get("event_data") or {}
        stamp = row.get("@timestamp")
        host, slot = w.get("computer_name"), w.get("record_id")
        reason = None
        if w.get("channel") != "Security":
            reason = "channel"
        elif str(code) != "4768":
            reason = "code"
        elif (not isinstance(data, dict) or number(data.get("Status")) != 0 or
              number(data.get("PreAuthType")) != 2):
            reason = "status_or_kind"
        elif not isinstance(stamp, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", stamp):
            reason = "stamp"
        elif not isinstance(host, str) or not present(host) or type(slot) is not int:
            reason = "bad_id"
        if reason:
            if not labelled:
                raise ValueError("Original ticket differs from the full screen")
            stats[reason] += 1
            continue
        if (host, slot) in tickets or (host, slot) in repeated:
            if not labelled:
                raise ValueError("Repeated original event key")
            # Withhold every row at a duplicated identity rather than choosing by position.
            stats["duplicate_rows"] += 1 + int((host, slot) in tickets)
            repeated.add((host, slot))
            tickets.pop((host, slot), None)
            positions.pop((host, slot), None)
            continue
        positions[host, slot] = count
        tickets[host, slot] = Fields(data.get("TargetDomainName"), data.get("TargetUserName"), stamp,
                                     data.get("IpAddress"), data.get("IpPort"))
    if 2*stats["winlog_4768"] != sum(stats.values()) + len(tickets):
        raise ValueError("Event filtering counts disagree")
    return tickets, positions, unreadable, count, dict(stats)


def extract_labelled(lines):
    return extract(lines, labelled=True)


def score(source, copy, mode):
    """Only visible fields define candidate sets. Record keys score their contents."""
    table = defaultdict(list)
    c = Counter(dict.fromkeys(METRICS, 0))
    for idx, fields in copy.items():
        key = fields.features(mode)
        if key is None:
            c["missing_copy_fields"] += 1
        else:
            table[key].append(idx)
    for truth, fields in source.items():
        c["queries"] += 1
        key = fields.features(mode)
        if key is None:
            c["missing_query_fields"] += 1
            continue
        candidates = table.get(key, ())
        c["candidate_pairs"] += len(candidates)
        c["retained"] += truth in candidates
        if len(candidates) == 1:
            c["correct" if candidates[0] == truth else "wrong"] += 1
            c["wrong_without_counterpart"] += truth not in copy
        else:
            c["ambiguous" if candidates else "no_match"] += 1
    if c["queries"] != sum(c[k] for k in ("correct", "wrong", "ambiguous", "no_match", "missing_query_fields")):
        raise ValueError("Decision accounting error")
    return dict(c)


def pair(task):
    folder, label, info, expected = task
    name = info["archive"]
    v = name.removeprefix("SL300_variant_").removesuffix(".zip")
    period = {"attack": "attack_day", "benign": "benign_days"}[label.split("/")[-2]]
    original = f"variant{v}/logs/{period}/dc.ecslogs"
    (raw, pos, _, raw_lines, _), first = read_member(folder, name, original, ARCHIVES[name]["members"][original], extract)
    (annotated, labelled_pos, invalid, lines, quality), second = read_member(folder, name, label, info, extract_labelled)
    if first != expected[original]["uncompressed_sha256"] or len(raw) != expected[original]["counts"]["events_4768"]:
        raise ValueError("Original stream differs from the full screen")
    common = raw.keys() & annotated.keys()
    return original, dict(labelled=label, labelled_sha256=second, original_sha256=first,
                          quality=quality, labelled_lines=lines, original_lines=raw_lines, invalid_json_lines=len(invalid),
                          same_position=sum(pos[k] == labelled_pos[k] for k in common),
                          missing_at_invalid_line=sum(pos[k] in invalid for k in raw.keys() - common),
                          intact={k: score(raw, raw, k) for k in KEYS},
                          originals=len(raw), copies=len(annotated), common=len(common),
                          changed_fields=sum(raw[k] != annotated[k] for k in common),
                          modes={k: score(raw, annotated, k) for k in KEYS})


def summarize(streams):
    periods = {}
    for scope in ("attack_day", "benign_days", "all"):
        rows = [value for path, value in streams.items() if scope == "all" or f"/{scope}/" in path]
        totals = {k: sum(row[k] for row in rows) for k in ("originals", "copies", "common", "changed_fields",
                       "labelled_lines", "original_lines", "invalid_json_lines", "same_position", "missing_at_invalid_line")}
        totals["quality"] = {k: sum(row["quality"][k] for row in rows) for k in rows[0]["quality"]}
        for view in ("modes", "intact"):
            totals[view] = {mode: {k: sum(row[view][mode][k] for row in rows) for k in METRICS}
                            for mode in KEYS}
        periods[scope] = totals
    return periods


def run(folder, workers):
    labels = json.loads((HERE/"sl300_pairs.json").read_bytes())
    expected = json.loads((HERE/"sl300_result.json").read_bytes())["by_file"]
    tasks = [(folder, label, info, expected) for label, info in labels.items()]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        streams = dict(pool.map(pair, tasks))
    if len(tasks) != 16 or set(streams) != {k for k in expected if k.endswith("/dc.ecslogs")}:
        raise ValueError("Require all 16 corresponding domain controller streams")
    return dict(by_stream=streams, totals=summarize(streams))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    print(json.dumps(run(args.cache, args.workers), indent=2, sort_keys=True))
