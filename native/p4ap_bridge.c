#include "p4ap_bridge.h"

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int make_path(char *out, size_t size, const char *directory, const char *name) {
    int n = snprintf(out, size, "%s/%s", directory, name);
    return n >= 0 && (size_t)n < size;
}

int p4ap_read_items(const char *directory, char *session, size_t session_capacity,
                    P4APItem *items, size_t capacity, size_t *count) {
    char path[4096], line[4096];
    FILE *file;
    size_t n = 0;
    int ok = 0;
    if (!directory || !session || !session_capacity || !count || (capacity && !items)) return 0;
    *count = 0;
    if (!make_path(path, sizeof path, directory, "items.native")) return 0;
    file = fopen(path, "rb");
    if (!file) return 0;
    if (!fgets(line, sizeof line, file)) goto done;
    line[strcspn(line, "\r\n")] = 0;
    if (strcmp(line, "P4AP1")) goto done;
    if (!fgets(line, sizeof line, file)) goto done;
    line[strcspn(line, "\r\n")] = 0;
    if (strlen(line) + 1 > session_capacity || line[0] != '{') goto done;
    memcpy(session, line, strlen(line) + 1);
    while (fgets(line, sizeof line, file)) {
        P4APItem item;
        char extra;
        if (sscanf(line, "%" SCNd64 " %" SCNd64 " %" SCNd64 " %" SCNd64 " %" SCNd64 " %c",
                   &item.index, &item.item, &item.location, &item.player, &item.flags, &extra) != 5) goto done;
        if (item.index != (int64_t)n) goto done;
        if (n < capacity) items[n] = item;
        n++;
    }
    if (ferror(file)) goto done;
    *count = n;
    ok = n <= capacity;
done:
    fclose(file);
    return ok;
}

int p4ap_publish_checks(const char *directory, const char *session,
                        const int64_t *locations, size_t count, int goal) {
    char path[4096], temporary[4096];
    FILE *file;
    int ok = 1;
    if (!directory || !session || session[0] != '{' || (count && !locations)) return 0;
    if (!make_path(path, sizeof path, directory, "checks.json") ||
        !make_path(temporary, sizeof temporary, directory, "checks.json.tmp")) return 0;
    file = fopen(temporary, "wb");
    if (!file) return 0;
    if (fprintf(file, "{\"schema_version\":1,\"session\":%s,\"checked_locations\":[", session) < 0) ok = 0;
    for (size_t i = 0; i < count; i++)
        if (fprintf(file, "%s%" PRId64, i ? "," : "", locations[i]) < 0) ok = 0;
    if (fprintf(file, "],\"goal\":%s}", goal ? "true" : "false") < 0) ok = 0;
    if (fclose(file)) ok = 0;
    /* Windows rename does not replace an existing file. */
#ifdef _WIN32
    if (ok) {
        extern int p4ap_replace_file(const char *, const char *);
        ok = p4ap_replace_file(temporary, path);
    }
#else
    if (ok) ok = rename(temporary, path) == 0;
#endif
    if (!ok) remove(temporary);
    return ok;
}

int p4ap_record_check(const char *directory, const char *journal_directory,
                      const char *session, int64_t location, int goal) {
    enum { LIMIT = 16384 };
    char path[4096], prefix[8192];
    int64_t *locations;
    FILE *file;
    size_t count = 0;
    int found = 0, ok = 0, ch, n;
    if (!directory || !journal_directory || !session || session[0] != '{' || location <= 0 ||
        !make_path(path, sizeof path, journal_directory, "checks.json")) return 0;
    n = snprintf(prefix, sizeof prefix, "{\"schema_version\":1,\"session\":%s,\"checked_locations\":[", session);
    if (n < 0 || (size_t)n >= sizeof prefix) return 0;
    locations = malloc(sizeof(*locations) * LIMIT);
    if (!locations) return 0;
    file = fopen(path, "rb");
    if (file) {
        /* Read only the compact format written by p4ap_publish_checks.
         * A mismatched or damaged journal is left untouched. */
        for (int i = 0; i < n; ++i)
            if (fgetc(file) != (unsigned char)prefix[i]) goto close_file;
        ch = fgetc(file);
        if (ch != ']') {
            if (ch == EOF || ungetc(ch, file) == EOF) goto close_file;
            for (;;) {
                int64_t value;
                if (count == LIMIT || fscanf(file, "%" SCNd64, &value) != 1 || value <= 0) goto close_file;
                locations[count++] = value;
                ch = fgetc(file);
                if (ch == ']') break;
                if (ch != ',') goto close_file;
            }
        }
        {
            static const char suffix[] = ",\"goal\":";
            for (size_t i = 0; i < sizeof suffix - 1; ++i)
                if (fgetc(file) != suffix[i]) goto close_file;
        }
        ch = fgetc(file);
        if (ch == 't') {
            if (fgetc(file) != 'r' || fgetc(file) != 'u' || fgetc(file) != 'e') goto close_file;
            goal = 1;
        } else if (ch == 'f') {
            if (fgetc(file) != 'a' || fgetc(file) != 'l' || fgetc(file) != 's' || fgetc(file) != 'e') goto close_file;
        } else goto close_file;
        if (fgetc(file) != '}' || fgetc(file) != EOF || ferror(file)) goto close_file;
        fclose(file);
    } else if (errno != ENOENT) goto done;
    for (size_t i = 0; i < count; ++i) if (locations[i] == location) found = 1;
    if (!found) {
        if (count == LIMIT) goto done;
        locations[count++] = location;
    }
    if (!p4ap_publish_checks(journal_directory, session, locations, count, goal)) goto done;
    ok = p4ap_publish_checks(directory, session, locations, count, goal);
    goto done;
close_file:
    fclose(file);
done:
    free(locations);
    return ok;
}

int p4ap_has_check(const char *journal_directory, const char *session, int64_t location) {
    char path[4096], prefix[8192];
    FILE *file;
    int ch, n, found = 0;
    if (!journal_directory || !session || session[0] != '{' || location <= 0 ||
        !make_path(path, sizeof path, journal_directory, "checks.json")) return 0;
    n = snprintf(prefix, sizeof prefix, "{\"schema_version\":1,\"session\":%s,\"checked_locations\":[", session);
    if (n < 0 || (size_t)n >= sizeof prefix) return 0;
    file = fopen(path, "rb");
    if (!file) return 0;
    for (int i = 0; i < n; ++i)
        if (fgetc(file) != (unsigned char)prefix[i]) goto done;
    ch = fgetc(file);
    if (ch != ']') {
        if (ch == EOF || ungetc(ch, file) == EOF) goto done;
        for (;;) {
            int64_t value;
            if (fscanf(file, "%" SCNd64, &value) != 1 || value <= 0) goto done;
            if (value == location) { found = 1; goto done; }
            ch = fgetc(file);
            if (ch == ']') break;
            if (ch != ',') goto done;
        }
    }
done:
    fclose(file);
    return found;
}

#ifdef _WIN32
#include <windows.h>
int p4ap_replace_file(const char *source, const char *destination) {
    return MoveFileExA(source, destination, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0;
}
#endif
