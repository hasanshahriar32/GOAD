"""Compare per-use elimination with a joint assignment on the saved identity projections."""
import argparse
from collections import Counter
import json
from pathlib import Path


import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'scripts'))
from local_certificate_decision import local_decision


def summarize(data):
    totals = {}
    for group in ('masks', 'reuse_controls', 'coverage_controls'):
        counts = Counter()
        for case in data[group]:
            decisions = [local_decision(s, c) for s, c in zip(
                case['strong']['candidates'], case['guarded']['candidates'], strict=True)]
            possible = [item[2] for item in decisions]
            chosen = [item[1] for item in decisions]
            joint = case['injective']
            truth = data['verified_truth'][case['batch']].copy()
            if group == 'reuse_controls':
                truth[case['target']] = truth[case['donor']]
            for row, link, parent, joint_row, joint_link in zip(
                    possible, chosen, truth, joint['candidates'], joint['chosen'], strict=True):
                counts['uses'] += 1
                counts['retained'] += parent in row
                counts['correct'] += link == parent
                counts['wrong'] += link is not None and link != parent
                counts['deferred'] += link is None
                counts['same_candidates_and_choice'] += row == sorted(joint_row) and link == joint_link
            counts['snapshots'] += 1
        totals[group] = counts
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decisions', nargs='?', type=Path, default=Path(__file__).with_name('decisions.json'))
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.decisions.read_bytes())), indent=2, sort_keys=True))
