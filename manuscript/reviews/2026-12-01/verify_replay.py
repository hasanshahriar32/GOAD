"""Check the principal certificate-lineage results with the standard library."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REVIEWS = HERE.parent
CAPTURE = REVIEWS / '2026-11-29/capture_replay'
CLOSED = CAPTURE / 'closed_batch'
ORDER = REVIEWS / '2026-11-30/timing_baseline'
SCRIPTS = REVIEWS.parent / 'scripts'


def check_output(script, expected, *args):
    result = subprocess.check_output([sys.executable, '-B', script, *args])
    if result.splitlines() != expected.read_bytes().splitlines():
        raise SystemExit(f'Reproduced values differ from {expected.name}')
    print(f'{script.name} reproduced {expected.name}', flush=True)


if __name__ == '__main__':
    check_output(SCRIPTS / 'summarize_replay_batches.py', CAPTURE / 'replay_batches.tsv', CAPTURE / 'results.json')
    subprocess.run([sys.executable, '-B', CLOSED / 'check.py'], check=True)
    check_output(CLOSED / 'local_exclusion.py', CLOSED / 'local_exclusion.json')
    check_output(ORDER / 'score.py', ORDER / 'results.tsv')
    check_output(HERE / 'crossed_masks.py', HERE / 'results.tsv', CLOSED / 'decisions.json')
    subprocess.run([sys.executable, '-B', HERE / 'check_bridge_integrity.py'], check=True)
    diagnostics = REVIEWS / '2026-12-19'
    for name in ('forced_links', 'delivery_order', 'direct_match'):
        check_output(diagnostics / (name + '.py'), diagnostics / (name + '.json'))
    checks = REVIEWS / '2026-12-20'
    check_output(checks / 'check_joint.py', checks / 'joint_checks.json')
    receipts = checks / 'receipt_check'
    check_output(receipts / 'replay.py', receipts / 'results.json')
    public = checks / 'public_sources'
    check_output(public / 'native_replay.py', public / 'native_results.json')
    check_output(public / 'example_controls.py', public / 'example_results.json')
    subprocess.run([sys.executable, '-B', public / 'audit_public.py'], check=True)
