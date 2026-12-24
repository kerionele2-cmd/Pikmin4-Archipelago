/* Pikmin 4 v2.0.0 title widget. The AP profile uses the Story action and
 * leaves save selection and the game's confirmation animation intact. */
#include "input.h"

static uint64_t ap_title_presenter, ap_title_widget, ap_title_column;
static uint64_t ap_title_confirm_at;
static int ap_title_locked, ap_title_ready, ap_title_a_held;

static uint64_t ap_title_label(Cpu *c, const char *label, uint64_t *cache) {
    if (*cache) return *cache;
    size_t n = strlen(label) + 1;
    uint64_t allocator = p4_read64(p4_main + 0x98a0340u);
    if (!allocator) return 0;
    uint64_t data = rt_call(c, p4_read64(p4_read64(allocator) + 0x18), 3,
                            allocator, (uint64_t)n * 2, (uint64_t)16);
    uint64_t *str = mem_kernel_alloc(16, 16), *text = mem_kernel_alloc(0x20, 16);
    if (!data || !str || !text) return 0;
    for (size_t i = 0; i < n; ++i) ((uint16_t *)(uintptr_t)data)[i] = (uint8_t)label[i];
    str[0] = data;
    str[1] = (uint64_t)n | (uint64_t)n << 32;
    c->x[8] = (uint64_t)(uintptr_t)text;
    rt_call(c, p4_main + 0x367e700u, 1, (uint64_t)(uintptr_t)str);
    return *cache = (uint64_t)(uintptr_t)text;
}

static int ap_title_find(void) {
    uint64_t chunks = p4_read64(p4_main + 0x98d75f0u);
    uint32_t count = *(const uint32_t *)(uintptr_t)(p4_main + 0x98d7604u);
    if (!chunks || count > 2000000) return 0;
    for (uint32_t i = 0; i < count; ++i) {
        uint64_t chunk = p4_read64(chunks + (uint64_t)(i >> 16) * 8);
        if (!chunk) continue;
        uint64_t o = p4_read64(chunk + (uint64_t)(i & 0xffff) * 0x18);
        if (!o || !mem_guest_readable(o, 0x90) || p4_read64(o) != p4_main + 0x8b19e00u) continue;
        uint64_t w = p4_read64(o + 0x88);
        if (!w || !mem_guest_readable(w, 0x5b0) || p4_read64(w) != p4_main + 0x8b75678u) continue;
        ap_title_presenter = o;
        ap_title_widget = w;
        return 1;
    }
    return 0;
}

static void ap_title_visible_widget(Cpu *c, uint64_t w, uint8_t visibility) {
    if (!w || !mem_guest_readable(w, 0xc4) || *(uint8_t *)(uintptr_t)(w + 0xc3) == visibility) return;
    rt_call(c, p4_read64(p4_read64(w) + 0x288), 2, w, (uint64_t)visibility);
}

void p4ap_update_title_menu(void *cpu) {
    static uint64_t last = UINT64_MAX, label, prompt;
    Cpu *c = cpu;
    if (!__atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED)) {
        ap_title_presenter = ap_title_widget = ap_title_column = 0;
        __atomic_store_n(&ap_title_locked, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&ap_title_ready, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&ap_title_confirm_at, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&p4ap_title_suppressed, 0, __ATOMIC_RELAXED);
        last = UINT64_MAX;
        return;
    }
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    uint64_t frame = rt_presents();
    uint64_t origin = __atomic_load_n(&p4ap_title_origin, __ATOMIC_RELAXED);
    if (!dir || !*dir || frame < origin + 105 || (last != UINT64_MAX && frame < last + 30)) return;
    last = frame;
    const RtLoaded *m = ldr_module(0);
    if (!m || strcmp(m->name, "main") || m->size <= 0x98d7610u) return;
    p4_main = m->base;
    if (ap_title_presenter && (!mem_guest_readable(ap_title_presenter, 0x90) ||
        p4_read64(ap_title_presenter) != p4_main + 0x8b19e00u)) ap_title_presenter = ap_title_widget = 0;
    if (!ap_title_presenter && !ap_title_find()) return;
    uint64_t w = ap_title_widget;
    if (!w || !mem_guest_readable(w, 0x5b0) || p4_read64(w) != p4_main + 0x8b75678u) return;
    __atomic_store_n(&ap_title_ready, 1, __ATOMIC_RELAXED);
    /* Guest calls can change the sequence update's argument registers. */
    uint64_t x[9];
    __uint128_t v[8];
    memcpy(x, c->x, sizeof x);
    memcpy(v, c->v, sizeof v);
    uint64_t text = ap_title_label(c, "Iniciar Archipelago", &label);
    uint64_t press = ap_title_label(c, "Iniciar Archipelago", &prompt);
    if (press) rt_call(c, p4_main + 0x2d5f210u, 2, p4_read64(w + 0x568), press);
    ap_title_visible_widget(c, p4_read64(w + 0x570), 1);
    uint64_t first = p4_read64(w + 0x590);
    if (first && text) rt_call(c, p4_main + 0x2d5f210u, 2, p4_read64(first + 0x528), text);
    for (int i = 1; i < 4; ++i) ap_title_visible_widget(c, p4_read64(w + 0x590 + i * 8), 2);
    uint64_t column = p4_read64(w + 0x540);
    if (column && column != ap_title_column && mem_guest_readable(column, 0x30)) {
        uint64_t slot = p4_read64(column + 0x28), cls = 0;
        char name[64];
        if (slot && mem_guest_readable(slot, 0x60)) cls = p4_read64(slot + 0x10);
        if (cls && mem_guest_readable(cls, 0x20) &&
            p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18), name, sizeof name) &&
            !strcmp(name, "CanvasPanelSlot")) {
            static float *layout;
            if (!layout) layout = mem_kernel_alloc(0x28, 16);
            if (layout) {
                memcpy(layout, (void *)(uintptr_t)(slot + 0x38), 0x28);
                layout[1] += 180.0f;
                rt_call(c, p4_main + 0x4c79b10u, 2, slot, (uint64_t)(uintptr_t)layout);
                ap_title_column = column;
            }
        }
    }
    if (last != UINT64_MAX && frame < origin + 140) rt_log("p4ap: Archipelago title action ready");
    memcpy(c->x, x, sizeof x);
    memcpy(c->v, v, sizeof v);
}

void p4ap_title_filter(uint64_t *buttons, int32_t *lx, int32_t *ly) {
    if (!__atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED) ||
        !__atomic_load_n(&ap_title_ready, __ATOMIC_RELAXED)) return;
    int a = !!(*buttons & NPAD_A);
    int was_a = __atomic_exchange_n(&ap_title_a_held, a, __ATOMIC_RELAXED);
    if (*buttons & (NPAD_B | NPAD_PLUS | NPAD_MINUS)) {
        int returning = __atomic_load_n(&p4ap_title_suppressed, __ATOMIC_RELAXED) && (*buttons & NPAD_B);
        __atomic_store_n(&ap_title_confirm_at, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&p4ap_title_suppressed, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&ap_title_locked, !!returning, __ATOMIC_RELAXED);
        return;
    }
    int was_locked = __atomic_load_n(&ap_title_locked, __ATOMIC_RELAXED);
    if (a && !was_a && !was_locked) {
        __atomic_store_n(&ap_title_locked, 1, __ATOMIC_RELAXED);
        /* The title prompt opens the menu first. Confirm its sole Story
         * action after the game's menu entrance animation has completed. */
        __atomic_store_n(&ap_title_confirm_at, rt_presents() + 60, __ATOMIC_RELAXED);
    }
    uint64_t due = __atomic_load_n(&ap_title_confirm_at, __ATOMIC_RELAXED);
    uint64_t frame = rt_presents();
    if (a && !was_a && was_locked && due && frame < due) {
        __atomic_store_n(&ap_title_confirm_at, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&p4ap_title_suppressed, 1, __ATOMIC_RELAXED);
        due = 0;
    }
    if (due && frame >= due) {
        if (frame < due + 4) *buttons |= NPAD_A;
        __atomic_store_n(&p4ap_title_suppressed, 1, __ATOMIC_RELAXED);
        if (frame >= due + 4) __atomic_store_n(&ap_title_confirm_at, 0, __ATOMIC_RELAXED);
    }
    if (__atomic_load_n(&ap_title_locked, __ATOMIC_RELAXED)) {
        *buttons &= ~((uint64_t)(NPAD_LEFT | NPAD_RIGHT | NPAD_UP | NPAD_DOWN) | (0xfull << 16));
        *lx = *ly = 0;
    }
}
