"""Update personagent after it has quit, then open it again.

Run as a file, from a copy outside the package, with one argument: a JSON plan
{"pid", "commands", "relaunch", "log", "result"}. Standard library only: the
packages around it are what the commands replace.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

WAIT_S = 120
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# Where the reopened app's output goes on macOS and Linux: main() names the plan's log folder.
LOG_DIR = "."


def gone(pid: int, seconds: float) -> bool:
    """Wait for a process to end."""
    if os.name == "nt":
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not handle:
            return True
        try:
            return kernel32.WaitForSingleObject(handle, int(seconds * 1000)) == 0
        finally:
            kernel32.CloseHandle(handle)
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except OSError:
            pass
        if _zombie(pid):
            return True
        time.sleep(0.3)
    return False


def _zombie(pid: int) -> bool:
    """Ended, but its parent has not collected it yet (Linux): it holds no file any more."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as stat:
            return stat.read().rpartition(")")[2].split()[:1] == ["Z"]
    except OSError:
        return False


def reopen(command: list[str]) -> None:
    if os.name == "nt":
        # No streams handed over: pythonw then has none, and logs to its own file.
        subprocess.Popen(command, close_fds=True,
                         creationflags=NO_WINDOW | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        return
    # Elsewhere the app would inherit this helper's /dev/null, and a start that
    # failed would leave no trace: what it says goes to app.log, beside update.log.
    log = subprocess.DEVNULL
    try:
        # Readable by this user only: `start` prints the page's link there.
        log = os.open(os.path.join(LOG_DIR, "app.log"), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        os.fchmod(log, 0o600)  # also when the file was there already
    except OSError:
        pass  # the app opens all the same
    try:
        # A session of its own: the terminal the old app ran in can close.
        subprocess.Popen(command, close_fds=True, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         start_new_session=True)
    finally:
        if log != subprocess.DEVNULL:
            os.close(log)


def main(argv: list[str]) -> int:
    global LOG_DIR
    with open(argv[0], encoding="utf-8") as source:
        plan = json.load(source)
    LOG_DIR = os.path.dirname(os.path.abspath(plan["log"]))
    code, failed = 0, ""
    with open(plan["log"], "w", encoding="utf-8", errors="replace") as log:
        if not gone(int(plan["pid"]), WAIT_S):
            code, failed = 1, "personagent did not quit"
            log.write(failed + "\n")
        for command in plan["commands"] if not code else ():
            log.write("> " + " ".join(command) + "\n")
            log.flush()
            try:
                code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL, creationflags=NO_WINDOW).returncode
            except OSError as error:
                code = 1
                log.write(f"{error}\n")
            if code:
                failed = " ".join(command)
                break
    with open(plan["result"], "w", encoding="utf-8") as result:
        json.dump({"ok": not code, "failed": failed, "from": plan.get("from", ""), "at": time.time()}, result)
    # Whatever happened, the person gets their app back.
    reopen(plan["relaunch"])
    return code


if __name__ == "__main__":
    if os.name != "nt":
        try:
            # Out of the old app's terminal session: closing that terminal must not end the update halfway.
            os.setsid()
        except OSError:
            pass  # already apart from it
    raise SystemExit(main(sys.argv[1:]))
