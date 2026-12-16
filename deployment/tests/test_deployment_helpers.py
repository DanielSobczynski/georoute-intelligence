"""Isolated tests of the startup helper; no database or Docker required."""
import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

PATH = Path(__file__).resolve().parents[1] / 'wait_for_db.py'


class StartupTests(unittest.TestCase):
    def setUp(self):
        fake = types.ModuleType('psycopg')
        fake.OperationalError = type('OperationalError', (Exception,), {})
        fake.connect = MagicMock()
        self.fake = fake
        spec = importlib.util.spec_from_file_location('deployment_wait_test', PATH)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'psycopg': fake}):
            spec.loader.exec_module(self.module)
        self.env = patch.dict(os.environ, {'POSTGRES_HOST': 'db', 'POSTGRES_PORT': '5432',
            'POSTGRES_DB': 'georoute', 'POSTGRES_USER': 'georoute_app', 'POSTGRES_PASSWORD': 'test-only'})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.fake.connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)

    def test_connection_parameters(self):
        params = self.module.connection_parameters()
        self.assertEqual(params['host'], 'db')
        self.assertEqual(params['user'], 'georoute_app')
        self.assertEqual(params['connect_timeout'], 5)

    def test_success_executes_one_worker(self):
        with patch.object(self.module.os, 'execvp') as execute:
            self.module.main()
        execute.assert_called_once()
        args = execute.call_args.args[1]
        self.assertEqual(args[-2:], ['--workers', '1'])
        self.assertIn('backend.app.main:app', args)

    def test_retry_then_success(self):
        connection = self.fake.connect.return_value
        self.fake.connect.side_effect = [self.fake.OperationalError('private detail'), connection]
        with patch.object(self.module.time, 'sleep') as sleep, patch.object(self.module.os, 'execvp') as execute:
            self.module.main()
        sleep.assert_called_once_with(2)
        execute.assert_called_once()

    def test_timeout_does_not_start_server(self):
        self.fake.connect.side_effect = self.fake.OperationalError('private detail')
        with patch.object(self.module.time, 'monotonic', side_effect=[0, 61]), patch.object(self.module.os, 'execvp') as execute:
            with self.assertRaises(SystemExit) as exc:
                self.module.main()
        self.assertNotIn('private detail', str(exc.exception))
        execute.assert_not_called()


if __name__ == '__main__':
    unittest.main()
