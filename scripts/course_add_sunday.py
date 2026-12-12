"""Add Sunday's kit beside this script while preserving existing student files."""
import argparse
import csv
import os
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile


def add_kit(archive, destination):
    headers = {
        Path('data/incidents.csv'): 'release,platform,attempts,client_errors,server_errors',
        Path('data/support.csv'): 'id,release,platform,test,result,observation',
    }
    replacements = []
    pending = []
    seen = set()
    with ZipFile(archive) as kit:
        for info in kit.infolist():
            name = PurePosixPath(info.filename)
            if name.is_absolute() or '..' in name.parts or '\\' in info.filename:
                raise ValueError('The archive contains an invalid path.')
            if not name.parts or name.parts[0] != 'student':
                raise ValueError('Choose the course Sunday ZIP with its student folder.')
            relative = Path(*name.parts[1:])
            if not relative.parts or info.is_dir():
                continue
            if relative.parts[0] in ('work', 'README.md'):
                raise ValueError('The Sunday archive must preserve work/ and README.md.')
            if relative in seen or info.external_attr >> 16 & 0o170000 == 0o120000:
                raise ValueError('The archive contains a duplicate path or a symbolic link.')
            seen.add(relative)
            target = destination / relative
            if any(part.is_symlink() for part in [target, *target.parents]):
                raise ValueError(f'Choose an ordinary folder for {relative}.')
            data = kit.read(info)
            if relative in headers:
                rows = list(csv.reader(data.decode('utf-8').splitlines()))
                if len(rows) < 2 or rows[0] != headers[relative].split(',') or any(len(row) != len(rows[0]) for row in rows[1:]):
                    raise ValueError(f'{relative} must contain the full Sunday data.')
                if target.is_file() and target.read_bytes() in {
                    headers[relative].encode() + ending for ending in (b'\n', b'\r\n')
                }:
                    replacements.append((target, data, target.read_bytes()))
                    continue
            if target.exists():
                if not target.is_file() or target.read_bytes() != data:
                    raise ValueError(f'{relative} already exists and differs. Your files were kept. Ask your instructor to compare the versions.')
            else:
                pending.append((target, data))
    if not headers.keys() <= seen or Path('SUNDAY.md') not in seen or Path('org_lab.py') not in seen:
        raise ValueError('Choose sunday-kit.zip from the course setup page.')
    # Validate the whole archive before adding any files. Exclusive creation also
    # prevents a file created during installation from being overwritten.
    for target, data in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
    for target, data, original in replacements:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        try:
            if target.read_bytes() != original:
                raise ValueError(f'{target.name} changed during installation. Your edit was kept.')
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    print(f'Sunday ready. Added {len(pending)} files. Your existing files are preserved.')
    print('Stay in this student folder and open SUNDAY.md for Hour 5.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip_file', type=Path, help='Path to the downloaded sunday-kit.zip; keep it zipped.')
    args = parser.parse_args()
    destination = Path(__file__).resolve().parent
    if not (destination / 'verify.py').is_file() or not (destination / 'data/activation.csv').is_file():
        parser.error('Put add_sunday.py in your Saturday student folder beside verify.py, then run it there.')
    try:
        add_kit(args.zip_file.expanduser(), destination)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
