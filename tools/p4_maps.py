"""Self-contained pure-Python Pikmin 4 v2.0.0 map codec wrapper.

Uses tools/p4_uasset.py (zero P4UassetEditor or native cityhash dependency).
The source RomFS is always read-only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from tools.p4_uasset import P4UAssetCodec
except ImportError:
    from p4_uasset import P4UAssetCodec


class Codec:
    """Thin compatibility wrapper matching tutorial_skip.py & build_seed_maps.py."""

    def __init__(self, store) -> None:
        raw = (store.paks / "global.ucas").read_bytes()
        self.inner = P4UAssetCodec(raw)

    def decode_datatable(self, data: bytes | bytearray) -> dict[str, Any]:
        return self.inner.decode_datatable(data)

    def encode_datatable(self, doc: dict[str, Any]) -> bytes:
        return self.inner.encode_datatable(doc)

    def decode_asset(self, data: bytes | bytearray) -> dict[str, Any]:
        return self.inner.decode_asset(data)

    def encode_asset(self, doc: dict[str, Any]) -> bytes:
        return self.inner.encode_asset(doc)

    def decode(self, path: str, data: bytes | bytearray) -> dict[str, Any]:
        stem = Path(path).stem
        if stem.startswith("DT_"):
            doc = self.inner.decode_datatable(data)
            return {
                "_p4_doc": doc,
                "Content": [doc["header_props"], {"Rows": doc["rows"]}],
            }
        doc = self.inner.decode_asset(data)
        return {
            "_p4_doc": doc,
            "Content": [doc["props"]],
        }

    def encode(self, path: str, reduced: dict[str, Any]) -> bytes:
        doc = reduced["_p4_doc"]
        if doc["kind"] == "datatable":
            return self.inner.encode_datatable(doc)
        return self.inner.encode_asset(doc)
