# Security

## Report a vulnerability

Use GitHub's **Security → Report a vulnerability** if private reporting is enabled. If unavailable, open a public issue requesting a private contact channel without exploit details, logs, tokens or personal data. No response-time SLA is promised. The maintainer will investigate and coordinate a fix and disclosure.

## Scope and threat model

The maintained controller is version 3.0.0; earlier instruction-only snapshots have no security support promise. Treat local agent configuration, checkpoint content and host permissions as trusted inputs. Protect checkpoint/transcript directories as private working data.

Controls include atomic writes, OS-level controller-state locking, workspace/checkpoint hashes, session/request matching, verified terminal identities, acknowledgement before closure, and no automatic retries of uncertain external actions. Agent argv reject known permission-bypass flags. These checks do not create an OS sandbox.

Known gaps: no global product writer lock across independent agents, cooperative dependent-process declarations, excluded ignored files, no signed/tamper-proof audit chain, no real quota adapter, and host-specific command contracts needing live tests. Use separate worktrees and review state before recovery. Do not put credentials in prompts, checkpoints, CLI arguments or logs.

Run `python -m unittest discover -s tests -v` before proposing a fix. Include synthetic failing cases and avoid publishing real transcripts or secret values.
