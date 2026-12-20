"""Build the anonymous manuscript source and offline capture-replay supplements."""

from hashlib import sha256
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MANUSCRIPT = Path(__file__).resolve().parents[1]
ROOT = MANUSCRIPT.parent
CAPTURE = Path('manuscript/reviews/2026-11-29/capture_replay')


def manuscript_inputs(entry='main.tex'):
    pending = [Path(entry)]
    files = {Path(name) for name in ('references.bib', 'compile.sh', 'manuscript.sty')}
    while pending:
        path = pending.pop()
        if path in files:
            continue
        files.add(path)
        tex = (MANUSCRIPT / path).read_text()
        for name in re.findall(r'\\input\{([^}]+)\}', tex):
            pending.append(Path(name).with_suffix('.tex'))
        for name in re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', tex):
            figure = Path(name)
            files.add(figure)
            if (MANUSCRIPT / figure.with_suffix('.svg')).is_file():
                files.add(figure.with_suffix('.svg'))
    return {('main.tex' if path == Path(entry) else str(path)): (MANUSCRIPT / path).read_bytes()
            for path in files}


FIELD = Path("manuscript/reviews/2026-12-20")
KIT = CAPTURE.parent / "independent_validation"


def validation_paths():
    names = ("PROTOCOL.md", "adjudicate.py", "test_adjudicate.py", "evidence.jsonl",
             "roster.csv", "batch_review.csv", "batch_roster.csv", "FIELD_SCREEN.md",
             "field_screen.py", "screen_columns.csv", "test_field_screen.py",
             "batch_score.py", "test_batch_score.py")
    return [KIT / name for name in names] + [FIELD / name for name in
            ("PARTNER_BRIEF.pdf", "STUDY_REGISTRATION.md")]


def checked_files(paths):
    # Check the template bytes that will actually be distributed.
    files = {str(path): (ROOT / path).read_bytes() for path in paths}
    for name in ("roster.csv", "batch_review.csv", "batch_roster.csv", "screen_columns.csv"):
        if len(files[str(KIT / name)].splitlines()) != 1:
            raise ValueError("Only header-only field forms may be packaged")
    registration = files[str(FIELD / "STUDY_REGISTRATION.md")].replace(b"\r\n", b"\n")
    blank = "a51fcf38dfbf4fd4fb2dedf60d26b49de5eb35d3c4fc85331b7d977690b819ef"
    if sha256(registration).hexdigest() != blank:
        raise ValueError("Study registration changed. Verify that the distributable template is blank")
    if files[str(KIT / "evidence.jsonl")]:
        raise ValueError("Never package populated field observations")
    return files


def replay_inputs():
    paths = [Path('LICENSE')]
    paths.extend(CAPTURE / name for name in (
        'PROTOCOL.md', 'results.json', 'replay_batches.tsv', 'export_audit.json', 'retained_issuances.tsv',
    ))
    paths.extend(Path('manuscript/scripts') / name for name in (
        'audit_replay_exports.py', 'replay_transfer_evidence.py', 'replay_retained_issuances.py',
        'summarize_replay_batches.py', 'verify_public_certificate_evidence.py', 'local_certificate_decision.py',
    ))
    paths.extend(Path('thesis_research/src/lineage_constraints') / name
                 for name in ('engine.py', 'sql_lineage.py'))
    paths.extend(CAPTURE / 'closed_batch' / name for name in
                 ('README.md', 'check.py', 'decisions.json', 'replay.py', 'local_exclusion.py', 'local_exclusion.json'))
    paths.extend(CAPTURE.parent / 'external_data_screen' / name for name in
                 ('SCREEN.md', 'check_splunk_fixture.py'))
    paths.extend(validation_paths())
    paths.extend(FIELD / name for name in ("check_collection.py", "collection_checks.json",
                                            "check_joint.py", "joint_checks.json",
                                            "check_public_candidates.py", "public_candidates.json"))
    paths.extend(FIELD / "receipt_check" / name for name in (
        "README.md", "PROTOCOL.md", "extract.py", "equality.json", "windows.py", "windows.json",
        "replay.py", "results.json", "test_receipts.py",
    ))
    paths.extend(FIELD / "public_sources" / name for name in (
        "README.md", "fetch_sources.py", "lanl_day.py", "lanl_result.json",
        "lanl_labels.py", "lanl_labels.json", "sl300_files.json", "sl300_screen.py",
        "sl300_result.json", "extract_native.py", "native_equality.json", "native_replay.py",
        "native_results.json", "audit_public.py", "test_public.py",
        "PUBLIC_TEST_DESIGN.md", "sl300_pairs.json", "ticket_replay.py", "ticket_results.json",
        "example_controls.py", "exercise.json", "example_results.json", "test_followup.py", "check_label_parser.py",
    ))
    crossed = Path('manuscript/reviews/2026-12-01')
    paths.extend(crossed / name for name in ('verify_replay.py', 'crossed_masks.py', 'results.tsv', 'bridge_integrity.py', 'check_bridge_integrity.py', 'bridge_integrity.tsv', 'REPLAY.md'))
    diagnostics = Path('manuscript/reviews/2026-12-19')
    paths.extend(diagnostics / name for name in (
        'forced_links.py', 'forced_links.json', 'delivery_order.py', 'delivery_order.json',
    ))
    paths.extend(diagnostics / name for name in ('direct_match.py', 'direct_match.json'))
    synthetic = Path('manuscript/reviews/2026-11-14/extended_validation/evidence_value')
    paths.extend(synthetic / name for name in ('predictions.jsonl', 'manifest.json'))
    inventory = Path('manuscript/reviews/2026-11-30/capture_inventory')
    paths.extend(inventory / name for name in ('README.md', 'audit_capture_inventory.py', 'test_capture_inventory.py', 'results.json'))
    external = Path('manuscript/reviews/2026-11-30/external_case')
    paths.extend(external / name for name in ('README.md', 'records.json', 'replay.py', 'results.json'))
    timing = Path('manuscript/reviews/2026-11-30/timing_baseline')
    paths.extend(timing / name for name in ('README.md', 'order.json', 'score.py', 'extract.py', 'results.tsv'))
    files = checked_files(paths)
    files['README.md'] = (ROOT / CAPTURE / 'REVIEWER_README.md').read_bytes()
    files['SHA256SUMS'] = ''.join(
        f'{sha256(data).hexdigest()}  {name}\n' for name, data in sorted(files.items())
    ).encode()
    return files


def site_inputs():
    paths = validation_paths()
    paths.extend(Path('thesis_research/src/lineage_constraints') / name for name in ('engine.py', 'sql_lineage.py'))
    paths.extend((Path('manuscript/scripts/local_certificate_decision.py'), Path('LICENSE')))
    files = checked_files(paths)
    files['README.md'] = (ROOT / KIT / 'SITE_README.md').read_bytes()
    files['SHA256SUMS'] = ''.join(
        f'{sha256(data).hexdigest()}  {name}\n' for name, data in sorted(files.items())
    ).encode()
    return files


def save_zip(path, files):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with ZipFile(temporary_path, 'w') as archive:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (0o100755 if name == 'compile.sh' else 0o100644) << 16
                entry.compress_type = ZIP_DEFLATED
                archive.writestr(entry, data)
        temporary_path.chmod(0o644)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


if __name__ == '__main__':
    output = MANUSCRIPT / 'submission_files'
    save_zip(output / 'CertGraph_IEEE_Professor_Revision.zip', manuscript_inputs())
    save_zip(output / 'CertGraph_Certificate_Lineage_Source.zip', manuscript_inputs('certificate_lineage.tex'))
    save_zip(output / 'CertGraph_Capture_Replay.zip', replay_inputs())
    save_zip(output / 'CertGraph_Independent_Validation.zip', site_inputs())
