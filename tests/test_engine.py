"""Regression tests for the safe file-editing engine."""
import json
import pathlib
import tempfile
import unittest

import engine


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.root.joinpath('a.py').write_text('before\n', encoding='utf-8')

    def tearDown(self):
        self.temp.cleanup()

    def test_parse_and_commit(self):
        changes = engine.parse(self.root, json.dumps([
            {'path': 'a.py', 'content': 'after\n'},
            {'path': 'new.py', 'content': 'created\n'},
        ]))
        self.assertEqual(len(changes), 2)
        journal = engine.commit(self.root, changes)
        self.assertEqual(self.root.joinpath('a.py').read_text(), 'after\n')
        self.assertEqual(self.root.joinpath('new.py').read_text(), 'created\n')
        engine.undo(self.root, journal)
        self.assertEqual(self.root.joinpath('a.py').read_text(), 'before\n')
        self.assertFalse(self.root.joinpath('new.py').exists())

    def test_reject_escape(self):
        for name in ('../outside.py', '/etc/passwd', '.env', 'C:/secret.txt'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    engine.parse(self.root, json.dumps([{'path': name, 'content': 'x'}]))

    def test_refuse_external_edit(self):
        changes = engine.parse(self.root, json.dumps([{'path': 'a.py', 'content': 'after\n'}]))
        self.root.joinpath('a.py').write_text('edited by user\n')
        with self.assertRaises(ValueError):
            engine.commit(self.root, changes)


if __name__ == '__main__':
    unittest.main()
