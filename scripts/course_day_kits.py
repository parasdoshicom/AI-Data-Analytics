"""Build day-specific downloads from the canonical student kit."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

COURSE = Path(__file__).resolve().parents[1] / 'docs/course'
SATURDAY = {
    'verify.py', 'handoff.py',
    'data/activation.csv', 'data/incidents.csv', 'data/support.csv',
    'starter/model.json', 'starter/mix-worksheet.csv', 'starter/route-review.csv',
    'starter/decision.md', 'starter/extension-example.json', 'starter/handoff-template.md',
    *[f'reviewer/{i}.md' for i in range(1, 5)],
    *[f'role-cards/{i}-{role}.txt' for i in (2, 3) for role in ('analyst', 'stakeholder')],
}
SUNDAY_START = '''# Sunday · continue in your Saturday folder

Download and unzip sunday-kit.zip into a temporary folder. Copy the contents of its student folder into the student folder you used on Saturday. Keep your existing README.md and work folder. Then open SUNDAY.md in that same project.

This download adds new files only. Your approved model, handoff, response rules and other Saturday work stay in work/. If your computer asks to replace existing files, check that you are copying the contents into the Saturday folder. If you already added this kit, keep your existing files.

Start Hour 5 in the live companion. Download the separate blind release only when the lesson asks for it.

'''


def day_contents():
    with ZipFile(COURSE / 'student-kit.zip') as source:
        files = {name.removeprefix('student/'): source.read(name)
                 for name in source.namelist() if name.startswith('student/') and not name.endswith('/')}
    missing = SATURDAY - files.keys()
    if missing:
        raise ValueError(f'Saturday dependencies missing: {sorted(missing)}')
    workbook = files['README.md'].decode()
    saturday, divider, sunday = workbook.partition('### 5 · ')
    if not divider:
        raise ValueError('Cannot locate the Sunday workbook boundary')
    saturday = saturday.replace('Download the student kit', 'Download saturday-kit.zip')
    saturday += '\n## Continue on Sunday\n\nDownload sunday-kit.zip from the course setup page. Copy the contents of its student folder into this folder. Keep your work folder and README.md. Open SUNDAY.md for Hours 5–8.\n'
    sat = {'student/' + name: files[name] for name in sorted(SATURDAY)}
    sat['student/README.md'] = saturday.encode()
    sat['student/work/'] = b''
    sun = {'student/' + name: value for name, value in files.items()
           if name not in SATURDAY and name != 'README.md' and not name.startswith('work/')}
    sun['student/SUNDAY.md'] = (SUNDAY_START + divider + sunday).encode()
    return {'saturday-kit.zip': sat, 'sunday-kit.zip': sun}


def build(check=False):
    for filename, entries in day_contents().items():
        path = COURSE / filename
        if check:
            with ZipFile(path) as archive:
                actual = {name: archive.read(name) for name in archive.namelist()}
            if actual != entries:
                raise SystemExit(f'{filename} is stale. Run python3 scripts/course_bundle.py.')
        else:
            with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
                for name, data in sorted(entries.items()):
                    archive.writestr(name, data)
