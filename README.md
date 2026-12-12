# HKEX IPO Reporter · 港股首次递表日报

想知道过去几天哪些公司首次递表，可以先看一张名单，再挑出值得读原文的公司。这个 Python 工具从港交所主板和 GEM 的披露页面筛选「申请版本（第一次呈交）」，保存来源链接，生成一份中文日报和每家公司的 Markdown、HTML 阅读稿。

## 先看一份虚构日报

下载并解压源码，在包含 `pyproject.toml` 的项目目录打开终端。使用 Python 3.12 或更高版本运行下面的命令。示例只用标准库，不联网，也无需安装浏览器。

```sh
python examples/offline.py
```

打开 `example-output/runs/2026-01-02/daily-brief.md`，或用浏览器打开同一目录的 `reports/demo.html`。示例公司 2025 年收入为 150，毛利为 45，毛利率为 30.0%。示例有意省略融资现金流，便于观察缺失项如何标记。[查看样例日报](examples/daily-brief.md)

## 查询最近三天

建议使用独立虚拟环境，在项目目录中依次运行以下命令。

```sh
python -m venv .venv
```

在 Windows PowerShell 中运行 `.\.venv\Scripts\Activate.ps1` 激活环境，在 macOS 或 Linux 中运行 `source .venv/bin/activate`。然后安装依赖和 Chromium。

```sh
python -m pip install -e ".[dev]"
python -m playwright install chromium
python -m hkex_ipo_reporter.cli --days 3 --output-dir .
```

`--days 3` 包括本机当天及前两个自然日。程序读取索引页当次显示的记录，较长的日期范围可能缺项。请按数据源的访问规则和使用条款运行，避免频繁请求。该工具与港交所无隶属关系。

程序将文件写到 `runs/YYYY-MM-DD/`，同日重跑会更新同名文件。要保留各次结果，请指定不同的 `--output-dir`。

| 文件 | 怎么用 |
| --- | --- |
| `companies.csv`、`summary.md` | 核对公司名单、递表日期、板块和原始链接 |
| `daily-brief.md` | 主要输出，汇总公司业务、财务表和待核对的缺失字段 |
| `reports/*.md`、`reports/*.html` | 单家公司阅读稿（memo），附原始资料入口 |
| `source/` | 下载的披露页、PDF 和章节文本，仅留在本机 |

没有符合条件的记录时，本次仅写出名单与摘要。单家下载或解析失败时会跳过该公司并提示，建议对照 CSV 检查日报覆盖。下载的资料与生成的报告默认由 Git 忽略，仓库不分发真实披露文件。

## 可选的交叉核对与台账

下面的命令在项目根目录执行。示例假设你在 2026 年 1 月 3 日联网运行过 3 天查询。请将两个日期替换成自己的查询起止日。第一条命令联网核对年度索引，发现差异时会输出待复核条目并返回非零状态。

```sh
python -m tools.check_hkex_window --from-date 2026-01-01 --run-date 2026-01-03
```

有日报后，可将新增公司写到 `runs/hkex-ipo-ledger.json`，导出同名 Excel 并逐格校验。台账按公司名去重，跳过已有行，财务值留待人工确认。Excel 会在重新导出时覆盖，请在 JSON 中维护核实过的字段。

```sh
python -m tools.update_ledger_from_run --run-date 2026-01-03
python -m tools.build_hkex_ledger_xlsx
python -m tools.verify_hkex_ledger_xlsx
```

## 使用边界

- 日报财务表预设 2023、2024、2025 三年。其他报告期、不同币种与单位、含中期数字的列和扫描件都可能造成误读。请逐项核对披露原文，缺失也不代表零。
- 报告使用规则提取文本与数字，不做 OCR。单家公司页的文字判断仅供定位原文，不能作为投资建议。
- 披露页面结构变化、网络故障或缺失章节可能导致遗漏。若索引加载失败，请先确认 Chromium 已安装，再检查页面是否可访问。

## 运行测试

安装开发依赖后，在项目根目录运行 `python -m pytest -q`。测试使用本地构造的输入，不会下载真实招股书。

## 许可

代码按 [MIT 许可证](LICENSE) 发布。
