"""The page on other devices: whether it may be opened there, its password, and who
is signed in. Seen and changed on this computer only (welcome.LOCAL_ONLY)."""
from __future__ import annotations

from fastapi import HTTPException, Request

ERRORS: frozenset[str] = frozenset({
    "remote_locked", "remote_port", "password_required", "password_short", "password_repetitive"})


def mount(app, workspace, body) -> None:
    def door():
        if app.state.door is None:
            raise HTTPException(404)
        return app.state.door

    @app.get("/api/remote")
    async def remote():
        return door().view()

    @app.post("/api/remote")
    async def set_remote(request: Request):
        payload = await body(request)
        on, password = payload.get("on"), payload.get("password")
        if not isinstance(on, bool | None) or not isinstance(password, str | None):
            raise ValueError("invalid_value")
        return await door().set(on, password)

    @app.post("/api/remote/signout")
    async def sign_devices_out(request: Request):
        app.state.gate.sessions.sign_out(str((await body(request)).get("id") or ""))
        return door().view()
