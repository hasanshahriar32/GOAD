"""Recount a per-use policy that defers singleton exclusions without direct support."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

REVIEWS = Path(__file__).resolve().parents[1]
INPUT = REVIEWS / '2026-11-29/capture_replay/closed_batch/decisions.json'
SYNTH = REVIEWS / '2026-11-14/extended_validation/evidence_value'


def decide(compatible, direct, conflict=False):
    if not conflict and len(direct) == 1:
        if direct[0] not in compatible:
            raise ValueError('Strong match outside compatible set')
        return direct[0], direct
    return None, compatible


def record(stats, choice, truth):
    selected, pairs = choice
    stats['uses'] += 1
    stats['correct'] += selected == truth
    stats['wrong'] += selected is not None and selected != truth
    stats['deferred'] += selected is None
    stats['retained'] += truth in pairs
    stats['pairs'] += len(pairs)


def run():
    data = json.loads(INPUT.read_bytes())
    totals = defaultdict(Counter)
    for group in ('masks', 'reuse_controls', 'coverage_controls'):
        for case in data[group]:
            labels = list(data['verified_truth'][case['batch']])
            if group == 'reuse_controls':
                labels[case['target']] = labels[case['donor']]
            strong, compatible = [case[k]['candidates'] for k in ('strong', 'guarded')]
            for i, label in enumerate(labels):
                decision = decide(compatible[i], strong[i])
                record(totals[group], decision, label)
                if group == 'masks' and len(case['omitted']) == 1:
                    record(totals['one_omission'], decision, label)
            if group == 'masks' and not case['omitted']:
                for a, b in combinations(range(4), 2):
                    for hidden in range(4):
                        for i, label in enumerate(labels):
                            projected = [{a:b, b:a}.get(x, x) for x in strong[i]]
                            choice = decide(list(range(4)), []) if i == hidden else decide(projected, projected)
                            record(totals['transpositions'], choice, label)
    # Reuse only final predicted domains and source-conflict status from the saved experiment.
    blob = (SYNTH / 'predictions.jsonl').read_bytes()
    if sha256(blob).hexdigest() != json.loads((SYNTH / 'manifest.json').read_bytes())['predictions.jsonl']:
        raise ValueError('Synthetic prediction file changed')
    cases = defaultdict(dict)
    for row in map(json.loads, blob.splitlines()):
        if row['final'] and row['method'] in ('reference', 'sql_strong'):
            if row['method'] in cases[row['case']]:
                raise ValueError('Duplicate final prediction')
            cases[row['case']][row['method']] = row
    if len(cases) != 432:
        raise ValueError('Incomplete synthetic cohort')
    sizes = []
    for rows in cases.values():
        guard, strong = rows['reference'], rows['sql_strong']
        if guard['truth'] != strong['truth']:
            raise ValueError('Labels disagree')
        choice = decide(guard['candidates'], strong['candidates'], guard['status'] == 'conflicting_evidence')
        sizes.append(len(choice[1]))
        record(totals['synthetic'], choice, guard['truth'])
        for name, row in rows.items():
            record(totals['synthetic_' + name], (row['chosen'], row['candidates']), row['truth'])
    totals["synthetic"]["p95"] = sorted(sizes)[(95*len(sizes)+99)//100-1]
    return totals


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
