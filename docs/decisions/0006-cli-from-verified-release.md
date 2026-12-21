# 0006 · CodeCrafters CLI from a checksum-verified release

Status: **assumed** (agent) · Date: 2026-12-20

**Context.** The CLI was not installed. The usual install is a piped shell script.

**Decision.** Download the release archive `v54_linux_amd64.tar.gz` from `github.com/codecrafters-io/cli`, check its SHA-256 against the release's checksum file (they matched), and run the binary from a temporary session folder, without a system-wide install.

**Alternatives.** `curl … | sh`: avoided, so as not to run an unreviewed remote script.

**Consequences.** The binary must be fetched again in a new session. Logs record the version (`v54`).
