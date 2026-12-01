# Architecture and trust boundaries

## Components

`skills/orca-context-handoff/scripts/handoff.py` contains filesystem persistence, OS locking, telemetry adapters, the Orca CLI adapter, launch bootstrap, gate and handoff state machine. All are standard-library Python. `skills/orca-maestro/` contains routing/orchestration instructions and JSON assets; it is not a quota-monitor daemon.

```mermaid
flowchart TD
  A["Registered source"] --> B["Checkpoint and release"]
  B --> C["Validate hashes"]
  C --> D["Launch successor"]
  D --> E["Read and acknowledge"]
  E --> F["Confirm source closure"]
  F --> G["Grant successor writing"]
  C --> H["Block on mismatch"]
  E --> H
  F --> H
```

## Durable state

Session JSON files live under `.orca/handoff/sessions/`. Writes use a temporary file, fsync and replace. CLI mutations acquire the controller lock. Events append to `events.jsonl` and a readable index. STATUS/RESUME are under `.context-handoff/<session>/`; their hashes and the Git workspace digest are checked after release and before transfer.

Normal path: RUNNING → CHECKPOINT_REQUESTED (optional) → HANDOFF_REQUESTED → SOURCE_READY → LAUNCHING → WAIT_ACK → ACKED → CLOSING → CLOSED. Successor starts WAIT_RELEASE and only becomes RUNNING after closure confirmation. Uncertain launch/close actions fail closed and require inspection rather than automatic replay.

## Trust boundaries

- Configuration and argv are trusted local inputs. A launch bootstrap avoids interpolating user paths/prompts into terminal shell syntax.
- Normal agent permissions remain active; a hook cannot replace a sandbox.
- Source declarations about dependent processes are cooperative, not OS-level proof.
- Independent writers can still mutate product files; use isolated worktrees. Digest checks detect changes at checkpoints, not continuous exclusion.
- Runtime files, checkpoints and Git-ignored files are excluded from product digest calculation. Hashes detect accidental changes; an attacker with local write access can modify manifests too.
- No network quota collector exists. Repeating the same conversation on another provider is not automatic in this runtime.
- Host CLI contracts and telemetry formats may change. Synthetic tests validate known payload shapes; live compatibility requires a separate run.
