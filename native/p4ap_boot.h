#ifndef P4AP_BOOT_H
#define P4AP_BOOT_H

#include <stdint.h>

/* Prototype only. Observe the title state reported by Pluckomp's boot sequence. */
void p4ap_observe_boot(unsigned state);
void p4ap_update_title_menu(void *cpu);
void p4ap_title_filter(uint64_t *buttons, int32_t *lx, int32_t *ly);

int p4ap_title_layout(int sw, int sh, int *x, int *y, int *w, int *h);
void p4ap_title_paint(uint8_t *pixels, int w, int h, int bgra);

int p4ap_icon_layout(int sw, int sh, int *x, int *y, int *w, int *h);
void p4ap_icon_paint(uint8_t *pixels, int w, int h, int bgra);

int p4ap_toast_layout(int sw, int sh, int *x, int *y, int *w, int *h);
void p4ap_toast_paint(uint8_t *pixels, int w, int h, int bgra);

/* Install the optional area-pass adapter on the player controller update. */
void p4ap_install_game_adapter(void);

#endif
