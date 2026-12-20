"""Verify the authentication schema and scope of the separate 2015 LANL labels."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from fetch_sources import FILES, file_hash


def run(cache):
    for name in ("redteam.txt.gz", "auth.prefix"):
        if file_hash(cache/name) != FILES[name][2]:
            raise ValueError("Unexpected 2015 source")
    # Discard any line split by the one-MiB range boundary.
    prefix = (cache/"auth.prefix").read_bytes().split(b"\n")[:-1]
    with gzip.open(cache/"redteam.txt.gz", "rb") as source:
        labels = [row.rstrip(b"\r\n") for row in source]
    counts = {}
    for name, rows, width in (("authentication_prefix", prefix, 9), ("label_file", labels, 4)):
        widths = Counter(len(row.split(b",")) for row in rows)
        if set(widths) != {width} or not all(row.partition(b",")[0].isdigit() for row in rows):
            raise ValueError("Record differs from published schema")
        counts[name] = {"complete_rows": len(rows), "columns": width}
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    print(json.dumps(run(parser.parse_args().cache), sort_keys=True, indent=2))
