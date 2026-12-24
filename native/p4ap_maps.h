// Read-only split files for AP. Handles retain the original descriptor for the base range.
#include <ctype.h>
#define P4AP_CONTAINER "Carrot4/Content/Paks/Carrot4-Switch"
static char ap_index[PLAT_PATH_MAX];
static PlatFile *ap_tail;
static int64_t ap_base_size, ap_tail_size;
static PlatFile *ap_pak_tail;
static int64_t ap_pak_base_size, ap_pak_tail_size;
static unsigned char ap_split[MAX_HANDLES]; // 0 = normal, 1 = ucas tail, 2 = pak tail
static PlatOnce ap_first_read;
static PlatOnce ap_first_pak_read;

static int ap_same_path(const char *path, const char *target) {
    while (*path && *target && tolower((unsigned char)*path) == tolower((unsigned char)*target)) {
        ++path;
        ++target;
    }
    return !*path && !*target;
}

static void ap_maps_init(void) {
    const char *dir = getenv("P4AP_MAP_DIR");
    if (!dir || !*dir) return;
    char data[PLAT_PATH_MAX], base[PLAT_PATH_MAX];
    if (snprintf(ap_index, sizeof ap_index, "%s/maps.utoc", dir) < (int)sizeof ap_index &&
        snprintf(data, sizeof data, "%s/maps.ucas", dir) < (int)sizeof data &&
        snprintf(base, sizeof base, "%s/" P4AP_CONTAINER ".ucas", root) < (int)sizeof base &&
        plat_file_exists(ap_index) && plat_file_exists(data)) {
        ap_base_size = plat_file_size(base);
        ap_tail_size = plat_file_size(data);
        if (ap_base_size <= 0 || ap_tail_size <= 0 || !(ap_tail = plat_file_open(data)))
            rt_fatal("AP: incomplete map files in %s", dir);
        rt_log("AP: seed maps mounted from %s", dir);
    }
    if (snprintf(data, sizeof data, "%s/mission.pak", dir) < (int)sizeof data &&
        snprintf(base, sizeof base, "%s/" P4AP_CONTAINER ".pak", root) < (int)sizeof base &&
        plat_file_exists(data)) {
        ap_pak_base_size = plat_file_size(base);
        ap_pak_tail_size = plat_file_size(data);
        if (ap_pak_base_size <= 0 || ap_pak_tail_size <= 0 || !(ap_pak_tail = plat_file_open(data)))
            rt_fatal("AP: incomplete mission.pak in %s", dir);
        rt_log("AP: mission pak patch mounted from %s", dir);
    }
}

static void ap_maps_log(void *unused) {
    (void)unused;
    rt_log("AP: reading randomized container data");
}

static void ap_pak_log(void *unused) {
    (void)unused;
    rt_log("AP: reading patched mission pak data");
}

static int64_t ap_maps_read(uint64_t j, void *dest, uint32_t bytes, uint64_t offset) {
    if (ap_split[j] == 1) {
        if (offset >= (uint64_t)ap_base_size) {
            plat_once(&ap_first_read, ap_maps_log, NULL);
            return plat_file_pread(ap_tail, dest, bytes, offset - (uint64_t)ap_base_size);
        }
        uint64_t remaining = (uint64_t)ap_base_size - offset;
        if (bytes > remaining) bytes = (uint32_t)remaining;
    } else if (ap_split[j] == 2) {
        if (offset >= (uint64_t)ap_pak_base_size) {
            plat_once(&ap_first_pak_read, ap_pak_log, NULL);
            return plat_file_pread(ap_pak_tail, dest, bytes, offset - (uint64_t)ap_pak_base_size);
        }
        uint64_t remaining = (uint64_t)ap_pak_base_size - offset;
        if (bytes > remaining) bytes = (uint32_t)remaining;
    }
    return plat_file_pread(handles[j], dest, bytes, offset);
}
