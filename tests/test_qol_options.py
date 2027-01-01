"""Tests for configurable Quality of Life (QoL) options and map patcher toggles."""

from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.build_seed_maps import (  # noqa: E402
    OATCHI_SPEED_OPTIONS,
    PIKMIN_HEAD_VANILLA_GRAVITY,
    SEED_SPEED_OPTIONS,
    _preset_signature,
    patch_oatchi_carry_speed_datatable,
    patch_seed_gravity_uasset,
    zero_creature_sparklium_datatable,
)
from tools.dandori_dialog import AP_FIELDS  # noqa: E402
from tools.dandori_preset import DEFAULTS  # noqa: E402
from tools.i18n_options import CATEGORIES, QOL_OPTIONS_META, qol_meta  # noqa: E402
from tools.tutorial_skip import (  # noqa: E402
    ANNOUNCE_PRIORITY_TABLE,
    ANNOUNCE_TABLE,
    CAMERA_FIX_DPP_ASSETS,
    DEMO_TABLE,
    ETC_TABLE,
    HAPPY_SKILL_TABLE,
    TUTORIAL_TABLE,
    UD_ETC_TABLE,
    build_tutorial_skip_changes,
)
from tools.unified_randomizer import CATEGORY_ITEMS, QOL_CHOICES  # noqa: E402


def _make_fake_uasset(gravity: float = PIKMIN_HEAD_VANILLA_GRAVITY) -> tuple[bytes, int]:
    """Build a minimal UE4 IoStore-style uasset buffer containing GravityScale FloatProperty."""
    names = ["None", "FloatProperty", "GravityScale"]
    name_bytes = bytearray()
    for n in names:
        enc = n.encode("ascii")
        name_bytes.extend(struct.pack(">H", len(enc)))
        name_bytes.extend(enc)
    nm_off = 64
    hashes_off = nm_off + len(name_bytes)
    header_size = hashes_off + 16
    body = bytearray()
    # Tagged property: GravityScale(idx=2, num=0), FloatProperty(idx=1, num=0), size=4, arr=0, has_guid=0, float
    body.extend(struct.pack("<IIIII", 2, 0, 1, 0, 4))
    body.extend(struct.pack("<IB", 0, 0))
    val_off = header_size + len(body)
    body.extend(struct.pack("<f", gravity))

    hdr = [0] * 16
    hdr[5] = header_size
    hdr[6] = nm_off
    hdr[7] = hashes_off
    buf = bytearray(header_size)
    struct.pack_into("<16I", buf, 0, *hdr)
    buf[nm_off:hashes_off] = name_bytes
    buf.extend(body)
    return bytes(buf), val_off


class _FakeStore:
    def __init__(self, paths: list[str]):
        self.files = {p: i for i, p in enumerate(paths)}

    def read(self, _idx: int) -> bytes:
        return b""


class _FakeCodec:
    def decode(self, path: str, _raw: bytes) -> dict:
        if path in CAMERA_FIX_DPP_ASSETS:
            return {"Content": [{"bIsDemoEndCameraFixedAngle": True, "ResetPlayerCameraDirType": "EResetPlayerCameraDirType::ApplySeqCamRot"}]}
        if path.startswith("Demo/PlayParam/"):
            return {"Content": [{"SequenceAsset": {"AssetPathName": "/Game/Demo/Test"}, "StartFadeOutTime": 1.0}]}
        if path == ANNOUNCE_PRIORITY_TABLE:
            return {"Content": [{}, {"Rows": {"SomeHint": {"Priority": 5, "DelayFrame": 0.0}}}]}
        if path == HAPPY_SKILL_TABLE:
            return {"Content": [{}, {"Rows": {"UnlockHappySkill_Ride_Demo": {"BeginDemoPlayParam": {"AssetPathName": "/Game/Demo/Ride"}}}}]}
        if path == DEMO_TABLE:
            return {"Content": [{}, {"Rows": {"Quest_Demo_DiscoveryOnyon_Red": {"bEnable": True}}}]}
        if path == TUTORIAL_TABLE:
            return {"Content": [{}, {"Rows": {"Tutorial_Announce_Test": {"bEnable": True}}}]}
        if path == ETC_TABLE:
            return {"Content": [{}, {"Rows": {"Check_Areaguide_Area001": {"bEnable": True}}}]}
        if path == UD_ETC_TABLE:
            return {"Content": [{}, {"Rows": {"UD_Unlock_DecoPikmin_Demo": {"bEnable": True}}}]}
        if path == ANNOUNCE_TABLE:
            return {"Content": [{}, {"Rows": {"Quest_Announce_Hint": {"bEnable": True}}}]}
        return {"Content": [{}, {"Rows": {}}]}

    def encode(self, _path: str, _dec: dict) -> bytes:
        return b"patched"


class TestQolOptions(unittest.TestCase):
    def test_seed_gravity_patch_scales_cleanly(self):
        raw, val_off = _make_fake_uasset(0.25)
        self.assertIsNone(patch_seed_gravity_uasset(raw, "vanilla"))
        p4 = patch_seed_gravity_uasset(raw, "4x")
        p10 = patch_seed_gravity_uasset(raw, "10x")
        assert p4 is not None and p10 is not None
        self.assertEqual(len(p4), len(raw))
        self.assertEqual(len(p10), len(raw))
        self.assertAlmostEqual(struct.unpack_from("<f", p4, val_off)[0], 1.0, places=5)
        self.assertAlmostEqual(struct.unpack_from("<f", p10, val_off)[0], 2.5, places=5)
        # Non-vanilla source value is refused safely
        bad, _ = _make_fake_uasset(1.0)
        self.assertIsNone(patch_seed_gravity_uasset(bad, "10x"))

    def test_zero_creature_sparklium_keeps_poko(self):
        class _MiniCodec:
            def decode_datatable(self, _raw: bytes) -> dict:
                return {"rows": {
                    "CHAPPY": {"Kira": 10, "Poko": 10},
                    "KOCHAPPY": {"Kira": 3, "Poko": 3},
                    "BOSSINU": {"Kira": 0, "Poko": 0},
                }}

            def encode_datatable(self, doc: dict) -> bytes:
                self.last_doc = doc
                return b"encoded"

        codec = _MiniCodec()
        res = zero_creature_sparklium_datatable(codec, b"raw")
        assert res is not None
        out_bytes, count = res
        self.assertEqual(out_bytes, b"encoded")
        self.assertEqual(count, 2)
        self.assertEqual(codec.last_doc["rows"]["CHAPPY"], {"Kira": 0, "Poko": 10})
        self.assertEqual(codec.last_doc["rows"]["KOCHAPPY"], {"Kira": 0, "Poko": 3})

    def test_oatchi_carry_speed_patch(self):
        class _SpeedCodec:
            def decode(self, _path: str, _raw: bytes) -> dict:
                return {"Content": [{}, {"Rows": {"HappyOtakara": {"MoveSpeedRate": 0.5}, "HappyWater": {"MoveSpeedRate": 0.5}}}]}

            def encode(self, _path: str, dec: dict) -> bytes:
                self.last = dec
                return b"speed_patched"

        codec = _SpeedCodec()
        self.assertIsNone(patch_oatchi_carry_speed_datatable(codec, b"raw", "vanilla"))
        self.assertEqual(patch_oatchi_carry_speed_datatable(codec, b"raw", "2x"), b"speed_patched")
        self.assertAlmostEqual(codec.last["Content"][1]["Rows"]["HappyOtakara"]["MoveSpeedRate"], 1.0)
        self.assertAlmostEqual(codec.last["Content"][1]["Rows"]["HappyWater"]["MoveSpeedRate"], 0.5)
        self.assertEqual(patch_oatchi_carry_speed_datatable(codec, b"raw", "4x"), b"speed_patched")
        self.assertAlmostEqual(codec.last["Content"][1]["Rows"]["HappyOtakara"]["MoveSpeedRate"], 2.0)

    def test_signature_tracks_all_qol_flags(self):
        romfs = Path(".")
        base = _preset_signature(romfs, "s", None, "nintendo", "10x", True, True, True, True, "2x")
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "vanilla", True, True, True, True, "2x"))
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "10x", False, True, True, True, "2x"))
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "10x", True, False, True, True, "2x"))
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "10x", True, True, False, True, "2x"))
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "10x", True, True, True, False, "2x"))
        self.assertNotEqual(base, _preset_signature(romfs, "s", None, "nintendo", "10x", True, True, True, True, "4x"))

    def test_tutorial_skip_flags_isolate_categories(self):
        paths = [
            ANNOUNCE_TABLE,
            ANNOUNCE_PRIORITY_TABLE,
            DEMO_TABLE,
            TUTORIAL_TABLE,
            ETC_TABLE,
            UD_ETC_TABLE,
            HAPPY_SKILL_TABLE,
            "Demo/PlayParam/Common/DPP_JoinPikmin.uasset",
            CAMERA_FIX_DPP_ASSETS[0],
        ]
        store = _FakeStore(paths)
        codec = _FakeCodec()

        all_off = {p for p, _ in build_tutorial_skip_changes(
            store, codec, skip_tutorials=False, skip_cutscenes=False, skip_chatter=False
        )}
        self.assertEqual(all_off, {CAMERA_FIX_DPP_ASSETS[0]})

        tut_only = {p for p, _ in build_tutorial_skip_changes(
            store, codec, skip_tutorials=True, skip_cutscenes=False, skip_chatter=False
        )}
        self.assertEqual(tut_only, {TUTORIAL_TABLE, ETC_TABLE, CAMERA_FIX_DPP_ASSETS[0]})

        cut_only = {p for p, _ in build_tutorial_skip_changes(
            store, codec, skip_tutorials=False, skip_cutscenes=True, skip_chatter=False
        )}
        self.assertEqual(
            cut_only,
            {DEMO_TABLE, UD_ETC_TABLE, HAPPY_SKILL_TABLE, "Demo/PlayParam/Common/DPP_JoinPikmin.uasset", CAMERA_FIX_DPP_ASSETS[0]},
        )

        chat_only = {p for p, _ in build_tutorial_skip_changes(
            store, codec, skip_tutorials=False, skip_cutscenes=False, skip_chatter=True
        )}
        self.assertEqual(chat_only, {ANNOUNCE_TABLE, ANNOUNCE_PRIORITY_TABLE, CAMERA_FIX_DPP_ASSETS[0]})

    def test_qol_metadata_is_bilingual_and_local_only(self):
        cat_ids = [c[0] for c in CATEGORIES]
        self.assertIn("qol", cat_ids)
        qol_keys = [k for kind, k in CATEGORY_ITEMS["qol"] if kind == "qol"]
        self.assertEqual(set(qol_keys), set(QOL_CHOICES.keys()))
        self.assertEqual(set(qol_keys), set(QOL_OPTIONS_META.keys()))
        self.assertEqual(QOL_CHOICES["qol_fast_seeds"], SEED_SPEED_OPTIONS)
        self.assertEqual(QOL_CHOICES["qol_oatchi_carry_speed"], OATCHI_SPEED_OPTIONS)
        ap_keys = {k for k, _, _ in AP_FIELDS}
        for key in qol_keys:
            self.assertNotIn(key, DEFAULTS)
            self.assertNotIn(key, ap_keys)
            en_label, en_desc, en_choices = qol_meta(key, "en")
            es_label, es_desc, es_choices = qol_meta(key, "es")
            self.assertTrue(en_label and en_desc and es_label and es_desc)
            self.assertEqual(set(en_choices.keys()), set(es_choices.keys()))


if __name__ == "__main__":
    unittest.main()
