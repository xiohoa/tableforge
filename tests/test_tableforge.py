import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from tableforge.cli import main
from tableforge.core import parse_input, sort_rows, to_html, to_markdown


class ParseTest(unittest.TestCase):
    def test_csv_with_quoted_comma(self):
        rows = parse_input('name,note\n"西湖, 颍州",好看\n')
        self.assertEqual(rows, [["name", "note"], ["西湖, 颍州", "好看"]])

    def test_tsv_sniffed(self):
        self.assertEqual(parse_input("a\tb\n1\t2\n"), [["a", "b"], ["1", "2"]])

    def test_semicolon_sniffed(self):
        self.assertEqual(parse_input("a;b\n1;2\n"), [["a", "b"], ["1", "2"]])

    def test_ragged_rows_padded(self):
        self.assertEqual(parse_input("a,b,c\n1,2\n"), [["a", "b", "c"], ["1", "2", ""]])

    def test_json_objects_union_of_keys(self):
        rows = parse_input('[{"a": 1}, {"a": 2, "b": true}]')
        self.assertEqual(rows, [["a", "b"], ["1", ""], ["2", "true"]])

    def test_json_array_of_arrays(self):
        self.assertEqual(parse_input('[["a"], [null]]'), [["a"], [""]])

    def test_json_rejects_scalar(self):
        with self.assertRaises(ValueError):
            parse_input("[1, 2]")


class RenderTest(unittest.TestCase):
    def test_markdown_numeric_column_right_aligned(self):
        out = to_markdown([["name", "score"], ["西湖", "4.8"]])
        self.assertIn("| :--- | ---: |", out)

    def test_markdown_escapes_pipe_and_newline(self):
        out = to_markdown([["a"], ["x|y\nz"]])
        self.assertIn(r"x\|y z", out)

    def test_markdown_no_header_synthesizes_one(self):
        out = to_markdown([["1", "2"]], header=False)
        self.assertTrue(out.startswith("| col1 | col2 |"))

    def test_max_width_truncates(self):
        out = to_markdown([["a"], ["123456"]], max_width=4)
        self.assertIn("123…", out)

    def test_html_escapes(self):
        out = to_html([["a"], ["<script>"]])
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<script>", out)


class SortTest(unittest.TestCase):
    def test_numeric_sort_not_lexicographic(self):
        rows = [["n"], ["10"], ["2"], ["1"]]
        self.assertEqual([r[0] for r in sort_rows(rows, "n")], ["n", "1", "2", "10"])

    def test_descending_by_index(self):
        rows = [["n"], ["1"], ["3"]]
        self.assertEqual([r[0] for r in sort_rows(rows, 1, descending=True)],
                         ["n", "3", "1"])

    def test_unknown_column_raises(self):
        with self.assertRaises(ValueError):
            sort_rows([["n"]], "nope")


class CliTest(unittest.TestCase):
    def run_cli(self, argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        import sys
        old = sys.stdin
        sys.stdin = io.StringIO(stdin)
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = main(argv)
        finally:
            sys.stdin = old
        return code, out.getvalue(), err.getvalue()

    def test_stdin_to_markdown(self):
        code, out, _ = self.run_cli([], "a,b\n1,2\n")
        self.assertEqual(code, 0)
        self.assertIn("| a | b |", out)

    def test_limit_and_sort(self):
        code, out, _ = self.run_cli(["--sort", "n", "--desc", "--limit", "1"],
                                    "n\n1\n9\n5\n")
        self.assertEqual(code, 0)
        self.assertIn("| 9 |", out)
        self.assertNotIn("| 5 |", out)

    def test_empty_input_exit_1(self):
        code, _, err = self.run_cli([], "")
        self.assertEqual(code, 1)
        self.assertIn("输入为空", err)

    def test_bad_align_exit_1(self):
        code, _, _ = self.run_cli(["--align", "middle"], "a\n1\n")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
