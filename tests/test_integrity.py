"""Filesystem and locking regressions; no provider or Orca calls."""
import subprocess
import sys
import time
import unittest
from test_handoff import ControllerTests, h, SCRIPT


class IntegrityTests(ControllerTests):
    def test_checkpoint_symlink_cannot_release(self):
        s = self.request()
        folder = self.root / '.context-handoff/source'
        folder.mkdir(parents=True)
        (folder / 'RESUME.md').write_text('Resume tests')
        try:
            (folder / 'STATUS.md').symlink_to(self.root / 'app.txt')
        except OSError:
            self.skipTest('Platform does not permit symlinks')
        with self.assertRaises(ValueError):
            h.release(self.store, 'source', s['request_id'], True)
        self.assertFalse(self.api.created)

    def test_staged_change_blocks_launch(self):
        self.ready()
        (self.root / 'app.txt').write_text('unexpected staged change')
        subprocess.run(['git', 'add', 'app.txt'], cwd=self.root, check=True)
        h.tick(self.store, self.api)
        self.assertEqual(self.store.get('source')['state'], 'FAILED')
        self.assertFalse(self.api.created)

    def test_new_untracked_file_blocks_launch(self):
        self.ready()
        (self.root / 'other-worker.txt').write_text('concurrent work')
        h.tick(self.store, self.api)
        self.assertFalse(self.api.created)

    def test_missing_or_tampered_resume_blocks_ack(self):
        s = self.opened()
        (self.root / '.context-handoff/source/RESUME.md').unlink()
        with self.assertRaises(ValueError):
            h.acknowledge(self.store, s['successor'], s['request_id'])
        self.assertFalse(self.api.closed)

    def test_replayed_ack_after_transfer_cannot_grant_again(self):
        s = self.opened()
        h.acknowledge(self.store, s['successor'], s['request_id'])
        h.tick(self.store, self.api)
        with self.assertRaises(ValueError):
            h.acknowledge(self.store, s['successor'], s['request_id'])
        self.assertEqual(self.api.closed, ['origin'])

    def test_other_process_cannot_enter_controller_lock(self):
        code = (
            'import importlib.util,sys;from pathlib import Path;'
            's=importlib.util.spec_from_file_location("h",sys.argv[1]);'
            'h=importlib.util.module_from_spec(s);s.loader.exec_module(h);'
            'store=h.Store(sys.argv[2]);Path(sys.argv[2],"lock-ready.txt").write_text("ready");'
            '\nwith store.lock(): Path(sys.argv[2],"lock-acquired.txt").write_text("yes")'
        )
        process = None
        try:
            with self.store.lock():
                process = subprocess.Popen([sys.executable, '-c', code, str(SCRIPT), str(self.root)])
                deadline = time.monotonic() + 5
                while not (self.root / 'lock-ready.txt').exists() and time.monotonic() < deadline:
                    time.sleep(.01)
                self.assertTrue((self.root / 'lock-ready.txt').exists())
                with self.assertRaises(subprocess.TimeoutExpired):
                    process.wait(timeout=.2)
                self.assertFalse((self.root / 'lock-acquired.txt').exists())
            self.assertEqual(process.wait(timeout=5), 0)
            self.assertTrue((self.root / 'lock-acquired.txt').exists())
        finally:
            if process and process.poll() is None:
                process.kill()
                process.wait()


# Avoid rerunning imported baseline tests through unittest discovery.
def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name in IntegrityTests.__dict__:
        if name.startswith('test_'):
            suite.addTest(IntegrityTests(name))
    return suite
