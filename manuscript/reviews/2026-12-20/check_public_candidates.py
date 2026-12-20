"""Count matches by account and by printed time in the pinned public Windows fixture."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

EXPECTED = "eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f"


def count_matches(payload):
    if sha256(payload).hexdigest() != EXPECTED:
        raise ValueError("This check is scoped to the pinned public fixture")
    requests, uses = {}, []
    for event in ET.fromstring(b"<Events>" + payload + b"</Events>"):
        code = event.findtext("{*}System/{*}EventID")
        if code not in {"4768", "4887"}:
            continue
        raw = event.find("{*}System/{*}TimeCreated").get("SystemTime")
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        fields = {v.get("Name"): v.text or "" for v in event.findall("{*}EventData/{*}Data")}
        if code == "4887":
            key = (event.findtext("{*}System/{*}Computer"), fields["RequestId"])
            if key in requests or not all(key):
                raise ValueError("Expected distinct authority-scoped request identifiers")
            names = re.findall(r"(?i)upn=([^\r\n&]+)", fields["Attributes"])
            requests[key] = (stamp, {s.strip().casefold() for s in names if s.strip()})
        elif int(fields["Status"], 0) == 0 and int(fields["PreAuthType"]) in (15, 16, 17):
            uses.append((stamp, fields["TargetUserName"].strip().casefold()))
    if len(uses) != 1 or not uses[0][1]:
        raise ValueError("Expected one named successful certificate authentication")
    time, target = uses[0]
    return {
        "fixture_sha256": EXPECTED,
        "successful_certificate_signins": len(uses),
        "distinct_issuances": len(requests),
        "issuances_with_upn": sum(bool(names) for _, names in requests.values()),
        "before_use_by_printed_clock": sum(t < time for t, _ in requests.values()),
        "matching_full_account": sum(target in names for _, names in requests.values()),
        "matching_full_account_and_before": sum(t < time and target in names for t, names in requests.values()),
        "independently_known_parent": None,
    }


if __name__ == "__main__":
    print(json.dumps(count_matches(Path(sys.argv[1]).read_bytes()), indent=2))
