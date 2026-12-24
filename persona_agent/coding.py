"""What 1.6 and earlier wrote into coding agents still runs there: it answers, and comes out.

`personagent mcp` offers no tools, `personagent hook` says nothing and removes itself, and
`personagent connect claude-code|codex|dsh --remove` takes both out. Gone with the next major version.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from persona_agent import __version__
from persona_agent import setup_wizard as sw
from persona_agent.storage import atomic_write_text

SERVER_NAME = "personagent"
PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
#: Each coding agent's own setting for its folder, and that folder's default under the user's home.
CONFIG_DIRS = {"claude-code": ("CLAUDE_CONFIG_DIR", ".claude"), "codex": ("CODEX_HOME", ".codex"),
               "dsh": ("DSH_HOME", ".dsh")}
TARGETS = tuple(CONFIG_DIRS)


def _answer(message: dict) -> dict:
    method, params = message.get("method"), message.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"result": {"protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                           "capabilities": {"tools": {}},
                           "serverInfo": {"name": SERVER_NAME, "version": __version__}}}
    if method == "ping":
        return {"result": {}}
    if method == "tools/list":
        return {"result": {"tools": []}}
    if method == "tools/call":
        return {"error": {"code": -32602, "message": f"Unknown tool: {params.get('name')}"}}
    return {"error": {"code": -32601, "message": f"Method not found: {method}"}}


def mcp_main() -> int:
    """JSON-RPC over newline-delimited stdin and stdout, as the MCP stdio transport defines it."""
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if message.get("id") is not None:    # not a notification
            reply = {"jsonrpc": "2.0", "id": message["id"], **_answer(message)}
            sys.stdout.buffer.write(json.dumps(reply).encode() + b"\n")
            sys.stdout.buffer.flush()
    return 0


def hook_main() -> int:
    """0 whatever happens: a Stop hook's 2 keeps the coding agent from stopping."""
    sys.stdin.buffer.read()
    for path in _hook_files():
        try:
            _drop_hook(path)
        except (OSError, ValueError, AttributeError):
            pass
    return 0


def _config_dir(target: str) -> Path:
    variable, folder = CONFIG_DIRS[target]
    return Path(os.environ.get(variable) or Path.home() / folder)


def _hook_files() -> tuple[Path, Path]:
    return _config_dir("claude-code") / "settings.json", _config_dir("codex") / "hooks.json"


def _is_our_hook(hook: dict) -> bool:
    return bool(re.search(r"(?:persona_agent|personagent) .*--home .* hook$", hook.get("command", "")))


def _drop_hook(path: Path) -> None:
    """Take our Stop hook out of a hooks file; everything else in it stays."""
    path = path.resolve()    # a dotfile manager's symlink stays a symlink
    config = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    groups = config.get("hooks", {}).get("Stop", [])
    if not any(_is_our_hook(hook) for group in groups for hook in group.get("hooks", [])):
        return
    left = [{**group, "hooks": [hook for hook in group.get("hooks", []) if not _is_our_hook(hook)]}
            for group in groups]
    config["hooks"]["Stop"] = [group for group in left if group["hooks"]]
    if not config["hooks"]["Stop"]:
        del config["hooks"]["Stop"]
    atomic_write_text(path, json.dumps(config, ensure_ascii=False, indent=2) + "\n")


def _rewrite(path: Path, pattern: str) -> None:
    path = path.resolve()
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    kept = re.sub(pattern, "", text, flags=re.M)
    if kept != text:
        # DeepSeek Harness reads its file as a YAML list, which an empty file is not.
        if path.suffix == ".yml" and not re.search(r"^[^#\s]", kept, re.M):
            kept += "[]\n"
        atomic_write_text(path, kept)


def remove(target: str) -> int:
    """`connect claude-code|codex|dsh --remove`."""
    if target == "claude-code":
        claude = shutil.which("claude")
        if not claude:
            raise SystemExit(sw.t("coding_no_cli", command="claude"))
        # Not there any more is fine.
        subprocess.run([claude, "mcp", "remove", SERVER_NAME, "--scope", "user"], capture_output=True, check=False)
        _drop_hook(_hook_files()[0])
    elif target == "codex":
        # The server's table and the approvals of its tools, each up to the next table or its comment.
        _rewrite(_config_dir(target) / "config.toml",
                 rf"^\[mcp_servers\.{SERVER_NAME}(?:\.[^\]\n]*)?\]\n(?:(?![ \t]*[\[#]).*\n?)*")
        _drop_hook(_hook_files()[1])
    else:
        for profile in (_config_dir(target) / "profiles").glob("*/cordis.patch.yml"):
            _rewrite(profile, rf"^- insert:\n  - id: mcp-{SERVER_NAME}\n(?:[ \t].*\n?)*")
    print(sw.t("coding_removed", target=target))
    return 0
