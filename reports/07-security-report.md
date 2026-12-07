# 07 — Security and supply chain

**Status: PARTIALLY TESTED.** The library has no runtime dependencies and the local `pip-audit --local` run reported no known vulnerabilities. Source inspection found no deserialization, dynamic code execution, embedded credentials, or network behavior in the package.

Implemented: read-only CI permissions, immutable action references, no automatic publishing, security disclosure guidance, and ignored local credential files. Not verified: GitHub branch protection, dependency review, CodeQL, SBOM generation, release provenance, or an OpenSSF Scorecard result. The project must not claim a security certification or score until the owner runs and records those services.

OpenSSF guidance treats branch protection and CI checks as meaningful supply-chain controls [1].

## References

[1]: https://github.com/ossf/scorecard/blob/main/docs/checks.md "OpenSSF Scorecard checks"
