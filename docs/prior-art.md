# Related work

The original survey was compiled in August 2026. These projects cover
different parts of the workflow.

## Linking claims to evidence

[jtoman/claims](https://github.com/jtoman/claims) pairs LaTeX markers with
verification commands in YAML. In `texclaims`, the YAML file matches text
already in the manuscript and selects fields from saved results.

## Generating numbers while writing

[showyourwork](https://github.com/showyourwork/showyourwork) tracks the
provenance of figures and values in a build workflow. [knitr](https://github.com/yihui/knitr),
[Quarto](https://quarto.org/docs/computations/inline-code.html), and
[PythonTeX](https://ctan.org/pkg/pythontex) support computations within
a document. [paper-pipeline](https://github.com/jbrusey/paper-pipeline)
uses Make to generate LaTeX macros.

## Checking reported results

[statcheck](https://github.com/MicheleNuijten/statcheck) recalculates
p-values from reported statistics. [rsprite2](https://lukaswallrich.github.io/rsprite2/)
checks whether summary statistics are arithmetically possible.
[CODECHECK](https://codecheck.org.uk/) documents independent reruns of
research code. [SciCoQA](https://arxiv.org/abs/2601.12910v3) is a benchmark
for discrepancies between papers and code.
