"""Check replay selection against unfiltered local CA exports. Reads saved files only."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path

from replay_transfer_evidence import COHORT, TIME, Observation, predictions, project, snapshots
from verify_public_certificate_evidence import read, verify


def audit(evidence, captures, saved):
    verify(evidence)
    batches = defaultdict(list)
    completeness = defaultdict(Counter)
    for case in read(evidence / 'cases.json'):
        item = read(evidence / case / 'evidence.json')
        if item['cohort'] == COHORT:
            batches[item['trial'].split('_')[0]].append((case, item))
        if item['cohort'] in ('current_patch_sid_01', 'current_patch_upn_01'):
            original = '99_ca_bridge.json' in item['source_provenance']['selected_source_sha256']
            timing = 'trial_capture' if original else 'later_read_only_supplement'
            if timing != item['ca_export_timing']:
                raise ValueError('CA export timing disagrees with capture inventory')
            completeness[item['reported_outcome']][timing] += 1

    reference_rows = read(saved)['decisions']
    truth = {(r['batch'], r['auth_id']): r['truth'] for r in reference_rows
             if r['condition'] == 'full' and r['method'] == 'reference'}
    expected = {(r['batch'], r['condition'], r['method'], r['auth_id']):
                (r['status'], r['chosen'], tuple(r['candidates'])) for r in reference_rows}
    checked = set()
    rows = []
    for batch, cases in sorted(batches.items()):
        issued, uses, selected = project([item for _, item in cases])
        exports = []
        for case, item in cases:
            path = captures / case / '99_ca_bridge.json'
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['source_provenance']['selected_source_sha256'][path.name]:
                raise ValueError(f'CA export hash mismatch in {case}')
            table = {}
            for row in csv.DictReader(io.StringIO(read(path)['stdout'])):
                request = row['Issued Request ID']
                if not request.isdigit() or request in table:
                    raise ValueError(f'Invalid or repeated request ID in {case}')
                table[request] = Observation(f'ca:{request}', 'bridge', TIME, issued[0].issuer,
                                             request, row['Serial Number'], row['Certificate Hash'])
            exports.append(table)
        full = exports[0]
        if any(table != full for table in exports[1:]):
            raise ValueError(f'Differing CA identity rows within {batch}')
        batch_requests = {r.request_id for r in issued}
        direct = {request: full[request] for request in batch_requests}
        if direct != selected:
            raise ValueError(f'Selected CA rows differ from audit-request projection in {batch}')
        extra = [r for request, r in full.items() if request not in batch_requests]
        count = 0
        for condition, records in snapshots(issued, uses, direct):
            all_rows = records if condition == 'no_ca_rows' else records + extra
            for method, decisions in predictions(all_rows).items():
                for aid, result in decisions.items():
                    key = batch, condition, method, aid
                    if key in checked or result != expected[key]:
                        raise ValueError(f'Unexpected decision for {key}')
                    checked.add(key)
                    count += 1
        # Cycle through each in-batch omission separately. Repeated uses stay paired.
        omission_results = {}
        for omitted in sorted(batch_requests, key=int):
            records = issued + uses + [r for key, r in full.items() if key != omitted]
            methods = {}
            for method, decisions in predictions(records).items():
                counts = Counter(correct=0, wrong=0, retained=0, candidate_pairs=0)
                for aid, (_, chosen, candidates) in decisions.items():
                    target = truth[batch, aid]
                    counts['correct'] += chosen == target
                    counts['wrong'] += chosen is not None and chosen != target
                    counts['retained'] += target in candidates
                    counts['candidate_pairs'] += len(candidates)
                methods[method] = dict(counts)
            omission_results[str(len(omission_results) + 1)] = methods
        rows.append(dict(batch=batch, original_ca_rows=len(full), in_batch=len(direct),
                         outside_batch=len(extra), decisions_equal=count,
                         omissions_by_request_rank=omission_results))
    if checked != set(expected) or len(checked) != 504:
        raise ValueError('Incomplete decision comparison')
    return dict(batches=rows, matched_decisions=len(checked), ca_export_timing=completeness)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('captures', type=Path)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.evidence, args.captures, args.results), indent=2, sort_keys=True))
