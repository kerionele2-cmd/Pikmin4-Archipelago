"""Write the shared Dandori option schema packaged with the APWorld."""
import json
from pathlib import Path
from dandori_preset import GROUPS, option_name

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = [{"key": key, "option": option_name(key), "group": group,
             "label": label, "default": default, "description": description}
            for group, entries in GROUPS.items() for key, label, default, description in entries]
    target = ROOT / "worlds/pikmin4/dandori_options.json"
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
