"""Build offline investigator-pilot packets from fictional audit records."""
from dataclasses import dataclass
from pathlib import Path
import csv
import io
import zipfile


@dataclass(frozen=True)
class Case:
    initial: tuple[str, ...]
    update: str
    states: tuple[str, str]
    explanation: tuple[str, str]


CASES = (
    Case(
        ("I1: Issuer North, serial 31, issuance completed before authentication.",
         "K1: Successful certificate authentication, issuer North, serial 31."),
        "I2: Issuer North, serial unavailable, issuance completed before K1.",
        ("resolved:I1", "ambiguous"),
        ("I1 is the sole retained candidate and shares the scoped serial with K1.",
         "I2 is also compatible. Withdraw the unique association until a distinguishing identifier arrives."),
    ),
    Case(
        ("I1: Issuer North, serial 31, issuance completed before authentication.",
         "I2: Issuer North, serial unavailable, issuance completed before authentication.",
         "K1: Successful certificate authentication, issuer North, serial 31."),
        "E2: Independently verified export for I2 gives serial 47.",
        ("ambiguous", "resolved:I1"),
        ("I1 matches K1, and the missing serial leaves I2 compatible.",
         "E2 excludes I2. I1 shares the scoped serial and precedes K1."),
    ),
    Case(
        ("I1: Issuer North, serial 31, issuance completed before authentication.",
         "I2: Issuer South, serial 31, issuance completed before authentication.",
         "K1: Successful certificate authentication, issuer unavailable, serial 31."),
        "E1: Independently verified copy of K1 identifies issuer South.",
        ("ambiguous", "resolved:I2"),
        ("A serial alone cannot distinguish the two issuers.",
         "E1 scopes the serial to South, excluding I1."),
    ),
    Case(
        ("I1: Issuer North, serial 31, issuance completed before authentication.",
         "K1: Certificate authentication outcome unavailable, issuer North, serial 31."),
        "E1: Verified outcome for K1 is rejected.",
        ("unverified", "rejected"),
        ("The observed identifiers do not establish that K1 succeeded.",
         "E1 records rejection. The case establishes no successful issuance-to-use link."),
    ),
    Case(
        ("I1: Issuer North, serial 31, effective issuance time in [8, 12].",
         "K1: Successful certificate authentication, issuer North, serial 31, time in [10, 14]."),
        "E1: Verified operation ordering places issuance I1 before K1.",
        ("uncertain_order", "resolved:I1"),
        ("The time intervals permit both orders despite the matched identifier.",
         "The operation-order evidence establishes issuance before K1."),
    ),
    Case(
        ("I1: Issuer North, serial 31, issuance completed before authentication.",
         "K1: Successful certificate authentication, issuer North, serial 31."),
        "E1: A second retained source reports serial 47 for I1. Neither source has priority.",
        ("resolved:I1", "conflicting"),
        ("I1 shares the scoped serial with K1 and precedes it.",
         "The two serial observations disagree. Withdraw the resolved link pending adjudication."),
    ),
)

OPTIONS = """Record one conclusion for K1:
  resolved:I1 or resolved:I2   One supported issuance
  ambiguous                    Multiple compatible issuances
  uncertain_order              Issuance-before-use is unestablished
  conflicting                  Retained evidence conflicts
  unverified                   Success is unestablished
  rejected                     An explicit rejection is observed

Decisions refer to records delivered so far. Missing values can remain
compatible. Use the stated time bounds and source relationships. Report
confidence as an integer from 0 to 100 and cite the evidence record IDs.
Do not infer intent or authorization. All records are fictional.
"""

ASSIGNMENTS = (
    ("A", "plain", "B", "assisted"),
    ("A", "assisted", "B", "plain"),
    ("B", "plain", "A", "assisted"),
    ("B", "assisted", "A", "plain"),
)


def alternate(text):
    for old, new in (
        ("North", "East"), ("South", "West"), ("31", "63"), ("47", "75"),
        ("[8, 12]", "[18, 22]"), ("[10, 14]", "[20, 24]"),
    ):
        text = text.replace(old, new)
    return text


def csv_text(header, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue()


def build(output):
    key = []
    for variant in ("A", "B"):
        for index, case in enumerate(CASES, 1):
            for stage, state in enumerate(case.states, 1):
                key.append((f"{variant}{index}", stage, state))
    (output / "facilitator_key.csv").write_text(
        csv_text(("case_id", "stage", "expected"), key), encoding="utf-8"
    )
    for group, (first, first_arm, second, second_arm) in enumerate(ASSIGNMENTS, 1):
        response_rows = []
        path = output / f"packet_{group}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as packet:
            packet.writestr("START.txt", OPTIONS + """
Your facilitator will release one stage at a time. Enter your response
before seeing the next stage. Some cases include a proposed conclusion and
its rationale. Assess it against the evidence and record your own answer.
""")
            for block, (variant, arm) in enumerate(((first, first_arm), (second, second_arm)), 1):
                # Change the second block's order to reduce immediate repetition.
                order = range(6) if block == 1 else (2, 4, 0, 5, 1, 3)
                for position, index in enumerate(order, 1):
                    case = CASES[index]
                    case_id = f"{variant}{index + 1}"
                    for stage in (1, 2):
                        lines = case.initial if stage == 1 else (*case.initial, case.update)
                        convert = alternate if variant == "B" else str
                        body = "\n".join(map(convert, lines))
                        if arm == "assisted":
                            body += (
                                f"\n\nProposed conclusion: {case.states[stage - 1]}\n"
                                + convert(case.explanation[stage - 1])
                            )
                        packet.writestr(
                            f"block_{block}/{position:02}_{case_id}_stage{stage}.txt",
                            f"Case {case_id}, stage {stage}\n\n{body}\n",
                        )
                        response_rows.append(("", case_id, stage, block, position, arm, "", "", "", ""))
            packet.writestr("responses.csv", csv_text(
                ("participant_code", "case_id", "stage", "block", "position", "arm",
                 "conclusion", "confidence", "evidence_ids", "elapsed_seconds"),
                response_rows,
            ))


if __name__ == "__main__":
    build(Path(__file__).resolve().parent)
