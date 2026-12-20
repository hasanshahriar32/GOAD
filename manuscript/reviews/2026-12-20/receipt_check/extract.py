"""Extract equality relations from archived public client material and Security logs."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

RELEASE = "b3ab9c2b6e47bddc6f62e0cd439661877d4cfceeefb96a750ed7fa7e6c009cce"
PILOT = "eb83aef0d86af7fac91f048a9da36dfed90dfb17d2a6d3132a1e994356b322a5"


def checked(path, digest):
    blob = path.read_bytes()
    if sha256(blob).hexdigest() != digest:
        raise ValueError("Source digest changed")
    return blob


def reader(base, pin):
    manifest = json.loads(checked(base/"MANIFEST.json" if pin == RELEASE else base/"manifest.json", pin))
    return lambda name: checked(base/name, manifest[name])


def request_number(output):
    numbers = re.findall(r'(?m)^[ \t]*RequestId:[ \t]*(?:"(\d+)"|(\d+))\s*$', output["stdout"])
    ids = [str(int(a or b)) for a, b in numbers]
    if (output["returncode"] != 0 or "Certificate retrieved(Issued)" not in output["stdout"]
            or re.findall(r"SUBMIT_EXIT:(-?\d+)", output["stdout"]) != ["0"]
            or len(ids) != 2 or len(set(ids)) != 1):
        raise ValueError("Missing or inconsistent receipt")
    return ids[0]


def client(read, compare=None):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as ser
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.x509.oid import NameOID

    request = request_number(json.loads(read("09_submission.json")))
    leaf = x509.load_pem_x509_certificate(read("issued_certificate.cer"))
    csr = x509.load_pem_x509_csr(read("request.csr"))
    if compare and (leaf.public_bytes(ser.Encoding.DER) != compare("certificate.der")
                    or csr.public_bytes(ser.Encoding.DER) != compare("request.der")):
        raise ValueError("Public file differs")
    # Verify the recorded RSA signature directly, including the legacy SHA-1 cohort.
    csr.public_key().verify(csr.signature, csr.tbs_certrequest_bytes, padding.PKCS1v15(), csr.signature_hash_algorithm)
    def key(o):
        return o.public_key().public_bytes(ser.Encoding.DER, ser.PublicFormat.SubjectPublicKeyInfo)
    if key(leaf) != key(csr):
        raise ValueError("Public keys differ")
    cn, = leaf.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)
    return dict(request=request, scope=cn.value.strip().casefold(), serial=format(leaf.serial_number, "x"),
                fingerprint=leaf.fingerprint(hashes.SHA1()).hex(), key=sha256(key(csr)).hexdigest(),
                csr=sha256(csr.public_bytes(ser.Encoding.DER)).hexdigest(), algorithm=csr.signature_hash_algorithm.name)


def hexvalue(raw, serial=False):
    value = re.sub(r"[\s:]", "", raw).lower().removeprefix("0x")
    if not re.fullmatch(r"[a-f0-9]+", value) or (not serial and len(value) != 40):
        raise ValueError("Unexpected identifier encoding")
    return (value.lstrip("0") or "0") if serial else value


def collect(read, paths):
    events = {}
    for path in paths:
        for event in ET.fromstring(read(path)):
            sy = event.find("{*}System")
            code = int(sy.findtext("{*}EventID"))
            if code not in (4768, 4886, 4887) or sy.findtext("{*}Channel") != "Security":
                continue
            identity = sy.findtext("{*}Computer"), int(sy.findtext("{*}EventRecordID"))
            fields = {d.get("Name"): d.text or "" for d in event.findall("{*}EventData/{*}Data")}
            if code == 4768 and (int(fields["Status"], 0) or fields.get("PreAuthType") not in ("15", "16", "17")):
                continue
            row = code, sy.findtext("{*}Version"), fields
            if events.setdefault(identity, row) != row:
                raise ValueError("Conflicting event copies")
    return events


def labels(values, name):
    # Rank by a field-specific digest so unrelated columns do not share a numbering order.
    keys = sorted(set(values), key=lambda v: sha256((name+"|"+v).encode()).digest())
    return {v: format(i+1, "x") for i, v in enumerate(keys)}


def project(cases, exports=()):
    clients, events, windows, flags = [], {}, {}, {}
    for batch, c, records, arm in cases:
        if c:
            clients.append(c.copy())
        for uid, entry in records.items():
            if events.setdefault(uid, entry) != entry or windows.setdefault(uid, batch) != batch:
                raise ValueError("Conflicting capture windows")
            if arm:
                if uid in flags:
                    raise ValueError("Pilot runs overlap")
                flags[uid] = arm
    scope, = {c.pop("scope") for c in clients}
    issued, uses, audits = [], [], []
    for uid, (code, version, fields) in sorted(events.items()):
        if code == 4886:
            audits.append(str(int(fields["RequestId"])))
        elif code == 4887:
            serial = fields.get("SerialNumber", "").strip()
            issued.append(dict(request=str(int(fields["RequestId"])), version=version,
                               serial=hexvalue(serial, True) if serial else "", batch=windows[uid]))
        else:
            if fields["CertIssuerName"].strip().casefold() != scope:
                raise ValueError("Ticket outside issuer scope")
            row = dict(serial=hexvalue(fields["CertSerialNumber"], True),
                       fingerprint=hexvalue(fields["CertThumbprint"]), preauth=int(fields["PreAuthType"]),
                       batch=windows[uid])
            if uid in flags:
                arm, poll, verified = flags[uid]
                row.update(arm=arm, in_poll=uid in poll, in_verification=uid in verified)
            uses.append(row)
    order = [r["request"] for r in issued]
    if len(set(order)) != len(order) or sorted(order) != sorted(audits):
        raise ValueError("Unexpected issuance or request event roster")
    # Align the original ordinal request namespace by sorted event ID, never by label.
    order += sorted({r["request"] for r in exports} - set(order))
    mapping = {v: str(i+1) for i, v in enumerate(order)}
    rows = clients + issued + uses + list(exports)
    for r in rows:
        if "request" in r:
            r["request"] = mapping[r["request"]]
    for name in ("serial", "fingerprint", "key", "csr"):
        codes = labels([r[name] for r in rows if r.get(name)], name)
        for r in rows:
            if r.get(name):
                r[name] = codes[r[name]]
    return dict(issues=issued, receipts=sorted(clients, key=lambda c: int(c["request"])),
                uses=uses, request_audits=len(audits), inventory=exports)


def inventory(read, name):
    data = json.loads(read(name))
    if data["returncode"] != 0:
        raise ValueError("Incomplete pilot inventory")
    rows = csv.DictReader(io.StringIO(data["stdout"]))
    return sorted((dict(request=str(int(r["Issued Request ID"])), serial=hexvalue(r["Serial Number"], True),
                        fingerprint=hexvalue(r["Certificate Hash"])) for r in rows), key=lambda r: r["request"])


def pilot(base):
    read = reader(base, PILOT)
    manifest = json.loads(checked(base/"manifest.json", PILOT))
    receipt = client(lambda name: read("seed_certificate/"+name))
    seed = collect(read, ["seed_events.xml"])
    issues = {k: v for k, v in seed.items() if v[0] != 4768}
    rows = inventory(read, "seed_ca.json")
    cases = [(None, receipt, issues, None)]
    snapshots = 0
    for i in range(1, 4):
        for arm in ("idle", "polling"):
            name = f"p{i:02d}_{arm}"
            def files(prefix, ext):
                return sorted(k for k in manifest if k.startswith(name+"/"+prefix) and k.endswith(ext))
            truth = collect(read, [name+"/ground_truth_events.xml"])
            poll = collect(read, files("poll_", ".xml"))
            verified = collect(read, files("verification_", ".xml"))
            if len(truth) != 8 or set(truth) & set(seed) or any(r[0] != 4768 for r in truth.values()):
                raise ValueError("Seed overlap or fresh enrollment in pilot")
            for collected in (poll, verified):
                if any(collected[k] != truth[k] for k in collected.keys() & truth.keys()):
                    raise ValueError("Pilot record changed")
            for path in files("poll_", "_ca.json"):
                if inventory(read, path) != rows:
                    raise ValueError("CA inventory changed during pilot")
                snapshots += 1
            cases.append((None, None, truth, (name, poll, verified)))
    return dict(project(cases, rows), excluded_seed_uses=len(seed)-len(issues), poll_exports=snapshots)


def extract(public, raw):
    artifact = reader(public, RELEASE)
    groups = defaultdict(list)
    for case in json.loads(artifact("cases.json")):
        name, trial = case.split("/")
        # No request numbers, labels, outcomes or CA rows are selected from evidence.json.
        digest = json.loads(artifact(case+"/evidence.json"))["source_provenance"]["trial_manifest_sha256"]
        read = reader(raw/case, digest)
        receipt = client(read, lambda file: artifact(case+"/"+file))
        records = collect(read, ["events.xml"])
        batch = trial.split("_")[0] if name == "transfer_workload_01" else None
        groups[name].append((batch, receipt, records, None))
    cohorts = {name: project(cases) for name, cases in groups.items()}
    return dict(release_sha256=RELEASE, pilot_sha256=PILOT, cohorts=cohorts, pilot=pilot(raw/"collection_pilot_02"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.public, args.raw), sort_keys=True, indent=2))
