# Contributing

This repository is a benchmark record, so changes must keep its evidence trustworthy.

- **Workflow.** Work happens in Loop0 loops ([LOOP.md](LOOP.md)): a mission in `loops/NNN-mission.md`, a machine-checked report in `loops/NNN-report.json`. Only the owner accepts a loop. Past missions and reports are not edited.
- **Commits.** [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), small and focused, on `main`.
- **Before pushing.** Run `scripts/run_independent.sh` and `scripts/privacy_check.sh`; both must pass.
- **Solution code.** Changes are made in the CodeCrafters submission repository first, one commit per stage, then mirrored to `solution/`. `solution/app/main.py` stays identical to that repository's latest commit, and the scorecard says which stages that code has passed officially.
- **Official runs.** Use `scripts/stage_runner.py` (one step per call). Never add background polling or submits on stages outside the allow-list.
- **Claims.** A stage is "passed" only with a committed tester log. Independent results stay labelled as such.
- **Issues and ideas** are welcome. The challenge text belongs to CodeCrafters, so please do not paste it here.
