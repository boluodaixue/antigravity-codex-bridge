#!/usr/bin/env python3
"""Lightweight zero-dependency bridge to dispatch tasks to local Codex via `codex app-server`.

Why not `codex exec`?
- `codex exec` records sessions with `source = exec`, which Codex Desktop hides by default.
- `codex app-server` uses the official interactive IDE JSON-RPC channel (`source = vscode`),
  so every dispatched task appears directly under the matching `cwd` project in Codex Desktop.

Requirements: Python 3.9+ and official OpenAI Codex CLI (`codex`) installed locally.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional


def resolve_codex_bin() -> str:
    env_bin = os.environ.get("CODEX_BIN")
    if env_bin:
        return env_bin
    found = shutil.which("codex")
    if found:
        return found
    fallback = Path.home() / ".local" / "bin" / "codex"
    if fallback.exists():
        return str(fallback)
    raise FileNotFoundError(
        "Codex CLI ('codex') not found in PATH or ~/.local/bin/codex. "
        "Install Codex CLI first or set CODEX_BIN=/path/to/codex."
    )


def send_msg(proc: subprocess.Popen[str], payload: dict[str, Any]) -> None:
    line = json.dumps(payload, ensure_ascii=False)
    assert proc.stdin is not None
    proc.stdin.write(line + "\n")
    proc.stdin.flush()


def read_until_id(proc: subprocess.Popen[str], target_id: int, events_fp=None) -> dict[str, Any]:
    assert proc.stdout is not None
    while True:
        raw = proc.stdout.readline()
        if not raw:
            stderr_out = proc.stderr.read() if proc.stderr else ""
            raise RuntimeError(f"codex app-server exited before response {target_id}: {stderr_out}")
        raw = raw.strip()
        if not raw:
            continue
        if events_fp:
            events_fp.write(raw + "\n")
            events_fp.flush()
        msg = json.loads(raw)
        if msg.get("id") == target_id:
            if "error" in msg:
                raise RuntimeError(f"RPC error for id={target_id}: {msg['error']}")
            return msg.get("result", {})


def extract_agent_text(item: Any) -> str:
    if not isinstance(item, dict):
        return ""
    if item.get("type", "") not in ("agentMessage", "agent_message"):
        return ""
    if isinstance(item.get("text"), str) and item["text"]:
        return item["text"]
    content = item.get("content")
    if isinstance(content, list):
        parts = [
            part["text"]
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
        return "".join(parts)
    return ""


def run_check() -> int:
    try:
        codex_bin = resolve_codex_bin()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    res = subprocess.run([codex_bin, "--version"], capture_output=True, text=True)
    version = (res.stdout or res.stderr).strip()
    print(f"CODEX_BIN={codex_bin}")
    print(f"CODEX_VERSION={version}")
    return 0 if res.returncode == 0 else res.returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Dispatch tasks from Antigravity to local Codex via `codex app-server`."
    )
    parser.add_argument("--check", action="store_true", help="Verify local Codex CLI path and version, then exit.")
    parser.add_argument("-C", "--cwd", help="Project working directory (controls Codex Desktop project grouping).")
    parser.add_argument(
        "--sandbox",
        default="read-only",
        choices=["read-only", "workspace-write", "danger-full-access"],
        help="Codex sandbox mode (default: read-only).",
    )
    parser.add_argument(
        "--approval-policy",
        default="never",
        choices=["untrusted", "on-request", "never"],
        help="Codex approval policy (default: never).",
    )
    parser.add_argument("--resume", dest="thread_id", default=None, help="Existing THREAD_ID to resume.")
    parser.add_argument("--prompt-file", default=None, help="Path to prompt file (reads stdin if omitted).")
    parser.add_argument("--output-last-message", default=None, help="Write final Codex message to this file.")
    parser.add_argument("--events-out", default=None, help="Write raw JSON-RPC event stream to this file.")
    args = parser.parse_args()

    if args.check:
        return run_check()

    if not args.cwd:
        parser.error("-C/--cwd is required unless --check is specified.")

    codex_bin = resolve_codex_bin()
    prompt = Path(args.prompt_file).read_text(encoding="utf-8") if args.prompt_file else sys.stdin.read()
    if not prompt.strip():
        print("Error: empty prompt", file=sys.stderr)
        return 2

    cwd = os.path.abspath(args.cwd)
    events_fp: Optional[Any] = None
    if args.events_out:
        events_path = Path(args.events_out)
        events_path.parent.mkdir(parents=True, exist_ok=True)
        events_fp = open(events_path, "w", encoding="utf-8")

    proc = subprocess.Popen(
        [codex_bin, "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )

    try:
        # 1. Handshake
        send_msg(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "clientInfo": {
                        "name": "antigravity-codex-bridge",
                        "version": "1.0.0",
                    }
                },
            },
        )
        read_until_id(proc, 1, events_fp)
        send_msg(proc, {"jsonrpc": "2.0", "method": "initialized"})

        # 2. Start or resume thread
        if args.thread_id:
            send_msg(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "thread/resume",
                    "params": {
                        "threadId": args.thread_id,
                        "cwd": cwd,
                        "sandbox": args.sandbox,
                        "approvalPolicy": args.approval_policy,
                    },
                },
            )
            res = read_until_id(proc, 2, events_fp)
            thread_id = res.get("thread", {}).get("id") or args.thread_id
        else:
            send_msg(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "thread/start",
                    "params": {
                        "cwd": cwd,
                        "sandbox": args.sandbox,
                        "approvalPolicy": args.approval_policy,
                        "ephemeral": False,
                    },
                },
            )
            res = read_until_id(proc, 2, events_fp)
            thread_id = res.get("thread", {}).get("id")
            if not thread_id:
                raise RuntimeError(f"thread/start did not return thread.id: {res}")

        print(f"THREAD_ID={thread_id}", flush=True)

        # 3. Start turn
        send_msg(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "turn/start",
                "params": {
                    "threadId": thread_id,
                    "cwd": cwd,
                    "input": [{"type": "text", "text": prompt}],
                },
            },
        )
        read_until_id(proc, 3, events_fp)

        # 4. Collect notifications until turn/completed
        last_message = ""
        delta_buf: list[str] = []
        turn_status = "unknown"

        assert proc.stdout is not None
        while True:
            raw = proc.stdout.readline()
            if not raw:
                break
            raw = raw.strip()
            if not raw:
                continue
            if events_fp:
                events_fp.write(raw + "\n")
                events_fp.flush()
            msg = json.loads(raw)
            method = msg.get("method", "")
            params = msg.get("params", {}) or {}

            if method == "item/agentMessage/delta":
                delta = params.get("delta", "")
                if isinstance(delta, str):
                    delta_buf.append(delta)
            elif method == "item/completed":
                text = extract_agent_text(params.get("item", {}))
                if text:
                    last_message = text
                    delta_buf.clear()
            elif method == "turn/completed":
                turn_obj = params.get("turn", {}) or {}
                turn_status = turn_obj.get("status", "completed")
                break

        if not last_message and delta_buf:
            last_message = "".join(delta_buf)

        if args.output_last_message:
            out_path = Path(args.output_last_message)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            suffix = "\n" if last_message and not last_message.endswith("\n") else ""
            out_path.write_text(last_message + suffix, encoding="utf-8")

        print(f"TURN_STATUS={turn_status}", flush=True)
        return 0 if turn_status in ("completed", "succeeded") else 1
    finally:
        if events_fp:
            events_fp.close()
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
