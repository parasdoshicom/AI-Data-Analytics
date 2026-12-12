"""Add Sunday's kit beside this script while preserving existing student files."""
import argparse
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile


def add_kit(archive, destination):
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
            if target.exists():
                if not target.is_file() or target.read_bytes() != data:
                    raise ValueError(f'{relative} already exists and differs. Your files were kept. Ask your instructor to compare the versions.')
            else:
                pending.append((target, data))
    if Path('SUNDAY.md') not in seen or Path('org_lab.py') not in seen:
        raise ValueError('Choose sunday-kit.zip from the course setup page.')
    # Validate the whole archive before adding any files. Exclusive creation also
    # prevents a file created during installation from being overwritten.
    for target, data in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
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
