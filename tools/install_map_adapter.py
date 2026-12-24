"""Install the split UCAS reader only in the local AP build of Pluckomp."""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PLUCKOMP = ROOT / "external/Pluckomp"


def install_map_adapter():
    file = PLUCKOMP / "runtime/romfs.c"
    original = subprocess.check_output(["git", "show", "HEAD:runtime/romfs.c"], cwd=PLUCKOMP, text=True)
    source = original
    for anchor, replacement in (
        ("static void init_root", '#include "p4ap_maps.h"\n\nstatic void init_root'),
        ('rt_log("RomFS: %s", root);', 'rt_log("RomFS: %s", root);\n    ap_maps_init();'),
        ('    return snprintf(out, n, "%s%s%s"', '''    if (ap_tail && ap_same_path(p, P4AP_CONTAINER ".utoc"))
        return snprintf(out, n, "%s", ap_index) < (int)n;
    return snprintf(out, n, "%s%s%s"'''),
        ("            handles[i] = f;", '''            handles[i] = f;
            ap_split[i] = 0;
            if (ap_tail && ap_same_path(p + strlen(root) + 1, P4AP_CONTAINER ".ucas")) {
                ap_split[i] = 1;
                size = ap_base_size + ap_tail_size;
            } else if (ap_pak_tail && ap_same_path(p + strlen(root) + 1, P4AP_CONTAINER ".pak")) {
                ap_split[i] = 2;
                size = ap_pak_base_size + ap_pak_tail_size;
            }'''),
        ("plat_file_pread(handles[j],", "ap_maps_read(j,"),
    ):
        if source.count(anchor) != 1:
            raise SystemExit(f"RomFS incompatible · {anchor}")
        source = source.replace(anchor, replacement)
    if file.read_text(encoding="utf-8") not in (source, original):
        raise SystemExit("RomFS tiene otros cambios locales.")
    shutil.copyfile(ROOT / "native/p4ap_maps.h", file.with_name("p4ap_maps.h"))
    if source != file.read_text(encoding="utf-8"):
        file.write_text(source, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    install_map_adapter()
