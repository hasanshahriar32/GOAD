"""Recompute crossed CA-row omissions and KDC identity redactions in recorded transfer batches."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import combinations, permutations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
METHODS = ('per_use', 'guarded_assignment', 'strong_first_assignment')
FAMILIES = ('correct', 'wrong', 'deferred', 'retained', 'pairs')
IDS = tuple(range(4))
MASKS = tuple(mask for n in range(5) for mask in combinations(IDS, n))


def assignment(domains):
    feasible = [p for p in permutations(IDS) if all(i in domain for i, domain in zip(p, domains, strict=True))]
    if not feasible:
        raise ValueError('No feasible assignment in a verified complete batch')
    return [sorted(set(col)) for col in zip(*feasible, strict=True)]


def methods(compatible, strong):
    # In this experiment profiles are conflict-free and observation times are equal.
    # The singleton branch is represented directly by a one-member output domain.
    if len(compatible) != 4 or len(strong) != 4:
        raise ValueError('Expected four uses')
    for p,s in zip(compatible, strong, strict=True):
        if not set(s) <= set(p) <= set(IDS):
            raise ValueError('Invalid candidate set')
    local = [s or p for s,p in zip(strong, compatible, strict=True)]
    return dict(per_use=local, guarded_assignment=assignment(compatible),
                strong_first_assignment=assignment(local))


def counts(domains, truth):
    correct = wrong = retained = pairs = 0
    for d, parent in zip(domains, truth, strict=True):
        pairs += len(d)
        retained += parent in d
        if len(d) == 1:
            correct += d[0] == parent
            wrong += d[0] != parent
    return dict(correct=correct, wrong=wrong, deferred=len(domains)-correct-wrong,
                retained=retained, pairs=pairs)


def raw_projections(source, public):
    """Check the candidate projection directly against the two implementations."""
    sys.path.insert(0, str(source / 'manuscript/scripts'))
    from replay_transfer_evidence import COHORT, project, predictions, scoring_labels, verify, read
    if verify(public)['transfer_leaf_signatures_verified'] != 24:
        raise ValueError('Unverified certificates')
    batches = defaultdict(list)
    for name in sorted(read(public / 'cases.json')):
        if name.split('/')[0] == COHORT:
            batches[Path(name).name.split('_')[0]].append(name)
    out = {}
    labels = {}
    for batch, paths in batches.items():
        issued, uses, bridges = project([read(public / p / 'evidence.json') for p in paths])
        issued.sort(key=lambda r: r.record_id)
        uses.sort(key=lambda r: r.record_id)
        idx = {r.record_id:i for i,r in enumerate(issued)}
        truth = scoring_labels(issued, uses, bridges, paths, public)
        labels[batch] = [idx[truth[u.record_id][1]] for u in uses]
        for omits in MASKS:
            fixed = issued + [bridges[r.request_id] for i,r in enumerate(issued) if i not in omits]
            # All three compared engines score authentications separately. The two
            # endpoints therefore suffice to recover any mixture of per-use rows.
            for erased in (False, True):
                targets = [replace(u, serial='', thumbprint='') for u in uses] if erased else uses
                result = predictions(fixed + targets)
                out[batch, omits, erased] = [
                    [[idx[r] for r in result[method][u.record_id][2]] for u in uses]
                    for method in ('reference', 'strong_sql')]
    return out, labels


def summarize(data, raw=None):
    table = defaultdict(Counter)
    truth = data['verified_truth']
    seen = set()
    expected = {(b, m) for b in truth for m in MASKS}
    if len(truth) != 6 or any(sorted(x) != list(IDS) for x in truth.values()):
        raise ValueError('Expected six batches with one verified use per issuance')
    if raw and raw[1] != truth:
        raise ValueError('Certificate labels disagree')
    for rec in data['masks']:
        batch, omitted = rec['batch'], tuple(rec['omitted'])
        key = (batch, omitted)
        if key in seen or key not in expected:
            raise ValueError('Unexpected mask')
        seen.add(key)
        g, s = rec['guarded']['candidates'], rec['strong']['candidates']
        if data['distinct_use_identities'][batch] != {'issuer_serial':4, 'fingerprints':4}:
            raise ValueError('Distinct authenticating certificates required')
        if raw and (raw[0][batch, omitted, False] != [g,s] or
                    raw[0][batch, omitted, True] != [[list(IDS) for _ in IDS],[[] for _ in IDS]]):
            raise ValueError('Compact candidate projection disagrees with engine replay')
        for erased in MASKS:
            compatible = [list(IDS) if i in erased else g[i] for i in IDS]
            strong = [[] if i in erased else s[i] for i in IDS]
            by_method = methods(compatible, strong)
            if not erased and by_method['guarded_assignment'] != rec['injective']['candidates']:
                raise ValueError('Original joint replay disagrees')
            # Score only after the method outputs have been computed.
            scores = {k:counts(v, truth[batch]) for k,v in by_method.items()}
            cell = table[len(omitted),len(erased)]
            cell['batches'] += 1
            cell['use_decisions_per_method'] += 4
            for method, metrics in scores.items():
                for name,value in metrics.items():
                    cell[f'{method}_{name}'] += value
            local = scores['per_use']['correct']
            joint = scores['guarded_assignment']['correct']
            cell['more_guarded_assignments'] += joint > local
            cell['more_per_use'] += local > joint
            cell['same_correct_count'] += local == joint
    if seen != expected:
        raise ValueError('Missing masks')
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decisions', type=Path)
    parser.add_argument('--evidence', type=Path, help='Independently check compact projections against selected case records')
    args = parser.parse_args()
    root = next((p.parent for p in args.decisions.resolve().parents if p.name=='manuscript'), None)
    if args.evidence and root is None:
        parser.error('For --evidence, supply the decision rows inside the repository or extracted supplement')
    raw = raw_projections(root, args.evidence) if args.evidence else None
    table = summarize(json.loads(args.decisions.read_text()), raw)
    columns = ['ca_omitted','kdc_redacted','batches','use_decisions_per_method']
    columns.extend(f'{m}_{f}' for m in METHODS for f in FAMILIES)
    columns.extend(['more_guarded_assignments','more_per_use','same_correct_count'])
    writer = csv.DictWriter(sys.stdout, fieldnames=columns, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    for (m,k), metrics in sorted(table.items()):
        writer.writerow(dict(ca_omitted=m,kdc_redacted=k,**metrics))


if __name__=='__main__':
    main()
