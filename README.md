# ORCA Context Handoff

[Português](README.pt-BR.md) · [Architecture](docs/ARCHITECTURE.md) · [Reproducible demo](docs/DEMO.md) · [Contributing](CONTRIBUTING.md)

Reliable context handoff, checkpointing, and session recovery for AI coding agents, including Claude Code and Codex.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](skills/orca-context-handoff/scripts/handoff.py)

ORCA preserves task state outside a conversation and coordinates a verified successor handshake before transferring write access. The Python 3.0.0 controller uses only the standard library. This is an early-stage public project; real Orca/Claude Code installations still require host-specific validation.

## Try it without an account

Requires Python 3.10+ and Git. From a fresh checkout:

```bash
git clone https://github.com/IsmaelCaetano/orca-context-handoff.git
cd orca-context-handoff
python -m unittest discover -s tests -v
python examples/handoff_demo.py --output ../orca-demo
```

Use a new output directory. The demo creates an isolated Git workspace and two real Python worker processes. **Orca, LLM agents and token observations are simulated.** No API keys, paid calls, installed hooks or production data. Inspect `../orca-demo/DEMO_RESULT.json` and `../orca-demo/.orca/handoff/events.jsonl`.

## What is implemented

- Atomic checkpoint/state writes, SHA-256 checkpoint and workspace validation.
- A durable controller state machine, successor acknowledgement and source-terminal identity checks.
- Transfer blocked on missing checkpoints, changed files, missing acknowledgement or unconfirmed terminal closure.
- Claude Code statusline/PreToolUse adapter and Codex rollout adapter, covered with synthetic inputs.
- Local audit events, generation caps and recovery after a narrowly defined controller crash.
- Portable instructions for manual continuity and task-based multi-agent orchestration.

The controller serializes its state with an OS lock. Agent cooperation and normal host permissions remain necessary; this is not a sandbox or a repository-wide product-file lock.

## Context and quota are different

| Signal | Meaning | Runtime support |
|---|---|---|
| Active context | Current conversation occupancy vs effective capacity | Claude/Codex adapters; host validation required |
| Subscription quota | Provider plan allowance, reset window or credits | No quota poller/provider failover in this controller |
| Cumulative billed tokens | Accounting across requests | Never used as context occupancy |

For a 1M effective window, policy checkpoints at 400k and requests handoff at 450k, targeting completion around 500k with a 600k ceiling. Smaller windows advance these thresholds. These are project policy values, not official provider limits or a guarantee between telemetry samples. Missing/stale telemetry blocks the cooperative gate. See [limits](skills/orca-context-handoff/references/limits.md).

## Install into an agent host

Copy the complete `skills/orca-context-handoff` directory into your project's `.claude/skills/` for Claude Code or `.agents/skills/` for Codex/Antigravity. Keep existing settings and installations. Python, Git and a compatible Orca CLI are needed for the controller; skill-only manual checkpoints can be used separately.

Follow [controller setup](skills/orca-context-handoff/references/automatico.md), verify the installed Orca command contract, and configure explicit allowed agent argv. Do not copy hypothetical model names. Existing statuslines are preserved; compose manually where needed. There is no automatic activation just by downloading this repository.

## Compatibility and limitations

| Host / behavior | Status |
|---|---|
| Claude Code | Adapter code and synthetic tests; no live host validation in this preparation |
| Codex CLI | Rollout/session matching code and synthetic tests |
| Gemini / Antigravity / other providers | Manual protocol or explicit normalized adapter input; no validated native telemetry adapter here |
| Automatic successor | Same configured agent; fresh conversation |
| Switching providers on quota exhaustion | Orchestration guidance only; executable controller does not implement it |
| Concurrent independent workers | Separate worktrees recommended; changed workspace blocks an in-progress transfer |
| Windows / Orca terminal closure | Integration contract requires confirmation on the installed host |

Checkpoints are not a backup of uncommitted code. Ignored files and runtime state are excluded from the workspace digest; never store checkpoints or transcripts publicly without review.

## Documentation and project status

[Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Maestro](ORCA_MAESTRO.md) · [Third-party provenance](docs/PROVENANCE.md)

Original project work is available under the [MIT License](LICENSE), added with the owner's approval. Third-party materials retain their own terms; see [provenance](docs/PROVENANCE.md).

Inspiration: [KillTheContext](https://github.com/Jhonatan-de-Souza/KillTheContext). The existing repository describes the implementation as independently written; see the provenance review limitations.
