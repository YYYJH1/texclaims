# Contributing

From the repository root, use Python 3.10 or later.

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
```

For a bug fix, include a small example that reproduces the problem and a
regression test. Cases where incorrect numbers passed or escaped a scan go
in [test_failclosed.py](tests/test_failclosed.py).

Document ledger changes in [docs/ledger.md](docs/ledger.md). If the CLI
output changes, run the example in both READMEs and update the quoted lines.
The tests compare them with the actual output.

CI runs the suite on Python 3.10 through 3.14, checks the demo, and tests
the source distribution and wheel. The package version comes from
[src/texclaims/__init__.py](src/texclaims/__init__.py) and must match
[CITATION.cff](CITATION.cff).

Use the [bug report form](https://github.com/YYYJH1/texclaims/issues/new?template=bug_report.yml) for ordinary
bugs. Report an incorrect pass or a missed number privately under the
[security policy](SECURITY.md).
