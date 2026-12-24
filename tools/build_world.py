"""Build the custom .apworld using only the Python standard library."""

from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "worlds" / "pikmin4"
OUTPUT = ROOT / "dist" / "pikmin4.apworld"


def main() -> None:
    rules = ROOT / "tools/dandori_rules.py"
    target = SOURCE / "settings_rules.py"
    if not target.exists() or target.read_bytes() != rules.read_bytes():
        copyfile(rules, target)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(SOURCE.rglob("*")):
            if path.is_file() and path.suffix in {".py", ".json"} and "__pycache__" not in path.parts:
                archive.write(path, Path("pikmin4") / path.relative_to(SOURCE))
    print(OUTPUT)


if __name__ == "__main__":
    main()
