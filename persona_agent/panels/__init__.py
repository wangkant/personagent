"""Parts of the local page beyond its four first views.

Each module here adds its routes with `mount(app, workspace, body)`:
`app` is the page's FastAPI app (every `/api/...` route is already behind the
local token and the same-origin check), `workspace` the page's
`welcome.Workspace`, and `body` reads a request's JSON object
(`payload = await body(request)`). A `ValueError` whose text is a code the page
knows becomes a 400 `{"error": code}`; add the code to `ERRORS` in the module
and it is let through.
"""
from __future__ import annotations

from fastapi import Request


async def received(request: Request, limit: int, code: str) -> bytes:
    """The bytes of a request, refused with `code` once there are more than `limit`."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise ValueError(code)
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError(code)
    return bytes(data)
