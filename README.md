<div align="center">

# tableforge

**把 CSV / TSV / JSON 一键转成 Markdown、HTML 或 CSV 表格**

[![CI](https://github.com/xiohoa/tableforge/actions/workflows/ci.yml/badge.svg)](https://github.com/xiohoa/tableforge/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

</div>

写 README、PR 描述、实验报告时，手敲 Markdown 表格又慢又容易对不齐；
数据明明在 CSV / JSON 里，却要一格一格往里抄。`tableforge` 就是干这个的：
喂它一个 CSV、TSV 或 JSON 文件（或者直接管道输入），它吐出排版好的表格，
数字列自动右对齐，还能排序、限行、截断长单元格。

纯 Python 标准库实现，零第三方依赖，Python 3.9+ 就能跑。

## 特性

- **三种输入自动识别**：CSV、TSV（分隔符自动嗅探逗号 / 制表符 / 分号）、JSON
  （对象数组自动取所有键的并集当表头，缺失字段留空）
- **三种输出**：Markdown（默认）、带对齐样式的 HTML、CSV / TSV（格式互转）
- **数字列自动右对齐**：一列里 80% 以上是数字就右对齐，也可手动指定每列
- **排序**：按列名或列号排，数字按数值排（`2 < 10`，不是字典序），可升序可降序
- **限行与截断**：`--limit` 只取前 N 行，`--max-width` 截断超长单元格
- **转义安全**：Markdown 里的 `|`、HTML 里的 `<script>` 都会被正确转义
- **管道友好**：不给文件就读标准输入，结果可直接重定向或写文件

## 快速开始

### 安装

```bash
git clone https://github.com/xiohoa/tableforge.git
cd tableforge
pip install .
```

不想安装也可以在仓库根目录直接用 `python -m tableforge` 运行，效果一样。

### 第一条命令

仓库里带了示例数据 `examples/spots.csv`：

```bash
tableforge examples/spots.csv
```

输出（评分、门票两列是数字，自动右对齐）：

```markdown
| 景点 | 城市 | 评分 | 门票(元) |
| :--- | :--- | ---: | ---: |
| 颍州西湖 | 阜阳 | 4.8 | 0 |
| 八里河 | 阜阳 | 4.7 | 80 |
| 太和沙颍河 | 阜阳 | 4.5 | 0 |
```

### 更多例子

JSON 输入，按评分降序（`examples/spots.json` 里第二条才有 `ticket` 字段，
表头会自动补上，第一条留空）：

```bash
tableforge examples/spots.json --sort score --desc
```

```markdown
| name | city | score | ticket |
| :--- | :--- | ---: | ---: |
| 颍州西湖 | 阜阳 | 4.8 |  |
| 八里河 | 阜阳 | 4.7 | 80 |
```

管道输入，转 HTML：

```bash
printf 'a\tb\n<x>\t2\n' | tableforge -f html
```

```html
<table>
  <thead>
    <tr><th style="text-align:left">a</th><th style="text-align:right">b</th></tr>
  </thead>
  <tbody>
    <tr><td style="text-align:left">&lt;x&gt;</td><td style="text-align:right">2</td></tr>
  </tbody>
</table>
```

只看前两行、单元格最长 10 个字符、结果写进文件：

```bash
tableforge data.csv --limit 2 --max-width 10 -o table.md
```

## 用法

```
tableforge [file] [选项]
```

| 参数 | 说明 | 默认 |
| --- | --- | --- |
| `file` | 输入文件路径；省略或写 `-` 表示从标准输入读取 | 标准输入 |
| `-f, --format` | 输出格式：`md` / `html` / `csv` / `tsv` | `md` |
| `--from` | 输入格式：`auto` / `csv` / `json` | `auto`（按内容判断） |
| `-d, --delimiter` | 输入分隔符，如 `,`、`;`、`\t` | 自动识别 |
| `--align` | 每列对齐，逗号分隔，如 `left,right,center`；只写一个则全列相同 | 数字列自动右对齐 |
| `--sort` | 按列排序：列名或 1 起的列号 | 不排序 |
| `--desc` | 降序（配合 `--sort`） | 升序 |
| `--limit N` | 只输出前 N 行数据（不含表头） | 全部 |
| `--max-width N` | 单元格最大字符数，超出截断加 `…` | 不截断 |
| `--no-header` | 输入没有表头（Markdown 输出自动补 `col1`、`col2`…） | 第一行是表头 |
| `-o, --output` | 输出到文件 | 标准输出 |
| `--version` | 显示版本 | — |
| `-h, --help` | 显示帮助 | — |

退出码：成功 `0`；输入为空、文件不存在、参数错误等 `1`（错误信息写到 stderr）。

## 项目结构

```
tableforge/
├── tableforge/
│   ├── __init__.py    # 版本号
│   ├── __main__.py    # python -m tableforge 入口
│   ├── cli.py         # 命令行参数解析与主流程
│   └── core.py        # 解析（CSV/TSV/JSON）、排序、对齐推断、三种渲染
├── tests/
│   └── test_tableforge.py   # 19 个单元测试（标准库 unittest）
├── examples/
│   ├── spots.csv      # 示例：景点表
│   └── spots.json     # 示例：字段不齐的 JSON
├── pyproject.toml     # 打包配置（setuptools，零依赖）
└── .github/workflows/ci.yml  # CI：Python 3.10 / 3.11 / 3.12 跑测试
```

## 开发与测试

```bash
git clone https://github.com/xiohoa/tableforge.git
cd tableforge
python -m unittest discover -s tests -v
```

不需要装任何依赖。改代码前先跑一遍测试，改完再跑一遍，19 个全绿再提 PR。

## 贡献

欢迎提 Issue 和 PR：

1. 先开 Issue 说清问题或想法（小修复可以直接提 PR）；
2. Fork 后建分支，改动尽量小而聚焦；
3. 新功能请带测试，`python -m unittest discover -s tests` 全部通过；
4. PR 描述写清改了什么、为什么、怎么测的。

## 许可证

[MIT](LICENSE) © 2026 xiohoa
