"""Compare two-sided singleton elimination with all bijections, without using truth to infer."""
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / '2026-11-29/capture_replay/closed_batch/decisions.json'


def peel(rows):
    """Return forced edges found locally. Feasibility is an external precondition."""
    left = {i: set(row) for i, row in enumerate(rows)}
    right = set(range(len(rows)))
    forced = set()
    while left:
        columns = {j: {i for i in left if j in left[i]} for j in right}
        if not all(left.values()) or not all(columns.values()):
            raise ValueError('Empty row or column')
        edge = next(((i, min(row)) for i, row in left.items() if len(row) == 1), None)
        if edge is None:
            edge = next(((min(col), j) for j, col in columns.items() if len(col) == 1), None)
        if edge is None:
            break
        i, j = edge
        del left[i]
        right.remove(j)
        for row in left.values():
            row.discard(j)
        forced.add(edge)
    residual = {(i, j) for i, row in left.items() for j in row}
    return forced, forced | residual


def compare(rows, stats, truth=None):
    matches = [p for p in permutations(range(len(rows))) if all(v in row for v, row in zip(p, rows))]
    stats['graphs'] += 1
    if not matches:
        stats['infeasible'] += 1
        return
    stats['feasible'] += 1
    possible = {(i, v) for i, col in enumerate(zip(*matches)) for v in set(col)}
    forced = {(i, col[0]) for i, col in enumerate(zip(*matches)) if len(set(col)) == 1}
    found, remaining = peel(rows)
    if not found <= forced or not possible <= remaining:
        raise ValueError('Invalid singleton inference')
    stats['forced'] += len(forced)
    stats['graphs_with_forced_disagreement'] += found != forced
    stats['graphs_with_excess_candidates'] += remaining != possible
    if truth is not None:
        stats['correct'] += sum(truth[i] == j for i, j in forced)
        stats['wrong'] += sum(truth[i] != j for i, j in forced)
        stats['deferred'] += len(rows) - len(forced)


def run():
    graphs = Counter()
    choices = [tuple(j for j in range(4) if bits & (1 << j)) for bits in range(16)]
    for mask in range(1 << 16):
        compare([choices[(mask >> (4*i)) & 15] for i in range(4)], graphs)
    witness = Counter()
    compare([[0,1], [0,1], [0,1,2], [2,3,4], [3,4]], witness)
    if graphs['graphs_with_forced_disagreement'] or witness['graphs_with_forced_disagreement'] != 1:
        raise ValueError('Unexpected size boundary')
    out = {'all_4_by_4': graphs, 'five_by_five_witness': witness}
    data = json.loads(INPUT.read_text())
    ids = range(4)
    seen = set()
    for row in data['masks']:
        batch = row['batch']
        key = batch, tuple(row['omitted'])
        if key in seen:
            raise ValueError('Duplicate CA mask')
        seen.add(key)
        truth = data['verified_truth'][batch]
        for hidden in range(16):
            for rule in ('guarded', 'strong_first'):
                rows = []
                for i in ids:
                    compatible = row['guarded']['candidates'][i]
                    strong = row['strong']['candidates'][i]
                    domain = strong if rule == 'strong_first' and strong else compatible
                    rows.append(list(ids) if hidden & (1 << i) else domain)
                compare(rows, out.setdefault(rule, Counter()), truth)
        if not row['omitted']:
            for a, b in combinations(ids, 2):
                mapping = {a:b, b:a}
                for erased in ids:
                    rows = [[mapping.get(j, j) for j in domain] for domain in row['strong']['candidates']]
                    rows[erased] = list(ids)
                    compare(rows, out.setdefault('transposed', Counter()), truth)
    if len(seen) != 96 or out['transposed']['graphs'] != 144:
        raise ValueError('Incomplete control roster')
    return out


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
