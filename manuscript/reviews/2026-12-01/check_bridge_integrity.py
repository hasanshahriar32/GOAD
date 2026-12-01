"""Recount the integrity control from the deidentified complete-evidence candidate sets."""
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from crossed_masks import IDS, counts, methods


def recount(decisions):
    totals = defaultdict(Counter)
    full = [row for row in decisions['masks'] if not row['omitted']]
    if len(full) != 6 or len({row['batch'] for row in full}) != 6:
        raise ValueError('Expected one complete-evidence projection for each of six batches')
    for row in full:
        truth = decisions['verified_truth'][row['batch']]
        baseline = row['strong']['candidates']
        if baseline != row['guarded']['candidates'] or sorted(baseline) != [[i] for i in IDS]:
            raise ValueError('Expected four distinct complete-evidence matches')
        for swap in [(), *combinations(IDS, 2)]:
            mapping = dict(zip(swap, reversed(swap)))
            projected = [[mapping.get(i, i) for i in domain] for domain in baseline]
            for hidden in IDS:
                compatible = projected.copy()
                strong = projected.copy()
                compatible[hidden] = list(IDS)
                strong[hidden] = []
                result = methods(compatible, strong)
                group = 'clean' if not swap else ('hidden_parent_swapped' if truth[hidden] in swap else 'hidden_parent_intact')
                for method, domains in result.items():
                    metrics = totals[group, method]
                    metrics['snapshots'] += 1
                    metrics.update(counts(domains, truth))
    return totals


if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    path = here.parent / '2026-11-29/capture_replay/closed_batch/decisions.json'
    actual = recount(json.loads(path.read_text()))
    with (here / 'bridge_integrity.tsv').open() as stream:
        expected = {}
        for row in csv.DictReader(stream, delimiter='\t'):
            key = row.pop('condition'), row.pop('method')
            expected[key] = {name: int(value) for name, value in row.items()}
    if dict(actual) != expected:
        raise SystemExit('Published counts differ from the compact replay')
    print('Verified all nine aggregate rows from the complete-evidence candidate sets.')
