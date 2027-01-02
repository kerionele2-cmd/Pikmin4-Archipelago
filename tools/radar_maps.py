"""Local on-demand radar map extractor from the player's own Pikmin 4 v2.0.0 RomFS.

Decodes inline PF_DXT5 / PF_DXT1 textures referenced by Core/UI/DT_UIRadarTextureParameter.uasset
and caches PNGs strictly inside the local cache folder (build/tracker-maps/). No game assets are
ever bundled into the repository or launcher executable.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import struct

try:
    from PIL import Image
except ImportError:  # pragma: no cover - Pillow is optional in headless tests
    Image = None

try:
    from tools.p4_iostore import Store
    from tools.p4_maps import Codec
except ImportError:
    from p4_iostore import Store
    from p4_maps import Codec

RADAR_TABLE = "Core/UI/DT_UIRadarTextureParameter.uasset"
_CAVE_RE = re.compile(r"(Cave[A-Za-z]*\d+_F\d+)")
_AREA_RE = re.compile(r"(Area\d{3})")


def extract_scene_code(label: str) -> str | None:
    """Extract the DT_UIRadarTextureParameter scene key from a Tracker map label."""
    text = str(label or "")
    m = _CAVE_RE.search(text)
    if m:
        return m.group(1)
    m = _AREA_RE.search(text)
    if m:
        return m.group(1)
    return None


def world_to_radar_uv(x: float, y: float, capture_size: float,
                      offset_x: float = 0.0, offset_y: float = 0.0) -> tuple[float, float]:
    """Map Unreal world (x, y) to normalized radar texture coordinates (u, v) in [0, 1].

    Verified across all 6 main surface areas (Area001..Area010):
      +X (Unreal North) points UP on the radar texture (-v)
      +Y (Unreal East)  points RIGHT on the radar texture (+u)
    """
    cs = float(capture_size)
    u = 0.5 + (float(y) - float(offset_y)) / cs
    v = 0.5 - (float(x) - float(offset_x)) / cs
    return u, v


class RadarMapProvider:
    """Lazy, cached loader for radar map backgrounds extracted from a local read-only RomFS."""

    def __init__(self, cache_dir: Path):
        self.cache_dir = Path(cache_dir)
        self._romfs: str = ""
        self._store: Store | None = None
        self._meta: dict[str, dict] | None = None
        self._images: dict[str, tuple[object, float, float, float, str] | None] = {}

    def _reset_for_romfs(self, romfs: Path) -> None:
        resolved = str(romfs.resolve())
        if resolved != self._romfs:
            self._romfs = resolved
            self._store = None
            self._meta = None
            self._images.clear()
            self._landmarks: dict[str, list[dict]] | None = None

    def _extract_portal_dest(self, actor_entry: dict) -> str:
        """Read destination cave level (e.g. Cave001, CaveSP001, CaveVS000) from GMadori* actor blob."""
        try:
            from tools.p4_dandori_seed import _parse_portal_trigger
        except ImportError:
            try:
                from p4_dandori_seed import _parse_portal_trigger
            except ImportError:
                return ""
        ser = actor_entry.get("ActorSerializeParameter") or {}
        if isinstance(ser, dict):
            pt_node = ser.get("PortalTrigger") or {}
            static_blob = pt_node.get("Static") if isinstance(pt_node, dict) else None
            if isinstance(static_blob, (list, bytes, bytearray)):
                pt = _parse_portal_trigger(list(static_blob))
                if pt and pt.get("to_level"):
                    return str(pt["to_level"]).split("_", 1)[0]
        return ""

    def _classify_landmark(self, ref: str) -> tuple[str, str] | None:
        if "ForExit" in ref or "Nav" in ref or "Camp" in ref:
            return None
        if "GMadoriRuins" in ref:
            return ("cave", "blue")
        if "GMadoriPoko" in ref:
            return ("cave", "gray")
        if "GMadoriArena" in ref:
            return ("cave", "orange")
        if "VarGateDenki" in ref:
            return ("gate", "electric")
        if "VarGateIce" in ref:
            return ("gate", "ice")
        if "VarGateBomb" in ref:
            return ("gate", "bomb")
        if "VarGateCrystal" in ref:
            return ("gate", "crystal")
        if "VarGateSoft" in ref:
            return ("gate", "dirt")
        if "BridgeFlexible" in ref:
            return ("bridge", "bridge")
        if "WallFlexible" in ref:
            return ("wall", "wall")
        if "Mizunuki" in ref:
            return ("drain", "drain")
        if "HibaPoison" in ref:
            return ("poison", "poison")
        if "CrackPot" in ref or "CrackPlanter" in ref:
            return ("pot", "pot")
        if "DownWall" in ref or "PaperBag" in ref or "YBox" in ref:
            return ("bag", "bag")
        if "BridgeStation" in ref or "KinkaiStation" in ref:
            return ("material", "material")
        if "CrushJelly" in ref:
            return ("jelly", "jelly")
        if "Geyser" in ref:
            return ("geyser", "geyser")
        if "GOnyonCarry" in ref:
            for key, sub in (
                ("Yellow", "yellow"), ("Blue", "blue"), ("Ice", "ice"),
                ("Stone", "rock"), ("Pink", "wing"), ("White", "white"),
                ("Purple", "purple"), ("Boost", "flarlic"),
            ):
                if key in ref:
                    return ("onion", sub)
        return None

    def get_landmarks(self, romfs_path: str | Path, map_label: str) -> list[dict]:
        """Return cached RomFS landmarks (caves, gates, bridges, walls, drains, poison, pots, onions) for areas and caves."""
        if not romfs_path or not map_label:
            return []
        scene = extract_scene_code(map_label)
        if not scene or not (scene.startswith("Area") or scene.startswith("Cave")):
            return []
        romfs = Path(romfs_path)
        if not romfs.is_dir():
            return []
        self._reset_for_romfs(romfs)
        lm_path = self.cache_dir / "landmarks.json"
        if getattr(self, "_landmarks", None) is None:
            if lm_path.is_file():
                try:
                    cached = json.loads(lm_path.read_text(encoding="utf-8"))
                    if (
                        cached.get("v") == 3
                        and cached.get("romfs") == str(romfs.resolve())
                        and isinstance(cached.get("areas"), dict)
                    ):
                        self._landmarks = cached["areas"]
                except (OSError, ValueError):
                    self._landmarks = None
        if self._landmarks is None:
            self._landmarks = {}
        if scene in self._landmarks:
            return self._landmarks[scene]
        items: list[dict] = []
        try:
            store = self._ensure_store(romfs)
            codec = Codec(store)
            if scene.startswith("Cave"):
                cave_id = scene.split("_", 1)[0]
                ap_paths = (f"Maps/Madori/Cave/{cave_id}/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects.uasset",)
            else:
                ap_paths = (
                    f"Maps/Main/Area/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects.uasset",
                    f"Maps/Main/Area/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects_Day.uasset",
                )
            for ap in ap_paths:
                if ap not in store.files:
                    continue
                doc = codec.decode_asset(store.read(store.files[ap]))
                for actor in doc.get("props", {}).get("ActorGeneratorList", []):
                    ref = ((actor.get("SoftRefActorClass") or {}).get("AssetPathName") or "").split(".")[-1]
                    cls = self._classify_landmark(ref)
                    if not cls:
                        continue
                    loc = (actor.get("Transform") or {}).get("Translation") or {}
                    if "X" not in loc or "Y" not in loc:
                        continue
                    entry = {
                        "kind": cls[0],
                        "subtype": cls[1],
                        "x": float(loc["X"]),
                        "y": float(loc["Y"]),
                    }
                    if cls[0] == "cave":
                        dest = self._extract_portal_dest(actor)
                        if dest:
                            entry["dest"] = dest
                    items.append(entry)
            self._landmarks[scene] = items
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                lm_path.write_text(
                    json.dumps({"v": 3, "romfs": str(romfs.resolve()), "areas": self._landmarks}, indent=1),
                    encoding="utf-8",
                )
            except OSError:
                pass
        except (OSError, ValueError, KeyError, struct.error):
            return []
        return items

    def _ensure_meta(self, romfs: Path) -> dict[str, dict]:
        if self._meta is not None:
            return self._meta
        meta_path = self.cache_dir / "meta.json"
        if meta_path.is_file():
            try:
                saved = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(saved, dict) and saved.get("romfs") == self._romfs and isinstance(saved.get("scenes"), dict):
                    self._meta = saved["scenes"]
                    return self._meta
            except (OSError, ValueError):
                pass
        store = self._ensure_store(romfs)
        codec = Codec(store)
        dec = codec.decode(RADAR_TABLE, store.read(store.files[RADAR_TABLE]))
        rows = dec["Content"][1]["Rows"]
        scenes: dict[str, dict] = {}
        for key, row in rows.items():
            tex = row.get("Texture") or {}
            ap = str(tex.get("AssetPathName") or "")
            if not ap.startswith("/Game/Carrot4/"):
                continue
            rel = ap[len("/Game/Carrot4/"):].split(".")[0] + ".uasset"
            if rel not in store.files:
                continue
            off = row.get("PositionOffset") or {}
            scenes[str(key)] = {
                "asset": rel,
                "capture_size": float(row.get("CaptureSize") or 12000.0),
                "offset_x": float(off.get("X") or 0.0),
                "offset_y": float(off.get("Y") or 0.0),
            }
        self._meta = scenes
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            meta_path.write_text(
                json.dumps({"romfs": self._romfs, "scenes": scenes}, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass
        return scenes

    def _ensure_store(self, romfs: Path) -> Store:
        if self._store is None:
            self._store = Store(romfs)
        return self._store

    def _decode_texture(self, romfs: Path, rel_asset: str, max_size: int = 1024):
        store = self._ensure_store(romfs)
        raw = bytes(store.read(store.files[rel_asset]))
        w, h = struct.unpack_from("<ii", raw, len(raw) - 24)
        is_dxt1 = b"PF_DXT1" in raw[:512]
        bsize = (w * h) // (2 if is_dxt1 else 1)
        # Cooked UE4 inline textures terminate right before the 24-byte tail (width, height, ...).
        # Searching forward for (bsize, bsize) can hit a false match inside export headers
        # (e.g. T_ui_Map_Area001_WaterBox01_D.uasset), scrambling the BCn blocks.
        px_off = len(raw) - 24 - bsize
        if w <= 0 or h <= 0 or px_off < 0:
            raise ValueError(f"Unsupported radar texture layout: {rel_asset}")
        fmt_arg = 1 if is_dxt1 else 3  # Pillow bcn: 1 = DXT1/BC1, 3 = DXT5/BC3
        img = Image.frombytes("RGBA", (w, h), raw[px_off:px_off + bsize], "bcn", fmt_arg)
        if max(w, h) > max_size:
            scale = max_size / max(w, h)
            img = img.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.LANCZOS)
        return img

    def _get_water_boxes(self, romfs: Path, scene: str) -> list[dict]:
        """Extract GWaterBox* and GSwampBox* world rectangles (center, size, yaw) from RomFS."""
        import math
        wb_path = self.cache_dir / "waterboxes.json"
        cache = getattr(self, "_waterboxes", None)
        if cache is None:
            if wb_path.is_file():
                try:
                    saved = json.loads(wb_path.read_text(encoding="utf-8"))
                    if saved.get("v") == 2 and saved.get("romfs") == str(romfs.resolve()):
                        cache = saved.get("areas") or {}
                except (OSError, ValueError):
                    cache = None
            if cache is None:
                cache = {}
            self._waterboxes = cache
        if scene in cache:
            return cache[scene]
        boxes: list[dict] = []
        try:
            store = self._ensure_store(romfs)
            codec = Codec(store)
            if scene.startswith("Cave"):
                cave_id = scene.split("_", 1)[0]
                ap_paths = (f"Maps/Madori/Cave/{cave_id}/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects.uasset",)
            else:
                ap_paths = (
                    f"Maps/Main/Area/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects.uasset",
                    f"Maps/Main/Area/{scene}/ActorPlacementInfo/AP_{scene}_P_Objects_Day.uasset",
                )
            for ap in ap_paths:
                if ap not in store.files:
                    continue
                doc = codec.decode_asset(store.read(store.files[ap]))
                for actor in doc.get("props", {}).get("ActorGeneratorList", []):
                    ref = ((actor.get("SoftRefActorClass") or {}).get("AssetPathName") or "").split(".")[-1]
                    if "Nav" in ref or "External" in ref:
                        continue
                    is_water = ref.startswith("GWaterBox")
                    is_swamp = ref.startswith("GSwampBox")
                    if not (is_water or is_swamp):
                        continue
                    tf = actor.get("Transform") or {}
                    loc = tf.get("Translation") or {}
                    sc = tf.get("Scale3D") or {}
                    rot = tf.get("Rotation") or {}
                    qx, qy, qz, qw = (
                        float(rot.get("X", 0.0)), float(rot.get("Y", 0.0)),
                        float(rot.get("Z", 0.0)), float(rot.get("W", 1.0)),
                    )
                    yaw = math.degrees(math.atan2(2.0 * (qw * qz + qx * qy), 1.0 - 2.0 * (qy * qy + qz * qz)))
                    boxes.append({
                        "kind": "swamp" if is_swamp else "water",
                        "x": float(loc.get("X", 0.0)),
                        "y": float(loc.get("Y", 0.0)),
                        "sx": float(sc.get("X", 1.0)),
                        "sy": float(sc.get("Y", 1.0)),
                        "yaw": yaw,
                        "circle": "Circle" in ref,
                    })
            cache[scene] = boxes
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                wb_path.write_text(
                    json.dumps({"v": 2, "romfs": str(romfs.resolve()), "areas": cache}, indent=1),
                    encoding="utf-8",
                )
            except OSError:
                pass
        except (OSError, ValueError, KeyError, struct.error):
            return []
        return boxes

    def _composite_area_water(self, romfs: Path, scene: str, img_rgba, cs: float, rox: float, roy: float):
        """Composite RomFS water/swamp overlays (areas & caves) preserving authentic 2-tone depth RGB."""
        if Image is None or not (scene.startswith("Area") or scene.startswith("Cave")):
            return img_rgba
        from PIL import ImageDraw
        w, h = img_rgba.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        # Match real RomFS WaterBox textures to GWaterBox actors by index when counts match.
        store = self._ensure_store(romfs)
        wb_texs = sorted(
            p for p in store.files
            if p.startswith(f"UI/InGame/RadarMap/UMG/Map/{scene}/T_ui_Map_{scene}_WaterBox")
            and p.endswith("_D.uasset")
            and "ChangeDist" not in p
        )
        all_boxes = self._get_water_boxes(romfs, scene)
        water_actors = [wb for wb in all_boxes if wb["kind"] == "water"]
        swamp_actors = [wb for wb in all_boxes if wb["kind"] == "swamp"]
        if wb_texs and len(wb_texs) == len(water_actors):
            for rel, wb in zip(wb_texs, water_actors):
                try:
                    w_img = self._decode_texture(romfs, rel, max_size=1024).convert("RGBA")
                    pw = max(1, int(round((wb["sx"] * 100.0 / cs) * w)))
                    ph = max(1, int(round((wb["sy"] * 100.0 / cs) * h)))
                    # Pikmin 4 renders each WaterBox radar texture onto a square world canvas
                    # sized to max(sx, sy) * 100 (padding the shorter axis with transparency).
                    # Using resize((pw, ph)) stretches/squishes non-square water boxes.
                    ps = max(pw, ph)
                    w_rot = w_img.transpose(Image.ROTATE_270).resize((ps, ps), Image.BILINEAR)
                    if abs(wb["yaw"]) > 0.5:
                        w_rot = w_rot.rotate(-wb["yaw"], resample=Image.BILINEAR, expand=True)
                    # Preserve Pikmin 4's original 2-tone shoreline/depth RGB; only soften alpha gently.
                    r_ch, g_ch, b_ch, a_ch = w_rot.split()
                    tinted = Image.merge("RGBA", (
                        r_ch,
                        g_ch,
                        b_ch,
                        a_ch.point(lambda p: int(p * 0.72)),
                    ))
                    cx = int(round(((wb["x"] - rox) / cs + 0.5) * w))
                    cy = int(round(((wb["y"] - roy) / cs + 0.5) * h))
                    overlay.alpha_composite(tinted, (cx - tinted.width // 2, cy - tinted.height // 2))
                except (OSError, ValueError, KeyError, struct.error):
                    pass
            fallback_boxes = swamp_actors
        else:
            fallback_boxes = all_boxes
        if fallback_boxes:
            # Generic oriented water/swamp rectangles directly from RomFS ActorPlacementInfo.
            import math
            draw = ImageDraw.Draw(overlay)
            for wb in fallback_boxes:
                # Default UE water box half-extent is 50 units * scale (verified vs Area001 18x12 -> 1800x1200).
                hw = max(4.0, wb["sx"] * 50.0)
                hh = max(4.0, wb["sy"] * 50.0)
                ang = math.radians(wb["yaw"])
                ca, sa = math.cos(ang), math.sin(ang)
                fill = (108, 66, 152, 130) if wb["kind"] == "swamp" else (52, 92, 210, 135)
                outline = (150, 100, 200, 180) if wb["kind"] == "swamp" else (96, 148, 240, 175)
                pts = []
                for lx, ly in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
                    wx = wb["x"] + lx * ca - ly * sa
                    wy = wb["y"] + lx * sa + ly * ca
                    px = ((wx - rox) / cs + 0.5) * w
                    py = ((wy - roy) / cs + 0.5) * h
                    pts.append((px, py))
                draw.polygon(pts, fill=fill, outline=outline)
        out = img_rgba.copy()
        out.alpha_composite(overlay)
        return out

    def get_water_composited(self, romfs_path: str | Path, map_label: str, img_rot, cs: float, rox: float, roy: float):
        """Return cached ROTATE_270 radar image with RomFS water/swamp overlays composited (areas & caves)."""
        scene = extract_scene_code(map_label)
        if not scene or not (scene.startswith("Area") or scene.startswith("Cave")) or Image is None:
            return img_rot
        wcache = getattr(self, "_water_images", None)
        if wcache is None:
            wcache = {}
            self._water_images = wcache
        if scene in wcache:
            return wcache[scene]
        romfs = Path(romfs_path)
        if not romfs.is_dir():
            return img_rot
        self._reset_for_romfs(romfs)
        png_path = self.cache_dir / f"{scene}_water_v4.png"
        if png_path.is_file():
            try:
                out = Image.open(png_path).convert("RGBA")
                wcache[scene] = out
                return out
            except OSError:
                pass
        try:
            out = self._composite_area_water(romfs, scene, img_rot, cs, rox, roy)
            wcache[scene] = out
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                out.save(png_path)
            except OSError:
                pass
            return out
        except (OSError, ValueError, KeyError, struct.error):
            return img_rot

    def get(self, romfs_path: str | Path, map_label: str, max_size: int = 1024):
        """Return (PIL.Image, capture_size, offset_x, offset_y, scene) or None."""
        if Image is None or not romfs_path:
            return None
        romfs = Path(romfs_path)
        if not romfs.is_dir():
            return None
        scene = extract_scene_code(map_label)
        if not scene:
            return None
        self._reset_for_romfs(romfs)
        if scene in self._images:
            return self._images[scene]
        try:
            scenes = self._ensure_meta(romfs)
            info = scenes.get(scene)
            if not info:
                self._images[scene] = None
                return None
            png_path = self.cache_dir / f"{scene}.png"
            if png_path.is_file():
                img = Image.open(png_path).convert("RGBA")
            else:
                img = self._decode_texture(romfs, info["asset"], max_size=max_size)
                try:
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    img.save(png_path)
                except OSError:
                    pass
            result = (img, info["capture_size"], info["offset_x"], info["offset_y"], scene)
            self._images[scene] = result
            return result
        except (OSError, ValueError, KeyError, struct.error):
            self._images[scene] = None
            return None
