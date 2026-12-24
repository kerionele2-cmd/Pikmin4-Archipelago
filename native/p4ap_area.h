#ifndef P4AP_AREA_H
#define P4AP_AREA_H

#include "p4ap_bridge.h"

/* Order follows AREAS in worlds/pikmin4/data.py. */
static inline unsigned p4ap_area_camp_id(unsigned index) {
    static const unsigned ids[] = {2, 3, 10, 4, 6};
    return index < sizeof ids / sizeof ids[0] ? ids[index] : 0;
}

static inline unsigned p4ap_area_mask(const P4APItem *items, size_t count) {
    unsigned mask = 0, progressive = 0;
    for (size_t i = 0; i < count; ++i) {
        int64_t id = items[i].item;
        if (id >= 0x504B4000 && id < 0x504B4005)
            mask |= 1u << (unsigned)(id - 0x504B4000);
        else if (id == 0x504B4008 && progressive < 5) ++progressive;
    }
    for (unsigned i = 0; i < progressive; ++i) mask |= 1u << i;
    return mask;
}

#endif
