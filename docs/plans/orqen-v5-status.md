# ORQEN V5 delivery status

The approved goal is a finished commercial product following swarm-v5-commercial.md. This file records actual implementation. Beta identifiers describe work in progress and do not assert release readiness.

## Implemented and checked

- ORQEN CLI entry point at scripts/orqen.py.
- One VERSION source used by the CLI and installer receipts.
- Local collect command combines focused source evidence and bounded Git status.
- Existing installer compatibility is preserved during the brand migration.
- Installer regression passed 21 tests after the version change.

## Required remaining work

- Complete ORQEN naming across skill, installation, UI and documentation with migration tests.
- Verify naming availability and dependency licensing.
- Implement verification runner, structured evidence, local history and reusable project profiles.
- Add invalidation-aware source cache and measurement schema.
- Produce reproducible demo, distributable package, integrity manifest and installation guide.
- Resolve and verify Windows standard-permission runtime behavior.
- Prepare isolated benchmark variants and independent acceptance tests. Obtain the planned live-run spending limit before consuming model quota.
- Prepare interview materials, pilot onboarding, pricing and sales assets. Customer research and payment setup still require genuine external participation and owner decisions.
- Validate full regression, UI, fresh installation and permitted live activation checks.
- Only publish a stable release after evidence meets the approved criteria. Keep the goal active while these requirements remain incomplete.

No customer adoption, payment, savings percentage or release-readiness claim has been established.

## Additional verified progress

- ORQEN verification command returns bounded output, exit status, elapsed time and scope. Two tests passed.
- Canonical installation moved to ~/.agents/skills/orqen with V4 rollback and receipt restoration. Twenty-two installer tests passed.
- Actual user installation migrated successfully and reports one ORQEN registration with JS context support.
- Windows archive builder produced an internal beta zip and SHA-256 sidecar. Distribution and archive installation checks remain.
- UI brand strings are being migrated. UI regression for the renamed build remains pending.
