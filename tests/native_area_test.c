#include "p4ap_area.h"
#include <assert.h>

int main(void) {
    P4APItem items[9] = {0};
    assert(p4ap_area_mask(items, 0) == 0);
    items[0].item = 0x504B4002;
    items[1].item = 0x504B4004;
    items[2].item = 0x504B4005;
    assert(p4ap_area_mask(items, 3) == 0x14);
    items[3].item = items[4].item = 0x504B4008;
    assert(p4ap_area_mask(items, 5) == 0x17);
    for (unsigned i = 0; i < 9; ++i) items[i].item = 0x504B4008;
    assert(p4ap_area_mask(items, 9) == 0x1f);
    assert(p4ap_area_camp_id(0) == 2 && p4ap_area_camp_id(1) == 3);
    assert(p4ap_area_camp_id(2) == 10 && p4ap_area_camp_id(3) == 4);
    assert(p4ap_area_camp_id(4) == 6 && p4ap_area_camp_id(5) == 0);
    return 0;
}
