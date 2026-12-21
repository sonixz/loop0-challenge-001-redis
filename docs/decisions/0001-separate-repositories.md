# 0001 · Separate submission and showcase repositories

Status: **confirmed** (owner, 2026-12-20) · Date: 2026-12-20

**Context.** CodeCrafters gives each user a private Git repository; its URL is a credential. CodeCrafters can also "Publish to GitHub", a one-way sync that overwrites the target repository.

**Decision.** Two repositories. The submission repository lives next to this one and talks only to CodeCrafters. This showcase repository talks only to GitHub. Only `app/main.py` and redacted logs are copied across, by hand. "Publish to GitHub" stays off.

**Alternatives.** (a) Publish to GitHub: rejected, because it would overwrite documentation and could expose repository metadata. (b) One repository with two remotes: rejected, because one wrong push would publish the private remote's history.

**Consequences.** Mirroring is a manual step: `solution/app/main.py` must be compared with the submission repository (they are identical as of 2026-12-21). The starter README is not copied, since it carries a private progress id.
