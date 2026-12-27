"""Command line interface for tableforge."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import ALIGNMENTS, parse_input, sort_rows, to_csv, to_html, to_markdown


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tableforge",
        description="把 CSV / TSV / JSON 转成 Markdown、HTML 或 CSV 表格。")
    p.add_argument("file", nargs="?", default="-",
                   help="输入文件路径，省略或写 - 表示从标准输入读取")
    p.add_argument("-f", "--format", choices=("md", "html", "csv", "tsv"), default="md",
                   help="输出格式（默认 md）")
    p.add_argument("--from", dest="from_format", choices=("auto", "csv", "json"),
                   default="auto", help="输入格式（默认 auto，按内容判断）")
    p.add_argument("-d", "--delimiter", help="输入分隔符，如 ','、';' 或 '\\t'（默认自动识别）")
    p.add_argument("--align", help="每列对齐方式，逗号分隔，如 left,right,center"
                                   "（默认数字列自动右对齐）")
    p.add_argument("--sort", help="按某列排序：列名或 1 起的列号；数字列按数值排")
    p.add_argument("--desc", action="store_true", help="降序排序（配合 --sort）")
    p.add_argument("--limit", type=int, help="只输出前 N 行数据（不含表头）")
    p.add_argument("--max-width", type=int, help="单元格最大字符数，超出截断加 …")
    p.add_argument("--no-header", action="store_true",
                   help="输入没有表头（Markdown 输出自动补 col1、col2…）")
    p.add_argument("-o", "--output", help="输出到文件而不是标准输出")
    p.add_argument("--version", action="version", version=f"tableforge {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = sys.stdin.read() if args.file == "-" else \
            Path(args.file).read_text(encoding="utf-8-sig")
        delimiter = "\t" if args.delimiter == r"\t" else args.delimiter
        rows = parse_input(text, fmt=args.from_format, delimiter=delimiter)
        if not rows:
            print("tableforge: 输入为空，没有可转换的行", file=sys.stderr)
            return 1
        header = not args.no_header
        if args.sort:
            column: str | int = int(args.sort) if args.sort.isdigit() else args.sort
            rows = sort_rows(rows, column, descending=args.desc, header=header)
        if args.limit is not None:
            if args.limit < 0:
                raise ValueError("--limit 不能为负数")
            rows = rows[: 1 + args.limit] if header else rows[: args.limit]
        aligns = None
        if args.align:
            aligns = [a.strip() for a in args.align.split(",")]
            bad = [a for a in aligns if a not in ALIGNMENTS]
            if bad:
                raise ValueError(f"--align 只能是 left/center/right，收到：{', '.join(bad)}")
            if len(aligns) == 1:
                aligns = aligns * len(rows[0])
            elif len(aligns) != len(rows[0]):
                raise ValueError(
                    f"--align 给了 {len(aligns)} 列，表格有 {len(rows[0])} 列")
        if args.format == "md":
            out = to_markdown(rows, aligns, args.max_width, header)
        elif args.format == "html":
            out = to_html(rows, aligns, args.max_width, header)
        else:
            out = to_csv(rows, "\t" if args.format == "tsv" else ",")
    except (OSError, ValueError) as exc:
        print(f"tableforge: {exc}", file=sys.stderr)
        return 1
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
