"""FastAPI + Uvicorn + SSE local (and optional LAN) web server for PoE2 Gear Mentor."""

from __future__ import annotations

import asyncio
import json
import queue
import socket
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from poe2_vault.mentor.scanner import MentorScanner
from poe2_vault.mentor.store import MentorStore
from poe2_vault.pob.poe_api_auth import resolve_tokens
from poe2_vault.pob.poe_api_client import PoE2ApiClient, PoE2ApiError
from poe2_vault.trade.client import PoE2TradeClient, PoE2TradeError

_STATIC_DIR = Path(__file__).resolve().parent / "static"


def detect_lan_ips() -> list[str]:
    """Discover non-loopback IPv4 addresses on this machine for LAN sharing."""
    ips: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            primary = sock.getsockname()[0]
            if primary and not primary.startswith("127."):
                ips.append(primary)
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return ips


def create_mentor_app(
    store: MentorStore | None = None,
    scanner: MentorScanner | None = None,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> FastAPI:
    """Create the FastAPI application serving the Mentor REST/SSE API and static UI."""
    mentor_store = store or MentorStore()
    mentor_scanner = scanner or MentorScanner(mentor_store)
    lan_urls = [f"http://{ip}:{port}" for ip in detect_lan_ips()] if host in ("0.0.0.0", "::") else []

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        if scanner is None:
            mentor_scanner.shutdown()

    app = FastAPI(title="PoE2 Gear Mentor", lifespan=lifespan)
    if _STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(_STATIC_DIR / "index.html")

    @app.get("/api/state")
    def get_state() -> dict[str, Any]:
        data = mentor_store.get_state_dict()
        data["runtime"] = mentor_scanner.get_runtime_status()
        data["network"] = {
            "host": host,
            "port": port,
            "local_url": f"http://127.0.0.1:{port}",
            "lan_urls": lan_urls,
        }
        return data

    @app.get("/api/characters")
    def list_characters_and_leagues() -> dict[str, Any]:
        cfg = mentor_store.get_config()
        characters: list[dict[str, Any]] = []
        leagues: list[dict[str, Any]] = []
        auth_error: str | None = None

        tokens = resolve_tokens()
        if tokens is None:
            auth_error = "Not authenticated. Run `poe2-pob api-auth` first."
        else:
            try:
                with PoE2ApiClient(tokens, realm=cfg.realm) as client:
                    characters = client.list_characters()
            except PoE2ApiError as exc:
                auth_error = str(exc)

        try:
            with PoE2TradeClient(tokens=tokens, realm=cfg.realm) as tclient:
                leagues = tclient.list_leagues()
        except PoE2TradeError:
            leagues = [{"id": "Conquerors of Wraeclast"}, {"id": "Standard"}]

        return {"characters": characters, "leagues": leagues, "auth_error": auth_error}

    @app.put("/api/config")
    def update_config(patch: dict[str, Any]) -> dict[str, Any]:
        updated = mentor_store.update_config(patch)
        mentor_scanner._emit("status", mentor_scanner.get_runtime_status())  # noqa: SLF001
        return {"config": updated.model_dump()}

    @app.post("/api/timer/start")
    def start_timer(scan_now: bool = True) -> dict[str, Any]:
        return mentor_scanner.start_timer(scan_immediately=scan_now)

    @app.post("/api/timer/pause")
    def pause_timer() -> dict[str, Any]:
        return mentor_scanner.pause_timer()

    @app.post("/api/scan")
    def trigger_full_scan() -> dict[str, Any]:
        if not mentor_scanner.trigger_scan(None):
            raise HTTPException(status_code=409, detail="A scan is already running.")
        return {"started": True}

    @app.post("/api/scan/{slot_name}")
    def trigger_slot_scan(slot_name: str) -> dict[str, Any]:
        if not mentor_scanner.trigger_scan(slot_name):
            raise HTTPException(status_code=409, detail="A scan is already running.")
        return {"started": True, "slot": slot_name}

    @app.post("/api/alerts/{item_id}/dismiss")
    def dismiss_alert(item_id: str) -> dict[str, Any]:
        found = mentor_store.dismiss_alert(item_id)
        return {"dismissed": found, "item_id": item_id}

    @app.post("/api/alerts/clear")
    def clear_alerts() -> dict[str, Any]:
        mentor_store.clear_alerts()
        return {"cleared": True}

    @app.get("/api/events")
    async def sse_events() -> StreamingResponse:
        sub_q = mentor_scanner.subscribe()

        async def _stream():
            try:
                yield f"event: status\ndata: {json.dumps(mentor_scanner.get_runtime_status())}\n\n"
                last_ping = asyncio.get_running_loop().time()
                while True:
                    try:
                        msg = sub_q.get_nowait()
                        yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'])}\n\n"
                        last_ping = asyncio.get_running_loop().time()
                    except queue.Empty:
                        now = asyncio.get_running_loop().time()
                        if now - last_ping >= 15.0:
                            yield ": keepalive\n\n"
                            last_ping = now
                        await asyncio.sleep(0.25)
            finally:
                mentor_scanner.unsubscribe(sub_q)

        return StreamingResponse(_stream(), media_type="text/event-stream")

    return app


def run_mentor_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    character: str | None = None,
    league: str | None = None,
    autostart: bool = False,
) -> None:
    """Boot the PoE2 Gear Mentor web server on localhost or LAN (`0.0.0.0`)."""
    store = MentorStore()
    patch: dict[str, Any] = {}
    if character:
        patch["character_name"] = character
    if league:
        patch["league"] = league
    if patch:
        store.update_config(patch)

    scanner = MentorScanner(store)
    if autostart:
        scanner.start_timer(scan_immediately=True)

    app = create_mentor_app(store=store, scanner=scanner, host=host, port=port)
    local_url = f"http://127.0.0.1:{port}"
    print(f"PoE2 Gear Mentor running at: {local_url}")
    if host in ("0.0.0.0", "::"):
        for ip in detect_lan_ips():
            print(f"LAN access URL: http://{ip}:{port}")
        print("Note: If another device cannot connect, allow TCP port", port, "in Windows Firewall.")

    if open_browser:
        webbrowser.open(local_url)
    try:
        uvicorn.run(app, host=host, port=port, log_level="warning")
    finally:
        scanner.shutdown()
