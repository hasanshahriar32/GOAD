"""Check the shipped source counts offline. Optionally check locally cached public files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

from fetch_sources import ARCHIVES, DAY_SHA, FILES, file_hash, plan
import lanl_labels
import ticket_replay

HERE = Path(__file__).resolve().parent
REVIEWS = HERE.parents[1]
CASE = REVIEWS / "2026-11-30/external_case"


def read(path):
    return json.loads((HERE / path).read_bytes())


def require(condition, name):
    if not condition:
        raise ValueError(f"Inconsistent result for {name}")


def check_sl300(report):
    expected = {f"variant{i}/logs/{period}/{host}.ecslogs"
                for i in (2, 4, 5, 6, 7, 8, 9, 10)
                for period in ("attack_day", "benign_days") for host in ("dc", "ca", "rootca")}
    require(set(report["by_file"]) == expected == {m for a in ARCHIVES.values() for m in a["members"]},
            "SL300 member coverage")
    require(report["files"] == 48 and report["variants"] == 8, "SL300 scope")
    for period in ("attack_day", "benign_days", "all"):
        items = [v for k, v in report["by_file"].items() if period == "all" or f"/{period}/" in k]
        for name in ("counts", "field_keys_4768", "status_and_preauth"):
            total = Counter()
            for row in items:
                total.update(row[name])
            require(dict(total) == report["by_period"][period][name], f"SL300 {period} {name}")
    for path, row in report["by_file"].items():
        c = row["counts"]
        n = c["events_4768"]
        require(n == c["successful_type2"] == c["successful_4768"] and
                (path.endswith("/dc.ecslogs") or n == 0), "SL300 type and source")
        require(c["events_4886"] == c["events_4887"] == c["repeated_target_record_ids"] ==
                c["unavailable_grouping_fields"] == c["any_certificate_value"] == 0, "SL300 coverage")
    counts = report["by_period"]["all"]["counts"]
    require([counts[k] for k in ("lines", "security", "events_4768", "multiple_record_groups",
                                 "records_in_multiple_record_groups")] ==
            [3436144, 3239021, 58257, 15572, 31209], "SL300 table")


def check_ticket_pairs(report, primary):
    streams = report["by_stream"]
    labels = read("sl300_pairs.json")
    expected = {k for k in primary["by_file"] if k.endswith("/dc.ecslogs")}
    require(len(streams) == len(labels) == 16 and set(streams) == expected, "paired files")
    require({v["labelled"] for v in streams.values()} == set(labels), "paired directory")
    require(report["totals"] == ticket_replay.summarize(streams), "paired aggregates")
    for name, row in streams.items():
        first = primary["by_file"][name]
        require(first["uncompressed_sha256"] == row["original_sha256"] and
                first["counts"]["events_4768"] == row["originals"], "paired baseline")
        require(row["labelled_lines"] == row["original_lines"] == first["counts"]["lines"],
                "labelled and original line totals")
        require(row["common"] <= min(row["copies"], row["originals"]), "paired roster")
        require(row["intact"]["second"]["ambiguous"] == first["counts"]["records_in_multiple_record_groups"],
                "repeated record baseline")
        for m in [*row["modes"].values(), *row["intact"].values()]:
            require(m["queries"] == row["originals"] ==
                    sum(m[k] for k in ("correct", "wrong", "ambiguous", "no_match", "missing_query_fields")),
                    "ticket accounting")
            require(m["correct"] <= m["retained"] <= row["originals"] and
                    m["candidate_pairs"] >= m["correct"] + m["wrong"] + 2*m["ambiguous"],
                    "ticket retention and candidate count")
        require(all(m["wrong_without_counterpart"] <= m["wrong"] and m["retained"] <= row["common"]
                    for m in row["modes"].values()), "wrong singleton denominator")
        q = row["quality"]
        require(q["winlog_4768"] == row["copies"] + sum(v for k, v in q.items() if k != "winlog_4768"),
                "label exclusion accounting")
    totals = report["totals"]["all"]
    require(tuple(totals[k] for k in ("labelled_lines", "invalid_json_lines", "originals", "copies", "common")) ==
            (2824848, 426670, 58257, 48848, 48817), "published ticket denominators")
    printed = {
        "second": (24339, 1774, 24443, 7701, 1768), "second_ip": (25003, 1768, 23779, 7707, 1762),
        "second_ip_port": (48769, 8, 0, 9480, 8), "millisecond": (48770, 11, 0, 9476, 11),
        "millisecond_ip": (48770, 11, 0, 9476, 11), "millisecond_ip_port": (48769, 8, 0, 9480, 8),
    }
    for mode, expected in printed.items():
        require(tuple(totals["modes"][mode][k] for k in ("correct", "wrong", "ambiguous", "no_match",
                                                         "wrong_without_counterpart")) == expected, mode)
    clean = [row for row in streams.values() if not row["invalid_json_lines"]]
    require(len(clean) == 12 and sum(row["modes"]["millisecond"]["correct"] for row in clean) ==
            sum(row["originals"] for row in clean) == 33957, "clean stream breakdown")
    for phase, counts in report["totals"].items():
        require(counts["originals"] == primary["by_period"][phase]["counts"]["events_4768"], "ticket denominator")


def check_totals():
    primary = read("sl300_result.json")
    check_sl300(primary)
    check_ticket_pairs(read("ticket_results.json"), primary)
    day = read("lanl_result.json")
    c = day["counts"]
    require(day["compressed_sha256"] == DAY_SHA and c["records"] == 55609151 and
            c["4768"] == c["success_with_grouping_fields"] == sum(day["schemas_4768"].values()) == 696025
            and c["4886"] == c["4887"] == 0, "LANL coverage")
    require(c["multiple_record_groups"] == 78587 and c["multiple_source_groups"] == 1376 and
            c["records_in_multiple_record_groups"] == 269122 and
            set(day["fields_4768"]) == {"EventID", "DomainName", "Time", "UserName", "LogHost", "Source", "Status"}
            and not any(day["certificate_field_presence_4768"].values()), "LANL fields")
    d = day["projection_sensitivity"]
    require(d["distinct_released_vectors"] == 507325 and d["vectors_in_multiple_vector_groups"] == 3622 and
            d["rows_collapsed"] + d["distinct_released_vectors"] == c["4768"] and
            d["repeated_groups_with_one_vector"] + d["multiple_vector_groups"] == c["multiple_record_groups"]
            and d["distinct_released_vectors"] - d["vectors_in_multiple_vector_groups"] ==
            c["distinct_domain_user_seconds"] - d["multiple_vector_groups"], "LANL collapse")
    require(read("lanl_labels.json") == {"authentication_prefix": {"columns": 9, "complete_rows": 16687},
             "label_file": {"columns": 4, "complete_rows": 749}}, "LANL 2015")
    scope = read("../collection_checks.json")
    lab = scope["lab_sums"]
    require((lab["source"]["events_4768"], lab["source"]["screen_successes"],
             lab["source"]["events_4887"]) == (1436, 66, 72), "GOAD table")
    ver = read("native_results.json")["schema"]
    require(lab["paired"]["issuances_lost_serial"] == lab["source"]["issuances_with_serial"] ==
            ver["v1"]["serial_agrees"] == 48 and ver["v0"]["serial"] ==
            lab["projection"]["issuances_with_serial"] == 0, "native and selected serials")
    fixture = read("../public_candidates.json")
    require(scope["splunk_sha256"] == fixture["fixture_sha256"] == FILES["splunk.xml"][2] and
            scope["splunk"]["events_4887"] == fixture["distinct_issuances"] == 6 and
            scope["splunk"]["events_4768"] == fixture["successful_certificate_signins"] == 1 and
            fixture["matching_full_account"] == fixture["before_use_by_printed_clock"] == 5 and
            fixture["matching_full_account_and_before"] == 4 and fixture["independently_known_parent"] is None,
            "Splunk comparison")
    controls = read("example_results.json")
    receipts = controls["receipt_to_issuance"]
    require(receipts["shared_keys"] == 5 and receipts["latest_nonfuture"]["correct"] == 5 and
            receipts["latest_nonfuture_wrong_lags_ns"] == [91237800], "published CA receipt test")
    require(controls["relative_clock_seconds"]["0"]["matching_account"]["definitely_prior"] ==
            fixture["matching_full_account_and_before"], "fixed clocks")
    for figure, row in controls["fingerprint_only"].items():
        expected = "match" if read(CASE/"results.json")["matches_request_10_by_withheld_fingerprint"][figure] else "exclude"
        require(set(row["fingerprint_decisions"].values()) == {row["serial_check"]} == {expected},
                "reverse identifier test")
    require(read(CASE/"records.json")["source_pdf_sha256"] == FILES["crowdstrike.pdf"][2] and
            read(CASE/"results.json")["matches_request_10_by_withheld_fingerprint"] ==
            {"21": True, "23": False}, "published example")


def verify_cache(cache):
    for name, _, _, _, size, digest in plan():
        path = cache / name
        require(path.stat().st_size == size and file_hash(path) == digest, name)
    require(lanl_labels.run(cache) == read("lanl_labels.json"), "2015 schema")
    def output(script, *args):
        return json.loads(subprocess.check_output([sys.executable, "-B", script, *args]))
    require(output(HERE/"example_controls.py", "--extract", cache/"splunk.xml") ==
            read("exercise.json"), "timing control input")
    require(output(HERE.parent/"check_public_candidates.py", cache/"splunk.xml") ==
            read("../public_candidates.json"), "account and time filters")
    results = output(REVIEWS/"2026-11-29/external_data_screen/check_splunk_fixture.py", cache/"splunk.xml")
    identity = results["identity_only"]
    require([len(identity[k]["candidate_requests"]) for k in ("reference", "guarded_sql", "strong_sql")] ==
            [6, 6, 0] and len(results["reported_utc"]["reference"]["candidate_requests"]) == 5, "fixture replay")
    require(output(CASE/"replay.py") == read(CASE/"results.json"), "published pair replay")


def recompute(cache, workers):
    import lanl_day
    import sl300_screen
    for filename, evaluate in (
            ("lanl_result.json", lambda: lanl_day.run(cache/"wls_day-01.bz2")),
            ("sl300_result.json", lambda: sl300_screen.run(cache, workers)),
            ("ticket_results.json", lambda: ticket_replay.run(cache, workers))):
        require(evaluate() == read(filename), filename)
        print(f"Recomputed {filename} from public records", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Check downloads and rerun the small external examples")
    parser.add_argument("--recompute", action="store_true", help="Read all large inputs again")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.recompute and not args.cache:
        parser.error("--recompute requires --cache")
    check_totals()
    print("Public data tables and source-versus-release counts agree")
    if args.cache:
        verify_cache(args.cache)
        print("Cached public inputs, label schema and two published examples verified", flush=True)
    if args.recompute:
        recompute(args.cache, args.workers)
