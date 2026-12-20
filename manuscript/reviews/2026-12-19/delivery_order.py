"""Replay both delivery orders through the incremental reference and two SQLite comparators."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
INPUT = HERE.parent / '2026-11-29/capture_replay/closed_batch/decisions.json'
from thesis_research.src.lineage_constraints.engine import LineageEngine, Observation, TimeRange
from thesis_research.src.lineage_constraints.sql_lineage import SQLiteLineage


def projections(data, evidence):
    complete = {r['batch']: r['strong']['candidates'] for r in data['masks'] if not r['omitted']}
    if len(complete) != 6:
        raise ValueError('Expected six full projections')
    if evidence:
        sys.path.insert(0, str(ROOT / 'manuscript/scripts'))
        from replay_transfer_evidence import COHORT, project, read, scoring_labels, verify
        if verify(evidence)['transfer_leaf_signatures_verified'] != 24:
            raise ValueError('Missing certificate verification')
        cases = defaultdict(list)
        for name in sorted(read(evidence / 'cases.json')):
            if name.split('/')[0] == COHORT:
                cases[Path(name).name.split('_')[0]].append(name)
        if set(cases) != set(complete):
            raise ValueError('Unexpected batch roster')
    for batch, observed in sorted(complete.items()):
        truth = data['verified_truth'][batch]
        if sorted(observed) != [[i] for i in range(4)] or sorted(truth) != list(range(4)):
            raise ValueError('Invalid four-use projection')
        if evidence:
            paths = cases[batch]
            issued, uses, rows = project([read(evidence / p / 'evidence.json') for p in paths])
            issued.sort(key=lambda r:r.record_id)
            uses.sort(key=lambda r:r.record_id)
            labels = scoring_labels(issued, uses, rows, paths, evidence)
            if [labels[u.record_id][1] for u in uses] != [issued[i].record_id for i in truth]:
                raise ValueError('Labels differ')
            bridges = [rows[r.request_id] for r in issued]
        else:
            # Encode only the equality pattern of complete STRONG observations, never the key.
            t = TimeRange(0, 0)
            def identity(i):
                return dict(serial=str(i+1), thumbprint=f'aa{i+1}')
            issued = [Observation(f'i{i}', 'issuance', t, 'ca', str(i)) for i in range(4)]
            bridges = [Observation(f'b{i}', 'bridge', t, 'ca', str(i), **identity(i)) for i in range(4)]
            uses = [Observation(f'u{i}', 'authentication', t, 'ca', **identity(row[0]))
                    for i, row in enumerate(observed)]
        yield issued, bridges, uses, truth


def run(evidence=None):
    return evaluate(projections(json.loads(INPUT.read_text()), evidence))


def evaluate(batches):
    totals = defaultdict(Counter)
    for issued, bridges, uses, truth in batches:
        for i in range(4):
            start = uses + [r for j in range(4) if j != i for r in (issued[j], bridges[j])]
            for order, sequence in [('issuance_first', (issued[i], bridges[i])),
                                    ('export_first', (bridges[i], issued[i]))]:
                engine = LineageEngine()
                dbs = {mode: SQLiteLineage(mode) for mode in ('guarded', 'strong_join')}
                try:
                    previous = {}
                    for stage, records in enumerate([start, sequence[:1], sequence[1:]]):
                        for r in records:
                            updates = engine.add(r)
                            for db in dbs.values():
                                db.add(r)
                        sql = {mode: db.decisions() for mode, db in dbs.items()}
                        retracted = {x.current.auth_id for x in updates if x.retracts_resolved_link}
                        for u, parent in zip(uses, truth, strict=True):
                            aid = u.record_id
                            ref, guard = engine.decisions[aid], sql['guarded'][aid]
                            if (ref.status, ref.issuance_id, ref.candidate_ids) != (
                                guard.status, guard.issuance_id, tuple(sorted(guard.candidates))):
                                raise ValueError('Guard implementations disagree')
                            for method, decision in [('reference', ref), ('strong_sql', sql['strong_join'][aid])]:
                                group = 'delayed' if parent == i else 'other'
                                row = totals[f'{order}/{method}/{group}']
                                chosen = decision.issuance_id
                                old = previous.get((aid, method))
                                withdrew = old is not None and old != chosen
                                if stage and method == 'reference' and withdrew != (aid in retracted):
                                    raise ValueError('Incorrect incremental retraction signal')
                                row[f'correct_stage_{stage}'] += chosen == issued[parent].record_id
                                row['wrong_across_stages'] += chosen is not None and chosen != issued[parent].record_id
                                row['withdrawals'] += withdrew
                                row['trajectories'] += stage == 0
                                previous[aid, method] = chosen
                finally:
                    for db in dbs.values():
                        db.close()
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, help='Use the selected Windows records instead of the equality projection')
    args = parser.parse_args()
    print(json.dumps(run(args.evidence), sort_keys=True, indent=2))
