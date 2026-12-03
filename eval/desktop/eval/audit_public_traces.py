"""Audit public redacted assessment exports without calling a model."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    script_dir = Path(__file__).resolve().parent
    repo = script_dir.parents[2]
    output = (args.output_dir or repo / 'eval/public_trace_audit').resolve()
    traces = sorted((repo / 'traces').glob('case*_run*.redacted.json'))
    if len(traces) != 30:
        parser.error(f'Expected 30 redacted evaluation traces; found {len(traces)}')
    with tempfile.TemporaryDirectory(prefix='streamwatch-public-audit-') as name:
        work = Path(name)
        shutil.copytree(script_dir.parent / 'reports', work / 'reports')
        archive = work / 'redacted_inputs.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as handle:
            for trace in traces:
                handle.write(trace, trace.name.replace('.redacted.json', '.json'))
        subprocess.run([sys.executable, str(script_dir / 'audit_exports.py'),
                        str(archive), '--root', str(work)], check=True)
        output.mkdir(parents=True, exist_ok=True)
        for path in (work / 'results').iterdir():
            shutil.copy2(path, output / path.name)
        (output / 'INPUT_NOTICE.md').write_text(
            'These results were generated from public REDACTED copies. '
            'Legacy original_trace_* filenames do not identify unmodified originals. '
            'Case filenames were temporarily renamed for the existing auditor; '
            'message indices and shared-session relationships were preserved. '
            'No model calls or exported code were executed.\n', encoding='utf-8')
    print(f'Public redacted-trace audit saved to: {output}')


if __name__ == '__main__':
    main()
