#ifndef P4AP_BRIDGE_H
#define P4AP_BRIDGE_H

#include <stddef.h>
#include <stdint.h>

/* The caller owns save persistence and calls these functions on one thread. */
typedef struct {
    int64_t index, item, location, player, flags;
} P4APItem;

/* Read the latest native snapshot. Returns 1 on success, 0 on failure.
 * session receives the JSON session object. count receives the total item count.
 * If capacity is too small, returns 0 and reports the required count. */
int p4ap_read_items(const char *directory, char *session, size_t session_capacity,
                    P4APItem *items, size_t capacity, size_t *count);

/* Publish the complete checked-location history from the current save. */
int p4ap_publish_checks(const char *directory, const char *session,
                        const int64_t *locations, size_t count, int goal);

/* Append an observed check to the profile journal and publish its full history.
 * The journal directory must already exist and belong to this AP session. */
int p4ap_record_check(const char *directory, const char *journal_directory,
                      const char *session, int64_t location, int goal);

/* Return 1 if location is already recorded in the session's checks.json journal. */
int p4ap_has_check(const char *journal_directory, const char *session, int64_t location);

#endif
