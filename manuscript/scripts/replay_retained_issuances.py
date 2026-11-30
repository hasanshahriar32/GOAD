"""Score the existing transfer uses against an expanding pool of captured issuance events."""
import argparse
import csv
from pathlib import Path
import sys

from replay_transfer_evidence import COHORT, predictions, project, scoring_labels
from verify_public_certificate_evidence import read, verify


def evaluate(evidence):
    cases = sorted(case for case in read(evidence / 'cases.json') if case.startswith(COHORT + '/'))
    batches = {}
    for case in cases:
        batches.setdefault(Path(case).name.split('_')[0], []).append(case)
    if sorted(batches) != [f'r{i:02}' for i in range(1, 7)]:
        raise ValueError('Unexpected transfer batch roster')
    history, exports, gaps = [], {}, set()
    pending = []
    for batch, paths in sorted(batches.items()):
        issued, uses, bridges = project([read(evidence / path / 'evidence.json') for path in paths])
        if exports.keys() & bridges.keys():
            raise ValueError('CA request identifiers repeated across batches')
        history.extend(issued)
        if len({r.record_id for r in history}) != len(history) or len({r.issuer for r in history}) != 1:
            raise ValueError('Expected distinct issuance observations from one authority')
        exports.update(bridges)
        missing = min(bridges, key=int)
        gaps.add(missing)
        for mask, withheld in [('complete', set()), ('current_only', {missing}), ('persistent', gaps)]:
            visible = [row for key, row in exports.items() if key not in withheld]
            methods = predictions(history + uses + visible)
            pending.append((batch, mask, len(history), len(withheld), methods, (issued, uses, bridges, paths)))
    if verify(evidence)['transfer_leaf_signatures_verified'] != 24:
        raise ValueError('Transfer certificate verification failed')
    for batch, mask, size, missing, methods, args in pending:
        labels = scoring_labels(*args, evidence)
        for method, decisions in methods.items():
            if decisions.keys() != labels.keys():
                raise ValueError('Mismatched authentication roster')
            pairs = correct = wrong = retained = 0
            for aid, (_, chosen, candidates) in decisions.items():
                truth = labels[aid][1]
                pairs += len(candidates)
                correct += chosen == truth
                wrong += chosen is not None and chosen != truth
                retained += truth in candidates
            yield (batch, mask, size, missing, method, pairs, correct, wrong, retained)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('batch', 'mask', 'issuances', 'rows_missing', 'method',
                     'candidate_pairs', 'correct_definite', 'wrong_definite', 'uses_with_true_candidate'))
    writer.writerows(evaluate(args.evidence))
