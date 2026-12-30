import tempfile
import unittest
from pathlib import Path
import app


class StartupTests(unittest.TestCase):
    def test_first_start_and_restart(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / 'database'
            app.prepare_database(folder)
            self.assertEqual(len(app.all_records(folder)['sha256']), 5)
            app.add_user('local_test', 'demo-only', folder)
            app.prepare_database(folder)
            self.assertIn('local_test', app.all_records(folder)['sha256'])
            self.assertNotIn(b'local_test', app.demo_export())

    def test_partial_database_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            path = app.file_of(folder, 'md5')
            path.write_bytes(b'keep')
            with self.assertRaises(RuntimeError):
                app.prepare_database(folder)
            self.assertEqual(path.read_bytes(), b'keep')
            self.assertEqual(list(folder.iterdir()), [path])
