"""Score the latest prior issuance using relative event order, with ties left open."""
import argparse
from collections import Counter
import json
from pathlib import Path


def rank_issuances(issuances, use_order):
    eligible = [i for i, order in enumerate(issuances) if order <= use_order]
    levels = sorted({issuances[i] for i in eligible}, reverse=True)
    return [[i for i in eligible if issuances[i] == level] for level in levels]


def score(cohort):
    ranked = [rank_issuances(cohort['issuances'], use) for use in cohort['uses']]
    truth = cohort['parents']
    if len(set(truth)) != len(truth) or not all(0 <= i < len(cohort['issuances']) for i in truth):
        raise ValueError('Unexpected parent labels for distinct verified certificates')
    counts = Counter()
    for tiers, parent in zip(ranked, truth, strict=True):
        if not tiers or len(tiers[0]) != 1:
            counts['deferred'] += 1
        else:
            counts['correct' if tiers[0][0] == parent else 'wrong'] += 1
        depth = next((i for i, group in enumerate(tiers, 1) if parent in group), None)
        counts[f'rank_{depth}' if depth else 'outside_prior_pool'] += 1
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('order_file', nargs='?', type=Path, default=Path(__file__).with_name('order.json'))
    args = parser.parse_args()
    metrics = ('correct', 'wrong', 'deferred', 'rank_1', 'rank_2', 'rank_3', 'rank_4')
    print('\t'.join(('cohort', 'issuances', 'uses', *metrics)))
    for name, cohort in json.loads(args.order_file.read_bytes()).items():
        counts = score(cohort)
        if set(counts) - set(metrics):
            raise ValueError(f'Unreported outcome in {name}: {counts}')
        print('\t'.join(map(str, (name, len(cohort['issuances']), len(cohort['uses']), *(counts[k] for k in metrics)))))
