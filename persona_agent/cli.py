"""The `personagent` command.

Each subcommand imports its module only when it runs, so `--home` is in the
environment before anything resolves a path or reads a setting.
"""
from __future__ import annotations

import argparse
import importlib
import os
import sys
import textwrap

from persona_agent import langs
from persona_agent import __version__

# name -> (module, function, one-line help). The function takes (argv, prog).
COMMANDS = {
    "start": ("persona_agent.welcome", "main",
              "Open setup and chat in a window of their own"),
    "shortcut": ("persona_agent.shortcut", "main",
                 "Put personagent on the desktop and in the Start menu (Windows)"),
    "up": ("persona_agent.services", "main",
           "Start personagent and its connected chat platforms together"),
    "service": ("persona_agent.service", "main",
                "Keep `personagent up` running after a reboot: install, restart, remove or check it"),
    "page": ("persona_agent.pageaccess", "main",
             "Set the password that lets other devices sign in to the page"),
    "init": ("persona_agent.setup_wizard", "main",
             "Set up a home: model, key, character, language"),
    "character": ("persona_agent.character", "main",
                  "Import a character card, save the character as one, or draft a persona"),
    "chat": ("persona_agent.chat", "run",
             "Talk to the character in this terminal"),
    "demo": ("persona_agent.demo", "main",
             "Watch it stay quiet and learn from a correction"),
    "run": ("persona_agent.cli", "_run_server",
            "Start the service the connectors talk to"),
    "connect": ("persona_agent.setup_wizard", "connect_main",
                "Connect a chat platform, AstrBot, a coding assistant or other software (api)"),
    "tools": ("persona_agent.mcp_tools", "main",
              "Give the character tools from MCP servers: list, add, remove, check, call"),
    "mcp": ("persona_agent.coding", "mcp_main",
            "Serve the character over MCP (run by coding assistants, not by hand)"),
    "hook": ("persona_agent.coding", "hook_main",
             "React when a coding agent finishes a turn (run by coding assistants, not by hand)"),
    "doctor": ("persona_agent.doctor", "main",
               "Check the setup and every upstream service"),
    "learned": ("persona_agent.ledger_admin", "main",
                "Review, promote or roll back what it learned"),
    "memory": ("persona_agent.memory_admin", "main",
               "Look at what it remembers, forget an item or bring one back"),
    "access": ("persona_agent.approvals", "main",
               "Approve or decline new chats on the platforms that ask for approval"),
    "eval": ("persona_agent.evals", "main",
             "Measure speaking, persona, learning and memory on labelled cases"),
}


#: Commands that only read an existing home: a mistyped --home must not pass for an empty one.
READ_A_HOME = ("memory", "learned", "doctor", "access")

#: Where someone who is stuck reads on, and where a report, a question or an idea goes.
TROUBLESHOOTING_URL = "https://github.com/wangkant/personagent/blob/main/docs/guide.md#troubleshooting"
FEEDBACK_URL = "https://github.com/wangkant/personagent/issues/new/choose"


def pointers() -> list[str]:
    """The last lines of `--help` and of `doctor`: where to read on, and where
    to report or ask. Each link ends its line, so it can be copied or clicked.
    The first is part of its sentence: each language links its own guide."""
    return [langs.term(f"Troubleshooting: {TROUBLESHOOTING_URL}"),
            langs.term(f"Problems, questions and ideas: {FEEDBACK_URL}", keep=(FEEDBACK_URL,))]


def report_line() -> str:
    """What follows the name of a log after a start that failed for no reason of the user's."""
    return langs.term(f"If this keeps happening, report it with that file: {FEEDBACK_URL}",
                      keep=(FEEDBACK_URL,))


def _missing_home() -> str:
    """Why there is no home to read, or '' when the folder exists."""
    from persona_agent import home
    from persona_agent.setup_wizard import command

    found = home.find_home()
    if found.is_dir():
        return ""
    return langs.term(f"There is no personagent home at {found}. "
                      f"Run `{command('init', found)}` to set one up there.")


def _refusal_status(command: str) -> int:
    """What `command` exits with when .env or persona.txt cannot be read."""
    if command == "hook":
        return 1  # a Stop hook's 2 would keep the coding agent from stopping
    if command == "up":
        from persona_agent.services import SERVICE_ENV

        if os.environ.get(SERVICE_ENV) == "launchd":
            return 0  # as services.main: launchd starts a job again after any other
    return 2


def _run_server(argv: list[str], prog: str) -> int:
    p = argparse.ArgumentParser(prog=prog, description=langs.term(COMMANDS["run"][2]))
    p.add_argument("--host", default=None, help=langs.term("default SERVER_HOST or 127.0.0.1"))
    p.add_argument("--port", type=int, default=None, help=langs.term("default SERVER_PORT or 8080"))
    args = p.parse_args(argv)
    from persona_agent import server

    server.main(host=args.host, port=args.port)
    return 0


def _broken_without_a_terminal() -> int:
    """pythonw, as the shortcut starts it, has nowhere to print an install
    that does not import: it goes to the log, and a dialog names the log."""
    import traceback

    from persona_agent import home, window

    log = home.find_home() / "runtime" / "desktop" / "app.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    # The link is in the log too: it cannot be copied out of a dialog.
    with open(log, "a", encoding="utf-8") as out:
        traceback.print_exc(file=out)
        print(report_line(), file=out)
    window.alert(langs.term(f"personagent could not start. The details are in {log}.")
                 + "\n" + report_line())
    return 1


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="personagent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.fill(langs.term("An agent that behaves like a person, on every platform you use: "
                    "it has a character of its own, remembers, learns from the people it talks to, "
                    "and judges for itself when to speak."), 78),
        # Raw, so the command list keeps one line per command.
        epilog=_usage() + "\n\n" + textwrap.fill(langs.term(
            "Run `personagent` to open local setup and chat. On a machine without a display, "
            "use `personagent up` (the service and its platforms) or `personagent run` (the service alone). "
            "Messages follow AGENT_LANG, else the system language."), 78)
        + "\n" + textwrap.fill(langs.term("`personagent <command> --help` lists a command's options."), 78)
        # Not wrapped: a link broken over two lines opens nothing.
        + "\n\n" + "\n".join(pointers()))
    p.add_argument("--version", action="version", version=f"personagent {__version__}")
    p.add_argument("--home", metavar="DIR",
                   help=langs.term("the folder holding .env, persona.txt and runtime/ "
                        "(default: AGENT_HOME, this checkout, or ~/personagent)"))
    p.add_argument("command", nargs="?", choices=list(COMMANDS), metavar="command",
                   help=langs.term("one of the commands below"))
    p.add_argument("args", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    return p


def _usage() -> str:
    width = max(map(len, COMMANDS))
    lines = [f"  {name:<{width}}  {langs.term(spec[2])}" for name, spec in COMMANDS.items()]
    return langs.term("commands:") + "\n" + "\n".join(lines)


def _take_home(args: list[str]) -> tuple[str | None, list[str]]:
    """Pull `--home DIR` out of the words after the command, so it works there too."""
    home, rest, i = None, [], 0
    while i < len(args):
        word = args[i]
        if word == "--":
            rest += args[i:]
            break
        if word == "--home":
            if i + 1 >= len(args):
                raise SystemExit(langs.term("personagent: --home needs a folder"))
            home, i = args[i + 1], i + 2
        elif word.startswith("--home="):
            home, i = word[len("--home="):], i + 1
        else:
            rest.append(word)
            i += 1
    return home, rest


def _unknown_leading_option(words: list[str]) -> str | None:
    """An option before the command that personagent does not know; argparse
    would take the word after it for the command (`--hme H doctor`)."""
    i = 0
    while i < len(words):
        word = words[i]
        if word == "--home":
            i += 2
        elif word in ("-h", "--help", "--version") or word.startswith("--home="):
            i += 1
        elif word.startswith("-") and word != "--":
            return word
        else:
            return None
    return None


def _plain_words(words: list[str]) -> list[str]:
    """`help` and `version` typed as words are the options of those names;
    `help <command>` is that command's own help."""
    if words[:1] == ["version"]:
        return ["--version"]
    if words[:1] == ["help"]:
        return [words[1], "--help"] if words[1:2] and words[1] in COMMANDS else ["--help"]
    return words


def main(argv: list[str] | None = None) -> int:
    langs.utf8_console()
    # argparse asks gettext for its own words: usage, options, its errors.
    argparse._ = langs.term
    p = _parser()
    words = _plain_words(list(sys.argv[1:] if argv is None else argv))
    unknown = _unknown_leading_option(words)
    if unknown:
        p.error(argparse._("unrecognized arguments: %s") % unknown)
    args = p.parse_args(words)
    if not args.command and langs.interactive():
        args.command = "start"
    if not args.command:
        p.print_help()
        return 0
    later_home, rest = _take_home(args.args)
    chosen = later_home or args.home
    if chosen:
        os.environ["AGENT_HOME"] = os.path.abspath(os.path.expanduser(chosen))
    if args.command in READ_A_HOME and not {"-h", "--help"} & set(rest):
        missing = _missing_home()
        if missing:
            print(missing, file=sys.stderr)
            return 2
    if not {"-h", "--help"} & set(rest) and sys.stderr is not None:
        from persona_agent import home

        # Several commands read .env line by line, without `home.load_env`.
        problem = home.env_problem(home.find_home())
        if problem:
            # Never stdout: `mcp` speaks its protocol there.
            print(problem, file=sys.stderr)
            return _refusal_status(args.command)
    module_name, func_name, _help = COMMANDS[args.command]
    try:
        func = getattr(importlib.import_module(module_name), func_name)
    except Exception:
        if sys.stderr is not None:
            raise
        return _broken_without_a_terminal()
    try:
        result = func(rest, f"personagent {args.command}")
    except SystemExit as stop:
        if {"-h", "--help"} & set(rest) and not stop.code:
            print(langs.term("\nAlso accepted: --home DIR, the folder holding .env, persona.txt and runtime/."))
        raise
    return int(result or 0)


if __name__ == "__main__":
    raise SystemExit(main())
