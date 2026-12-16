# texclaims

[English](https://github.com/YYYJH1/texclaims/blob/main/README.md) · [配置参考](https://github.com/YYYJH1/texclaims/blob/main/docs/ledger.md) · [完整示例](https://github.com/YYYJH1/texclaims/tree/main/examples/demo)

`texclaims` 用 JSON 或 CSV 中的实验结果核对 LaTeX 和 Markdown 论文里的数字。在 `claims.yaml` 里写明要检查的句子和对应的结果字段即可。

## 运行示例

需要 Python 3.10 或更高版本。安装时会自动装好 PyYAML。

```sh
git clone https://github.com/YYYJH1/texclaims
cd texclaims
python -m pip install -e .
cd examples/demo
texclaims check
```

示例论文的引言和实验部分都写了吞吐量提高 `12.7\%`。打开 `paper.tex`，只把第二处改成 `13.7\%`，再运行一次检查。下面摘录这两处的核对结果和全文汇总。

```console
$ texclaims check
PASS     headline-improvement paper.tex:6 claimed=12.7 expected=12.73421 tol=0.05
FAIL     headline-improvement paper.tex:10 claimed=13.7 expected=12.73421 tol=0.05 :: |claimed - expected| = 0.96579 exceeds display-precision tolerance
== 8 PASS, 1 FAIL, 0 MISS, 0 UNMAPPED, 1 WAIVED — FAIL ==
```

## 核对规则

只检查吞吐量时，`claims.yaml` 可以这样写。

```yaml
version: 1
documents: [paper.tex]
sources:
  summary: results/summary.json
claims:
  - name: headline-improvement
    file: paper.tex
    anchor: { template: 'throughput by {num}\%' }
    expect: 2
    value: 'summary:.improvement.throughput_pct'
```

`expect: 2` 指定这段文字在 `paper.tex` 里应出现两次。两处都与 `results/summary.json` 中的 `improvement.throughput_pct` 比较。

默认容差随文中数字的精度变化。这里保留一位小数，允许相差 `0.05`。实验结果为 `12.73421`，所以第 6 行的 `12.7` 通过，第 10 行的 `13.7` 超出容差。核对样本数等整数时，可以用 `abs_tol: 0` 要求完全相等。

## 检查自己的论文

在论文目录运行 `texclaims init --doc main.tex`，然后编辑 `claims.yaml`，把 `sources:` 改成实验结果文件的路径。所有路径都相对于这份配置文件。

1. 运行 `texclaims scan`。标为 `UNMAPPED` 的数字还缺少核对规则。
2. 为实验结果填写 `claims:`。置信水平等固定参数可以列入 `exemptions:`，写明豁免原因。
3. 在 CI 中运行 `texclaims scan --strict`。它会核对已配置的数字，遇到遗漏也会报错。

多文件论文可以用 `texclaims init --doc main.tex --discover` 自动列出本地 LaTeX 章节并设置[扫描范围](https://github.com/YYYJH1/texclaims/blob/main/docs/ledger.md#scan-regions)。已有配置时，`texclaims scan --discover` 会一并扫描新章节，原配置保持不变。

运行 `texclaims scan --columns` 查看行号和列号。在 GitHub Actions 中用 `texclaims scan --strict --github`，就能在对应的源码行查看错误。

配置了 `emit:` 后，运行 `texclaims generate` 可以从实验结果生成 LaTeX 宏。用 `texclaims generate --check` 检查宏文件是否需要更新。

## 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 检查通过。普通扫描仍可能列出 `UNMAPPED`。 |
| 1 | 数值不符、缺少必需的匹配项、严格扫描发现遗漏，或生成的宏需要更新。 |
| 2 | 请检查命令参数、配置或输入文件。 |

`check` 和 `scan` 都支持 `--json`。从其他目录运行时，用 `--ledger` 指定配置文件。

工具直接读取源码，会跳过常见的 LaTeX 排版参数和注释。它不展开宏，也不识别图片里的数字或判断不等式。负号要紧挨数字，例如 `$-5$`。
