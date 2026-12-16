# texclaims

[简体中文](https://github.com/YYYJH1/texclaims/blob/main/README.zh-CN.md) · [Ledger reference](https://github.com/YYYJH1/texclaims/blob/main/docs/ledger.md) · [Example project](https://github.com/YYYJH1/texclaims/tree/main/examples/demo)

`texclaims` checks numbers in LaTeX and Markdown against JSON or CSV results.
A YAML file tells it where a number appears and which field to compare it with.

## Try it

Use Python 3.10 or later. The only runtime dependency is PyYAML.

```sh
git clone https://github.com/YYYJH1/texclaims
cd texclaims
python -m pip install -e .
cd examples/demo
texclaims check
```

The example reports a throughput gain of `12.7\%` in both the introduction
and the evaluation. In `paper.tex`, change just the second copy to `13.7\%`.
Run the check again. The second occurrence now fails.

```console
$ texclaims check
PASS     headline-improvement paper.tex:6 claimed=12.7 expected=12.73421 tol=0.05
FAIL     headline-improvement paper.tex:10 claimed=13.7 expected=12.73421 tol=0.05 :: |claimed - expected| = 0.96579 exceeds display-precision tolerance
== 8 PASS, 1 FAIL, 0 MISS, 0 UNMAPPED, 1 WAIVED — FAIL ==
```

## How the check works

This minimal `claims.yaml` checks both occurrences against
`improvement.throughput_pct` in `results/summary.json`.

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

`expect: 2` requires exactly two matches in this file. The default tolerance is
half a unit in the last printed digit. For `12.7` that's `0.05`, so the source
value `12.73421` fits. Use `abs_tol: 0` for an exact count.

## Check your own paper

Run `texclaims init --doc main.tex` in the paper directory. Edit `sources:` in
`claims.yaml` to point to your results. Paths are relative to the ledger.

1. Run `texclaims scan` to list numbers with no matching entry (`UNMAPPED`).
2. Add claims for results and exemptions with reasons for constants such as a confidence level.
3. Run `texclaims scan --strict` in CI. It checks the claims and fails on any remaining `UNMAPPED` entry.

For a multi-file paper, start with `texclaims init --doc main.tex --discover`.
It adds local LaTeX sections and their [scan regions](https://github.com/YYYJH1/texclaims/blob/main/docs/ledger.md#scan-regions).
With an existing ledger, `texclaims scan --discover` checks new sections without editing the file.

Use `texclaims scan --columns` for exact positions or
`texclaims scan --strict --github` for GitHub Actions annotations.

If the ledger has an `emit:` section, `texclaims generate` writes LaTeX macros
from the results. Run `texclaims generate --check` in CI to detect stale macros.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Checks passed. A non-strict scan can still list unmapped numbers. |
| 1 | A check failed, a required anchor is missing, a strict scan found unmapped numbers, or macros are stale. |
| 2 | Check the command, ledger, or input files. |

`check` and `scan` accept `--json` for machine-readable output. Use
`--ledger path/to/claims.yaml` to run from another directory.

## Limitations

The scanner reads source text. It skips common TeX markup, comments and
layout dimensions. It does not expand macros, read numbers inside images,
or evaluate inequalities. Keep signs next to
their numbers (`$-5$`).

[Contributing](https://github.com/YYYJH1/texclaims/blob/main/CONTRIBUTING.md) · [Related work](https://github.com/YYYJH1/texclaims/blob/main/docs/prior-art.md) · [MIT license](https://github.com/YYYJH1/texclaims/blob/main/LICENSE)
