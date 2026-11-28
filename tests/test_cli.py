import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SamplingTests(unittest.TestCase):
    def cli(self, *args, data=b""):
        return subprocess.run(
            [sys.executable, "-m", "jsonl_reservoir", *map(str, args)],
            input=data,
            capture_output=True,
            check=False,
        )

    def test_stdin_reproducible_without_replacement_in_input_order(self):
        rows = [str(i).encode() for i in range(100)]
        data = b"\n".join(rows) + b"\n"
        args = ("-", "--size", "16", "--seed", "42")
        first = self.cli(*args, data=data)
        second = self.cli(*args, data=data)
        selected = first.stdout.splitlines()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertNotEqual(
            first.stdout, self.cli("-", "--size", "16", "--seed", "43", data=data).stdout
        )
        self.assertEqual(len(set(selected)), 16)
        self.assertTrue(set(selected) <= set(rows))
        self.assertEqual(selected, sorted(selected, key=int))

    def test_retains_exact_json_text_and_writes_lf(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            path.write_bytes(' {"café":1.200,"huge":1e999}  \r\nnull\r\n[1,2]'.encode())
            result = self.cli(path, "--size", "10", "--seed", "-1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, ' {"café":1.200,"huge":1e999}  \nnull\n[1,2]\n'.encode())

    def test_reports_bad_line_even_if_requested_sample_is_already_full(self):
        for bad in (
            b"private invalid data",
            b"",
            b"NaN",
            b'{"x":Infinity}',
            b'"\xff"',
            b"\xef\xbb\xbf{}",
        ):
            with self.subTest(bad=bad):
                result = self.cli("-", "--size", "1", data=b"1\n2\n" + bad + b"\n")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"line 3", result.stderr)
                self.assertNotIn(b"private invalid data", result.stderr)

    def test_empty_stream_outputs_empty_sample(self):
        result = self.cli("-", "--size", "4")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

    def test_usage_and_unreadable_input_use_exit_two(self):
        self.assertEqual(self.cli("-", "--size", "0").returncode, 2)
        with tempfile.TemporaryDirectory() as directory:
            result = self.cli(Path(directory) / "absent", "--size", "2")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
