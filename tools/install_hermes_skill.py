"""Copy this project's skill into a local Hermes skills directory, without overwrites."""
import argparse
import os
from pathlib import Path
import shutil


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination', help='Active Hermes skills directory, if not ~/.hermes/skills.')
    args = p.parse_args()
    source = Path(__file__).resolve().parents[1] / 'skill/stream-watch'
    default = Path(os.environ.get('HERMES_HOME', str(Path.home() / '.hermes'))) / 'skills'
    destination = (Path(args.destination).expanduser() if args.destination else default) / 'stream-watch'
    if destination.exists():
        p.error(f'Already exists: {destination}. Inspect it before replacing anything.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    print('Copied StreamWatch to:', destination)
    print('Open Hermes and ask it to use stream-watch to review a synthetic JSON report.')


if __name__ == '__main__':
    main()
