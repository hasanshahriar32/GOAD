"""Optional independent JSON decoder check for the published labelled SL300 streams."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from fetch_sources import HERE
from sl300_screen import read_member

# A second implementation checks every labelled line, independently of the ticket matcher.
DECODER = r"""
// Decode each line strictly. readline replaces malformed UTF-8 by default.
const decoder = new TextDecoder("utf-8", {fatal: true});
let out = { labelled_lines: 0, invalid_json_lines: 0, winlog_4768: 0 };
let pending = Buffer.alloc(0);
function check(bytes) {
  out.labelled_lines++;
  let item;
  try { item = JSON.parse(decoder.decode(bytes)); }
  catch (e) { out.invalid_json_lines++; return; }
  const w = item.winlog;
  if (w && String(w.event_id) === "4768") out.winlog_4768++;
}
process.stdin.on("data", chunk => {
  const data = pending.length ? Buffer.concat([pending, chunk]) : chunk;
  let start = 0, end;
  while ((end = data.indexOf(10, start)) !== -1) {
    check(data.subarray(start, end));
    start = end + 1;
  }
  pending = data.subarray(start);
});
process.stdin.on("end", () => {
  if (pending.length) check(pending);
  process.stdout.write(JSON.stringify(out));
});
"""


def decode(lines):
    with subprocess.Popen(["node", "-e", DECODER], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        with proc.stdin:
            proc.stdin.writelines(lines)
        counts = proc.stdout.read()
        if proc.wait() != 0:
            raise ValueError("Independent JSON parser failed")
    return json.loads(counts)


def check(cache, workers):
    info = json.loads((HERE/"sl300_pairs.json").read_bytes())

    def one(name):
        data = info[name]
        counts, digest = read_member(cache, data["archive"], name, data, decode)
        return name, dict(counts, labelled_sha256=digest)

    with ThreadPoolExecutor(workers) as pool:
        return dict(pool.map(one, sorted(info)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    observed = check(args.cache, args.workers)
    expected = json.loads((HERE/"ticket_results.json").read_bytes())["by_stream"]
    if len(observed) != len(expected):
        raise ValueError("Unexpected stream count")
    for row in expected.values():
        for key, value in observed[row["labelled"]].items():
            reported = row["quality"][key] if key == "winlog_4768" else row[key]
            if reported != value:
                raise ValueError(f"Different {key} for {row['labelled']}: {reported} versus {value}")
    print(f"Two decoders agree on all {len(observed)} streams")
