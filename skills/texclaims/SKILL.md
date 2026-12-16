---
name: texclaims
description: Check numbers in LaTeX or Markdown against JSON or CSV results. Use to create or update a texclaims ledger, investigate audit failures, or check generated LaTeX macros.
---

# texclaims

Start with the existing `claims.yaml`. If the paper has no ledger, run
`texclaims init --doc main.tex` from its directory and set `sources:` to
the result files. List each manuscript file in `documents:` and give it
a region in `scan.regions`.

Run `texclaims scan --json`. For each `UNMAPPED` value, check the surrounding
sentence and the source field, including units. Report ambiguous mappings
to the author. Use a stable phrase or table label as the anchor.

```yaml
claims:
  - name: headline-improvement
    file: main.tex
    anchor: { template: 'throughput by {num}\%' }
    expect: 2
    value: 'summary:.improvement.throughput_pct'
```

`expect` is the exact number of matches in that file. For tables, use a
`pattern` with a `groups` mapping. A `near` anchor counts forward from its
context to the end of the paragraph. See the
[ledger reference](https://github.com/YYYJH1/texclaims/blob/main/docs/ledger.md)
for selectors, transforms, and examples.

- For `FAIL`, check the result, units, selector, and match count. Keep the
  documented tolerance unless the author changes the rounding rule.
- For `MISS`, locate the passage and update the anchor if the wording changed.
- Use an exemption for a documented constant. Check the `waived` counts
  because each exemption covers every number inside its match.
- For `CONFIG_ERROR`, read `error.message` and correct the input before
  interpreting any results.

Run `texclaims scan --strict` for the final check. If the ledger defines
`emit:`, run `texclaims generate --check` as well. Report the commands,
exit codes, and unresolved findings with file names and line numbers.
