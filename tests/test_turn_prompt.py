"""What the model is told on one turn: the owner's call, a picture it cannot
see, a long message that calls it, and several people calling at once."""
from __future__ import annotations

from pathlib import Path

from persona_agent.access import ADMIN_MODE

from helpers import check, isolated_agent

GROUP = "555"


def _agent(tmp: Path):
    a = isolated_agent(tmp, persona_name="Luna", admin_ids=("42",),
                       admin_name="Kay")
    return a


def test_the_owner_calling_is_told_it_was_called_and_not_invited_to_pass(
        tmp: Path) -> None:
    a = _agent(tmp)
    a._append_buffer(GROUP, "Ann", "anyone watching the match", "7")
    a._append_buffer(GROUP, "Kay", "@Luna what should I cook tonight", "42")
    owner = a._build_group_prompt(GROUP, ADMIN_MODE,
                                  "@Luna what should I cook tonight").user
    check("the owner's prompt says they called", "Kay (id=42)\x1f is talking to you" in owner, owner)
    check("...and offers no PASS", "PASS" not in owner, owner)
    check("...and says who they are", "closest to you here" in owner, owner)
    called = a._build_group_prompt(GROUP, "called",
                                   "@Luna what should I cook tonight").user
    check("anyone else's call is only a call", "called you" in called
          and "closest" not in called and "PASS" not in called, called)


def test_a_private_picture_it_cannot_see_is_named_as_unseen(tmp: Path) -> None:
    a = _agent(tmp)
    blind = a._build_dm_prompt([{"role": "user", "content": "[image]"}],
                               pkey="private:42")
    notes = [line for line in blind.turn_context.splitlines()
             if "cannot see" in line]
    check("a bare picture in a DM gets the can't-see note", len(notes) == 1,
          blind.turn_context)
    check("...which offers no PASS, a DM has none",
          notes and "PASS" not in notes[0], repr(notes))
    seen = a._build_dm_prompt([{"role": "user", "content": "[image: a cat on a sofa]"}],
                              pkey="private:42")
    check("a described picture does not",
          "cannot see" not in seen.turn_context, seen.turn_context)


def test_a_bare_picture_in_a_group_is_named_as_unseen(tmp: Path) -> None:
    a = _agent(tmp)
    a._append_buffer(GROUP, "Ann", "[image]", "7")
    user = a._build_group_prompt(GROUP, "called", "[image]").user
    check("the can't-see note is there", "cannot see" in user, user)
    b = _agent(tmp / "seen")
    b._append_buffer(GROUP, "Ann", "[image: a cat on a sofa]", "7")
    user = b._build_group_prompt(GROUP, "called", "[image: a cat on a sofa]").user
    check("not for a described one", "cannot see" not in user, user)
