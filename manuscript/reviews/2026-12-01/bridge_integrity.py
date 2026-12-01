"""Test how a mistaken request-to-certificate association affects a closed batch."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import combinations
from pathlib import Path

from crossed_masks import IDS, counts, methods


def run(decisions, evidence):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / 'scripts'))
    from replay_transfer_evidence import COHORT, predictions, project, read, scoring_labels, verify

    verify(evidence)
    grouped = defaultdict(list)
    for case in read(evidence / 'cases.json'):
        if case.split('/')[0] == COHORT:
            grouped[Path(case).name.split('_')[0]].append(case)
    if set(grouped) != set(decisions['verified_truth']) or len(grouped) != 6:
        raise ValueError('Transfer batch roster mismatch')
    totals = defaultdict(Counter)
    for batch, cases in sorted(grouped.items()):
        issued, uses, bridges = project([read(evidence / case / 'evidence.json') for case in cases])
        issued.sort(key=lambda record: record.record_id)
        uses.sort(key=lambda record: record.record_id)
        labels = scoring_labels(issued, uses, bridges, cases, evidence)
        index = {record.record_id: i for i, record in enumerate(issued)}
        truth = [index[labels[u.record_id][1]] for u in uses]
        if truth != decisions['verified_truth'][batch]:
            raise ValueError('Labels differ from the original replay')
        clean = [bridges[r.request_id] for r in issued]
        for swap in [(), *combinations(IDS, 2)]:
            rows = clean.copy()
            for a, b in zip(swap, reversed(swap)):
                rows[a] = replace(clean[a], serial=clean[b].serial, thumbprint=clean[b].thumbprint)
            for hidden in IDS:
                targets = uses.copy()
                targets[hidden] = replace(uses[hidden], serial='', thumbprint='')
                pred = predictions(issued + rows + targets)
                domains = []
                for rule in ('reference', 'strong_sql'):
                    domains.append([sorted(index[v] for v in pred[rule][u.record_id][2]) for u in targets])
                condition = 'clean' if not swap else ('hidden_parent_swapped' if truth[hidden] in swap else 'hidden_parent_intact')
                for method, result in methods(*domains).items():
                    stats = totals[condition, method]
                    stats['snapshots'] += 1
                    stats.update(counts(result, truth))
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decisions', type=Path)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    rows = run(json.loads(args.decisions.read_text()), args.evidence)
    writer = csv.DictWriter(sys.stdout, ['condition','method','snapshots','correct','wrong','deferred','retained','pairs'], delimiter='\t', lineterminator='\n')
    writer.writeheader()
    for (condition, method), values in sorted(rows.items()):
        writer.writerow(dict(condition=condition, method=method, **values))
