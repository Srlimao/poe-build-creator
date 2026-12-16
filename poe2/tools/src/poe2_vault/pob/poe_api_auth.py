"""PoB2-compatible PKCE OAuth2 authentication and token cache management."""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import secrets
import time
import urllib.parse
import webbrowser
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable

import httpx

from poe2_vault.paths import OAUTH_TOKEN_CACHE_PATH, POB_SRC_ROOT, get_local_pob2_settings_path

CLIENT_ID = "pob"
SCOPES = ("account:profile", "account:leagues", "account:characters", "account:trade")
OAUTH_AUTHORIZE_URL = "https://www.pathofexile.com/oauth/authorize"
OAUTH_TOKEN_URL = "https://www.pathofexile.com/oauth/token"
CALLBACK_PORTS = (49082, 49083, 49084)


@dataclass
class OAuthTokens:
    """OAuth2 access/refresh token bundle with source tracking."""

    access_token: str
    refresh_token: str | None = None
    token_expiry: int = 0
    source: str = "cache"

    def is_expired(self, leeway_seconds: int = 30) -> bool:
        return self.token_expiry > 0 and time.time() >= (self.token_expiry - leeway_seconds)

    def to_dict(self) -> dict[str, Any]:
        return {"access_token": self.access_token, "refresh_token": self.refresh_token, "token_expiry": self.token_expiry}

    @classmethod
    def from_dict(cls, data: dict[str, Any], source: str = "cache") -> OAuthTokens:
        return cls(
            access_token=str(data.get("access_token") or ""),
            refresh_token=str(data["refresh_token"]) if data.get("refresh_token") else None,
            token_expiry=int(data.get("token_expiry") or 0),
            source=source,
        )


def get_pob2_user_agent() -> str:
    """Return PoB2's User-Agent string from manifest.xml (fallback 0.24.0)."""
    manifest_path = POB_SRC_ROOT / "manifest.xml"
    try:
        root = ET.parse(manifest_path).getroot()
        ver_el = root.find("Version")
        if ver_el is not None and ver_el.attrib.get("number"):
            return f"Path of Building/{ver_el.attrib['number']}"
    except Exception:
        pass
    return "Path of Building/0.24.0"


def generate_pkce_pair() -> tuple[str, str]:
    """Generate an RFC 7636 S256 (code_verifier, code_challenge) pair."""
    verifier = secrets.token_urlsafe(32)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def build_authorize_url(state: str, code_challenge: str, port: int) -> str:
    """Build PoB2's OAuth2 authorization URL matching PoEAPI.lua + LaunchServer.lua."""
    params = urllib.parse.urlencode(
        {
            "client_id": CLIENT_ID,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "redirect_uri": f"http://localhost:{port}",
        },
        quote_via=urllib.parse.quote,
    )
    return f"{OAUTH_AUTHORIZE_URL}?{params}"


def load_tokens_from_cache(cache_path: Path = OAUTH_TOKEN_CACHE_PATH) -> OAuthTokens | None:
    if not cache_path.is_file():
        return None
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        tokens = OAuthTokens.from_dict(data, source="cache")
        return tokens if (tokens.access_token or tokens.refresh_token) else None
    except Exception:
        return None


def save_tokens_to_cache(tokens: OAuthTokens, cache_path: Path = OAUTH_TOKEN_CACHE_PATH) -> Path:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(tokens.to_dict(), indent=2), encoding="utf-8")
    return cache_path


def clear_token_cache(cache_path: Path = OAUTH_TOKEN_CACHE_PATH) -> bool:
    if cache_path.is_file():
        cache_path.unlink()
        return True
    return False


def load_tokens_from_pob2_settings(settings_path: Path | None = None) -> OAuthTokens | None:
    path = settings_path or get_local_pob2_settings_path()
    if path is None or not path.is_file():
        return None
    try:
        root = ET.parse(path).getroot()
        accounts = root.find("Accounts")
        if accounts is None:
            return None
        access = accounts.attrib.get("lastToken") or ""
        refresh = accounts.attrib.get("lastRefreshToken") or None
        expiry_raw = accounts.attrib.get("tokenExpiry") or "0"
        expiry = int(float(expiry_raw)) if expiry_raw else 0
        if not access and not refresh:
            return None
        return OAuthTokens(access_token=access, refresh_token=refresh, token_expiry=expiry, source=f"pob2_settings:{path}")
    except Exception:
        return None


def sync_tokens_to_pob2_settings(tokens: OAuthTokens, settings_path: Path | None = None) -> bool:
    """Optionally persist refreshed tokens back to desktop PoB2 Settings.xml."""
    path = settings_path or get_local_pob2_settings_path()
    if path is None or not path.is_file():
        return False
    tree = ET.parse(path)
    root = tree.getroot()
    accounts = root.find("Accounts")
    if accounts is None:
        accounts = ET.SubElement(root, "Accounts")
    accounts.attrib["lastToken"] = tokens.access_token
    if tokens.refresh_token:
        accounts.attrib["lastRefreshToken"] = tokens.refresh_token
    accounts.attrib["tokenExpiry"] = str(tokens.token_expiry)
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return True


def resolve_tokens(
    explicit_token: str | None = None,
    cache_path: Path = OAUTH_TOKEN_CACHE_PATH,
    settings_path: Path | None = None,
) -> OAuthTokens | None:
    """Resolve tokens by precedence: explicit > env > local cache > PoB2 Settings.xml."""
    if explicit_token:
        return OAuthTokens(access_token=explicit_token.strip(), source="cli")
    env_token = os.environ.get("POE2_API_TOKEN", "").strip()
    if env_token:
        env_refresh = os.environ.get("POE2_API_REFRESH_TOKEN", "").strip() or None
        expiry_str = os.environ.get("POE2_API_TOKEN_EXPIRY", "").strip()
        return OAuthTokens(
            access_token=env_token,
            refresh_token=env_refresh,
            token_expiry=int(expiry_str) if expiry_str.isdigit() else 0,
            source="env",
        )
    cached = load_tokens_from_cache(cache_path)
    if cached is not None:
        return cached
    return load_tokens_from_pob2_settings(settings_path)


def _post_token_form(form: dict[str, str], client: httpx.Client | None = None, source: str = "oauth") -> OAuthTokens:
    headers = {"User-Agent": get_pob2_user_agent()}
    own_client = client is None
    http = client or httpx.Client(timeout=30.0)
    try:
        resp = http.post(OAUTH_TOKEN_URL, data=form, headers=headers)
        resp.raise_for_status()
        payload = resp.json()
    finally:
        if own_client:
            http.close()

    access = str(payload.get("access_token") or "")
    if not access:
        raise RuntimeError("OAuth token endpoint returned no access_token.")
    expires_in = int(payload.get("expires_in") or 0)
    return OAuthTokens(
        access_token=access,
        refresh_token=str(payload["refresh_token"]) if payload.get("refresh_token") else form.get("refresh_token"),
        token_expiry=int(time.time()) + expires_in if expires_in else 0,
        source=source,
    )


def refresh_access_token(refresh_token: str, client: httpx.Client | None = None) -> OAuthTokens:
    form = {"client_id": CLIENT_ID, "grant_type": "refresh_token", "refresh_token": refresh_token}
    return _post_token_form(form, client=client, source="refresh")


def exchange_auth_code(code: str, code_verifier: str, port: int, client: httpx.Client | None = None) -> OAuthTokens:
    form = {
        "client_id": CLIENT_ID,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": f"http://localhost:{port}",
        "scope": " ".join(SCOPES),
        "code_verifier": code_verifier,
    }
    return _post_token_form(form, client=client, source="oauth")


def _bind_callback_server(handler_cls: type[BaseHTTPRequestHandler]) -> tuple[HTTPServer, int]:
    for port in CALLBACK_PORTS:
        try:
            return HTTPServer(("127.0.0.1", port), handler_cls), port
        except OSError:
            continue
    raise RuntimeError(f"Could not bind PoB2 OAuth callback port on {CALLBACK_PORTS}.")


def authorize_interactive(
    timeout: int = 120,
    open_browser: bool = True,
    cache_path: Path = OAUTH_TOKEN_CACHE_PATH,
    on_url: Callable[[str], None] | None = None,
) -> OAuthTokens:
    """Run local PKCE OAuth2 callback server on PoB2's registered ports and save tokens."""
    verifier, challenge = generate_pkce_pair()
    expected_state = secrets.token_hex(8)
    result: dict[str, str | None] = {"code": None, "state": None, "error": None, "error_description": None}

    class _CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" not in qs and "error" not in qs:
                self.send_response(204)
                self.end_headers()
                return
            if "code" in qs:
                result["code"], result["state"] = qs["code"][0], qs.get("state", [None])[0]
                body = "<h1>PoB2 OAuth Complete</h1><p>Authentication succeeded. You can close this tab.</p>"
            else:
                result["error"] = qs.get("error", ["unknown"])[0]
                result["error_description"] = qs.get("error_description", [""])[0]
                err_msg = html.escape(f"{result['error']}: {result['error_description']}")
                body = f"<h1>PoB2 OAuth Failed</h1><code>{err_msg}</code>"
            payload = f"<!DOCTYPE html><html><body>{body}</body></html>".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server, bound_port = _bind_callback_server(_CallbackHandler)

    try:
        auth_url = build_authorize_url(expected_state, challenge, bound_port)
        if on_url:
            on_url(auth_url)
        if open_browser:
            webbrowser.open(auth_url)
        server.timeout = 1.0
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and result["code"] is None and result["error"] is None:
            server.handle_request()
    finally:
        server.server_close()

    if result["error"] is not None:
        raise RuntimeError(f"OAuth authorization failed: {result['error']} ({result['error_description']})")
    if not result["code"]:
        raise TimeoutError(f"Timed out after {timeout}s waiting for Path of Exile OAuth callback.")
    if result["state"] != expected_state:
        raise RuntimeError("OAuth state mismatch during authentication.")

    tokens = exchange_auth_code(result["code"], verifier, bound_port)
    save_tokens_to_cache(tokens, cache_path=cache_path)
    return tokens
