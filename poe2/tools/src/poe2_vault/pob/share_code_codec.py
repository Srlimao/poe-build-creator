"""PoB2 share code (URL-safe base64 + zlib) encoder and decoder."""

from __future__ import annotations

import base64
import zlib


def decode_share_code(code: str) -> str:
    """Decode a Path of Building 2 share code into UTF-8 XML text."""
    cleaned = "".join(code.strip().split())
    b64 = cleaned.replace("-", "+").replace("_", "/")
    pad = len(b64) % 4
    if pad:
        b64 += "=" * (4 - pad)
    compressed = base64.b64decode(b64)
    return zlib.decompress(compressed).decode("utf-8")


def encode_share_code(xml_text: str) -> str:
    """Encode Path of Building 2 XML text into a URL-safe base64 share code."""
    compressed = zlib.compress(xml_text.encode("utf-8"), level=9)
    return base64.b64encode(compressed).decode("ascii").replace("+", "-").replace("/", "_")
