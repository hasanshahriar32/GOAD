"""Fetch only the named public data. Use a private cache outside the repository."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
ARCHIVES = json.loads((HERE / "sl300_files.json").read_bytes())
LANL = "https://huggingface.co/datasets/Taqui/lanl-cyber-datasets/resolve/26b44e74f7ee7fd76acd37c1bef97064a423c977/lanl-2017/wls/wls_day-01.bz2"
LEGACY = LANL.split("lanl-2017/")[0] + "lanl-2015/"
DAY_SHA = "65621c6bf500bd69ff24104cae8540fa6e24a70546acbbd802a40bf934b23643"
SPLUNK = ("https://media.githubusercontent.com/media/splunk/attack_data/"
          "8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/"
          "T1649/certify_abuse/certify_esc1_abuse_winsecurity.log")
REPORT = "https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf"
FILES = {
    "redteam.txt.gz": (LEGACY+"redteam.txt.gz", 4846, "606635837c684ad11e464075ecf97bc5df325ff7d7f64614d2d8c8af18051669"),
    "auth.prefix": (LEGACY+"auth.txt", 1048576, "66a4cea4320c1ea1c024299f1fdc4df6b98bf0a570ec4b079982cb5fc3d78e87"),
    "wls_day-01.bz2": (LANL, 408954096, DAY_SHA),
    "splunk.xml": (SPLUNK, 12490, "eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f"),
    "crowdstrike.pdf": (REPORT, 1077018, "ff4a92883b5128e81599ac4fab923beee72b5fcb87a8dcd9d6f241f6be172329"),
}


def file_hash(path):
    h = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def part_name(member):
    return member.replace("/", "_") + ".part"


def plan():
    for name, (url, size, digest) in FILES.items():
        total = 31666995200 if name == "auth.prefix" else size
        yield name, url, total, 0, size, digest
    for name, archive in sorted(ARCHIVES.items()):
        url = f"https://zenodo.org/records/17659656/files/{name}?download=1"
        size = archive["size"]
        yield name+".tail", url, size, size-131072, 131072, archive["tail_sha256"]
        for member, info in sorted(archive["members"].items()):
            # Include enough bytes for the ZIP local header. Only the declared log is decoded.
            yield part_name(member), url, size, info["offset"], info["compressed"]+1024, info["range_sha256"]

    for member, info in json.loads((HERE/"sl300_pairs.json").read_bytes()).items():
        archive = info["archive"]
        url = f"https://zenodo.org/records/17659656/files/{archive}?download=1"
        yield (part_name(member), url, ARCHIVES[archive]["size"], info["offset"],
               info["compressed"]+1024, info["range_sha256"])


def fetch(folder, task):
    key, url, total, start, length, digest = task
    path = folder / key
    if path.is_file():
        if path.stat().st_size == length and (not digest or file_hash(path) == digest):
            return
        raise ValueError(f"Invalid cached file {key}. Use a clean directory")
    with TemporaryDirectory(dir=folder) as scratch:
        staged, headers = Path(scratch)/"part", Path(scratch)/"headers"
        args = ["curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                "--connect-timeout", "20", "--max-time", "1000", "--max-filesize", str(length),
                "-D", str(headers), "-o", str(staged)]
        if total != length:
            args.extend(["--range", f"{start}-{start+length-1}"])
        for attempt in range(4):
            if attempt:
                time.sleep(5 * 2**attempt)
            result = subprocess.run([*args, url])
            if not result.returncode and staged.stat().st_size == length:
                break
        else:
            raise RuntimeError(f"Could not retrieve {key}")
        if total != length:
            ranges = re.findall(rb"(?im)^content-range:\s*bytes (\d+-\d+/\d+)", headers.read_bytes())
            if not ranges or ranges[-1].decode() != f"{start}-{start+length-1}/{total}":
                raise ValueError(f"Unexpected byte range for {key}")
        if digest and file_hash(staged) != digest:
            raise ValueError(f"Public source changed for {key}")
        staged.replace(path)
        print("Retrieved", key, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--source", choices=("all", "sl300", "lanl", "examples"), default="all")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    tasks = [t for t in plan() if args.source == "all" or
             args.source == ("lanl" if t[0] in ("wls_day-01.bz2", "auth.prefix", "redteam.txt.gz") else "examples" if t[0] in FILES else "sl300")]
    with ThreadPoolExecutor(3) as executor:
        list(executor.map(lambda task: fetch(args.cache, task), tasks))
