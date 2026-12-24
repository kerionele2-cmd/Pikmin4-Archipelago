"""Local Pikmin 4 v2 map codec. The source RomFS is always read-only."""
from pathlib import Path
import json
import struct
import sys
import re
from p4_iostore import little

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "build/p4asset-work/P4UassetEditor"
sys.path.insert(0, str(EDITOR))
from UAssetDecoder import UAssetDecoder
from UAssetEncoder import UAssetEncoder
from simplify_tree import simplify_tree, simplify_global_ucas
from extend_tree import (deduce_base_name_map, complete_name_map, extend_tree,
                         obtain_import_names, invert_global_name_map)

TABLES = ("Core/GActor/DT_TekiParameter.uasset", "Core/GActor/DT_OtakaraParameter.uasset",
          "Core/Shop/DT_Shop.uasset")
PLACEMENTS = re.compile(r"Maps/(?:Main/Area/Area\d{3}|Madori/Cave/Cave\d{3}/Cave\d{3}_F\d\d)"
                        r"/ActorPlacementInfo/AP_(Area\d{3}|Cave\d{3}_F\d\d)_P_"
                        r"(Hero_)?(Objects|Teki)(_Day|_Night)?\.uasset")


def sources(store):
    for path in sorted(store.files):
        match = PLACEMENTS.fullmatch(path)
        if match and match[1] != "Area011":
            yield path
    yield from TABLES


def read_json(path):
    return json.loads(path.read_bytes())


class Codec:
    def __init__(self, store):
        self.parsers = read_json(EDITOR / 'parsers.json')
        self.classes = read_json(EDITOR / 'name_classes.json')
        raw = bytearray((store.paks / 'global.ucas').read_bytes())
        self.names = {str(k): v for k, v in simplify_global_ucas(
            UAssetDecoder(raw, {}, '').decode_global_ucas()).items()}
        self.inverse = invert_global_name_map(self.names)

    def decode(self, path, data):
        name = Path(path).stem
        info = UAssetDecoder(data, self.parsers, name).decode_uasset()
        for elem in info["Content"]:
            simplify_tree(elem, self.classes, self.names, name)
        return {key: info[key] for key in ("Content", "Extra")}

    def encode(self, path, reduced):
        name = Path(path).stem
        extra = reduced["Extra"]
        base = deduce_base_name_map(reduced['Content'], self.classes, name)
        imports = obtain_import_names(extra['ExImports'], self.names)
        names = complete_name_map(base, imports, self.classes, extra['FileReferences'], name)
        extended = extend_tree(reduced, names, self.classes, self.inverse, name)
        headers = extended["Headers"]
        # Keep existing FName indices (package header and opaque export data).
        table = headers["NameMap"]
        old = extra["ExNameMap"]
        order = old + sorted(set(table["Names"]) - set(old))
        indices = {v: i for i, v in enumerate(table["Names"])}
        permutation = [indices[v] for v in order]
        if len(permutation) != len(indices) or len(extra["ExExports"]) != 1:
            raise ValueError(f"Estructura de mapa incompatible en {name}")
        for key, items in table.items():
            table[key] = [items[i] for i in permutation]
        hashes = headers["NameMapHashes"]["Hashes"]
        headers["NameMapHashes"]["Hashes"] = [hashes[i] for i in permutation]
        data = UAssetEncoder(extended, self.parsers).encode_uasset()
        export = little(data[44:48])
        start = little(data[52:56]) + little(data[56:60])
        if not 64 <= export < start < len(data):
            raise ValueError(f"Exportación inválida en {name}")
        struct.pack_into("<Q", data, export + 8, len(data) - start)
        return data


def prepare_inputs(store, codec, cache):
    import tempfile
    import os
    cache.parent.mkdir(parents=True, exist_ok=True)
    if (cache / "classes.json").is_file():
        codec.classes = read_json(cache / "classes.json")
        return
    print("Preparando los mapas originales una sola vez…", flush=True)
    with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
        base = Path(tmp) / "data"
        for i, path in enumerate(sources(store)):
            if i % 50 == 0:
                print(f"Lectura de mapas y tablas · {i}", flush=True)
            dest = (base / path).with_suffix(".json")
            dest.parent.mkdir(exist_ok=True, parents=True)
            reduced = codec.decode(path, store.read(store.files[path]))
            dest.write_text(json.dumps(reduced), encoding="utf-8")
        (base / "classes.json").write_text(json.dumps(codec.classes), encoding="utf-8")
        os.rename(base, cache)
