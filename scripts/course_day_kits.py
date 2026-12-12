"""Build day-specific downloads from the canonical student kit."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

COURSE = Path(__file__).resolve().parents[1] / 'docs/course'
SATURDAY = {
    'verify.py', 'handoff.py', 'COURSE-GUIDE.md',
    'data/activation.csv', 'data/incidents.csv', 'data/support.csv',
    'starter/model.json', 'starter/mix-worksheet.csv', 'starter/route-review.csv',
    'starter/decision.md', 'starter/extension-example.json', 'starter/handoff-template.md',
    *[f'role-cards/{i}-{role}.txt' for i in (2, 3) for role in ('analyst',)],
}
SUNDAY_START = '''# Sunday · continue in your Saturday folder

Download sunday-kit.zip and keep it zipped. From your Saturday student folder run:

```sh
python3 add_sunday.py "/path/to/sunday-kit.zip"
```

Replace the quoted path with the location of your download. On Windows use py -3 instead of python3. You can paste this instruction into Codex, Claude Code or Cursor and ask it to use the downloaded ZIP. The command adds the Sunday files and fills the two untouched header-only CSVs and preserves your work. Running it again is safe. If a file differs, it stops so you can compare versions.

Stay in the same project and open SUNDAY.md. Your model and Saturday decisions remain in work/. Download the [separate blind release](https://parasdoshicom.github.io/AI-Data-Analytics/course/sunday-blind-case.zip) when Hour 5 asks for it. Sunday covers L3 Context (Hours 5–6) and L4 Loop (Hours 7–8).

'''
SUNDAY_HANDOFF = '''
## Continue on Sunday

Download [Sunday’s kit](https://parasdoshicom.github.io/AI-Data-Analytics/course/sunday-kit.zip) and keep it zipped. In this student folder, run:

```sh
python3 add_sunday.py "/path/to/sunday-kit.zip"
```

Use the actual location of the downloaded ZIP. On Windows use py -3 instead of python3. Or ask your agent, “Run add_sunday.py with my downloaded sunday-kit.zip. Keep my Saturday work.” After it says Sunday ready, stay in this project and open SUNDAY.md for Hours 5–8.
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
    saturday = saturday.replace('November 14–15, 8 AM–noon Pacific.', 'Saturday and Sunday, 8 AM–noon Pacific.')
    saturday += SUNDAY_HANDOFF
    sat = {'student/' + name: files[name] for name in sorted(SATURDAY)}
    # Keep worked reviews and stakeholder receipts outside the Saturday agent project.
    for hour in range(1, 5):
        for path in (f'reviewer/{hour}.md', f'role-cards/{hour}-stakeholder.txt'):
            saturday = saturday.replace(f']({path})', f'](https://parasdoshicom.github.io/AI-Data-Analytics/course/{path})')
    saturday = saturday.replace('Open only activation.csv during setup.', 'Saturday includes the activation rows. incidents.csv and support.csv contain only column names until you install Sunday’s kit. Open only activation.csv during setup.')
    for path in ('data/incidents.csv', 'data/support.csv'):
        sat['student/' + path] = files[path].splitlines(keepends=True)[0]
    sat['student/README.md'] = saturday.encode()
    sat['student/work/'] = b''
    sat['student/add_sunday.py'] = (Path(__file__).parent / 'course_add_sunday.py').read_bytes()
    sun = {'student/' + name: value for name, value in files.items()
           if name not in SATURDAY and name != 'README.md' and not name.startswith('work/')}
    for path in ('data/incidents.csv', 'data/support.csv'):
        sun['student/' + path] = files[path]
    sun['student/SUNDAY.md'] = (SUNDAY_START + divider + sunday).encode()
    return {'saturday-kit.zip': sat, 'sunday-kit.zip': sun}


def build(check=False):
    helper = (Path(__file__).parent / 'course_add_sunday.py').read_bytes()
    public_helper = COURSE / 'add_sunday.py'
    if check:
        if public_helper.read_bytes() != helper:
            raise SystemExit('add_sunday.py is stale. Run python3 scripts/course_bundle.py.')
    else:
        public_helper.write_bytes(helper)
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
