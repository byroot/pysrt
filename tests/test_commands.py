# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest
from io import StringIO

from pysrt.commands import SubRipShifter


class TestCommandOutput(unittest.TestCase):

    def setUp(self):
        self.command = SubRipShifter()
        self.cue = b'1\n00:00:02,000 --> 00:00:04,000\nOpen\n\n'
        with tempfile.NamedTemporaryFile(delete=False) as source:
            self.path = source.name
            source.write(self.cue)
        self.second = self.path + '.other'

    def tearDown(self):
        # Also release the handle if a regression leaves it open on Windows.
        output = getattr(self.command, '_output_file', None)
        if self.command.output_file_path and output is not None:
            output.close()
        for path in (self.path, self.path + '.bak', self.second,
                     self.second + '.bak'):
            if os.path.exists(path):
                os.remove(path)

    def test_in_place_rate_writes_the_whole_file_before_returning(self):
        # A file larger than the stream buffer can lose just the final cues.
        data = b''.join(b'%d\n00:00:02,000 --> 00:00:04,000\n' % index
                        + b'x' * 1000 + b'\n\n' for index in range(1, 121))
        with open(self.path, 'wb') as source:
            source.write(data)

        self.command.run(['-i', 'rate', '25.0', '25.0', self.path])
        self.assertEqual(os.path.getsize(self.path), len(data))
        for path in (self.path, self.path + '.bak'):
            with open(path, 'rb') as result:
                self.assertEqual(result.read(), data)

    def test_in_place_shift_closes_the_stream(self):
        self.command.run(['-i', 'shift', '1s', self.path])
        self.assertTrue(self.command.output_file.closed)
        with open(self.path, 'rb') as result:
            self.assertEqual(result.read(),
                             b'1\n00:00:03,000 --> 00:00:05,000\nOpen\n\n')

    def test_in_place_error_before_writing_does_not_truncate_input(self):
        self.assertRaises(ZeroDivisionError, self.command.run,
                          ['-i', 'rate', '0.0', '25', self.path])
        with open(self.path, 'rb') as result:
            self.assertEqual(result.read(), self.cue)

    def test_in_place_encoding_error_releases_output(self):
        data = b'\xef\xbb\xbf' + self.cue.replace(b'Open', b'Caf\xc3\xa9')
        with open(self.path, 'wb') as source:
            source.write(data)
        self.assertRaises(UnicodeEncodeError, self.command.run,
                          ['-i', '-e', 'ascii', 'shift', '1s', self.path])
        self.assertTrue(self.command.output_file.closed)
        with open(self.path + '.bak', 'rb') as backup:
            self.assertEqual(backup.read(), data)

    def test_reuse_with_a_different_in_place_file(self):
        with open(self.second, 'wb') as source:
            source.write(self.cue.replace(b'Open', b'Next'))
        self.command.run(['-i', 'shift', '1s', self.path])
        self.command.run(['-i', 'shift', '2s', self.second])
        with open(self.second, 'rb') as result:
            self.assertEqual(result.read(),
                             b'1\n00:00:04,000 --> 00:00:06,000\nNext\n\n')
        with open(self.path, 'rb') as result:
            self.assertEqual(result.read(),
                             b'1\n00:00:03,000 --> 00:00:05,000\nOpen\n\n')

    def test_reuse_with_stdout_after_in_place(self):
        with open(self.second, 'wb') as source:
            source.write(self.cue.replace(b'Open', b'Next'))
        self.command.run(['-i', 'shift', '1s', self.path])
        previous, sys.stdout = sys.stdout, StringIO()
        try:
            self.command.run(['shift', '2s', self.second])
            self.assertEqual(sys.stdout.getvalue(),
                             '1\n00:00:04,000 --> 00:00:06,000\nNext\n\n')
            self.assertFalse(sys.stdout.closed)
        finally:
            sys.stdout = previous

    def test_stdout_remains_open(self):
        previous, sys.stdout = sys.stdout, StringIO()
        try:
            self.command.run(['shift', '1s', self.path])
            self.assertFalse(sys.stdout.closed)
            self.assertIn('Open', sys.stdout.getvalue())
        finally:
            sys.stdout = previous
