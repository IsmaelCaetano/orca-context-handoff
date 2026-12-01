# Reproduce a handoff without paid services

Requires Python 3.10+, Git and a POSIX-like terminal. Tested on Linux in this preparation; do not infer Windows/Orca validation.

```bash
python -m unittest discover -s tests -v
python examples/handoff_demo.py --output ../orca-demo
```

The output folder must not exist. The example creates a disposable Git workspace, a fictional Markdown document, task state and a registered session. Worker A records its completed step, writes and rereads STATUS/RESUME, releases ownership and exits. The controller opens worker B as a real Python subprocess, checks ACK and confirms worker A exited. Worker B waits for CONTINUAR, continues the pending heading-count task and records the result.

Inspect `DEMO_RESULT.json`, `task.json`, `.context-handoff/source/` and `.orca/handoff/events.jsonl`. Expected: two completed steps, no pending step, source CLOSED, both processes exit zero and one TRANSFER_COMPLETE event.

## Controlled Personal Fitness example

With sibling project checkouts:

```bash
python examples/handoff_demo.py --output ../fitness-handoff-demo --sample-file ../personal-fitness/README.md
```

Only a **copy of the public README** enters the disposable workspace. Its SHA-256 is recorded. The original Fitness repository, production database, credentials and deployment are untouched. This tests preservation of a documentation-maintenance task across simulated agent sessions; it does not demonstrate live Claude/Gemini coding, and it is not evidence of historical ORCA use on Fitness.

## What is simulated

Orca terminal APIs, token counts, agent reasoning and provider identities. Workers, files, locks, hashes, ACK waiting and controller state transitions execute locally. This is a correctness demonstration, not a performance or token-saving benchmark.
