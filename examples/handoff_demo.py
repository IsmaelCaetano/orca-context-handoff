#!/usr/bin/env python3
"""Offline two-worker demonstration. Orca transport and LLMs are simulated.

Run from the repository: python examples/handoff_demo.py --output /tmp/orca-demo
Optional --sample-file copies a public source document into the disposable repo.
Never use an existing output directory. No host hooks or remote services are used.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

SCRIPT = Path(__file__).resolve()
HELPER = SCRIPT.parents[1] / 'skills/orca-context-handoff/scripts/handoff.py'
spec = importlib.util.spec_from_file_location('handoff', HELPER)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


def source(root):
    store = h.Store(root)
    session = store.get('source')
    h.atomic(root / 'task.json', {'completed': ['Inspect public document'], 'next': 'Count document headings'})
    with store.lock():
        # Synthetic threshold observation; never presented as provider telemetry.
        h.observe(store, 'source', 460000, 1000000, 'synthetic-demo')
        h.tick(store, DemoTransport(root))
    session = store.get('source')
    checkpoint = root / '.context-handoff/source'
    h.atomic(checkpoint / 'STATUS.md', 'Goal: inspect sample.md. Completed: initial inspection. Next: count headings. Synthetic demo; no credentials or user data.\n')
    h.atomic(checkpoint / 'RESUME.md', 'Read STATUS.md and task.json. Count Markdown headings in sample.md after accept returns CONTINUAR.\n')
    assert (checkpoint / 'STATUS.md').read_text()
    assert (checkpoint / 'RESUME.md').read_text()
    with store.lock():
        h.release(store, 'source', session['request_id'], True)
    # Real source worker exits before the parent grants successor write access.


def successor(root, session_id, request_id):
    store = h.Store(root)
    assert (root / '.context-handoff/source/STATUS.md').read_text()
    assert (root / '.context-handoff/source/RESUME.md').read_text()
    task = json.loads((root / 'task.json').read_text())
    assert task['completed'] == ['Inspect public document']
    code = h.main(['--root', str(root), 'accept', '--session', session_id, '--request', request_id, '--timeout', '15'])
    if code:
        return code
    text = (root / 'sample.md').read_text(encoding='utf-8')
    count = sum(line.startswith('#') for line in text.splitlines())
    task.update(completed=[*task['completed'], 'Count document headings'], next=None, headings=count)
    h.atomic(root / 'task.json', task)
    with store.lock():
        store.event(session_id, 'DEMO_TASK_COMPLETED', headings=count)
    return 0


class DemoTransport:
    """Fake terminal API; uses real local worker processes, never a real Orca."""
    def __init__(self, root, origin=None):
        self.root, self.origin, self.child = root, origin, None

    def identity(self, terminal):
        return 'demo-pty-' + terminal

    def send(self, session, prompt):
        pass  # Worker explicitly follows the checkpoint protocol in this demo.

    def create(self, title, shell_command):
        self.child = subprocess.Popen(shlex.split(shell_command), cwd=self.root)
        return 'destination'

    def close(self, session):
        if self.origin is None or self.origin.poll() != 0:
            raise RuntimeError('Demo source has not exited cleanly')


def demo(output, sample_file):
    root = output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    sample = sample_file.read_bytes() if sample_file else b'# Fictional maintenance task\n\n## Next step\nCount these headings.\n'
    (root / 'sample.md').write_bytes(sample)
    h.atomic(root / '.gitignore', '.orca/\n.context-handoff/\n')
    store = h.Store(root)
    argv = [sys.executable, str(SCRIPT), '--worker', 'successor', '--root', str(root), '--prompt', '{prompt}']
    h.atomic(store.config_path, {'version': 1, 'agents': {'demo': {'argv': argv}}})
    store.put({'id': 'source', 'state': 'RUNNING', 'terminal': 'origin', 'pty_id': 'demo-pty-origin',
               'agent': 'demo', 'generation': 0, 'parent': None, 'writer': True, 'created_at': h.now()})
    origin = subprocess.Popen([sys.executable, str(SCRIPT), '--worker', 'source', '--root', str(root)], cwd=root)
    transport = DemoTransport(root, origin)
    try:
        if origin.wait(timeout=15) != 0:
            raise RuntimeError('Source failed')
        with store.lock():
            h.tick(store, transport)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            with store.lock():
                h.tick(store, transport)
                state = store.get('source')['state']
            if state == 'FAILED':
                raise RuntimeError('Transfer failed')
            if transport.child and transport.child.poll() is not None:
                if transport.child.returncode:
                    raise RuntimeError('Successor failed')
                break
            time.sleep(.05)
        else:
            raise TimeoutError('Successor did not finish')
        task = json.loads((root / 'task.json').read_text())
        assert task['next'] is None and len(task['completed']) == 2
        assert store.get('source')['state'] == 'CLOSED'
        report = {'kind': 'simulation-with-real-python-workers', 'orca': 'simulated', 'llm': 'simulated',
                  'sample_sha256': hashlib.sha256(sample).hexdigest(), 'source_exited': origin.returncode == 0,
                  'successor_exited': transport.child.returncode == 0, 'task': task}
        h.atomic(root / 'DEMO_RESULT.json', report)
        print(json.dumps(report, indent=2))
    finally:
        for worker in (origin, transport.child):
            if worker and worker.poll() is None:
                worker.terminate()
                worker.wait(timeout=5)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--sample-file', type=Path)
    parser.add_argument('--worker', choices=['source', 'successor'], help=argparse.SUPPRESS)
    parser.add_argument('--root', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--prompt', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker == 'source':
        source(args.root)
    elif args.worker == 'successor':
        parent = h.Store(args.root).get('source')
        raise SystemExit(successor(args.root, os.environ['ORCA_HANDOFF_ID'], parent['request_id']))
    elif args.output:
        demo(args.output, args.sample_file)
    else:
        parser.error('--output is required')
