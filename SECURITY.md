# Security

Report vulnerabilities in the [private advisory form](https://github.com/YYYJH1/texclaims/security/advisories/new).
Please include the version, command, exit code, and a minimal example with
any sensitive data removed. Expect a first reply within a week.

Use this channel for unexpected code execution, paths outside the project,
crashes on valid input, and incorrect passes. Examples include a `PASS` for a
value outside tolerance or a successful `scan --strict` that missed an
unclaimed, non-exempt number in a declared region.

## File access

`texclaims` reads the YAML ledger, listed manuscripts, result files, and
files named in `pinning.sha256`. Paths in the ledger must resolve inside
its directory. The YAML loader extends PyYAML's `SafeLoader` to reject
duplicate keys. Selectors support field access and built-in operations.
The tool makes no network requests and loads no plugins.

`init` creates `claims.yaml` in the working directory. `generate` writes a
temporary file next to the output and renames it into place. `generate --check`
reads the existing output.

Security fixes target the [latest release](https://github.com/YYYJH1/texclaims/releases/latest).
