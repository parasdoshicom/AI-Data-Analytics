import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

COURSE = Path(__file__).resolve().parents[1] / 'docs/course'


def hashes(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}


class CourseDayKitsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        with ZipFile(COURSE / 'saturday-kit.zip') as kit:
            kit.extractall(self.root)
        self.student = self.root / 'student'
        (self.student / 'work/model.json').write_text('student-approved model')
        (self.student / 'starter/model.json').write_text('student edited starter')

    def install(self, archive=None):
        return subprocess.run([sys.executable, str(self.student / 'add_sunday.py'),
                               str(archive or COURSE / 'sunday-kit.zip')],
                              cwd=self.root, text=True, capture_output=True)

    def test_sunday_preserves_saturday_and_can_be_retried(self):
        before = hashes(self.student)
        self.assertFalse((self.student / 'org').exists())
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        after = hashes(self.student)
        self.assertEqual(before, {name: after[name] for name in before})
        self.assertTrue((self.student / 'org_lab.py').is_file())
        self.assertTrue((self.student / 'starter/model.json').is_file())
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(after, hashes(self.student))

    def test_conflicting_file_stops_before_adding_anything(self):
        (self.student / 'SUNDAY.md').write_text('my existing notes')
        before = hashes(self.student)
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('already exists and differs', result.stderr)
        self.assertEqual(before, hashes(self.student))

    def test_archive_cannot_overwrite_work(self):
        bad = self.root / 'bad.zip'
        with ZipFile(COURSE / 'sunday-kit.zip') as source, ZipFile(bad, 'w') as target:
            for name in source.namelist():
                target.writestr(name, source.read(name))
            target.writestr('student/work/model.json', 'replacement')
        before = hashes(self.student)
        self.assertNotEqual(self.install(bad).returncode, 0)
        self.assertEqual(before, hashes(self.student))
