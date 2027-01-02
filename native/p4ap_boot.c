#include "p4ap_boot.h"
#include "p4ap_bridge.h"
#include "p4ap_area.h"
#include "p4ap_offsets.h"

#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <math.h>
#include <zlib.h>

#include "dispatch.h"
#include "host.h"
#include "ui_paint.h"
#include "p4ap_title_sprite.h"
#include "p4ap_logo_icon.h"

static int p4ap_title_visible;
static int p4_flow_title;
static int p4ap_title_suppressed;
static uint64_t p4ap_title_origin;
static char p4ap_goal_message[256];
static GuestFn p4ap_text_set_original;
static uint64_t p4ap_goal_ftext;
static uint64_t p4ap_title_ftext;
static uint64_t p4ap_client_ftext;
static uint64_t p4ap_mission_info_w[2];
static int p4ap_mission_card_visible;
static unsigned char p4ap_icon_sprite[P4AP_ICON_W * P4AP_ICON_H * 4];
static int p4ap_icon_ready;
static uint64_t p4_main;
static unsigned p4ap_title_tick;
static unsigned char p4ap_title_sprite[P4AP_SPRITE_W * P4AP_SPRITE_H * 4];
static int p4ap_sprite_ready;

static uint64_t p4_read64(uint64_t address);
static void p4ap_load_goal(void);

static int p4ap_title_intro_done;
static uint64_t p4ap_title_fade_origin;
static float p4ap_title_fade_alpha = 1.0f;

int p4ap_title_layout(int sw, int sh, int *x, int *y, int *w, int *h) {
    int title_visible = __atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED);
    int flow_title = __atomic_load_n(&p4_flow_title, __ATOMIC_RELAXED);
    int title_suppressed = __atomic_load_n(&p4ap_title_suppressed, __ATOMIC_RELAXED);
    uint64_t present = rt_presents();
    static uint64_t diagnostic_present;
    if (getenv("P4AP_UI_PROBE") && present >= diagnostic_present + 120) {
        rt_log("p4ap-ui: present %llu title %d flow %d suppressed %d origin %llu",
               (unsigned long long)present, title_visible, flow_title, title_suppressed,
               (unsigned long long)__atomic_load_n(&p4ap_title_origin, __ATOMIC_RELAXED));
        diagnostic_present = present;
    }
    if (sw <= 0 || sh <= 0) return 0;
    if (!title_visible || title_suppressed) {
        __atomic_store_n(&p4ap_title_fade_origin, 0, __ATOMIC_RELAXED);
        p4ap_title_fade_alpha = 1.0f;
        return 0;
    }
    int intro_done = __atomic_load_n(&p4ap_title_intro_done, __ATOMIC_RELAXED);
    if (flow_title) {
        __atomic_store_n(&p4ap_title_fade_origin, 0, __ATOMIC_RELAXED);
        p4ap_title_fade_alpha = 1.0f;
    } else {
        if (!intro_done) return 0;
        uint64_t fade_origin = __atomic_load_n(&p4ap_title_fade_origin, __ATOMIC_RELAXED);
        if (!fade_origin) {
            fade_origin = present;
            __atomic_store_n(&p4ap_title_fade_origin, fade_origin, __ATOMIC_RELAXED);
        }
        uint64_t elapsed = present - fade_origin;
        if (elapsed >= 15) {
            p4ap_title_fade_alpha = 0.0f;
            return 0;
        }
        float t = (float)elapsed / 15.0f;
        p4ap_title_fade_alpha = 1.0f - t * t * (3.0f - 2.0f * t);
    }
    uint64_t origin = __atomic_load_n(&p4ap_title_origin, __ATOMIC_RELAXED);
    if (!intro_done && present < origin + 96) return 0;
    uint64_t age = intro_done ? (150 + present) : (present - origin);
    if (!intro_done && age >= 150) {
        __atomic_store_n(&p4ap_title_intro_done, 1, __ATOMIC_RELAXED);
        intro_done = 1;
    }
    /* The game's title sequence fades PIKMIN in from left to right.
     * Its first letter appears about 96 presents after OnMenuTitle.
     * Once the intro has completed, keep the logo visible without re-hiding it. */
    p4ap_title_tick = (!intro_done && age < 150) ? (unsigned)age : 150 + (unsigned)((age - 150) / 3 % 80);
    *w = (int)(sh * 0.60f);
    if (*w > (int)(sw * 0.35f)) *w = (int)(sw * 0.35f);
    *h = *w * P4AP_SPRITE_H / P4AP_SPRITE_W;
    if (!*w || !*h) return 0;
    *x = (int)(sw * 0.725f) - *w / 2;
    if (*x < 0 || *x + *w > sw) return 0;
    *y = (int)(sh * 0.268f);
    return 1;
}

void p4ap_title_paint(uint8_t *pixels, int w, int h, int bgra) {
    static int paint_reported;
    static unsigned paint_tick_reported = UINT32_MAX;
    int report = pixels && getenv("P4AP_UI_PROBE") && !paint_reported;
    if (report) {
        paint_reported = 1;
        rt_log("p4ap-ui: paint started %dx%d tick %u bgra %d", w, h, p4ap_title_tick, bgra);
    }
    /* Include the animation tick and fade-out alpha in the panel cache's painting signature. */
    Canvas signature = {pixels, w, h, 1, bgra, w};
    ui_text_ex(&signature, (float)(p4ap_title_tick * 100u + (unsigned)(p4ap_title_fade_alpha * 99.0f)), 0, "", UI_BLACK, UI_FONT_BODY);
    if (!pixels) return;
    memset(pixels, 0, (size_t)w * h * 4);
    if (!p4ap_sprite_ready) {
        uLongf size = sizeof p4ap_title_sprite;
        int result = uncompress(p4ap_title_sprite, &size, p4ap_sprite_z, sizeof p4ap_sprite_z);
        if (result != Z_OK || size != sizeof p4ap_title_sprite) {
            if (report) rt_log("p4ap-ui: sprite decompress failed %d size %llu", result, (unsigned long long)size);
            return;
        }
        p4ap_sprite_ready = 1;
        if (report) rt_log("p4ap-ui: sprite decompressed %llu bytes", (unsigned long long)size);
    }
    /* Boundaries fall in the gaps between the eleven letters. The left and
     * right flowers belong to the first and last letters respectively. */
    static const int bounds[] = {0, 219, 281, 344, 413, 444, 504, 563, 618, 681, 748, 900};
    float opacity[11];
    for (int i = 0; i < 11; ++i) {
        float t = fminf(1, fmaxf(0, ((float)p4ap_title_tick - 96.0f - i * 3.4f) / 8.0f));
        opacity[i] = t * t * (3 - 2 * t) * p4ap_title_fade_alpha;
    }
    float phase = p4ap_title_tick >= 150 ? (float)(p4ap_title_tick - 150) / 80.0f : 0;
    float ratio_x = (float)P4AP_SPRITE_W / w, ratio_y = (float)P4AP_SPRITE_H / h;
    /* The glint crosses the lettering once per cycle, leaving a quiet pause. */
    float shine = phase < 0.27f ? -110.0f + phase / 0.27f * 1120.0f : -500.0f;
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        float sx = (x + 0.5f) * ratio_x - 0.5f;
        float sy = (y + 0.5f) * ratio_y - 0.5f;
        if (sx < 0 || sy < 0 || sx >= P4AP_SPRITE_W - 1 || sy >= P4AP_SPRITE_H - 1) continue;
        int letter = 0;
        while (letter < 10 && sx >= bounds[letter + 1]) ++letter;
        float fade = opacity[letter];
        if (fade <= 0) continue;
        int ix = (int)sx, iy = (int)sy;
        float fx = sx - ix, fy = sy - iy;
        const unsigned char *a = p4ap_title_sprite + (iy * P4AP_SPRITE_W + ix) * 4;
        const unsigned char *b = a + P4AP_SPRITE_W * 4;
        float v[4];
        for (int k = 0; k < 4; ++k)
            v[k] = ((a[k] * (1-fx) + a[4+k] * fx) * (1-fy) +
                    (b[k] * (1-fx) + b[4+k] * fx) * fy) * fade;
        float glint = fmaxf(0.0f, 1.0f - fabsf(sx + sy * 0.7f - shine) / 24.0f) * 0.48f;
        for (int k = 0; k < 3; ++k) v[k] += (v[3] - v[k]) * glint;
        uint8_t *out = pixels + ((size_t)y * w + x) * 4;
        out[bgra ? 2 : 0] = (uint8_t)v[0];
        out[1] = (uint8_t)v[1];
        out[bgra ? 0 : 2] = (uint8_t)v[2];
        out[3] = (uint8_t)v[3];
    }
    if (report) {
        size_t visible = 0;
        for (size_t i = 3; i < (size_t)w * h * 4; i += 4) visible += pixels[i] != 0;
        rt_log("p4ap-ui: painted %llu visible pixels", (unsigned long long)visible);
    }
    if (getenv("P4AP_UI_PROBE") && p4ap_title_tick >= 120 && p4ap_title_tick % 30 == 0 &&
        paint_tick_reported != p4ap_title_tick) {
        size_t visible = 0;
        for (size_t i = 3; i < (size_t)w * h * 4; i += 4) visible += pixels[i] != 0;
        rt_log("p4ap-ui: repaint tick %u visible pixels %llu", p4ap_title_tick, (unsigned long long)visible);
        paint_tick_reported = p4ap_title_tick;
    }
    /* Small four-point glints bloom around the flowers at different times. */
    const float stars[][3] = {{64, 39, 0.0f}, {809, 46, 0.36f}, {360, 28, 0.71f}};
    for (unsigned i = 0; i < sizeof stars / sizeof stars[0]; ++i) {
        float pulse = fmaxf(0, cosf((phase - stars[i][2]) * 6.2831853f));
        pulse = p4ap_title_tick >= 150 ? powf(pulse, 12) : 0;
        if (pulse < 0.015f) continue;
        float inv = 1.0f / ratio_x;
        float ox = (stars[i][0] + 0.5f) / ratio_x - 0.5f;
        float oy = (stars[i][1] + 0.5f) / ratio_y - 0.5f;
        float radius = (7.0f + 9.0f * pulse) * inv;
        int left = (int)fmaxf(0, ox - radius), right = (int)fminf(w - 1, ox + radius);
        int top = (int)fmaxf(0, oy - radius), bottom = (int)fminf(h - 1, oy + radius);
        for (int y = top; y <= bottom; ++y) for (int x = left; x <= right; ++x) {
            float dx = fabsf(x - ox) / radius, dy = fabsf(y - oy) / radius;
            float star = 1.0f - sqrtf(dx) - sqrtf(dy);
            if (star <= 0) continue;
            float alpha = fminf(1, star * 5) * pulse;
            uint8_t *out = pixels + ((size_t)y * w + x) * 4;
            for (int k = 0; k < 4; ++k) out[k] = (uint8_t)(out[k] * (1-alpha) + 255 * alpha);
        }
    }
}

int p4ap_icon_layout(int sw, int sh, int *x, int *y, int *w, int *h) {
    (void)sw; (void)sh; (void)x; (void)y; (void)w; (void)h;
    /* Disabled: mission.pak now bakes Goal: Archipelago, Archipelago and the
     * goal text natively before frame 0. Keeping a floating overlay icon
     * caused it to stay stuck on screen after closing the card. */
    return 0;
}

/* Native Pikmin 4-style ("¡Diario actualizado!") toast banner for received AP items.
 * Rendered purely via gfx_present.c's safe overlay panel — zero Unreal calls. */
#define P4AP_TOAST_MAX 4
#define P4AP_TOAST_LIFE_MS 3500u /* exactly 3.5s regardless of framerate */
#define P4AP_TOAST_FADE_IN_MS 220u
#define P4AP_TOAST_FADE_OUT_MS 420u
#define P4AP_TOAST_PW 118
#define P4AP_TOAST_PH 24

typedef struct {
    int flags;
    char item[52];
    char sender[36];
    uint64_t born_ms;
} P4APToast;

static P4APToast p4ap_toasts[P4AP_TOAST_MAX];
static int p4ap_toast_count;
static int64_t p4ap_toast_cursor = -1;
static uint64_t p4ap_toast_last_poll;
static float p4ap_toast_scale = 1.0f;
static uint64_t p4ap_toast_now_ms;

#ifdef _WIN32
#include <windows.h>
#include <mmsystem.h>
static uint64_t p4ap_now_ms(void) { return (uint64_t)GetTickCount64(); }
#else
#include <time.h>
static uint64_t p4ap_now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
}
#endif

static double p4ap_note_tone(double t, double freq, double decay, double attack, double h2, double h3) {
    if (t < 0.0) return 0.0;
    double env = (t < attack) ? (t / attack) : exp(-(t - attack) * decay);
    return env * (sin(2.0 * 3.14159265358979 * freq * t)
                  + h2 * sin(2.0 * 3.14159265358979 * freq * 2.0 * t) * exp(-t * decay * 1.4)
                  + h3 * sin(2.0 * 3.14159265358979 * freq * 3.0 * t) * exp(-t * decay * 2.0));
}

static void p4ap_write_wav_header(uint8_t *w, uint32_t sr, uint32_t samples) {
    uint32_t data_sz = samples * 2u;
    uint32_t file_sz = 36u + data_sz;
    uint32_t fmt_sz = 16u, byte_rate = sr * 2u;
    uint16_t pcm = 1u, ch = 1u, align = 2u, bits = 16u;
    memcpy(w, "RIFF", 4);
    memcpy(w + 4, &file_sz, 4);
    memcpy(w + 8, "WAVEfmt ", 8);
    memcpy(w + 16, &fmt_sz, 4);
    memcpy(w + 20, &pcm, 2);
    memcpy(w + 22, &ch, 2);
    memcpy(w + 24, &sr, 4);
    memcpy(w + 28, &byte_rate, 4);
    memcpy(w + 32, &align, 2);
    memcpy(w + 34, &bits, 2);
    memcpy(w + 36, "data", 4);
    memcpy(w + 40, &data_sz, 4);
}

static double p4ap_drop_tone(double dt, double f0) {
    if (dt < 0.0) return 0.0;
    double f = f0 * (1.0 + 0.25 * exp(-dt * 42.0));
    double env = (dt < 0.006) ? (dt / 0.006) : exp(-(dt - 0.006) * 13.0);
    return env * sin(2.0 * 3.14159265358979 * f * dt);
}

static void p4ap_play_toast_chime(int flags) {
#ifdef _WIN32
    enum { SR = 22050, MAX_SAMPLES = 12127, NUM_SOUNDS = 10 };
    static uint8_t wavs[NUM_SOUNDS][44 + MAX_SAMPLES * 2];
    static int init_done;
    static unsigned rng = 0x504B4D4Eu;
    static int last_pick = -1;
    static ULONGLONG last_play_ms = 0;
    (void)flags;
    ULONGLONG now_ms = GetTickCount64();
    if (last_play_ms != 0 && (now_ms - last_play_ms) < 1200u) return;
    last_play_ms = now_ms;
    if (!init_done) {
        init_done = 1;
        /* 0: Warm wooden marimba (F4 -> A4 -> C5) */
        {
            uint32_t n = (uint32_t)(SR * 0.45);
            p4ap_write_wav_header(wavs[0], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5800.0 * (0.55 * p4ap_note_tone(t, 349.23, 12.0, 0.006, 0.10, 0.02)
                                     + 0.55 * p4ap_note_tone(t - 0.065, 440.00, 11.0, 0.006, 0.10, 0.02)
                                     + 0.65 * p4ap_note_tone(t - 0.130, 523.25, 8.5, 0.006, 0.12, 0.02));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[0] + 44 + i * 2, &v, 2);
            }
        }
        /* 1: Gentle leaf pluck / soft bubble pop (G4 gliding up to D5) */
        {
            uint32_t n = (uint32_t)(SR * 0.38);
            double phase = 0.0;
            p4ap_write_wav_header(wavs[1], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double f = 392.0 + (587.33 - 392.0) * (1.0 - exp(-t * 28.0));
                phase += 2.0 * 3.14159265358979 * f / SR;
                double env = (t < 0.012) ? (t / 0.012) : exp(-(t - 0.012) * 10.0);
                double tail = 0.32 * p4ap_note_tone(t - 0.075, 783.99, 9.0, 0.010, 0.08, 0.0);
                double s = 5600.0 * (0.72 * env * sin(phase) + tail);
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[1] + 44 + i * 2, &v, 2);
            }
        }
        /* 2: Sunlit harp arpeggio (C5 -> E5 -> G5 -> B5) */
        {
            uint32_t n = (uint32_t)(SR * 0.52);
            p4ap_write_wav_header(wavs[2], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5000.0 * (0.42 * p4ap_note_tone(t, 523.25, 6.5, 0.010, 0.15, 0.04)
                                     + 0.42 * p4ap_note_tone(t - 0.055, 659.25, 6.2, 0.010, 0.14, 0.03)
                                     + 0.44 * p4ap_note_tone(t - 0.110, 783.99, 5.8, 0.010, 0.12, 0.02)
                                     + 0.40 * p4ap_note_tone(t - 0.165, 987.77, 5.2, 0.012, 0.10, 0.0));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[2] + 44 + i * 2, &v, 2);
            }
        }
        /* 3: Cozy wooden kalimba (D5 -> F#5 -> A5) */
        {
            uint32_t n = (uint32_t)(SR * 0.48);
            p4ap_write_wav_header(wavs[3], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5600.0 * (0.50 * p4ap_note_tone(t, 587.33, 9.0, 0.005, 0.22, 0.04)
                                     + 0.45 * p4ap_note_tone(t - 0.048, 739.99, 8.2, 0.005, 0.18, 0.03)
                                     + 0.52 * p4ap_note_tone(t - 0.115, 880.00, 6.5, 0.006, 0.14, 0.02));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[3] + 44 + i * 2, &v, 2);
            }
        }
        /* 4: Soft dewdrop pad swell (G4 + D5 + B5) */
        {
            uint32_t n = MAX_SAMPLES;
            p4ap_write_wav_header(wavs[4], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5200.0 * (0.38 * p4ap_note_tone(t, 392.00, 5.2, 0.035, 0.06, 0.0)
                                     + 0.36 * p4ap_note_tone(t - 0.040, 587.33, 5.0, 0.035, 0.05, 0.0)
                                     + 0.42 * p4ap_note_tone(t - 0.085, 987.77, 4.6, 0.040, 0.05, 0.0));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[4] + 44 + i * 2, &v, 2);
            }
        }
        /* 5: Soft flute/whistle chirp (A4 -> E5) */
        {
            uint32_t n = (uint32_t)(SR * 0.42);
            double ph = 0.0;
            p4ap_write_wav_header(wavs[5], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double u = t / 0.16;
                if (u > 1.0) u = 1.0;
                double f = 440.0 + 219.0 * sin(u * 3.14159265358979 * 0.5);
                ph += 2.0 * 3.14159265358979 * f / SR;
                double env = (t < 0.025) ? (t / 0.025) : exp(-(t - 0.025) * 7.8);
                double s = 4800.0 * env * (sin(ph) + 0.08 * sin(2.0 * ph));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[5] + 44 + i * 2, &v, 2);
            }
        }
        /* 6: Cute double wooden block/mallet (E5 -> A5) */
        {
            uint32_t n = (uint32_t)(SR * 0.36);
            p4ap_write_wav_header(wavs[6], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5800.0 * (0.60 * p4ap_note_tone(t, 659.25, 18.0, 0.004, 0.14, 0.04)
                                     + 0.65 * p4ap_note_tone(t - 0.075, 880.00, 14.0, 0.004, 0.12, 0.03));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[6] + 44 + i * 2, &v, 2);
            }
        }
        /* 7: Delicate bellflower chord (A4 + E5 + C#6) */
        {
            uint32_t n = MAX_SAMPLES;
            p4ap_write_wav_header(wavs[7], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 4600.0 * (0.45 * p4ap_note_tone(t, 440.00, 5.2, 0.015, 0.10, 0.03)
                                     + 0.42 * p4ap_note_tone(t - 0.045, 659.25, 4.9, 0.015, 0.09, 0.02)
                                     + 0.35 * p4ap_note_tone(t - 0.095, 1108.73, 4.5, 0.018, 0.06, 0.0));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[7] + 44 + i * 2, &v, 2);
            }
        }
        /* 8: Tumbling raindrop plinks (B4 -> F#5 -> E5) */
        {
            uint32_t n = (uint32_t)(SR * 0.46);
            p4ap_write_wav_header(wavs[8], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 5500.0 * (0.50 * p4ap_drop_tone(t, 493.88)
                                     + 0.52 * p4ap_drop_tone(t - 0.085, 739.99)
                                     + 0.44 * p4ap_drop_tone(t - 0.170, 659.25));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[8] + 44 + i * 2, &v, 2);
            }
        }
        /* 9: Dreamy celesta music box (G5 -> B5 -> D6 -> A5) */
        {
            uint32_t n = (uint32_t)(SR * 0.54);
            p4ap_write_wav_header(wavs[9], SR, n);
            for (uint32_t i = 0; i < n; ++i) {
                double t = (double)i / SR;
                double s = 4800.0 * (0.38 * p4ap_note_tone(t, 783.99, 7.5, 0.006, 0.18, 0.04)
                                     + 0.38 * p4ap_note_tone(t - 0.060, 987.77, 7.0, 0.006, 0.15, 0.03)
                                     + 0.34 * p4ap_note_tone(t - 0.120, 1174.66, 6.2, 0.006, 0.12, 0.02)
                                     + 0.40 * p4ap_note_tone(t - 0.190, 880.00, 5.4, 0.008, 0.10, 0.0));
                int16_t v = (int16_t)(s > 32767 ? 32767 : (s < -32768 ? -32768 : s));
                memcpy(wavs[9] + 44 + i * 2, &v, 2);
            }
        }
        rng ^= (unsigned)GetTickCount();
    }
    /* Pick a random sound, avoiding repeating the previous one back-to-back. */
    rng = rng * 1664525u + 1013904223u;
    int pick = (int)((rng >> 16) % (unsigned)NUM_SOUNDS);
    if (pick == last_pick) pick = (pick + 1 + (int)((rng >> 24) % (unsigned)(NUM_SOUNDS - 1))) % NUM_SOUNDS;
    last_pick = pick;
    PlaySoundA((LPCSTR)wavs[pick], NULL, SND_MEMORY | SND_ASYNC | SND_NODEFAULT);
#else
    (void)flags;
#endif
}

#ifndef _WIN32
#include <sys/stat.h>
#endif

static int p4ap_file_sig(const char *path, uint64_t *mtime, uint64_t *size) {
#ifdef _WIN32
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &data)) return 0;
    *mtime = ((uint64_t)data.ftLastWriteTime.dwHighDateTime << 32) | (uint64_t)data.ftLastWriteTime.dwLowDateTime;
    *size = ((uint64_t)data.nFileSizeHigh << 32) | (uint64_t)data.nFileSizeLow;
    return 1;
#else
    struct stat st;
    if (stat(path, &st) != 0) return 0;
    *mtime = (uint64_t)st.st_mtime;
    *size = (uint64_t)st.st_size;
    return 1;
#endif
}

static void p4ap_toast_poll(uint64_t present) {
    static uint64_t last_mtime, last_size;
    static int have_sig;
    if (present < p4ap_toast_last_poll + 15u) return;
    p4ap_toast_last_poll = present;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !*dir) return;
    char path[4096], line[256];
    int n = snprintf(path, sizeof path, "%s/notifications.native", dir);
    if (n <= 0 || (size_t)n >= sizeof path) return;
    uint64_t mtime = 0, size = 0;
    if (!p4ap_file_sig(path, &mtime, &size)) return;
    if (have_sig && mtime == last_mtime && size == last_size) return;
    have_sig = 1;
    last_mtime = mtime;
    last_size = size;
    FILE *f = fopen(path, "rb");
    if (!f) return;
    if (!fgets(line, sizeof line, f) || strncmp(line, "P4NT1", 5) != 0) {
        fclose(f);
        return;
    }
    int initial_sync = (p4ap_toast_cursor < 0);
    int64_t max_seen = p4ap_toast_cursor;
    int pushed = 0, last_flags = 0;
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\r\n")] = 0;
        char *p1 = strchr(line, '|');
        if (!p1) continue;
        *p1++ = 0;
        char *p2 = strchr(p1, '|');
        if (!p2) continue;
        *p2++ = 0;
        char *p3 = strchr(p2, '|');
        if (!p3) continue;
        *p3++ = 0;
        int64_t idx = strtoll(line, NULL, 10);
        int flags = (int)strtol(p1, NULL, 10);
        if (idx > max_seen) max_seen = idx;
        if (initial_sync || idx <= p4ap_toast_cursor) continue;
        if (p4ap_toast_count >= P4AP_TOAST_MAX) {
            memmove(&p4ap_toasts[0], &p4ap_toasts[1], (P4AP_TOAST_MAX - 1) * sizeof(P4APToast));
            p4ap_toast_count = P4AP_TOAST_MAX - 1;
        }
        P4APToast *t = &p4ap_toasts[p4ap_toast_count++];
        t->flags = flags;
        strncpy(t->item, p2, sizeof t->item - 1);
        t->item[sizeof t->item - 1] = 0;
        strncpy(t->sender, p3, sizeof t->sender - 1);
        t->sender[sizeof t->sender - 1] = 0;
        t->born_ms = p4ap_now_ms();
        pushed = 1;
        last_flags = flags;
    }
    fclose(f);
    p4ap_toast_cursor = max_seen;
    if (pushed) p4ap_play_toast_chime(last_flags);
}

int p4ap_toast_layout(int sw, int sh, int *x, int *y, int *w, int *h) {
    if (sw <= 0 || sh <= 0) return 0;
    uint64_t present = rt_presents();
    uint64_t now_ms = p4ap_now_ms();
    p4ap_toast_now_ms = now_ms;
    p4ap_toast_poll(present);
    /* Drop expired banners. */
    int keep = 0;
    for (int i = 0; i < p4ap_toast_count; ++i) {
        if (now_ms >= p4ap_toasts[i].born_ms && (now_ms - p4ap_toasts[i].born_ms) < P4AP_TOAST_LIFE_MS) {
            if (keep != i) p4ap_toasts[keep] = p4ap_toasts[i];
            ++keep;
        }
    }
    p4ap_toast_count = keep;
    if (!p4ap_toast_count) return 0;
    int pw = P4AP_TOAST_PW;
    int ph = P4AP_TOAST_PH * p4ap_toast_count;
    float sc = ui_panel_size(pw, ph, sw, sh, w, h);
    if (sc <= 0.0f) return 0;
    p4ap_toast_scale = sc;
    *x = sw - *w;
    *y = (int)(sh * 0.245f);
    if (*x < 0 || *y + *h > sh) return 0;
    return 1;
}

void p4ap_toast_paint(uint8_t *pixels, int w, int h, int bgra) {
    if (w <= 0 || h <= 0 || !p4ap_toast_count) return;
    uint64_t now_ms = p4ap_toast_now_ms;
    Canvas cv = {pixels, w, h, p4ap_toast_scale, bgra, P4AP_TOAST_PW};
    if (!pixels) {
        /* Signature includes active toast count, text, and ~30Hz anim step. */
        ui_text_ex(&cv, (float)(now_ms / 33u), 0, p4ap_toasts[p4ap_toast_count - 1].item, UI_WHITE, UI_FONT_SMALL);
        ui_text_ex(&cv, (float)p4ap_toast_count, 0, p4ap_toasts[0].item, UI_WHITE, UI_FONT_SMALL);
        return;
    }
    memset(pixels, 0, (size_t)w * (size_t)h * 4u);
    int row_h = h / p4ap_toast_count;
    if (row_h <= 0) return;
    for (int i = 0; i < p4ap_toast_count; ++i) {
        const P4APToast *t = &p4ap_toasts[i];
        uint64_t age = now_ms >= t->born_ms ? (now_ms - t->born_ms) : 0u;
        float alpha = 1.0f;
        if (age < P4AP_TOAST_FADE_IN_MS) {
            float u = (float)age / (float)P4AP_TOAST_FADE_IN_MS;
            alpha = u * u * (3.0f - 2.0f * u);
        } else if (age > P4AP_TOAST_LIFE_MS - P4AP_TOAST_FADE_OUT_MS) {
            float u = (float)(P4AP_TOAST_LIFE_MS - age) / (float)P4AP_TOAST_FADE_OUT_MS;
            alpha = u > 0.0f ? u * u * (3.0f - 2.0f * u) : 0.0f;
        }
        if (alpha <= 0.01f) continue;
        int slide = (age < P4AP_TOAST_FADE_IN_MS) ? (int)((1.0f - alpha) * (float)(w / 5)) : 0;
        int y0 = i * row_h + 2;
        int y1 = (i + 1) * row_h - 3;
        if (y1 <= y0) continue;
        /* Accent color: progression = lime/gold, useful = cyan, filler = slate. */
        uint8_t br = 148, bg = 163, bb = 184;
        Rgb title_col = {226, 232, 240};
        if (t->flags & 1) {
            br = 167; bg = 224; bb = 90;
            title_col = (Rgb){255, 224, 130};
        } else if (t->flags & 2) {
            br = 53; bg = 208; bb = 255;
            title_col = (Rgb){139, 233, 253};
        }
        int bar_w = (int)(p4ap_toast_scale * 1.4f);
        if (bar_w < 3) bar_w = 3;
        for (int yy = y0; yy < y1; ++yy) {
            uint8_t *row = pixels + (size_t)yy * (size_t)w * 4u;
            /* Soft top/bottom feathered edges + subtle rarity hairline trim. */
            float edge_a = 1.0f;
            if (yy == y0 || yy == y1 - 1) edge_a = 0.55f;
            int is_trim = (yy == y0 + 1 || yy == y1 - 2);
            for (int xx = slide; xx < w; ++xx) {
                float grad = (float)(xx - slide) / (float)(w - slide > 0 ? w - slide : 1);
                /* Smooth Pikmin 4 translucent deep-teal gradient fading out to the left. */
                float a = grad < 0.08f ? 0.0f : ((grad - 0.08f) / 0.92f);
                if (a > 1.0f) a = 1.0f;
                float px_a = a * 0.88f * alpha * edge_a;
                uint8_t r = 12, g = 58, b = 86;
                if (is_trim && grad > 0.25f) {
                    r = (uint8_t)((int)r + ((int)br - (int)r) / 2);
                    g = (uint8_t)((int)g + ((int)bg - (int)g) / 2);
                    b = (uint8_t)((int)b + ((int)bb - (int)b) / 2);
                    px_a = a * 0.72f * alpha;
                }
                if (xx >= w - bar_w) {
                    px_a = 0.98f * alpha * edge_a;
                    r = br; g = bg; b = bb;
                }
                uint8_t *out = row + (size_t)xx * 4u;
                out[bgra ? 2 : 0] = (uint8_t)((float)r * px_a);
                out[1] = (uint8_t)((float)g * px_a);
                out[bgra ? 0 : 2] = (uint8_t)((float)b * px_a);
                out[3] = (uint8_t)(255.0f * px_a);
            }
        }
        char line1[80], line2[64];
        const char *p4_lang = getenv("P4AP_LANG");
        int is_es = p4_lang && (p4_lang[0] == 'e' || p4_lang[0] == 'E') && (p4_lang[1] == 's' || p4_lang[1] == 'S');
        snprintf(line1, sizeof line1, "%s", t->item);
        if (t->sender[0])
            snprintf(line2, sizeof line2, is_es ? "Enviado por %s" : "Sent by %s", t->sender);
        else
            snprintf(line2, sizeof line2, is_es ? "Encontrado en tu partida" : "Found in your world");
        float base_y = (float)(i * P4AP_TOAST_PH) + 4.5f;
        float x_shift = (float)slide / p4ap_toast_scale;
        float w1 = ui_text_wf(line1, UI_FONT_SMALL_BOLD);
        float w2 = ui_text_wf(line2, UI_FONT_SMALL);
        float right = (float)P4AP_TOAST_PW - 5.0f + x_shift;
        if (alpha > 0.25f) {
            /* Subtle drop shadow so item titles remain crisp over grass or snow. */
            Rgb shadow = {4, 14, 22};
            ui_text_ex(&cv, right - w1 + 0.6f, base_y + 0.6f, line1, shadow, UI_FONT_SMALL_BOLD);
            ui_text_ex(&cv, right - w1, base_y, line1, title_col, UI_FONT_SMALL_BOLD);
            ui_text_ex(&cv, right - w2 + 0.5f, base_y + 9.0f, line2, shadow, UI_FONT_SMALL);
            ui_text_ex(&cv, right - w2, base_y + 8.5f, line2, (Rgb){226, 245, 255}, UI_FONT_SMALL);
        }
    }
}

void p4ap_icon_paint(uint8_t *pixels, int w, int h, int bgra) {
    if (!pixels || w <= 0 || h <= 0) return;
    memset(pixels, 0, (size_t)w * h * 4);
    if (!p4ap_icon_ready) {
        uLongf size = sizeof p4ap_icon_sprite;
        if (uncompress(p4ap_icon_sprite, &size, p4ap_icon_z, sizeof p4ap_icon_z) != Z_OK ||
            size != sizeof p4ap_icon_sprite) return;
        p4ap_icon_ready = 1;
    }
    float rx = (float)P4AP_ICON_W / w, ry = (float)P4AP_ICON_H / h;
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        float sx = (x + 0.5f) * rx - 0.5f;
        float sy = (y + 0.5f) * ry - 0.5f;
        if (sx < 0 || sy < 0 || sx >= P4AP_ICON_W - 1 || sy >= P4AP_ICON_H - 1) continue;
        int ix = (int)sx, iy = (int)sy;
        float fx = sx - ix, fy = sy - iy;
        const unsigned char *a = p4ap_icon_sprite + (iy * P4AP_ICON_W + ix) * 4;
        const unsigned char *b = a + P4AP_ICON_W * 4;
        uint8_t *out = pixels + ((size_t)y * w + x) * 4;
        float alpha = ((a[3] * (1 - fx) + a[7] * fx) * (1 - fy) +
                       (b[3] * (1 - fx) + b[7] * fx) * fy) / 255.0f;
        for (int k = 0; k < 3; ++k) {
            float c = ((a[k] * (1 - fx) + a[4 + k] * fx) * (1 - fy) +
                       (b[k] * (1 - fx) + b[4 + k] * fx) * fy) * alpha;
            out[bgra && k == 0 ? 2 : bgra && k == 2 ? 0 : k] = (uint8_t)c;
        }
        out[3] = (uint8_t)(alpha * 255.0f);
    }
}

void p4ap_observe_boot(unsigned state) {
    static unsigned calls;
    static int title_seen, published;
    const char *directory;
    char session[4096] = {0};
    size_t count = 0;
    const int64_t location = 0x504B4100;
    int read_ok;

    int title = state == 0x1a || state == 0x1b;
    if (state == 0x1a) title_seen = 1;
    if (title_seen && !p4ap_goal_message[0]) p4ap_load_goal();
    if (title && !__atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED) &&
        !__atomic_load_n(&p4ap_title_intro_done, __ATOMIC_RELAXED))
        __atomic_store_n(&p4ap_title_origin, rt_presents(), __ATOMIC_RELAXED);
    __atomic_store_n(&p4ap_title_visible, title, __ATOMIC_RELAXED);
    if (published) return;
    if (!title_seen || (++calls % 60) != 0) return;
    directory = getenv("P4AP_BRIDGE_DIR");
    if (!directory || !*directory) return;
    read_ok = p4ap_read_items(directory, session, sizeof session, NULL, 0, &count);
    /* A nonempty inventory exceeds the zero capacity, but still supplies the session. */
    if ((!read_ok && !count) || !session[0]) return;
    {
        const char *journal = getenv("P4AP_JOURNAL_DIR");
        if (journal && *journal)
            published = p4ap_record_check(directory, journal, session, location, 0);
        else
            published = p4ap_publish_checks(directory, session, &location, 1, 0);
    }
}

/* Pikmin 4 v2.0.0. Layout and controller update follow Pluckomp's
 * runtime/debug_warp.c. Only activate camps in the dedicated AP profile.
 * This does not disable vanilla story unlocks or apply cave/story items. */
#define P4_SAVE_AT 0x1f8u
#define P4_MAX_TREASURE_ITEMS 512

typedef struct {
    int64_t item_id;
    char code[48];
    int32_t sparklium;
    uint32_t fname_index;
    int fname_resolved;
} P4TreasureMap;

static GuestFn p4_give_treasure_original;
static GuestFn p4_give_creature_original;
static int p4ap_give_treasure_active;
static P4TreasureMap p4_treasure_map[P4_MAX_TREASURE_ITEMS];
static size_t p4_treasure_map_count;
static int p4_treasure_map_loaded;
static int64_t p4_last_granted_idx = -1;
static char p4_last_granted_session[4096];
#define P4_CAMPS_AT 0xb00u
#define P4_CAMP_SIZE 0x28u
#define P4_ITEM_LIMIT 8192

static GuestFn p4_tick_original;
static char p4_session[4096];
static P4APItem p4_items[P4_ITEM_LIMIT];
static int p4_name(uint32_t index, char *out, size_t capacity);

static int p4ap_file_sig(const char *path, uint64_t *mtime, uint64_t *size);

static int p4ap_read_items_cached(const char *directory, char *session, size_t session_capacity,
                                  P4APItem *items, size_t capacity, size_t *count) {
    static volatile int lock;
    static int have_cache;
    static uint64_t cached_mtime, cached_size;
    static char cached_dir[4096];
    static char cached_session[4096];
    static P4APItem cached_items[P4_ITEM_LIMIT];
    static size_t cached_count;
    char path[4096];
    uint64_t mtime = 0, size = 0;
    if (!directory || !session || !session_capacity || !count || (capacity && !items)) return 0;
    if (__atomic_test_and_set(&lock, __ATOMIC_ACQUIRE))
        return p4ap_read_items(directory, session, session_capacity, items, capacity, count);
    int n = snprintf(path, sizeof path, "%s/items.native", directory);
    if (n <= 0 || (size_t)n >= sizeof path || !p4ap_file_sig(path, &mtime, &size)) {
        __atomic_clear(&lock, __ATOMIC_RELEASE);
        return 0;
    }
    if (!have_cache || mtime != cached_mtime || size != cached_size || strcmp(cached_dir, directory) != 0) {
        char tmp_session[sizeof cached_session] = {0};
        size_t tmp_count = 0;
        int ok = p4ap_read_items(directory, tmp_session, sizeof tmp_session,
                                 cached_items, P4_ITEM_LIMIT, &tmp_count);
        if (!ok && !tmp_count) {
            __atomic_clear(&lock, __ATOMIC_RELEASE);
            return 0;
        }
        strncpy(cached_dir, directory, sizeof cached_dir - 1);
        cached_dir[sizeof cached_dir - 1] = 0;
        memcpy(cached_session, tmp_session, sizeof cached_session);
        cached_count = tmp_count <= P4_ITEM_LIMIT ? tmp_count : P4_ITEM_LIMIT;
        cached_mtime = mtime;
        cached_size = size;
        have_cache = ok ? 1 : 0;
        if (!ok) {
            size_t slen = strlen(tmp_session);
            if (slen < session_capacity) memcpy(session, tmp_session, slen + 1);
            else session[0] = 0;
            *count = tmp_count;
            __atomic_clear(&lock, __ATOMIC_RELEASE);
            return 0;
        }
    }
    size_t slen = strlen(cached_session);
    int ok = (slen < session_capacity) && (cached_count <= capacity);
    if (slen < session_capacity) memcpy(session, cached_session, slen + 1);
    else session[0] = 0;
    if (items && capacity) {
        size_t copy_n = cached_count < capacity ? cached_count : capacity;
        if (copy_n) memcpy(items, cached_items, copy_n * sizeof(P4APItem));
    }
    *count = cached_count;
    __atomic_clear(&lock, __ATOMIC_RELEASE);
    return ok;
}

static uint64_t p4_read64(uint64_t address) {
    return *(const uint64_t *)(uintptr_t)address;
}

/* Native mission text hooks (see p4ap_offsets.h for v2.0.0 / v2.0.1 addresses). */

static int p4ap_ftext_display(Cpu *c, uint64_t text, char *out, size_t capacity) {
    uint64_t x[9];
    __uint128_t v[8];
    if (!text || !mem_guest_readable(text, 0x18) || !capacity) return 0;
    uint64_t data = p4_read64(text);
    if (!data || !mem_guest_readable(data, 0x20)) return 0;
    uint64_t vtable = p4_read64(data);
    if (!vtable || !mem_guest_readable(vtable, 0x20)) return 0;
    uint64_t get_display = p4_read64(vtable + 0x18);
    if (!get_display || !rt_dispatch_lookup(get_display)) return 0;
    memcpy(x, c->x, sizeof x);
    memcpy(v, c->v, sizeof v);
    uint64_t string = rt_call(c, get_display, 1, data);
    int ok = 0;
    if (mem_guest_readable(string, 16)) {
        uint64_t chars = p4_read64(string);
        int32_t count = *(const int32_t *)(uintptr_t)(string + 8);
        if (count > 0 && count < 2048 && mem_guest_readable(chars, (uint64_t)count * 2)) {
            size_t n = 0;
            const uint16_t *wide = (const uint16_t *)(uintptr_t)chars;
            for (int i = 0; i < count - 1 && n + 4 < capacity; ++i) {
                uint32_t cp = wide[i];
                if (cp < 0x80) out[n++] = (char)cp;
                else if (cp < 0x800) out[n++] = (char)(0xc0 | cp >> 6), out[n++] = (char)(0x80 | (cp & 0x3f));
                else out[n++] = (char)(0xe0 | cp >> 12), out[n++] = (char)(0x80 | (cp >> 6 & 0x3f)),
                     out[n++] = (char)(0x80 | (cp & 0x3f));
            }
            out[n] = 0;
            ok = 1;
        }
    }
    memcpy(c->x, x, sizeof x);
    memcpy(c->v, v, sizeof v);
    return ok;
}

static uint64_t p4ap_make_ftext(Cpu *c, const char *utf8, uint64_t *cache) {
    if (*cache) return *cache;
    uint64_t x[9];
    __uint128_t v[8];
    memcpy(x, c->x, sizeof x);
    memcpy(v, c->v, sizeof v);
    size_t len = strlen(utf8), count = 0;
    uint16_t wide[256];
    for (size_t i = 0; i < len && count < 254;) {
        uint8_t b = (uint8_t)utf8[i];
        uint32_t cp = b;
        int bytes = b < 0x80 ? 1 : b < 0xe0 ? 2 : b < 0xf0 ? 3 : 4;
        if (bytes > 1) cp = b & (0xffu >> (bytes + 1));
        for (int j = 1; j < bytes && i + j < len; ++j) cp = cp << 6 | ((uint8_t)utf8[i + j] & 0x3f);
        wide[count++] = cp < 0x10000 ? (uint16_t)cp : (uint16_t)'?';
        i += bytes;
    }
    wide[count++] = 0;
    uint64_t allocator = p4_read64(p4_main + P4_GMALLOC);
    uint64_t alloc_fn = allocator && mem_guest_readable(allocator, 0x20) ? p4_read64(p4_read64(allocator) + 0x18) : 0;
    uint64_t string_data = alloc_fn ? rt_call(c, alloc_fn, 3, allocator, count * 2, 16) : 0;
    uint64_t *string = mem_kernel_alloc(16, 16);
    uint64_t *ftext = mem_kernel_alloc(0x20, 16);
    if (!string_data || !string || !ftext || !mem_guest_readable(string_data, count * 2)) {
        memcpy(c->x, x, sizeof x);
        memcpy(c->v, v, sizeof v);
        return 0;
    }
    memcpy((void *)(uintptr_t)string_data, wide, count * 2);
    string[0] = string_data;
    string[1] = (uint64_t)count | (uint64_t)count << 32;
    c->x[8] = (uint64_t)(uintptr_t)ftext;
    rt_call(c, p4_main + P4_TEXT_FROM_STRING, 1, (uint64_t)(uintptr_t)string);
    memcpy(c->x, x, sizeof x);
    memcpy(c->v, v, sizeof v);
    *cache = (uint64_t)(uintptr_t)ftext;
    return *cache;
}

static uint64_t p4ap_make_goal_ftext(Cpu *c) {
    return p4ap_make_ftext(c, p4ap_goal_message, &p4ap_goal_ftext);
}

/* The AP client can finish writing this file after the game has left its
 * title state. Keep retrying until a non-empty goal is available. */
static void p4ap_load_goal(void) {
    if (p4ap_goal_message[0]) return;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !*dir) return;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/mission-goal.native", dir);
    if (n <= 0 || (size_t)n >= sizeof path) return;
    FILE *goal = fopen(path, "rb");
    if (!goal) return;
    size_t read = fread(p4ap_goal_message, 1, sizeof p4ap_goal_message - 1, goal);
    fclose(goal);
    p4ap_goal_message[read] = 0;
    while (read && (p4ap_goal_message[read - 1] == '\n' || p4ap_goal_message[read - 1] == '\r'))
        p4ap_goal_message[--read] = 0;
    if (!read) p4ap_goal_message[0] = 0;
}

static void p4ap_mission_log(const char *fmt, ...) {
    static unsigned count;
    if (count >= 64) return;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !*dir) return;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/mission-hook.log", dir);
    if (n <= 0 || (size_t)n >= sizeof path) return;
    FILE *file = fopen(path, count == 0 ? "wb" : "ab");
    if (!file) return;
    ++count;
    va_list args;
    va_start(args, fmt);
    vfprintf(file, fmt, args);
    va_end(args);
    fputc('\n', file);
    fclose(file);
}

static int p4ap_is_goal_text(const char *display) {
    if (!display || !display[0]) return 0;
    return strstr(display, "Objetivo AP:") != NULL ||
           strstr(display, "Completa el objetivo configurado") != NULL ||
           strstr(display, "Conecta con Archipelago") != NULL;
}

static int p4ap_is_first_mission_text(const char *display) {
    if (!display || !display[0] || !strstr(display, "Olimar")) return 0;
    if (strstr(display, "sufrió un accidente") || strstr(display, "sufrio un accidente")) return 1;
    if (strstr(display, "ha tenido un accidente")) return 1;
    if (strstr(display, "is shipwrecked on this unknown")) return 1;
    if (strstr(display, "planeta desconocido") && strstr(display, "Brigada")) return 1;
    return 0;
}

static int p4ap_object_class_name(uint64_t obj, char *out, size_t cap) {
    if (!obj || !cap || !mem_guest_readable(obj, 0x20)) return 0;
    uint64_t cls = p4_read64(obj + 0x10);
    if (!cls || !mem_guest_readable(cls, 0x20)) return 0;
    return p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18), out, cap);
}

static int p4ap_is_carrot_rich_text(uint64_t obj) {
    char cls_name[96];
    if (!p4ap_object_class_name(obj, cls_name, sizeof cls_name)) return 0;
    return !strcmp(cls_name, "CarrotRichTextBlock");
}

static void p4ap_maybe_replace_mission_text(Cpu *c, const char *tag) {
    static unsigned int probe_calls;
    static unsigned int replace_logs;
    static unsigned int miss_logs;
    uint64_t block = c->x[0], requested_text = c->x[1];
    char widget_name[96] = "?";
    char cls_name[96] = "?";
    if (block && mem_guest_readable(block + 0x18, 4))
        p4_name(*(const uint32_t *)(uintptr_t)(block + 0x18), widget_name, sizeof widget_name);
    if (block) p4ap_object_class_name(block, cls_name, sizeof cls_name);
    int probe = getenv("P4AP_UI_PROBE") != NULL;
    if (probe && probe_calls++ < 160) {
        rt_log("%s: widget=%s class=%s object=%llx ftext=%llx", tag, widget_name, cls_name,
               (unsigned long long)block, (unsigned long long)requested_text);
    }
    p4ap_load_goal();
    int emergency_widget = !strcmp(widget_name, "EmergencyMission") ||
                           !strcmp(widget_name, "F_EmergencyMission");
    int info_widget = strstr(widget_name, "InfoText") != NULL ||
                      strstr(widget_name, "Mission") != NULL ||
                      strstr(widget_name, "DialogText") != NULL;
    if (!requested_text) return;
    int match = emergency_widget;
    if (!match && info_widget) {
        char display[1024];
        if (p4ap_ftext_display(c, requested_text, display, sizeof display)) {
            if (p4ap_is_first_mission_text(display)) {
                match = 1;
            } else if (miss_logs++ < 24) {
                p4ap_mission_log("miss %s widget=%s class=%s text=%.200s", tag, widget_name, cls_name, display);
            }
            if (probe && (info_widget || !strcmp(widget_name, "F_MissionName_01")))
                rt_log("%s-display: widget=%s text=%s", tag, widget_name, display);
        } else if (miss_logs++ < 24) {
            p4ap_mission_log("unreadable %s widget=%s class=%s ftext=%llx", tag, widget_name, cls_name,
                             (unsigned long long)requested_text);
        }
    }
    if (match && p4ap_goal_message[0]) {
        uint64_t goal = p4ap_make_goal_ftext(c);
        if (goal) {
            c->x[0] = block;
            c->x[1] = goal;
            if (replace_logs++ < 16) {
                rt_log("p4ap: replaced first mission widget=%s with the Archipelago goal", widget_name);
                p4ap_mission_log("replaced %s widget=%s class=%s goal=%s", tag, widget_name, cls_name,
                                 p4ap_goal_message);
            }
        }
    }
}

static void p4ap_briefing_text_set(Cpu *c) {
    p4ap_maybe_replace_mission_text(c, "p4ap-text-call");
    __attribute__((musttail)) return p4ap_text_set_original(c);
}

static GuestFn p4ap_alt_text_set_original;

static void p4ap_alt_briefing_text_set(Cpu *c) {
    p4ap_maybe_replace_mission_text(c, "p4ap-text-alt-call");
    __attribute__((musttail)) return p4ap_alt_text_set_original(c);
}

static void p4ap_install_briefing_text(const RtLoaded *module) {
    if (!module || strcmp(module->name, "main") || module->size <= P4_TEXT_SET + 16 ||
        module->size <= P4_TEXT_FROM_STRING + 16 || module->size <= P4_GMALLOC + 8) return;
    p4_main = module->base;
    p4ap_text_set_original = rt_dispatch_lookup(p4_main + P4_TEXT_SET);
    if (!p4ap_text_set_original || !rt_dispatch_reroute(p4_main + P4_TEXT_SET, p4ap_briefing_text_set)) {
        rt_log("p4ap: could not hook native briefing text");
        return;
    }
    rt_log("p4ap: native briefing text hook installed");
    p4ap_alt_text_set_original = rt_dispatch_lookup(p4_main + P4_TEXT_SET_ALT);
    if (p4ap_alt_text_set_original && rt_dispatch_reroute(p4_main + P4_TEXT_SET_ALT, p4ap_alt_briefing_text_set))
        rt_log("p4ap: standard dialogue text probe installed");
}

/* Read-only layout diagnostics for the supported game build. Unreal may not
 * have created the player save yet. Never infer a check from these fields. */
static int p4_name(uint32_t index, char *out, size_t capacity) {
    uint64_t slot = p4_main + P4_FNAME_POOL + 0x28u + (uint64_t)(index >> 16) * 8;
    uint64_t block, entry;
    const uint8_t *bytes;
    unsigned header, length;
    if (!capacity || !mem_guest_readable(slot, 8)) return 0;
    block = p4_read64(slot);
    entry = block + (uint64_t)(index & 0xffff) * 2;
    if (!block || !mem_guest_readable(entry, 2)) return 0;
    bytes = (const uint8_t *)(uintptr_t)entry;
    header = bytes[0] | (unsigned)bytes[1] << 8;
    length = header >> 6;
    if ((header & 1) || !length || length >= capacity || !mem_guest_readable(entry + 2, length)) return 0;
    for (unsigned i = 0; i < length; ++i)
        if (bytes[i + 2] < 32 || bytes[i + 2] > 126) return 0;
    memcpy(out, bytes + 2, length);
    out[length] = 0;
    return 1;
}

static void p4ap_observe_save_layout(void) {
    static int recorded;
    const char *enabled = getenv("P4AP_SAVE_LAYOUT");
    const char *directory = getenv("P4AP_BRIDGE_DIR");
    uint64_t root, save, cls, field;
    char class_name[128], field_name[128], path[4096];
    FILE *file;
    int n, fields = 0;
    if (recorded || !enabled || strcmp(enabled, "1") || !directory) return;
    root = p4_read64(p4_main + P4_SAVE_ROOT);
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) return;
    save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, 0x20)) return;
    cls = p4_read64(save + 0x10);
    if (!cls || !mem_guest_readable(cls, 0x58) ||
        !p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18), class_name, sizeof class_name)) return;
    n = snprintf(path, sizeof path, "%s/save-layout.txt", directory);
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "wb"))) return;
    fprintf(file, "Player save class: %s\n", class_name);
    int dumped_ok = 1;
    for (unsigned depth = 0; cls && depth < 16; ++depth) {
        if (!mem_guest_readable(cls, 0x58)) break;
        if (!p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18), class_name, sizeof class_name)) break;
        fprintf(file, "[%s]\n", class_name);
        field = p4_read64(cls + 0x50);
        for (unsigned i = 0; field && i < 1024; ++i) {
            int32_t offset = -1, size = -1;
            uint64_t field_class, next = 0;
            char type_name[128] = "?";
            if (!mem_guest_readable(field, 0x58)) break;
            int got_name = 0;
            if (p4_name(*(const uint32_t *)(uintptr_t)(field + 0x28), field_name, sizeof field_name)) {
                /* UE4.27 64-bit FField: Next=+0x20, NamePrivate=+0x28, Offset_Internal=+0x4c/+0x48 */
                got_name = 1;
                next = p4_read64(field + 0x20);
                offset = *(const int32_t *)(uintptr_t)(field + 0x4c);
                size = *(const int32_t *)(uintptr_t)(field + 0x38);
                if (offset < 0 || offset > 0x100000) offset = *(const int32_t *)(uintptr_t)(field + 0x48);
            } else if (p4_name(*(const uint32_t *)(uintptr_t)(field + 0x20), field_name, sizeof field_name)) {
                got_name = 1;
                next = p4_read64(field + 0x18);
                offset = *(const int32_t *)(uintptr_t)(field + 0x50);
                size = *(const int32_t *)(uintptr_t)(field + 0x34);
            }
            if (!got_name) break;
            field_class = p4_read64(field + 8);
            if (field_class && mem_guest_readable(field_class, 4))
                p4_name(*(const uint32_t *)(uintptr_t)field_class, type_name, sizeof type_name);
            fprintf(file, "%s offset=0x%x(%d) size=%d type=%s\n", field_name, offset, offset, size, type_name);
            ++fields;
            field = next;
        }
        cls = p4_read64(cls + 0x40);
    }
    if (mem_guest_readable(save, 0x1000)) {
        fprintf(file, "[StorySummary_int32_nonzero]\n");
        for (uint32_t off = 0xb8; off < 0xb8 + 712; off += 4) {
            int32_t val = *(const int32_t *)(uintptr_t)(save + off);
            if (val != 0) fprintf(file, "save+0x%x=%d(0x%x)\n", off, val, (unsigned)val);
        }
        fprintf(file, "[OnyonCarryCollectInfos_int32_nonzero]\n");
        for (uint32_t off = 0xee8; off < 0xee8 + 160; off += 4) {
            int32_t val = *(const int32_t *)(uintptr_t)(save + off);
            if (val != 0) fprintf(file, "save+0x%x=%d(0x%x)\n", off, val, (unsigned)val);
        }
        fprintf(file, "[UnionPikmin_UniteOnyon]\n");
        uint64_t up_d = p4_read64(save + 0x658);
        int32_t up_c = *(const int32_t *)(uintptr_t)(save + 0x660);
        uint64_t uo_d = p4_read64(save + 0x668);
        int32_t uo_c = *(const int32_t *)(uintptr_t)(save + 0x670);
        fprintf(file, "UnionPikmin data=0x%llx count=%d:", (unsigned long long)up_d, up_c);
        if (up_d && up_c > 0 && up_c <= 32 && mem_guest_readable(up_d, (uint64_t)up_c)) {
            for (int32_t k = 0; k < up_c; ++k) fprintf(file, " %u", ((const uint8_t *)(uintptr_t)up_d)[k]);
        }
        fprintf(file, "\nUniteOnyon data=0x%llx count=%d:", (unsigned long long)uo_d, uo_c);
        if (uo_d && uo_c > 0 && uo_c <= 32 && mem_guest_readable(uo_d, (uint64_t)uo_c)) {
            for (int32_t k = 0; k < uo_c; ++k) fprintf(file, " %u", ((const uint8_t *)(uintptr_t)uo_d)[k]);
        }
        fprintf(file, "\n[StorySummary_PikminArrays]\n");
        static const uint32_t ss_arrs[] = {0x270u, 0x280u, 0x290u, 0x2a0u, 0x2b0u, 0x338u, 0x348u};
        for (size_t a = 0; a < sizeof ss_arrs / sizeof ss_arrs[0]; ++a) {
            uint32_t off = ss_arrs[a];
            uint64_t ptr = p4_read64(save + off);
            int32_t cnt = *(const int32_t *)(uintptr_t)(save + off + 8u);
            fprintf(file, "save+0x%x ptr=0x%llx count=%d\n", off, (unsigned long long)ptr, cnt);
            if (ptr && cnt > 0 && cnt <= 32 && mem_guest_readable(ptr, (uint64_t)cnt * 16u)) {
                /* Each entry is a nested TArray (ptr, count, max = 16 bytes). Dump index 0 (Red) and any non-zero entries. */
                for (int32_t k = 0; k < cnt; ++k) {
                    uint64_t eptr = p4_read64(ptr + (uint64_t)k * 16u);
                    int32_t ecnt = *(const int32_t *)(uintptr_t)(ptr + (uint64_t)k * 16u + 8u);
                    if (eptr && ecnt > 0 && ecnt <= 32 && mem_guest_readable(eptr, (uint64_t)ecnt * 4u)) {
                        int any_nz = (k == 0);
                        for (int32_t m = 0; m < ecnt; ++m) {
                            if (((const int32_t *)(uintptr_t)eptr)[m] != 0) any_nz = 1;
                        }
                        if (any_nz) {
                            fprintf(file, "  [%d] ecnt=%d:", k, ecnt);
                            for (int32_t m = 0; m < ecnt; ++m)
                                fprintf(file, " %d", ((const int32_t *)(uintptr_t)eptr)[m]);
                            fprintf(file, "\n");
                        }
                    }
                }
            }
        }
        static const uint32_t sub_offs[] = {0x1f0u, 0x200u, 0x208u, 0x210u};
        for (size_t s = 0; s < sizeof sub_offs / sizeof sub_offs[0]; ++s) {
            uint64_t sub = mem_guest_readable(root, sub_offs[s] + 8) ? p4_read64(root + sub_offs[s]) : 0;
            if (!sub || !mem_guest_readable(sub, 0x20)) continue;
            uint64_t scls = p4_read64(sub + 0x10);
            char scname[128] = "?";
            if (!scls || !mem_guest_readable(scls, 0x58) ||
                !p4_name(*(const uint32_t *)(uintptr_t)(scls + 0x18), scname, sizeof scname)) continue;
            fprintf(file, "\n=== SaveRoot+0x%x class=%s ptr=0x%llx ===\n",
                    sub_offs[s], scname, (unsigned long long)sub);
            for (unsigned d = 0; scls && d < 6; ++d) {
                if (!mem_guest_readable(scls, 0x58)) break;
                if (!p4_name(*(const uint32_t *)(uintptr_t)(scls + 0x18), scname, sizeof scname)) break;
                fprintf(file, "[%s]\n", scname);
                uint64_t sf = p4_read64(scls + 0x50);
                for (unsigned j = 0; sf && j < 256; ++j) {
                    if (!mem_guest_readable(sf, 0x58)) break;
                    char sfn[128] = "";
                    if (!p4_name(*(const uint32_t *)(uintptr_t)(sf + 0x28), sfn, sizeof sfn)) break;
                    uint64_t snext = p4_read64(sf + 0x20);
                    int32_t soff = *(const int32_t *)(uintptr_t)(sf + 0x4c);
                    int32_t ssz = *(const int32_t *)(uintptr_t)(sf + 0x38);
                    fprintf(file, "%s offset=0x%x(%d) size=%d\n", sfn, soff, soff, ssz);
                    sf = snext;
                }
                scls = p4_read64(scls + 0x40);
            }
        }
        /* Also inspect gameplay manager root and UIHudMgr. */
        uint64_t mgr = mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8) ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
        if (mgr && mem_guest_readable(mgr, 0x800)) {
            fprintf(file, "\n=== GameplayRoot 0x93d1bc8 ptr=0x%llx ===\n", (unsigned long long)mgr);
            for (uint32_t moff = 0x0u; moff < 0x800u; moff += 8u) {
                uint64_t child = p4_read64(mgr + moff);
                if (!child || !mem_guest_readable(child, 0x20)) continue;
                uint64_t ccls = p4_read64(child + 0x10);
                char ccname[128] = "";
                if (!ccls || !mem_guest_readable(ccls, 0x58) ||
                    !p4_name(*(const uint32_t *)(uintptr_t)(ccls + 0x18), ccname, sizeof ccname)) continue;
                fprintf(file, "  mgr+0x%x -> %s (0x%llx)\n", moff, ccname, (unsigned long long)child);
                if (strstr(ccname, "Kira") || strstr(ccname, "Onyon") || strstr(ccname, "Pikmin") ||
                    strstr(ccname, "Story") || strstr(ccname, "Result") || strstr(ccname, "Score") ||
                    strstr(ccname, "Otakara") || strstr(ccname, "Carry") || strstr(ccname, "Squad") ||
                    strstr(ccname, "Spark") || strstr(ccname, "Day") || strstr(ccname, "Player")) {
                    uint64_t sf = p4_read64(ccls + 0x50);
                    for (unsigned j = 0; sf && j < 128; ++j) {
                        if (!mem_guest_readable(sf, 0x58)) break;
                        char sfn[128] = "";
                        if (!p4_name(*(const uint32_t *)(uintptr_t)(sf + 0x28), sfn, sizeof sfn)) break;
                        uint64_t snext = p4_read64(sf + 0x20);
                        int32_t soff = *(const int32_t *)(uintptr_t)(sf + 0x4c);
                        int32_t ssz = *(const int32_t *)(uintptr_t)(sf + 0x38);
                        fprintf(file, "    %s +0x%x(%d) sz=%d\n", sfn, soff, soff, ssz);
                        sf = snext;
                    }
                }
            }
            uint64_t uimgr = p4_read64(mgr + 0x510u);
            uint64_t hudmgr = (uimgr && mem_guest_readable(uimgr, 0x288u)) ? p4_read64(uimgr + 0x280u) : 0;
            if (hudmgr && mem_guest_readable(hudmgr, 0x20)) {
                uint64_t hcls = p4_read64(hudmgr + 0x10);
                char hcname[128] = "?";
                if (hcls && mem_guest_readable(hcls, 0x58) &&
                    p4_name(*(const uint32_t *)(uintptr_t)(hcls + 0x18), hcname, sizeof hcname)) {
                    fprintf(file, "\n=== UIHudMgr class=%s ptr=0x%llx ===\n", hcname, (unsigned long long)hudmgr);
                    uint64_t sf = p4_read64(hcls + 0x50);
                    for (unsigned j = 0; sf && j < 256; ++j) {
                        if (!mem_guest_readable(sf, 0x58)) break;
                        char sfn[128] = "";
                        if (!p4_name(*(const uint32_t *)(uintptr_t)(sf + 0x28), sfn, sizeof sfn)) break;
                        uint64_t snext = p4_read64(sf + 0x20);
                        int32_t soff = *(const int32_t *)(uintptr_t)(sf + 0x4c);
                        int32_t ssz = *(const int32_t *)(uintptr_t)(sf + 0x38);
                        fprintf(file, "  %s +0x%x(%d) sz=%d\n", sfn, soff, soff, ssz);
                        sf = snext;
                    }
                }
            }
            /* Also dump BP_CarrotGameInstance_C (mgr+0x3f0) and BP_GameModeWithGameFramework_C (mgr+0xe0). */
            static const struct { uint32_t off; const char *label; } extras[] = {
                {0x3f0u, "GameInstance"},
                {0x0e0u, "GameMode"},
            };
            for (size_t e = 0; e < 2; ++e) {
                uint64_t eo = p4_read64(mgr + extras[e].off);
                if (!eo || !mem_guest_readable(eo, 0x20)) continue;
                uint64_t ecls = p4_read64(eo + 0x10);
                char ecname[128] = "?";
                if (!ecls || !mem_guest_readable(ecls, 0x58) ||
                    !p4_name(*(const uint32_t *)(uintptr_t)(ecls + 0x18), ecname, sizeof ecname)) continue;
                fprintf(file, "\n=== %s class=%s ptr=0x%llx ===\n", extras[e].label, ecname, (unsigned long long)eo);
                for (unsigned d = 0; ecls && d < 6; ++d) {
                    if (!mem_guest_readable(ecls, 0x58)) break;
                    if (!p4_name(*(const uint32_t *)(uintptr_t)(ecls + 0x18), ecname, sizeof ecname)) break;
                    fprintf(file, "[%s]\n", ecname);
                    uint64_t sf = p4_read64(ecls + 0x50);
                    for (unsigned j = 0; sf && j < 256; ++j) {
                        if (!mem_guest_readable(sf, 0x58)) break;
                        char sfn[128] = "";
                        if (!p4_name(*(const uint32_t *)(uintptr_t)(sf + 0x28), sfn, sizeof sfn)) break;
                        uint64_t snext = p4_read64(sf + 0x20);
                        int32_t soff = *(const int32_t *)(uintptr_t)(sf + 0x4c);
                        int32_t ssz = *(const int32_t *)(uintptr_t)(sf + 0x38);
                        fprintf(file, "  %s +0x%x(%d) sz=%d\n", sfn, soff, soff, ssz);
                        sf = snext;
                    }
                    ecls = p4_read64(ecls + 0x40);
                }
            }
            /* Dump GameState (GameMode+0x288) reflection fields. */
            uint64_t gm = p4_read64(mgr + 0x0e0u);
            uint64_t gs = (gm && mem_guest_readable(gm, 0x290u)) ? p4_read64(gm + 0x288u) : 0;
            if (gs && mem_guest_readable(gs, 0x20)) {
                uint64_t gcls = p4_read64(gs + 0x10);
                char gcname[128] = "?";
                if (gcls && mem_guest_readable(gcls, 0x58) &&
                    p4_name(*(const uint32_t *)(uintptr_t)(gcls + 0x18), gcname, sizeof gcname)) {
                    fprintf(file, "\n=== GameState class=%s ptr=0x%llx ===\n", gcname, (unsigned long long)gs);
                    for (unsigned d = 0; gcls && d < 6; ++d) {
                        if (!mem_guest_readable(gcls, 0x58)) break;
                        if (!p4_name(*(const uint32_t *)(uintptr_t)(gcls + 0x18), gcname, sizeof gcname)) break;
                        fprintf(file, "[%s]\n", gcname);
                        uint64_t sf = p4_read64(gcls + 0x50);
                        for (unsigned j = 0; sf && j < 256; ++j) {
                            if (!mem_guest_readable(sf, 0x58)) break;
                            char sfn[128] = "";
                            if (!p4_name(*(const uint32_t *)(uintptr_t)(sf + 0x28), sfn, sizeof sfn)) break;
                            uint64_t snext = p4_read64(sf + 0x20);
                            int32_t soff = *(const int32_t *)(uintptr_t)(sf + 0x4c);
                            int32_t ssz = *(const int32_t *)(uintptr_t)(sf + 0x38);
                            fprintf(file, "  %s +0x%x(%d) sz=%d\n", sfn, soff, soff, ssz);
                            sf = snext;
                        }
                        gcls = p4_read64(gcls + 0x40);
                    }
                }
            }
        }
    }
    fclose(file);
    if (!recorded && dumped_ok) {
        recorded = 1;
        rt_log("p4ap: player save layout recorded (%d fields)", fields);
    }
}

typedef struct {
    char level[32], name[64];
    int64_t id;
    float x, y;
    uint8_t has_pos;
    char type;
} P4Location;

static P4Location p4_locations[8192];
static size_t p4_location_count;
static char p4_location_session[4096];

/* Live player coordinates updated by p4ap_publish_player_pos for fallback matching. */
static float p4_player_x, p4_player_y;
static int p4_player_has_pos;
static char p4_player_lvl[32];

/* Recent dead creatures recorded by p4ap_mark_creatures_for_pod so CollectHistory
 * matches the defeated creature's spawn (x, y) to the exact Tracker dot. */
typedef struct {
    char name[64];
    char level[32];
    float x, y;
    uint64_t actor;
    uint8_t used;
} P4DeadCreature;

static P4DeadCreature p4_recent_dead[64];
static size_t p4_recent_dead_head;

static void p4ap_record_dead_creature(const char *name, const char *level, uint64_t actor, float x, float y) {
    if (!name || !name[0] || !level || !level[0] || !actor) return;
    for (size_t i = 0; i < sizeof p4_recent_dead / sizeof p4_recent_dead[0]; ++i) {
        if (p4_recent_dead[i].actor == actor && !strcmp(p4_recent_dead[i].level, level))
            return;
    }
    P4DeadCreature *slot = &p4_recent_dead[p4_recent_dead_head % (sizeof p4_recent_dead / sizeof p4_recent_dead[0])];
    ++p4_recent_dead_head;
    memset(slot, 0, sizeof *slot);
    strncpy(slot->name, name, sizeof slot->name - 1);
    strncpy(slot->level, level, sizeof slot->level - 1);
    slot->x = x;
    slot->y = y;
    slot->actor = actor;
    slot->used = 0;
}

static int64_t p4ap_pick_creature_location(
    const char *journal, const char *session, const char *level, const char *cname,
    int *used_pos, float *out_tx, float *out_ty, float *out_dist
) {
    if (used_pos) *used_pos = 0;
    if (out_tx) *out_tx = 0.0f;
    if (out_ty) *out_ty = 0.0f;
    if (out_dist) *out_dist = -1.0f;
    /* Find oldest unused dead creature with matching FName & level (FIFO carry order). */
    P4DeadCreature *dead_hit = NULL;
    float tx = 0.0f, ty = 0.0f;
    int have_target = 0;
    size_t cap = sizeof p4_recent_dead / sizeof p4_recent_dead[0];
    if (cname && cname[0] && level && level[0]) {
        for (size_t off = 0; off < cap; ++off) {
            size_t idx = (p4_recent_dead_head + off) % cap;
            P4DeadCreature *d = &p4_recent_dead[idx];
            if (!d->actor || d->used) continue;
            if (!strcmp(d->level, level) && !strcmp(d->name, cname)) {
                dead_hit = d;
                tx = d->x;
                ty = d->y;
                have_target = 1;
                break;
            }
        }
    }
    if (!have_target && p4_player_has_pos && level && !strcmp(p4_player_lvl, level)) {
        tx = p4_player_x;
        ty = p4_player_y;
        have_target = 1;
    }
    int64_t best_id = 0;
    float best_d2 = 1e30f;
    int64_t fallback_id = 0;
    for (size_t j = 0; j < p4_location_count; ++j) {
        P4Location *row = &p4_locations[j];
        if (row->type != 'C') continue;
        if (strcmp(row->level, "*") && (!level || strcmp(row->level, level))) continue;
        if (strcmp(row->name, "*") && (!cname || strcmp(row->name, cname))) continue;
        if (p4ap_has_check(journal, session, row->id)) continue;
        if (!fallback_id) fallback_id = row->id;
        if (have_target && row->has_pos) {
            float dx = row->x - tx;
            float dy = row->y - ty;
            float d2 = dx * dx + dy * dy;
            if (d2 < best_d2) {
                best_d2 = d2;
                best_id = row->id;
            }
        }
    }
    int64_t chosen = best_id ? best_id : fallback_id;
    if (chosen && dead_hit) dead_hit->used = 1;
    if (chosen && have_target && best_id) {
        if (used_pos) *used_pos = 1;
        if (out_tx) *out_tx = tx;
        if (out_ty) *out_ty = ty;
        if (out_dist) *out_dist = __builtin_sqrtf(best_d2);
    }
    return chosen;
}

static int64_t p4ap_pick_location_by_pos(
    const char *journal, const char *session, char kind, const char *level, const char *name,
    int allow_global, int *used_pos, float *out_dist
) {
    if (used_pos) *used_pos = 0;
    if (out_dist) *out_dist = -1.0f;
    int have_pos = (p4_player_has_pos && level && level[0] && !strcmp(p4_player_lvl, level));
    int64_t best_id = 0, fallback_id = 0;
    float best_d2 = 1e30f;
    for (size_t j = 0; j < p4_location_count; ++j) {
        P4Location *row = &p4_locations[j];
        if (row->type != kind) continue;
        if (!strcmp(row->level, "*")) {
            if (!allow_global) continue;
            if (strcmp(row->name, "*") && (!name || strcmp(row->name, name))) continue;
        } else {
            if (!level || strcmp(row->level, level)) continue;
            if (strcmp(row->name, "*") && (!name || strcmp(row->name, name))) continue;
        }
        if (p4ap_has_check(journal, session, row->id)) continue;
        if (!fallback_id) fallback_id = row->id;
        if (have_pos && row->has_pos) {
            float dx = row->x - p4_player_x;
            float dy = row->y - p4_player_y;
            float d2 = dx * dx + dy * dy;
            if (d2 < best_d2) {
                best_d2 = d2;
                best_id = row->id;
            }
        }
    }
    if (best_id) {
        if (used_pos) *used_pos = 1;
        if (out_dist) *out_dist = __builtin_sqrtf(best_d2);
        return best_id;
    }
    return fallback_id;
}

static int p4ap_load_locations(const char *dir, const char *session) {
    char path[4096], line[8192], header[8192];
    FILE *file;
    size_t count = 0;
    if (!strcmp(p4_location_session, session)) return 1;
    int n = snprintf(path, sizeof path, "%s/locations.native", dir);
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "rb"))) return 0;
    if (!fgets(line, sizeof line, file) || strcmp(line, "P4LOC1\n") ||
        !fgets(header, sizeof header, file)) goto fail;
    header[strcspn(header, "\r\n")] = 0;
    if (strcmp(header, session)) goto fail;
    p4_location_session[0] = 0;
    while (fgets(line, sizeof line, file)) {
        P4Location row = {0};
        long long id;
        float px = 0.0f, py = 0.0f;
        int parsed = sscanf(line, " %c %31s %63s %lld %f %f", &row.type, row.level, row.name, &id, &px, &py);
        if (count == sizeof p4_locations / sizeof p4_locations[0] ||
            (parsed != 4 && parsed != 6) ||
            (row.type != 'T' && row.type != 'R' && row.type != 'C' && row.type != 'S' &&
             row.type != 'B' && row.type != 'M' && row.type != 'D') || id <= 0) goto fail;
        row.id = id;
        if (parsed == 6) {
            row.x = px;
            row.y = py;
            row.has_pos = 1u;
        }
        p4_locations[count++] = row;
    }
    if (ferror(file)) goto fail;
    fclose(file);
    p4_location_count = count;
    memcpy(p4_location_session, session, strlen(session) + 1);
    rt_log("p4ap: loaded %u unambiguous locations", (unsigned)count);
    return 1;
fail:
    fclose(file);
    p4_location_session[0] = 0;
    return 0;
}

/* The controller belongs to a level whose outer is the current UWorld.
 * The world name is AreaNNN_P or CaveNNN_FNN_P in this game build. */
static int p4ap_level_name(uint64_t controller, char *out, size_t cap) {
    uint64_t object = controller;
    char name[128];
    out[0] = 0;
    for (unsigned i = 0; i < 2; ++i) {
        if (!object || !mem_guest_readable(object, 0x28)) return 0;
        object = p4_read64(object + 0x20);
    }
    if (!object || !mem_guest_readable(object, 0x20) ||
        !p4_name(*(const uint32_t *)(uintptr_t)(object + 0x18), name, sizeof name)) return 0;
    size_t len = strlen(name);
    if (len < 2 || strcmp(name + len - 2, "_P") || len - 2 >= cap) return 0;
    name[len - 2] = 0;
    if (strncmp(name, "Area", 4) && strncmp(name, "Cave", 4)) return 0;
    for (size_t i = 0; name[i]; ++i)
        if (name[i] >= 'a' && name[i] <= 'z') name[i] -= 'a' - 'A';
    memcpy(out, name, len - 1);
    return 1;
}

/* CollectHistorys is a TArray of { ECollectHistoryType, FName }, 12 bytes
 * per entry. Historic entries have no level, so only globally unique
 * treasures can be reconciled on load. Level-specific matches require a
 * newly appended entry while the same world is active. */
static char p4_current_level[32];
static char p4_published_level[32];

static void p4ap_publish_level(const char *dir, const char *level) {
    char path[4096], tmp[4096];
    if (!dir || !*dir || !level || !level[0]) return;
    if (!strcmp(level, p4_published_level)) return;
    if (snprintf(path, sizeof path, "%s/current-level.native", dir) >= (int)sizeof path) return;
    if (snprintf(tmp, sizeof tmp, "%s/current-level.native.tmp", dir) >= (int)sizeof tmp) return;
    FILE *f = fopen(tmp, "wb");
    if (!f) return;
    int ok = fprintf(f, "P4LV1\n%s\n", level) > 0;
    if (fclose(f)) ok = 0;
    if (ok) {
#ifdef _WIN32
        extern int p4ap_replace_file(const char *, const char *);
        ok = p4ap_replace_file(tmp, path);
#else
        ok = rename(tmp, path) == 0;
#endif
    }
    if (!ok) {
        remove(tmp);
        return;
    }
    strncpy(p4_published_level, level, sizeof p4_published_level - 1);
    p4_published_level[sizeof p4_published_level - 1] = 0;
}

static void p4ap_observe_collect_history(uint64_t controller) {
    static uint64_t last_save;
    static int32_t last_total = -1;
    static char last_level[32], last_session[4096];
    static int log_collect = -1;
    if (log_collect < 0) {
        const char *e = getenv("P4AP_LOG_CREATURES");
        log_collect = (e && !strcmp(e, "1")) ? 1 : 0;
    }
    const char *dir = getenv("P4AP_BRIDGE_DIR"), *journal = getenv("P4AP_JOURNAL_DIR");
    char session[4096] = {0}, level[32] = {0};
    size_t item_count = 0;
    uint64_t root, save, entries;
    int32_t count, total, start, delta;
    if (!dir || !journal) return;
    if (!p4ap_read_items_cached(dir, session, sizeof session, NULL, 0, &item_count) && !item_count) return;
    if (!session[0] || !p4ap_load_locations(dir, session)) return;
    root = p4_read64(p4_main + P4_SAVE_ROOT);
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) return;
    save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, 0xf9cu)) return;
    entries = p4_read64(save + 0xf88);
    count = *(const int32_t *)(uintptr_t)(save + 0xf90);
    total = *(const int32_t *)(uintptr_t)(save + 0xf98);
    if (count < 0 || count > 16384 || total < 0 || (count && (!entries ||
        !mem_guest_readable(entries, (uint64_t)count * 12)))) return;
    p4ap_level_name(controller, level, sizeof level);
    if (level[0]) {
        memcpy(p4_current_level, level, strlen(level) + 1);
        p4ap_publish_level(dir, level);
    }
    /* CollectHistory (save+0xf88) is capped at 10 entries via RemoveAt(0, 1).
     * save+0xf98 is the monotonic total push count, so track deltas via total
     * rather than count (otherwise observation permanently stalls at count=10). */
    int same_save = save == last_save && !strcmp(session, last_session) &&
                    last_total >= 0 && total >= last_total;
    int prev_level_ok = same_save && last_level[0];
    delta = same_save ? (total - last_total) : count;
    if (delta < 0) delta = 0;
    if (delta > count) delta = count;
    start = count - delta;
    for (int32_t i = start; i < count; ++i) {
        uint64_t entry = entries + (uint64_t)i * 12;
        unsigned type = *(const uint8_t *)(uintptr_t)entry;
        char name[64] = {0};
        char kind = type == 0 ? 'C' : type == 1 ? 'T' : type == 3 ? 'R' : 0;
        if (!p4_name(*(const uint32_t *)(uintptr_t)(entry + 4), name, sizeof name)) continue;
        int64_t matched_loc = 0;
        if (kind == 'C') {
            const char *match_lvl = (same_save && level[0]) ? level : (prev_level_ok ? last_level : "");
            if (match_lvl[0]) {
                int used_pos = 0;
                float tx = 0.0f, ty = 0.0f, dist = -1.0f;
                int64_t cid = p4ap_pick_creature_location(journal, session, match_lvl, name,
                                                          &used_pos, &tx, &ty, &dist);
                if (cid) {
                    if (!p4ap_record_check(dir, journal, session, cid, 0)) return;
                    matched_loc = cid;
                    if (used_pos) {
                        rt_log("p4ap: observed C %s in %s pos=(%.0f,%.0f) dist=%.0f (total=%d count=%d) -> %lld",
                               name, match_lvl, tx, ty, dist, total, count, (long long)cid);
                    } else {
                        rt_log("p4ap: observed C %s in %s (prev %s total=%d count=%d) -> %lld",
                               name, match_lvl, last_level, total, count, (long long)cid);
                    }
                }
            }
        } else if (kind) {
            const char *match_lvl = (same_save && level[0]) ? level : (prev_level_ok ? last_level : "");
            int allow_global = (kind == 'T');
            int used_pos = 0;
            float dist = -1.0f;
            int64_t picked = p4ap_pick_location_by_pos(journal, session, kind, match_lvl, name,
                                                       allow_global, &used_pos, &dist);
            if (!picked && kind == 'T' && prev_level_ok && strcmp(match_lvl, last_level)) {
                picked = p4ap_pick_location_by_pos(journal, session, kind, last_level, name,
                                                   0, &used_pos, &dist);
            }
            if (picked) {
                if (!p4ap_record_check(dir, journal, session, picked, 0)) return;
                matched_loc = picked;
                rt_log("p4ap: observed %c %s in %s (prev %s total=%d count=%d pos=%d dist=%.0f) -> %lld",
                       kind, name, level, last_level, total, count, used_pos, dist, (long long)picked);
            }
        }
        if (same_save && !matched_loc && (type == 0 || type == 1 || type == 3)) {
            static unsigned unmatched_log_n;
            if (unmatched_log_n < 64) {
                ++unmatched_log_n;
                rt_log("p4ap: collect unmatched type=%u name=%s level=%s prev=%s total=%d count=%d",
                       type, name, level, last_level, total, count);
            }
        }
        if (log_collect && journal && *journal && (type == 0 || type == 1 || type == 3)) {
            char lpath[4096];
            int ln = snprintf(lpath, sizeof lpath, "%s/p4ap-collect.log", journal);
            if (ln > 0 && (size_t)ln < sizeof lpath) {
                FILE *lf = fopen(lpath, "ab");
                if (lf) {
                    fprintf(lf, "idx=%d type=%u name=%s level=%s prev=%s total=%d count=%d loc=%lld\n",
                            i, type, name, level, last_level, total, count, (long long)matched_loc);
                    fclose(lf);
                }
            }
        }
    }
    last_save = save;
    last_total = total;
    memcpy(last_session, session, strlen(session) + 1);
    memcpy(last_level, level, strlen(level) + 1);
}

#define P4_SAVE_TOTAL_KIRA 0x2ccu
#define P4_SAVE_FAME_POINT 0xac8u
#define P4_SAVE_FLARLIC_CAP 0x368u
#define P4_SAVE_PREV_TOTAL_KIRA 0x594u
#define P4_SAVE_PREV_OTAKARA_KIRA 0x5f0u
#define P4_SAVE_ONYON_PIKMIN_NUM 0x290u
#define P4_SAVE_UNION_PIKMIN 0x658u
#define P4_SAVE_UNITE_ONYON 0x668u
#define P4_SAVE_POST_ENDING 0x1268u
#define P4_SAVE_POST_ENDING_HERO 0x1269u
#define P4_ITEM_CAVE_ACCESS 0x504B4006
#define P4_ITEM_CAVE_KEY_BASE 0x504B4100
#define P4_ITEM_DANDORI_SP_BASE 0x504B4500
#define P4_ITEM_DANDORI_VS_BASE 0x504B4520
#define P4_ITEM_DANDORI_SP_GROUP 0x504B4540
#define P4_ITEM_DANDORI_VS_GROUP 0x504B4541
#define P4_ITEM_FLARLIC 0x504B4207
#define P4_ITEM_RUSS_RESCUED 0x504B4208
#define P4_ITEM_DINGO_RESCUED 0x504B4209
#define P4_ITEM_YONNY_RESCUED 0x504B420A
#define P4_ITEM_LEAFLING_RESCUED 0x504B420B
#define P4_ITEM_OATCHI_RUSH 0x504B420C
#define P4_ITEM_OATCHI_RIDE 0x504B420F
#define P4_ITEM_PROGRESSIVE_OATCHI 0x504B4210
#define P4_GOAL_LOCATION 0x504B4100
#define P4_OWNER_GROWUP_OFF 0x14b8u
#define P4_OWNER_GROW_GROUP_OFF 0x152cu
#define P4_OWNER_GROW_MAX_OFF 0x1538u
#define P4_OWNER_GROW_PARAM_OFF 0x1638u
#define P4_OWNER_ACTOR_OFF 0x0208u
#define P4_SAVE_GROWUP_OFF 0x00e8u
#define P4_GROWUP_SKILLSTATE_OFF 0x18u
#define P4_SKILL_RUSH_FIRST 30u /* EGC_GrowSkill::Rush */
#define P4_SKILL_RUSH_LAST 35u  /* EGC_GrowSkill::RushLv6 */
#define P4_SKILL_RIDE_FIRST 39u /* EGC_GrowSkill::CarryAvatar */
#define P4_SKILL_RIDE_LAST 40u  /* EGC_GrowSkill::CarryAvatarLv2 */
#define P4_HAPPY_GROUP_BABY 1   /* DT_HappySkillGroup row 1: Scale=0.4015, Size=1 */
#define P4_HAPPY_GROUP_ADULT 2  /* DT_HappySkillGroup row 2: Scale=0.73,   Size=2 */

static char p4ap_goal_type[32];
static int p4ap_goal_type_loaded;
static int p4ap_goal_sent;

static const char *p4ap_read_goal_type(const char *dir) {
    if (p4ap_goal_type_loaded) return p4ap_goal_type;
    p4ap_goal_type_loaded = 1;
    p4ap_goal_type[0] = 0;
    if (!dir || !*dir) return p4ap_goal_type;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/goal-type.native", dir);
    if (n <= 0 || (size_t)n >= sizeof path) return p4ap_goal_type;
    FILE *f = fopen(path, "rb");
    if (!f) return p4ap_goal_type;
    if (fgets(p4ap_goal_type, sizeof p4ap_goal_type, f))
        p4ap_goal_type[strcspn(p4ap_goal_type, "\r\n")] = 0;
    fclose(f);
    return p4ap_goal_type;
}

static int p4ap_read_onion_mode(const char *directory) {
    static int cached_mode = 0, have_sig = 0;
    static uint64_t last_mtime = 0, last_size = 0;
    char path[1024], line[32];
    if (!directory || !*directory) return 0;
    if (snprintf(path, sizeof path, "%s/onion-mode.native", directory) >= (int)sizeof path) return 0;
    uint64_t mtime = 0, size = 0;
    if (!p4ap_file_sig(path, &mtime, &size)) return cached_mode;
    if (have_sig && mtime == last_mtime && size == last_size) return cached_mode;
    have_sig = 1;
    last_mtime = mtime;
    last_size = size;
    int mode = 0;
    FILE *f = fopen(path, "r");
    if (!f) return cached_mode;
    if (fgets(line, sizeof line, f) && strncmp(line, "P4OM1", 5) == 0 && fgets(line, sizeof line, f))
        mode = (atoi(line) != 0) ? 1 : 0;
    fclose(f);
    cached_mode = mode;
    return mode;
}

static int p4ap_read_oatchi_mode(const char *directory) {
    static int cached_mode = 0, have_sig = 0;
    static uint64_t last_mtime = 0, last_size = 0;
    char path[1024], line[32];
    if (!directory || !*directory) return 0;
    if (snprintf(path, sizeof path, "%s/oatchi-mode.native", directory) >= (int)sizeof path) return 0;
    uint64_t mtime = 0, size = 0;
    if (!p4ap_file_sig(path, &mtime, &size)) return cached_mode;
    if (have_sig && mtime == last_mtime && size == last_size) return cached_mode;
    have_sig = 1;
    last_mtime = mtime;
    last_size = size;
    int mode = 0;
    FILE *f = fopen(path, "r");
    if (!f) return cached_mode;
    if (fgets(line, sizeof line, f) && strncmp(line, "P4OT1", 5) == 0 && fgets(line, sizeof line, f))
        mode = (atoi(line) != 0) ? 1 : 0;
    fclose(f);
    cached_mode = mode;
    return mode;
}

/* Locate entry (stride 12 bytes) in a UE4.27 TMap<EGC_GrowSkill, FGrowSkillState> via its hash buckets. */
static uint8_t *p4ap_find_skill_entry(uint64_t tmap_addr, uint8_t skill_id) {
    if (!tmap_addr || !mem_guest_readable(tmap_addr, 0x50u)) return NULL;
    uint64_t data = p4_read64(tmap_addr + 0x00u);
    int32_t num = *(const int32_t *)(uintptr_t)(tmap_addr + 0x08u);
    int32_t hash_size = *(const int32_t *)(uintptr_t)(tmap_addr + 0x48u);
    uint64_t hash_ptr = p4_read64(tmap_addr + 0x40u);
    if (!hash_ptr) hash_ptr = tmap_addr + 0x38u;
    if (!data || num <= 0 || num > 256 || hash_size <= 0 || hash_size > 256) return NULL;
    if ((hash_size & (hash_size - 1)) != 0) return NULL;
    if (!mem_guest_readable(data, (uint64_t)num * 12u)) return NULL;
    if (!mem_guest_readable(hash_ptr, (uint64_t)hash_size * 4u)) return NULL;
    int32_t idx = *(const int32_t *)(uintptr_t)(hash_ptr + (uint64_t)((uint32_t)skill_id & (uint32_t)(hash_size - 1)) * 4u);
    for (int hops = 0; hops < 64 && idx >= 0 && idx < num; ++hops) {
        uint8_t *entry = (uint8_t *)(uintptr_t)(data + (uint64_t)idx * 12u);
        if (entry[0] == skill_id) return entry;
        idx = *(const int32_t *)(uintptr_t)(entry + 4u);
    }
    return NULL;
}

static void p4ap_apply_oatchi_group(
    uint64_t maps[2],
    int owned,
    unsigned first_skill,
    unsigned last_skill,
    const char *label,
    uint8_t saved_b2[2][6],
    uint8_t saved_b3[2][6],
    uint8_t have_saved[2][6]
) {
    const char *map_names[2] = {"live", "save"};
    for (int m = 0; m < 2; ++m) {
        if (!maps[m]) continue;
        for (unsigned s = first_skill; s <= last_skill; ++s) {
            unsigned slot = s - first_skill;
            uint8_t *e = p4ap_find_skill_entry(maps[m], (uint8_t)s);
            if (!e) continue;
            if (!have_saved[m][slot] && (e[2] || e[3])) {
                saved_b2[m][slot] = e[2];
                saved_b3[m][slot] = e[3];
                have_saved[m][slot] = 1;
            }
            if (owned) {
                uint8_t want_b1 = (s == first_skill) ? 1u : e[1];
                uint8_t want_b2 = (s == first_skill) ? 1u : (have_saved[m][slot] ? saved_b2[m][slot] : e[2]);
                uint8_t want_b3 = (s == first_skill) ? 0u : (have_saved[m][slot] ? saved_b3[m][slot] : e[3]);
                if (e[1] != want_b1 || e[2] != want_b2 || e[3] != want_b3) {
                    rt_log("p4ap-oatchi: UNLOCK %s %s skill=%u (%u,%u,%u)->(%u,%u,%u)",
                           map_names[m], label, s, e[1], e[2], e[3], want_b1, want_b2, want_b3);
                    e[1] = want_b1;
                    e[2] = want_b2;
                    e[3] = want_b3;
                }
            } else {
                if (e[2] != 0 || e[3] != 0) {
                    rt_log("p4ap-oatchi: LOCK %s %s skill=%u (%u,%u,%u)->(%u,0,0) (awaiting AP %s)",
                           map_names[m], label, s, e[1], e[2], e[3], e[1], label);
                    e[2] = 0;
                    e[3] = 0;
                }
            }
        }
    }
}

static void p4ap_apply_oatchi_rush(Cpu *c, uint64_t save, const char *directory, const P4APItem *items, size_t count) {
    if (!p4ap_read_oatchi_mode(directory)) return;
    int prog_oatchi = 0;
    int legacy_rush = 0;
    int legacy_ride = 0;
    for (size_t i = 0; i < count; ++i) {
        if (items[i].item == P4_ITEM_PROGRESSIVE_OATCHI) ++prog_oatchi;
        else if (items[i].item == P4_ITEM_OATCHI_RUSH) legacy_rush = 1;
        else if (items[i].item == P4_ITEM_OATCHI_RIDE) legacy_ride = 1;
    }
    /* Progressive Oatchi (3 tiers):
     *   0: Baby (Adult/Rush/Ride locked)
     *   1: Oatchi Adult (Ride Lv2 unlocked / growth tier)
     *   2: Oatchi Rush (30..35 unlocked)
     *   3: Oatchi Ride (CarryAvatar 39 unlocked)
     * Keeps backward compatibility with legacy Oatchi Rush / Oatchi Ride items.
     */
    int has_adult = (prog_oatchi >= 1);
    int has_rush = legacy_rush || (prog_oatchi >= 2);
    int has_ride = legacy_ride || (prog_oatchi >= 3);
    static int last_prog_tier = -1;
    int cur_tier = (prog_oatchi >= 3 ? 3 : (prog_oatchi == 2 ? 2 : (prog_oatchi == 1 ? 1 : 0)));
    if (cur_tier != last_prog_tier) {
        rt_log("p4ap-oatchi: Progressive Oatchi tier=%d (prog=%d adult=%d rush=%d ride=%d)",
               cur_tier, prog_oatchi, has_adult, has_rush, has_ride);
        last_prog_tier = cur_tier;
    }
    uint64_t owner = 0;
    uint64_t gmgr = (p4_main && mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8))
        ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
    if (gmgr && mem_guest_readable(gmgr, 0xfb0u) && c && p4_main) {
        uint64_t saved_x[9];
        __uint128_t saved_v[8];
        memcpy(saved_x, c->x, sizeof saved_x);
        memcpy(saved_v, c->v, sizeof saved_v);
        owner = rt_call(c, p4_main + P4_GET_HAPPY_OWNER, 0);
        memcpy(c->x, saved_x, sizeof saved_x);
        memcpy(c->v, saved_v, sizeof saved_v);
    }
    /* Remember original (b2, b3) bytes per map & skill tier so save flags never leak into live. */
    static uint8_t rush_b2[2][6], rush_b3[2][6], rush_have[2][6];
    static uint8_t ride_b2[2][6], ride_b3[2][6], ride_have[2][6];
    static uint8_t ride2_b2[2][6], ride2_b3[2][6], ride2_have[2][6];
    static int probed_once;
    uint64_t maps[2] = {
        (owner && mem_guest_readable(owner, P4_OWNER_GROWUP_OFF + 0x70u))
            ? (owner + P4_OWNER_GROWUP_OFF + P4_GROWUP_SKILLSTATE_OFF) : 0,
        (save && mem_guest_readable(save, P4_SAVE_GROWUP_OFF + 0x70u))
            ? (save + P4_SAVE_GROWUP_OFF + P4_GROWUP_SKILLSTATE_OFF) : 0,
    };
    const char *map_names[2] = {"live", "save"};
    const char *probe = getenv("P4AP_OATCHI_PROBE");
    if (!probed_once && probe && !strcmp(probe, "1") && owner) {
        probed_once = 1;
        /* Dump first 32 bytes of owner+0x14b8 and save+0xe8 (before SkillState TMap at +0x18) */
        if (mem_guest_readable(owner + P4_OWNER_GROWUP_OFF, 0x20u)) {
            const uint32_t *u = (const uint32_t *)(uintptr_t)(owner + P4_OWNER_GROWUP_OFF);
            const float *f = (const float *)(uintptr_t)(owner + P4_OWNER_GROWUP_OFF);
            rt_log("p4ap-oatchi: owner=0x%llx grow[0..5] u32=%u,%u,%u,%u,%u,%u f=%.3f,%.3f,%.3f,%.3f",
                   (unsigned long long)owner, u[0], u[1], u[2], u[3], u[4], u[5], f[0], f[1], f[2], f[3]);
        }
        if (save && mem_guest_readable(save + P4_SAVE_GROWUP_OFF, 0x20u)) {
            const uint32_t *u = (const uint32_t *)(uintptr_t)(save + P4_SAVE_GROWUP_OFF);
            const float *f = (const float *)(uintptr_t)(save + P4_SAVE_GROWUP_OFF);
            rt_log("p4ap-oatchi: save=0x%llx grow[0..5] u32=%u,%u,%u,%u,%u,%u f=%.3f,%.3f,%.3f,%.3f",
                   (unsigned long long)save, u[0], u[1], u[2], u[3], u[4], u[5], f[0], f[1], f[2], f[3]);
        }
        /* Dump matching FProperty names on owner UClass for Grow/Happy/Scale/Size/Group */
        uint64_t cls = mem_guest_readable(owner + 0x10u, 8u) ? p4_read64(owner + 0x10u) : 0;
        for (unsigned depth = 0; cls && depth < 12; ++depth) {
            if (!mem_guest_readable(cls, 0x58u)) break;
            char cname[128] = {0};
            if (!p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18u), cname, sizeof cname)) break;
            uint64_t fld = p4_read64(cls + 0x50u);
            for (unsigned i = 0; fld && i < 512; ++i) {
                if (!mem_guest_readable(fld, 0x58u)) break;
                char fn[128] = {0};
                if (!p4_name(*(const uint32_t *)(uintptr_t)(fld + 0x28u), fn, sizeof fn)) break;
                if (strstr(fn, "Grow") || strstr(fn, "Scale") || strstr(fn, "Size") ||
                    strstr(fn, "Group") || strstr(fn, "Rank") || strstr(fn, "RootComponent") ||
                    strstr(fn, "Happy") || strstr(fn, "Mesh")) {
                    int32_t off = *(const int32_t *)(uintptr_t)(fld + 0x4cu);
                    rt_log("p4ap-oatchi: prop %s.%s +0x%x", cname, fn, off);
                }
                fld = p4_read64(fld + 0x20u);
            }
            cls = p4_read64(cls + 0x40u);
        }
        for (int m = 0; m < 2; ++m) {
            uint64_t tm = maps[m];
            if (!tm || !mem_guest_readable(tm, 0x50u)) {
                rt_log("p4ap-oatchi: %s tmap=0x%llx unavailable", map_names[m], (unsigned long long)tm);
                continue;
            }
            uint64_t data = p4_read64(tm);
            int32_t num = *(const int32_t *)(uintptr_t)(tm + 0x08u);
            int32_t hsz = *(const int32_t *)(uintptr_t)(tm + 0x48u);
            rt_log("p4ap-oatchi: %s tmap=0x%llx data=0x%llx num=%d hash_size=%d",
                   map_names[m], (unsigned long long)tm, (unsigned long long)data, num, hsz);
            if (data && num > 0 && num <= 256 && mem_guest_readable(data, (uint64_t)num * 12u)) {
                for (int32_t i = 0; i < num && i < 80; ++i) {
                    const uint8_t *e = (const uint8_t *)(uintptr_t)(data + (uint64_t)i * 12u);
                    if ((e[0] >= P4_SKILL_RUSH_FIRST && e[0] <= P4_SKILL_RUSH_LAST) ||
                        (e[0] >= P4_SKILL_RIDE_FIRST && e[0] <= P4_SKILL_RIDE_LAST))
                        rt_log("p4ap-oatchi: %s[%d] skill=%u bytes=%u,%u,%u next=%d",
                               map_names[m], i, e[0], e[1], e[2], e[3],
                               *(const int32_t *)(uintptr_t)(e + 4u));
                }
            }
        }
    }
    p4ap_apply_oatchi_group(maps, has_rush, P4_SKILL_RUSH_FIRST, P4_SKILL_RUSH_LAST,
                            "Oatchi Rush", rush_b2, rush_b3, rush_have);
    p4ap_apply_oatchi_group(maps, has_ride, P4_SKILL_RIDE_FIRST, P4_SKILL_RIDE_FIRST,
                            "Oatchi Ride", ride_b2, ride_b3, ride_have);
    p4ap_apply_oatchi_group(maps, has_adult, P4_SKILL_RIDE_LAST, P4_SKILL_RIDE_LAST,
                            "Oatchi Ride Lv2", ride2_b2, ride2_b3, ride2_have);

    /* Force Oatchi physical/visual size live via UGenseiControlComponent::ApplyGrowScale (0x142c330),
     * independently of RescuerRank: group 1 = Baby (0.4015), group 2 = Adult (0.73). */
    if (owner && c && p4_main &&
        mem_guest_readable(owner, P4_OWNER_GROW_PARAM_OFF + 0xb4u)) {
        static uint64_t last_sized_owner;
        static int32_t last_applied_group = -1;
        static uint64_t last_size_try_frame;
        int32_t want_group = has_adult ? P4_HAPPY_GROUP_ADULT : P4_HAPPY_GROUP_BABY;
        float want_scale = has_adult ? 0.73f : 0.4015f;
        int32_t cur_group = *(const int32_t *)(uintptr_t)(owner + P4_OWNER_GROW_GROUP_OFF);
        int32_t max_group = *(const int32_t *)(uintptr_t)(owner + P4_OWNER_GROW_MAX_OFF);
        int32_t dt_max = *(const int32_t *)(uintptr_t)(owner + P4_OWNER_GROW_PARAM_OFF + 0xb0u);
        uint64_t dt_ptr = p4_read64(owner + P4_OWNER_GROW_PARAM_OFF + 0x18u);
        uint64_t actor = p4_read64(owner + P4_OWNER_ACTOR_OFF);
        uint64_t cap = (actor && mem_guest_readable(actor + 0x338u, 8u)) ? p4_read64(actor + 0x338u) : 0;
        uint64_t comp2 = (actor && mem_guest_readable(actor + 0x2e8u, 8u)) ? p4_read64(actor + 0x2e8u) : 0;
        uint64_t sub = (comp2 && mem_guest_readable(comp2 + 0x238u, 8u)) ? p4_read64(comp2 + 0x238u) : 0;
        float cur_scale = (actor && mem_guest_readable(actor + 0x1784u, 4u))
            ? *(const float *)(uintptr_t)(actor + 0x1784u) : want_scale;
        float scale_diff = cur_scale - want_scale;
        if (scale_diff < 0.0f) scale_diff = -scale_diff;
        int group_dirty = (owner != last_sized_owner) || (cur_group != want_group) || (last_applied_group != want_group);
        int scale_drift = (actor && scale_diff > 0.005f);
        if ((group_dirty || scale_drift) && dt_ptr && actor && cap && comp2 && sub &&
            mem_guest_readable(actor, 0x1dc8u) &&
            mem_guest_readable(cap, 0x3e0u) &&
            mem_guest_readable(sub, 0xc0u) &&
            rt_dispatch_lookup(p4_main + P4_HAPPY_APPLY_GROW)) {
            uint64_t cur_frame = rt_presents();
            int allow_drift = scale_drift && (cur_frame >= last_size_try_frame + 15u);
            if (group_dirty || allow_drift) {
                last_size_try_frame = cur_frame;
                int32_t prev_group = cur_group;
                float prev_scale = cur_scale;
                *(int32_t *)(uintptr_t)(owner + P4_OWNER_GROW_GROUP_OFF) = want_group;
                uint64_t saved_x[19];
                __uint128_t saved_v[16];
                uint32_t saved_nzcv = c->nzcv;
                memcpy(saved_x, c->x, sizeof saved_x);
                memcpy(saved_v, c->v, sizeof saved_v);
                rt_call(c, p4_main + P4_HAPPY_APPLY_GROW, 1, owner);
                memcpy(c->x, saved_x, sizeof saved_x);
                memcpy(c->v, saved_v, sizeof saved_v);
                c->nzcv = saved_nzcv;
                float new_scale = *(const float *)(uintptr_t)(actor + 0x1784u);
                rt_log("p4ap-oatchi: APPLY SIZE group %d -> %d (max=%d dt_max=%d scale %.4f -> %.4f owner=0x%llx actor=0x%llx%s)",
                       prev_group, want_group, max_group, dt_max, prev_scale, new_scale,
                       (unsigned long long)owner, (unsigned long long)actor,
                       group_dirty ? "" : " drift");
                last_sized_owner = owner;
                last_applied_group = want_group;
            }
        }
    }
}

static int p4ap_onion_color_for_item(int64_t item_id) {
    /* Follows ONION_TYPES in worlds/pikmin4/data.py: Yellow, Blue, Ice, Rock, Wing, White, Purple.
       Red Onion is appended at 0x504B420E (color index 0 in EPikminColor). */
    static const int colors[7] = {2, 1, 7, 6, 5, 3, 4};
    if (item_id >= 0x504B4200 && item_id <= 0x504B4206)
        return colors[item_id - 0x504B4200];
    if (item_id == 0x504B420E)
        return 0;
    return -1;
}

/* Forward declarations for Rescue receiver (defined below). */
static void p4ap_apply_rescues(Cpu *c, uint64_t root, uint64_t save, const P4APItem *items, size_t count);

/* Read-only observer for Oatchi Training skill changes (active when P4AP_OATCHI_PROBE=1). */
static void p4ap_observe_oatchi_skills(uint64_t save) {
    static uint8_t prev_b2[256];
    static uint8_t prev_b3[256];
    static uint8_t initialized;
    const char *probe = getenv("P4AP_OATCHI_PROBE");
    if (!probe || strcmp(probe, "1") != 0) return;
    if (!save || !mem_guest_readable(save, P4_SAVE_GROWUP_OFF + 0x70u)) return;
    uint64_t tm = save + P4_SAVE_GROWUP_OFF + P4_GROWUP_SKILLSTATE_OFF;
    if (!mem_guest_readable(tm, 0x50u)) return;
    uint64_t data = p4_read64(tm);
    int32_t num = *(const int32_t *)(uintptr_t)(tm + 0x08u);
    if (!data || num <= 0 || num > 256 || !mem_guest_readable(data, (uint64_t)num * 12u)) return;
    for (int32_t i = 0; i < num; ++i) {
        const uint8_t *e = (const uint8_t *)(uintptr_t)(data + (uint64_t)i * 12u);
        uint8_t id = e[0];
        if (!initialized) {
            prev_b2[id] = e[2];
            prev_b3[id] = e[3];
            rt_log("p4ap-training: init skill=%u bytes=%u,%u,%u", id, e[1], e[2], e[3]);
        } else if (prev_b2[id] != e[2] || prev_b3[id] != e[3]) {
            rt_log("p4ap-training: CHANGE skill=%u (%u,%u -> %u,%u)",
                   id, prev_b2[id], prev_b3[id], e[2], e[3]);
            prev_b2[id] = e[2];
            prev_b3[id] = e[3];
        }
    }
    initialized = 1;
}

/* Forward declarations for Area Select helpers (defined below). */
static int p4ap_area_ui_reveal;
static int p4ap_area_read_order(const char *directory, int out_order[6]);
static int p4ap_area_read_sparklium_mode(const char *directory);
static unsigned p4ap_area_slot_camp_id(int slot, const int order[6]);
static int32_t p4ap_area_required_sparklium(int slot, int spark_mode);
static int32_t p4ap_area_current_sparklium(uint64_t save);
static void p4ap_area_apply_order_table(const int order[6]);

static void p4_apply_area_passes(Cpu *c) {
    const char *directory = getenv("P4AP_BRIDGE_DIR");
    char session[sizeof p4_session] = {0};
    size_t count = 0;
    unsigned unlocked;
    int order[6];
    int spark_mode;
    uint64_t root, save, camps;
    int32_t camp_count;
    if (!directory || !p4ap_read_items_cached(directory, session, sizeof session,
                                             p4_items, P4_ITEM_LIMIT, &count) || !session[0]) return;
    if (p4_session[0] && strcmp(p4_session, session)) return;
    if (!p4_session[0]) memcpy(p4_session, session, strlen(session) + 1);
    unlocked = p4ap_area_mask(p4_items, count);
    p4ap_area_read_order(directory, order);
    spark_mode = p4ap_area_read_sparklium_mode(directory);
    p4ap_area_apply_order_table(order);
    root = p4_read64(p4_main + P4_SAVE_ROOT);
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) return;
    save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, P4_CAMPS_AT + 16)) return;
    int32_t cur_spark = p4ap_area_current_sparklium(save);
    camps = p4_read64(save + P4_CAMPS_AT);
    camp_count = *(const int32_t *)(uintptr_t)(save + P4_CAMPS_AT + 8);
    if (!__atomic_load_n(&p4ap_area_ui_reveal, __ATOMIC_ACQUIRE) &&
        camps && camp_count >= 12 && camp_count <= 64 &&
        mem_guest_readable(camps, (uint64_t)camp_count * P4_CAMP_SIZE)) {
        for (int slot = 0; slot < 6; ++slot) {
            unsigned camp_id = p4ap_area_slot_camp_id(slot, order);
            uint8_t *state;
            if (camp_id >= (unsigned)camp_count) continue;
            state = (uint8_t *)(uintptr_t)(camps + camp_id * P4_CAMP_SIZE);
            int has_pass = (slot == 0) || ((unlocked & (1u << (unsigned)(slot - 1))) != 0);
            int32_t req_spark = p4ap_area_required_sparklium(slot, spark_mode);
            int can_enter = has_pass && (cur_spark >= req_spark);
            if (can_enter) {
                /* AreaBaseCampSaveData.Areas[camp_id] holds 20 x { uint8_t CampState, uint8_t bVisited } (0x28 bytes).
                 * EAreaBaseCampState: 0=None, 1=Inactive, 2=Active, 3=Current.
                 * Preserve whichever sub-base the player moved the S.S. Beagle to (k >= 1 == Current),
                 * and only force sub-base 0 to Current when no sub-base is Current yet.
                 * Also repair saves corrupted by older builds where both camp 0 and camp k were 3. */
                int moved_base = -1;
                int any_current = 0;
                for (int k = 0; k < 20; ++k) {
                    uint8_t st = state[k * 2];
                    if (st == 3) {
                        any_current = 1;
                        if (k >= 1) moved_base = k;
                    }
                }
                if (moved_base >= 1) {
                    if (state[0] == 3) {
                        state[0] = 2; /* Active (keep sub-base 0 unlocked, leave Beagle at moved_base) */
                        rt_log("p4ap: restored Beagle to moved camp=%u sub=%d (cleared duplicate Current on sub=0)",
                               camp_id, moved_base);
                    }
                } else if (!any_current) {
                    *state = 3;
                    rt_log("p4ap: activated base camp for slot=%d camp=%u (spark=%d/%d)",
                           slot, camp_id, cur_spark, req_spark);
                }
            } else if (*state >= 3) {
                rt_log("p4ap: locked base camp for slot=%d camp=%u (was %u pass=%d spark=%d/%d)",
                       slot, camp_id, *state, has_pass, cur_spark, req_spark);
                *state = 0;
            }
        }
    }
    /* Enforce progressive Flarlic field cap (20 + 10 * AP Flarlic items, max 100). */
    int32_t flarlic_count = 0;
    for (size_t i = 0; i < count; ++i) {
        if (p4_items[i].item == P4_ITEM_FLARLIC) ++flarlic_count;
    }
    int32_t target_cap = 20 + 10 * flarlic_count;
    if (target_cap > 100) target_cap = 100;
    if (mem_guest_readable(save, P4_SAVE_FLARLIC_CAP + 4)) {
        int32_t *cap_ptr = (int32_t *)(uintptr_t)(save + P4_SAVE_FLARLIC_CAP);
        if (*cap_ptr != target_cap) {
            rt_log("p4ap: enforced Flarlic field cap %d -> %d (ap_flarlic=%d)",
                   *cap_ptr, target_cap, flarlic_count);
            *cap_ptr = target_cap;
        }
    }
    /* Wait until a real save is loaded before applying sandbox overrides (prevents crashing LoadSaveData). */
    int32_t saved_num = mem_guest_readable(save, 0x8cu) ? *(const int32_t *)(uintptr_t)(save + 0x88u) : 0;
    int save_ready = !__atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED) && saved_num > 0;
    /* Apply received individual AP Onions to UniteOnyon (save+0x668), UnionPikmin (save+0x658),
       and OnyonPikminNum (save+0x290: TArray<TArray<int32_t>> indexed by EPikminColor, [leaf, bud, flower, ?]).
       When onion-mode.native is 1 (randomize_red_onion), also lock Red (color 0) and zero its Onion count. */
    if (save_ready && mem_guest_readable(save, 0x678)) {
        int rand_red = p4ap_read_onion_mode(directory);
        unsigned onion_mask = 0u;
        for (size_t i = 0; i < count; ++i) {
            int color = p4ap_onion_color_for_item(p4_items[i].item);
            if (color >= 0 && color < 16)
                onion_mask |= (1u << (unsigned)color);
        }
        uint64_t up_data = p4_read64(save + P4_SAVE_UNION_PIKMIN);
        int32_t up_count = *(const int32_t *)(uintptr_t)(save + P4_SAVE_UNION_PIKMIN + 8u);
        uint64_t uo_data = p4_read64(save + P4_SAVE_UNITE_ONYON);
        int32_t uo_count = *(const int32_t *)(uintptr_t)(save + P4_SAVE_UNITE_ONYON + 8u);
        uint64_t op_data = p4_read64(save + P4_SAVE_ONYON_PIKMIN_NUM);
        int32_t op_count = *(const int32_t *)(uintptr_t)(save + P4_SAVE_ONYON_PIKMIN_NUM + 8u);
        if (up_data && up_count > 0 && up_count <= 32 && mem_guest_readable(up_data, (uint64_t)up_count) &&
            uo_data && uo_count > 0 && uo_count <= 32 && mem_guest_readable(uo_data, (uint64_t)uo_count)) {
            int op_valid = (op_data && op_count > 0 && op_count <= 32 &&
                            mem_guest_readable(op_data, (uint64_t)op_count * 16u));
            static const int managed_colors[8] = {0, 1, 2, 3, 4, 5, 6, 7};
            for (unsigned j = 0; j < 8; ++j) {
                int color = managed_colors[j];
                if (color == 0 && !rand_red) {
                    /* Even when Red Onion is vanilla, clamp the Day-1-skip starting count (13) down to 5 once per session. */
                    static char red_clamp_session[256];
                    if (op_valid && color < op_count && p4_session[0] && strcmp(red_clamp_session, p4_session) != 0) {
                        uint64_t eptr = p4_read64(op_data);
                        int32_t op_ecnt = *(const int32_t *)(uintptr_t)(op_data + 8u);
                        if (eptr && op_ecnt > 0 && op_ecnt <= 8 && mem_guest_readable(eptr, (uint64_t)op_ecnt * 4u)) {
                            int32_t *op_leaf = (int32_t *)(uintptr_t)eptr;
                            int32_t total = 0;
                            for (int32_t m = 0; m < op_ecnt; ++m) total += op_leaf[m];
                            if (total > 0) {
                                const char *jdir = getenv("P4AP_JOURNAL_DIR");
                                char flag_path[4096] = {0};
                                int already_done = 0;
                                if (jdir && *jdir && snprintf(flag_path, sizeof flag_path, "%s/red-start-clamped.flag", jdir) < (int)sizeof flag_path) {
                                    FILE *rf = fopen(flag_path, "rb");
                                    if (rf) {
                                        char saved_ses[256] = {0};
                                        if (fgets(saved_ses, sizeof saved_ses, rf)) {
                                            size_t len = strlen(saved_ses);
                                            while (len > 0 && (saved_ses[len - 1] == '\n' || saved_ses[len - 1] == '\r'))
                                                saved_ses[--len] = 0;
                                            if (!strcmp(saved_ses, p4_session)) already_done = 1;
                                        }
                                        fclose(rf);
                                    }
                                }
                                if (!already_done && total > 5 && total <= 13) {
                                    int32_t before = total;
                                    for (int32_t m = 0; m < op_ecnt; ++m) op_leaf[m] = 0;
                                    op_leaf[0] = 5;
                                    rt_log("p4ap: clamped vanilla starting Red Onion Pikmin %d -> 5", before);
                                }
                                if (!already_done && jdir && *jdir && flag_path[0]) {
                                    FILE *wf = fopen(flag_path, "wb");
                                    if (wf) {
                                        fprintf(wf, "%s\n", p4_session);
                                        fclose(wf);
                                    }
                                }
                                strncpy(red_clamp_session, p4_session, sizeof red_clamp_session - 1);
                                red_clamp_session[sizeof red_clamp_session - 1] = 0;
                            }
                        }
                    }
                    continue;
                }
                if (color >= up_count || color >= uo_count) continue;
                uint8_t *up = (uint8_t *)(uintptr_t)(up_data + (uint64_t)color);
                uint8_t *uo = (uint8_t *)(uintptr_t)(uo_data + (uint64_t)color);
                int32_t *op_leaf = NULL;
                int32_t op_ecnt = 0;
                if (op_valid && color < op_count) {
                    uint64_t eptr = p4_read64(op_data + (uint64_t)color * 16u);
                    op_ecnt = *(const int32_t *)(uintptr_t)(op_data + (uint64_t)color * 16u + 8u);
                    if (eptr && op_ecnt > 0 && op_ecnt <= 8 && mem_guest_readable(eptr, (uint64_t)op_ecnt * 4u))
                        op_leaf = (int32_t *)(uintptr_t)eptr;
                }
                if (onion_mask & (1u << (unsigned)color)) {
                    static unsigned onion_clamped_mask;
                    int was_locked = (*uo == 0 || *up == 0);
                    int needs_clamp = (rand_red && color == 0 && !(onion_clamped_mask & (1u << (unsigned)color)));
                    if (was_locked || needs_clamp) {
                        *uo = 1;
                        *up = 1;
                        if (op_leaf) {
                            int32_t total = 0;
                            for (int32_t m = 0; m < op_ecnt; ++m) total += op_leaf[m];
                            int32_t before = total;
                            if (total < 5 || (rand_red && color == 0 && total != 5)) {
                                for (int32_t m = 0; m < op_ecnt; ++m) op_leaf[m] = 0;
                                op_leaf[0] = 5;
                                total = 5;
                            }
                            onion_clamped_mask |= (1u << (unsigned)color);
                            rt_log("p4ap: Onion color %d Pikmin %d -> %d", color, before, total);
                        }
                    }
                } else if (rand_red && color == 0) {
                    if (*uo != 0 || *up != 0) {
                        *uo = 0;
                        *up = 0;
                        rt_log("p4ap: locked Red Onion (color 0, awaiting AP Red Onion)");
                    }
                    if (op_leaf) {
                        for (int32_t m = 0; m < op_ecnt; ++m) {
                            if (op_leaf[m] != 0) {
                                op_leaf[m] = 0;
                                rt_log("p4ap: zeroed Red Onion Pikmin slot %d (awaiting AP Red Onion)", m);
                            }
                        }
                    }
                }
            }
        }
    }
    /* Enforce Oatchi Rush (0x504B420C) when oatchi-mode.native is 1. */
    if (save_ready) {
        p4ap_apply_oatchi_rush(c, save, directory, p4_items, count);
        p4ap_observe_oatchi_skills(save);
        p4ap_apply_rescues(c, root, save, p4_items, count);
        /* Live Sparklium milestone checks ('S * <amount> <location_id>' rows in locations.native). */
        const char *journal = getenv("P4AP_JOURNAL_DIR");
        if (cur_spark > 0 && journal && *journal && p4_location_session[0] && p4_location_count > 0) {
            static int64_t sent_spark_ids[256];
            static size_t sent_spark_count;
            static char sent_spark_session[256];
            if (strcmp(sent_spark_session, p4_location_session) != 0) {
                sent_spark_count = 0;
                strncpy(sent_spark_session, p4_location_session, sizeof sent_spark_session - 1);
                sent_spark_session[sizeof sent_spark_session - 1] = 0;
            }
            for (size_t j = 0; j < p4_location_count; ++j) {
                P4Location *row = &p4_locations[j];
                if (row->type != 'S') continue;
                int32_t threshold = atoi(row->name);
                if (threshold <= 0 || cur_spark < threshold) continue;
                int already = 0;
                for (size_t s = 0; s < sent_spark_count; ++s) {
                    if (sent_spark_ids[s] == row->id) { already = 1; break; }
                }
                if (already) continue;
                if (p4ap_record_check(directory, journal, p4_location_session, row->id, 0)) {
                    if (sent_spark_count < sizeof sent_spark_ids / sizeof sent_spark_ids[0])
                        sent_spark_ids[sent_spark_count++] = row->id;
                    rt_log("p4ap-sparklium: reached %d (threshold %d) -> loc=%lld",
                           cur_spark, threshold, (long long)row->id);
                }
            }
        }
    }
    /* Automatic story goal triggers: rescue_olimar (0x1268) and olimar_shipwreck (0x1269). */
    if (save_ready && !p4ap_goal_sent && mem_guest_readable(save, 0x126cu)) {
        const char *gtype = p4ap_read_goal_type(directory);
        const char *journal = getenv("P4AP_JOURNAL_DIR");
        int hit = 0;
        if (gtype[0] && !strcmp(gtype, "rescue_olimar") && *(const uint8_t *)(uintptr_t)(save + P4_SAVE_POST_ENDING))
            hit = 1;
        else if (gtype[0] && !strcmp(gtype, "olimar_shipwreck") && *(const uint8_t *)(uintptr_t)(save + P4_SAVE_POST_ENDING_HERO))
            hit = 1;
        if (hit && journal && *journal && p4ap_record_check(directory, journal, session, P4_GOAL_LOCATION, 1)) {
            p4ap_goal_sent = 1;
            rt_log("p4ap: story goal '%s' triggered automatically!", gtype);
        }
    }
    /* Sandbox-only helper: add live Sparklium via AddSparklium (0x1ca96e0) + AddOtakaraSparklium (0x1cabf10). */
    static int test_kira_hud_dumped;
    if (save_ready && mem_guest_readable(save, 0xad0)) {
        const char *env = getenv("P4AP_TEST_KIRA");
        if (env && *env) {
            int32_t val = (int32_t)strtol(env, NULL, 10);
            if (val >= 0 && val <= 999999) {
                int32_t *fame_ptr = (int32_t *)(uintptr_t)(save + P4_SAVE_FAME_POINT);
                int32_t *kira_ptr = (int32_t *)(uintptr_t)(save + P4_SAVE_TOTAL_KIRA);
                int32_t *otakara_ptr = (int32_t *)(uintptr_t)(save + 0x328u);
                int32_t gensei = *(const int32_t *)(uintptr_t)(save + 0x324u);
                uint64_t spark_mgr = mem_guest_readable(p4_main + P4_SPARK_MGR_ROOT, 8)
                    ? p4_read64(p4_main + P4_SPARK_MGR_ROOT) : 0;
                if (*fame_ptr < val || *kira_ptr < val) {
                    int32_t delta = val - *fame_ptr;
                    if (delta > 0 && spark_mgr && c) {
                        uint64_t saved_x[9];
                        __uint128_t saved_v[8];
                        memcpy(saved_x, c->x, sizeof saved_x);
                        memcpy(saved_v, c->v, sizeof saved_v);
                        rt_log("p4ap-sandbox: calling AddSparklium(mgr=0x%llx, delta=%d, notify=1)+AddOtakaraSparklium [%d -> %d]",
                               (unsigned long long)spark_mgr, delta, *fame_ptr, val);
                        rt_call(c, p4_main + P4_ADD_SPARKLIUM, 3, spark_mgr, (uint64_t)(uint32_t)delta, 1ull);
                        rt_call(c, p4_main + P4_ADD_OTAKARA_SPARKLIUM, 2, spark_mgr, (uint64_t)(uint32_t)delta);
                        memcpy(c->x, saved_x, sizeof saved_x);
                        memcpy(c->v, saved_v, sizeof saved_v);
                    } else {
                        *fame_ptr = val;
                    }
                    *kira_ptr = val;
                    *otakara_ptr = val > gensei ? val - gensei : val;
                }
                if (!test_kira_hud_dumped) {
                    test_kira_hud_dumped = 1;
                    char wpath[4096];
                    if (directory && snprintf(wpath, sizeof wpath, "%s/spark-widget-probe.txt", directory) < (int)sizeof wpath) {
                        FILE *wf = fopen(wpath, "wb");
                        if (wf) {
                            uint64_t gmgr = mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8) ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
                            uint64_t uimgr = (gmgr && mem_guest_readable(gmgr, 0x520u)) ? p4_read64(gmgr + 0x510u) : 0;
                            fprintf(wf, "gmgr=0x%llx uimgr=0x%llx fame=%d prev_kira=%d cur_kira=%d\n",
                                    (unsigned long long)gmgr, (unsigned long long)uimgr, *fame_ptr,
                                    *(const int32_t *)(uintptr_t)(save + P4_SAVE_PREV_TOTAL_KIRA), *kira_ptr);
                            if (uimgr && mem_guest_readable(uimgr, 0x400u)) {
                                for (uint32_t off = 0; off < 0x400u; off += 8) {
                                    uint64_t obj = p4_read64(uimgr + off);
                                    if (!obj || obj < 0x100000000ull || !mem_guest_readable(obj, 0x20u)) continue;
                                    uint64_t cls = p4_read64(obj + 0x10u);
                                    char cname[128] = "";
                                    if (!cls || !mem_guest_readable(cls, 0x20u) ||
                                        !p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18u), cname, sizeof cname)) continue;
                                    if (strstr(cname, "Hud") || strstr(cname, "Kira") || strstr(cname, "Spark") ||
                                        strstr(cname, "Fame") || strstr(cname, "Day") || strstr(cname, "UI")) {
                                        fprintf(wf, "uimgr+0x%x -> %s (0x%llx)\n", off, cname, (unsigned long long)obj);
                                        if (mem_guest_readable(obj, 0x500u)) {
                                            for (uint32_t k = 0; k < 0x500u; k += 4) {
                                                int32_t v = *(const int32_t *)(uintptr_t)(obj + k);
                                                if (v == 300 || v == val) fprintf(wf, "  +0x%x=%d\n", k, v);
                                            }
                                        }
                                    }
                                }
                            }
                            fclose(wf);
                        }
                    }
                }
            }
        }
    }
    /* Keep PreviousStorySummary.TotalKira (save+0x594) synced with FamePoint (save+0xac8) everywhere
       so the top-right Sparklium HUD counter never lags behind real AP Sparklium deliveries. */
    if (save_ready && mem_guest_readable(save, 0xad0)) {
        int32_t fame = *(const int32_t *)(uintptr_t)(save + P4_SAVE_FAME_POINT);
        int32_t *prev_kira = (int32_t *)(uintptr_t)(save + P4_SAVE_PREV_TOTAL_KIRA);
        int32_t *cur_kira = (int32_t *)(uintptr_t)(save + P4_SAVE_TOTAL_KIRA);
        if (fame > 0 && fame <= 999999) {
            if (*prev_kira >= 0 && *prev_kira < fame) {
                rt_log("p4ap: synced HUD TotalKira save+0x594 %d -> %d", *prev_kira, fame);
                *prev_kira = fame;
            }
            if (*cur_kira >= 0 && *cur_kira < fame) {
                *cur_kira = fame;
            }
        }
    }
    /* Sandbox-only helper: clear UnionPikmin (save+0x658) & UniteOnyon (save+0x668) uint8_t flags. */
    static int test_clear_pikmin_done;
    if (save_ready && !test_clear_pikmin_done && mem_guest_readable(save, 0x678)) {
        const char *env = getenv("P4AP_TEST_CLEAR_PIKMIN");
        if (env && !strcmp(env, "1")) {
            uint64_t up_data = p4_read64(save + 0x658u);
            int32_t up_count = *(const int32_t *)(uintptr_t)(save + 0x660u);
            int cleared = 0;
            if (up_data && up_count > 0 && up_count <= 32 &&
                mem_guest_readable(up_data, (uint64_t)up_count)) {
                for (int32_t i = 0; i < up_count; ++i) {
                    uint8_t *flag = (uint8_t *)(uintptr_t)(up_data + (uint64_t)i);
                    if (*flag != 0) { *flag = 0; ++cleared; }
                }
            }
            uint64_t uo_data = p4_read64(save + 0x668u);
            int32_t uo_count = *(const int32_t *)(uintptr_t)(save + 0x670u);
            int unflagged = 0;
            if (uo_data && uo_count > 0 && uo_count <= 32 &&
                mem_guest_readable(uo_data, (uint64_t)uo_count)) {
                for (int32_t i = 0; i < uo_count; ++i) {
                    uint8_t *flag = (uint8_t *)(uintptr_t)(uo_data + (uint64_t)i);
                    if (*flag != 0) { *flag = 0; ++unflagged; }
                }
            }
            rt_log("p4ap-sandbox: cleared %d UnionPikmin flags and %d UniteOnyon flags", cleared, unflagged);
            test_clear_pikmin_done = 1;
        }
    }
}

static int p4ap_is_first_mission_title(const char *display) {
    if (!display || !display[0] || !strstr(display, "Olimar")) return 0;
    if (strstr(display, "El rescate de")) return 1;
    if (strstr(display, "Rescue")) return 1;
    return 0;
}

static int p4ap_is_shepherd_name(const char *display) {
    if (!display || !display[0]) return 0;
    /* Strip UE markup tags [...] and check exact speaker name. */
    char clean[128];
    size_t n = 0;
    for (const char *p = display; *p && n + 1 < sizeof clean; ) {
        if (*p == '[') {
            const char *end = strchr(p, ']');
            if (end) { p = end + 1; continue; }
        }
        clean[n++] = *p++;
    }
    clean[n] = 0;
    return !strcmp(clean, "Shepherd") || !strcmp(clean, "Shepperd");
}

static void p4ap_update_mission_card_visibility(void) {
    static int last_vis = -1;
    int vis = 0;
    for (int i = 0; i < 2; ++i) {
        uint64_t w = p4ap_mission_info_w[i];
        if (!w || !mem_guest_readable(w, 0xd0)) continue;
        uint8_t v = *(const uint8_t *)(uintptr_t)(w + 0xc3);
        if (v == 0 || v == 3 || v == 4) {
            /* Walk up a couple of outer widgets to confirm the notice itself is visible. */
            int ok = 1;
            uint64_t outer = p4_read64(w + 0x20);
            for (int depth = 0; depth < 6 && outer; ++depth) {
                if (!mem_guest_readable(outer, 0xd0)) break;
                char cname[64] = "";
                p4ap_object_class_name(outer, cname, sizeof cname);
                if (strstr(cname, "MissionNotice") || strstr(cname, "MainMission")) {
                    uint8_t ov = *(const uint8_t *)(uintptr_t)(outer + 0xc3);
                    if (ov == 1 || ov == 2) ok = 0;
                }
                outer = p4_read64(outer + 0x20);
            }
            if (ok) { vis = 1; break; }
        }
    }
    __atomic_store_n(&p4ap_mission_card_visible, vis, __ATOMIC_RELAXED);
    if (vis != last_vis && (p4ap_mission_info_w[0] || p4ap_mission_info_w[1])) {
        last_vis = vis;
        p4ap_mission_log("card-vis=%d w0=%llx w1=%llx", vis,
                         (unsigned long long)p4ap_mission_info_w[0],
                         (unsigned long long)p4ap_mission_info_w[1]);
    }
}

static int p4ap_card_complete;

static void p4ap_fast_scan_mission_text(Cpu *c, int check_candidates) {
    static uint64_t cls_rich_text;
    static uint32_t sweep_cursor;
    static int init_done;
    static uint64_t cand_objs[512];
    static uint64_t cand_last_td[512];
    static char cand_names[512][32];
    static unsigned cand_n;
    static uint64_t seen_objs[128];
    static char seen_texts[128][96];
    static unsigned seen_n;
    static unsigned cand_logged;
    static int title_done, client_done;
    if (!p4_main || !p4ap_text_set_original) return;
    p4ap_load_goal();
    if (!p4ap_goal_message[0]) return;
    /* Once the mission card's text, title and client are all replaced and the
     * widgets are still alive, stop sweeping GUObjectArray completely (0 FPS cost). */
    if (p4ap_card_complete) {
        if ((p4ap_mission_info_w[0] && mem_guest_readable(p4ap_mission_info_w[0], 0x20)) ||
            (p4ap_mission_info_w[1] && mem_guest_readable(p4ap_mission_info_w[1], 0x20)))
            return;
        p4ap_card_complete = 0;
        p4ap_mission_info_w[0] = p4ap_mission_info_w[1] = 0;
        title_done = client_done = 0;
    }
    if (!mem_guest_readable(p4_main + P4_AREA_GUOBJ_CHUNKS, 8) || !mem_guest_readable(p4_main + P4_AREA_GUOBJ_COUNT, 4)) return;
    uint64_t chunks = p4_read64(p4_main + P4_AREA_GUOBJ_CHUNKS);
    uint32_t count = *(const uint32_t *)(uintptr_t)(p4_main + P4_AREA_GUOBJ_COUNT);
    if (!chunks || count > 2000000) return;

    if (!cls_rich_text) {
        for (uint32_t i = 0; i < count; ++i) {
            if (!mem_guest_readable(chunks + (uint64_t)(i >> 16) * 8, 8)) continue;
            uint64_t chunk = p4_read64(chunks + (uint64_t)(i >> 16) * 8);
            if (!chunk) continue;
            uint64_t slot = chunk + (uint64_t)(i & 0xffff) * 0x18;
            if (!mem_guest_readable(slot, 8)) continue;
            uint64_t obj = p4_read64(slot);
            if (!obj || !mem_guest_readable(obj, 0x20)) continue;
            uint64_t cls = p4_read64(obj + 0x10);
            if (!cls || !mem_guest_readable(cls, 0x20)) continue;
            char cname[64];
            if (p4_name(*(const uint32_t *)(uintptr_t)(cls + 0x18), cname, sizeof cname) &&
                !strcmp(cname, "CarrotRichTextBlock")) {
                cls_rich_text = cls;
                p4ap_mission_log("fast-init cls_rich_text=%llx objects=%u", (unsigned long long)cls, count);
                uint64_t vt = p4_read64(obj);
                if (vt && mem_guest_readable(vt + 0x260, 0x140)) {
                    for (unsigned off = 0x260; off < 0x3a0; off += 0x20) {
                        p4ap_mission_log("vt+%x: %llx %llx %llx %llx", off,
                            (unsigned long long)(p4_read64(vt + off + 0x00) - p4_main),
                            (unsigned long long)(p4_read64(vt + off + 0x08) - p4_main),
                            (unsigned long long)(p4_read64(vt + off + 0x10) - p4_main),
                            (unsigned long long)(p4_read64(vt + off + 0x18) - p4_main));
                    }
                }
                break;
            }
        }
        if (!cls_rich_text) return;
    }

    /* Chunk-batched rotating sweep: 4096 slots per slice, checking each chunk
     * slice once. Auto-stops completely once the mission card is replaced. */
    if (sweep_cursor >= count) sweep_cursor = 0;
    uint32_t end = sweep_cursor + 4096;
    if (end > count) end = count;
    uint32_t i = sweep_cursor;
    while (i < end) {
        uint32_t ci = i >> 16;
        uint32_t in_chunk = i & 0xffff;
        uint32_t chunk_end = (ci + 1) << 16;
        if (chunk_end > end) chunk_end = end;
        uint32_t batch = chunk_end - i;
        uint64_t chunk = mem_guest_readable(chunks + (uint64_t)ci * 8, 8)
            ? p4_read64(chunks + (uint64_t)ci * 8) : 0;
        if (!chunk || !mem_guest_readable(chunk + (uint64_t)in_chunk * 0x18, (uint64_t)batch * 0x18)) {
            i = chunk_end;
            continue;
        }
        for (; i < chunk_end; ++i) {
            uint64_t obj = p4_read64(chunk + (uint64_t)(i & 0xffff) * 0x18);
            if (!obj || !mem_guest_readable(obj, 0x20)) continue;
            if (p4_read64(obj + 0x10) != cls_rich_text) continue;
            char wname[96];
            if (!p4_name(*(const uint32_t *)(uintptr_t)(obj + 0x18), wname, sizeof wname)) continue;
            if (strcmp(wname, "F_InfoText_000") && strcmp(wname, "F_InfoText_001") &&
                strcmp(wname, "F_MissionName_01") && strcmp(wname, "F_Name_000")) continue;
            int exists = 0;
            for (unsigned k = 0; k < cand_n; ++k) {
                if (cand_objs[k] == obj) { exists = 1; break; }
            }
            if (!exists && cand_n < 512) {
                cand_objs[cand_n] = obj;
                cand_last_td[cand_n] = 0;
                strncpy(cand_names[cand_n], wname, 31);
                cand_names[cand_n][31] = 0;
                ++cand_n;
            }
        }
    }
    sweep_cursor = end >= count ? 0 : end;
    if (!check_candidates) return;

    uint64_t x[9];
    __uint128_t v[8];
    int saved = 0;
    unsigned replaced = 0;
    unsigned keep = 0;
    for (unsigned k = 0; k < cand_n; ++k) {
        uint64_t obj = cand_objs[k];
        if (!obj || !mem_guest_readable(obj, 0x150) || p4_read64(obj + 0x10) != cls_rich_text) continue;
        uint64_t td = p4_read64(obj + 0x138u);
        uint64_t last_td = cand_last_td[k];
        if (keep != k) {
            cand_objs[keep] = obj;
            cand_last_td[keep] = last_td;
            memcpy(cand_names[keep], cand_names[k], 32);
        }
        const char *wname = cand_names[keep];
        unsigned idx = keep++;
        if (td && td == last_td) continue;
        cand_last_td[idx] = td;
        if (!saved) {
            memcpy(x, c->x, sizeof x);
            memcpy(v, c->v, sizeof v);
            saved = 1;
        }
        char display[1024];
        int ok = p4ap_ftext_display(c, obj + 0x138u, display, sizeof display);
        if (!init_done && cand_logged < 20) {
            ++cand_logged;
            p4ap_mission_log("fast-cand widget=%s obj=%llx td=%llx ok=%d text=%.120s",
                             wname, (unsigned long long)obj,
                             (unsigned long long)td, ok, ok ? display : "");
        }
        if (!ok) continue;
        int pak_baked = getenv("P4AP_PAK_PATCH") != NULL;
        if (!strcmp(wname, "F_MissionName_01")) {
            if (pak_baked) {
                title_done = 1;
            } else if (p4ap_is_first_mission_title(display)) {
                uint64_t title_ft = p4ap_make_ftext(c, "Goal: Archipelago", &p4ap_title_ftext);
                if (title_ft) {
                    c->x[0] = obj;
                    c->x[1] = title_ft;
                    p4ap_text_set_original(c);
                    cand_last_td[idx] = p4_read64(obj + 0x138u);
                    title_done = 1;
                    ++replaced;
                    p4ap_mission_log("fast-replaced-title widget=%s obj=%llx prev=%.120s", wname,
                                     (unsigned long long)obj, display);
                }
            }
        } else if (!strcmp(wname, "F_Name_000")) {
            if (pak_baked) {
                client_done = 1;
            } else if (!(p4ap_mission_info_w[0] || p4ap_mission_info_w[1])) {
                /* Wait until the mission card is detected before caching F_Name_000,
                 * otherwise Shepherd is skipped on every future pass. */
                cand_last_td[idx] = 0;
            } else if (p4ap_is_shepherd_name(display)) {
                uint64_t client_ft = p4ap_make_ftext(c, "Archipelago", &p4ap_client_ftext);
                if (client_ft) {
                    c->x[0] = obj;
                    c->x[1] = client_ft;
                    p4ap_text_set_original(c);
                    cand_last_td[idx] = p4_read64(obj + 0x138u);
                    client_done = 1;
                    ++replaced;
                    p4ap_mission_log("fast-replaced-client widget=%s obj=%llx prev=%.120s", wname,
                                     (unsigned long long)obj, display);
                }
            }
        } else if (pak_baked && p4ap_is_goal_text(display)) {
            if (!strcmp(wname, "F_InfoText_000")) p4ap_mission_info_w[0] = obj;
            else p4ap_mission_info_w[1] = obj;
            title_done = client_done = 1;
            p4ap_mission_log("pak-baked-card widget=%s obj=%llx", wname, (unsigned long long)obj);
        } else if (!pak_baked && p4ap_is_first_mission_text(display)) {
            int was_missing = !(p4ap_mission_info_w[0] || p4ap_mission_info_w[1]);
            if (!strcmp(wname, "F_InfoText_000")) p4ap_mission_info_w[0] = obj;
            else p4ap_mission_info_w[1] = obj;
            if (was_missing) {
                for (unsigned m = 0; m < cand_n; ++m)
                    if (!strcmp(cand_names[m], "F_Name_000")) cand_last_td[m] = 0;
            }
            uint64_t goal = p4ap_make_goal_ftext(c);
            if (goal) {
                c->x[0] = obj;
                c->x[1] = goal;
                p4ap_text_set_original(c);
                cand_last_td[idx] = p4_read64(obj + 0x138u);
                ++replaced;
                rt_log("p4ap: fast-scan replaced widget=%s with the Archipelago goal", wname);
                p4ap_mission_log("fast-replaced widget=%s obj=%llx prev=%.140s", wname,
                                 (unsigned long long)obj, display);
            }
        } else if (display[0]) {
            int already = 0;
            for (unsigned s = 0; s < seen_n; ++s) {
                if (seen_objs[s] == obj && !strncmp(seen_texts[s], display, 95)) {
                    already = 1;
                    break;
                }
            }
            if (!already && seen_n < 128) {
                seen_objs[seen_n] = obj;
                strncpy(seen_texts[seen_n], display, 95);
                seen_texts[seen_n][95] = 0;
                ++seen_n;
                p4ap_mission_log("fast-seen widget=%s obj=%llx text=%.180s", wname,
                                 (unsigned long long)obj, display);
            }
        }
    }
    cand_n = keep;
    if (saved) {
        memcpy(c->x, x, sizeof x);
        memcpy(c->v, v, sizeof v);
    }
    if ((p4ap_mission_info_w[0] || p4ap_mission_info_w[1]) && title_done && client_done) {
        p4ap_card_complete = 1;
        p4ap_mission_log("card-complete: stopped GUObjectArray sweep");
    }
    if (!init_done || replaced) {
        init_done = 1;
        p4ap_mission_log("fast-summary objects=%u candidates=%u replaced=%u", count, cand_n, replaced);
    }
}

static int p4ap_load_treasure_items(const char *dir) {
    char path[4096], line[128];
    FILE *file;
    int n;
    if (p4_treasure_map_loaded) return p4_treasure_map_count > 0;
    p4_treasure_map_loaded = 1;
    p4_treasure_map_count = 0;
    if (!dir || !*dir) return 0;
    n = snprintf(path, sizeof path, "%s/treasure-items.native", dir);
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "rb"))) return 0;
    if (!fgets(line, sizeof line, file) || strcmp(line, "P4TR1\n")) {
        fclose(file);
        return 0;
    }
    while (fgets(line, sizeof line, file) && p4_treasure_map_count < P4_MAX_TREASURE_ITEMS) {
        long long id = 0;
        char code[48] = {0};
        int spark = 0;
        int parsed = sscanf(line, "%lld %47s %d", &id, code, &spark);
        if (parsed >= 2 && id > 0 && code[0]) {
            P4TreasureMap *m = &p4_treasure_map[p4_treasure_map_count++];
            m->item_id = (int64_t)id;
            memcpy(m->code, code, sizeof m->code);
            m->code[sizeof m->code - 1] = 0;
            m->sparklium = spark > 0 && spark <= 10000 ? spark : 0;
            m->fname_index = 0;
            m->fname_resolved = 0;
        }
    }
    fclose(file);
    rt_log("p4ap: loaded %zu treasure item mappings", p4_treasure_map_count);
    return p4_treasure_map_count > 0;
}

static int p4ap_find_fname(const char *target, uint32_t *out_index) {
    size_t tlen = strlen(target);
    if (!tlen || tlen > 47 || !out_index) return 0;
    /* Scan FNamePool blocks (UE4.27) strictly read-only. */
    uint64_t pool_base = p4_main + P4_FNAME_POOL + 0x28u;
    for (uint32_t blk = 0; blk < 256; ++blk) {
        uint64_t slot = pool_base + (uint64_t)blk * 8;
        if (!mem_guest_readable(slot, 8)) break;
        uint64_t block = p4_read64(slot);
        if (!block || !mem_guest_readable(block, 2)) break;
        uint32_t off = 0;
        while (off < 0x20000u) {
            uint64_t entry = block + off;
            if (!mem_guest_readable(entry, 2)) break;
            const uint8_t *bytes = (const uint8_t *)(uintptr_t)entry;
            unsigned header = bytes[0] | ((unsigned)bytes[1] << 8);
            unsigned len = header >> 6;
            if (!len) break;
            int wide = header & 1;
            uint32_t str_bytes = wide ? len * 2u : len;
            if (!wide && len == tlen && mem_guest_readable(entry + 2, len) &&
                memcmp(bytes + 2, target, len) == 0) {
                *out_index = (blk << 16) | (off >> 1);
                return 1;
            }
            uint32_t advance = 2u + str_bytes;
            if (advance & 1u) advance++;
            off += advance;
        }
    }
    return 0;
}

static void p4ap_load_granted_cursor(const char *journal, const char *session) {
    if (!strcmp(p4_last_granted_session, session)) return;
    p4_last_granted_idx = -1;
    size_t slen = strlen(session);
    if (slen < sizeof p4_last_granted_session) memcpy(p4_last_granted_session, session, slen + 1);
    else p4_last_granted_session[0] = 0;
    if (!journal || !*journal) return;
    char path[4096], line[4096];
    int n = snprintf(path, sizeof path, "%s/granted-treasures.txt", journal);
    FILE *file;
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "rb"))) return;
    if (fgets(line, sizeof line, file)) {
        size_t l = strlen(line);
        while (l && (line[l - 1] == '\n' || line[l - 1] == '\r')) line[--l] = 0;
        if (!strcmp(line, session)) {
            long long idx = -1;
            if (fscanf(file, "%lld", &idx) == 1 && idx >= -1) p4_last_granted_idx = (int64_t)idx;
        }
    }
    fclose(file);
}

static void p4ap_save_granted_cursor(const char *journal, const char *session, int64_t idx) {
    p4_last_granted_idx = idx;
    if (!journal || !*journal) return;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/granted-treasures.txt", journal);
    FILE *file;
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "wb"))) return;
    fprintf(file, "%s\n%lld\n", session, (long long)idx);
    fclose(file);
}

/* P4_ADD_OTAKARA_SPARKLIUM is defined in p4ap_offsets.h. */

static void p4ap_grant_received_treasures(Cpu *c) {
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    char session[4096] = {0};
    P4APItem items[256];
    size_t count = 0;
    uint64_t root, save;
    if (!dir || __atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED)) return;
    if (!p4ap_load_treasure_items(dir)) return;
    root = p4_read64(p4_main + P4_SAVE_ROOT);
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) return;
    save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, 0xf98)) return;
    if (*(const int32_t *)(uintptr_t)(save + 0x88u) <= 0) return;
    if (!p4ap_read_items_cached(dir, session, sizeof session, items, 256, &count) || !session[0]) return;
    p4ap_load_granted_cursor(journal, session);
    /* Deliver at most one AP treasure's Sparklium per tick via AddSparklium (safe, no freeze). */
    for (size_t i = 0; i < count; ++i) {
        if (items[i].index <= p4_last_granted_idx) continue;
        P4TreasureMap *hit = NULL;
        for (size_t k = 0; k < p4_treasure_map_count; ++k) {
            if (p4_treasure_map[k].item_id == items[i].item) {
                hit = &p4_treasure_map[k];
                break;
            }
        }
        if (!hit) continue;
        uint64_t spark_mgr = mem_guest_readable(p4_main + P4_SPARK_MGR_ROOT, 8)
            ? p4_read64(p4_main + P4_SPARK_MGR_ROOT) : 0;
        if (hit->sparklium > 0 && spark_mgr && c) {
            uint64_t saved_x[9];
            __uint128_t saved_v[8];
            memcpy(saved_x, c->x, sizeof saved_x);
            memcpy(saved_v, c->v, sizeof saved_v);
            rt_call(c, p4_main + P4_ADD_SPARKLIUM, 3, spark_mgr, (uint64_t)(uint32_t)hit->sparklium, 1ull);
            rt_call(c, p4_main + P4_ADD_OTAKARA_SPARKLIUM, 2, spark_mgr, (uint64_t)(uint32_t)hit->sparklium);
            memcpy(c->x, saved_x, sizeof saved_x);
            memcpy(c->v, saved_v, sizeof saved_v);
            {
                int32_t fame = *(const int32_t *)(uintptr_t)(save + P4_SAVE_FAME_POINT);
                int32_t *prev_kira = (int32_t *)(uintptr_t)(save + P4_SAVE_PREV_TOTAL_KIRA);
                int32_t *cur_kira = (int32_t *)(uintptr_t)(save + P4_SAVE_TOTAL_KIRA);
                if (*prev_kira < fame) *prev_kira = fame;
                if (*cur_kira < fame) *cur_kira = fame;
            }
            rt_log("p4ap: granted AP treasure %s +%d Sparklium (idx=%lld item=%lld)",
                   hit->code, hit->sparklium, (long long)items[i].index, (long long)items[i].item);
        }
        p4ap_save_granted_cursor(journal, session, items[i].index);
        break;
    }
}

#define P4_SAVE_PHOTON_BALL_NUM 0xad4u
#define P4_SAVE_PIECES_NUM      0xad8u
#define P4_SAVE_TSUYU_NUM       0xae8u
/* Filler delivery helpers are defined in p4ap_offsets.h. */
#define P4_ITEM_FILLER_BASE     0x504B4400

static int64_t p4_last_filler_idx = -1;
static char p4_filler_session[4096];

static void p4ap_load_filler_cursor(const char *journal, const char *session) {
    if (!strcmp(p4_filler_session, session)) return;
    memcpy(p4_filler_session, session, strlen(session) + 1);
    p4_last_filler_idx = -1;
    if (!journal || !*journal) return;
    char path[4096], line[4096];
    int n = snprintf(path, sizeof path, "%s/granted-fillers.txt", journal);
    FILE *file;
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "rb"))) return;
    if (fgets(line, sizeof line, file)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!strcmp(line, session) && fgets(line, sizeof line, file)) {
            long long v = -1;
            if (sscanf(line, "%lld", &v) == 1 && v >= -1)
                p4_last_filler_idx = v;
        }
    }
    fclose(file);
}

static void p4ap_save_filler_cursor(const char *journal, const char *session, int64_t idx) {
    p4_last_filler_idx = idx;
    if (!journal || !*journal) return;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/granted-fillers.txt", journal);
    FILE *file;
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "wb"))) return;
    fprintf(file, "%s\n%lld\n", session, (long long)idx);
    fclose(file);
}

static int32_t p4ap_find_prop_offset(uint64_t obj, const char *prop_name);

static int p4ap_in_live_gameplay(uint64_t controller) {
    static int32_t off_pawn = -2, off_pcm = -2, off_vt = -2;
    if (!controller || __atomic_load_n(&p4ap_title_visible, __ATOMIC_RELAXED)) return 0;
    if (!p4_current_level[0]) return 0;
    if (strncmp(p4_current_level, "AREA", 4) != 0 && strncmp(p4_current_level, "CAVE", 4) != 0) return 0;
    if (off_pawn == -2) {
        off_pawn = p4ap_find_prop_offset(controller, "AcknowledgedPawn");
        if (off_pawn < 0) off_pawn = p4ap_find_prop_offset(controller, "Pawn");
    }
    uint64_t pawn = 0;
    if (off_pawn >= 0 && mem_guest_readable(controller + (uint64_t)off_pawn, 8u)) {
        pawn = p4_read64(controller + (uint64_t)off_pawn);
    }
    uint64_t vt = 0;
    if (off_pcm == -2) off_pcm = p4ap_find_prop_offset(controller, "PlayerCameraManager");
    if (off_pcm >= 0 && mem_guest_readable(controller + (uint64_t)off_pcm, 8u)) {
        uint64_t pcm = p4_read64(controller + (uint64_t)off_pcm);
        if (pcm) {
            if (off_vt == -2) off_vt = p4ap_find_prop_offset(pcm, "ViewTarget");
            if (off_vt >= 0 && mem_guest_readable(pcm + (uint64_t)off_vt, 8u)) {
                vt = p4_read64(pcm + (uint64_t)off_vt);
            }
        }
    }
    if (!pawn && !vt) return 0;
    if (vt) {
        char cls[96] = {0};
        if (p4ap_object_class_name(vt, cls, sizeof cls) && strstr(cls, "CharaEdit")) return 0;
    }
    if (pawn) {
        char cls[96] = {0};
        if (p4ap_object_class_name(pawn, cls, sizeof cls) && strstr(cls, "CharaEdit")) return 0;
    }
    return 1;
}

static void p4ap_grant_received_fillers(Cpu *c, uint64_t controller) {
    static const struct {
        int64_t item_id;
        uint8_t bag_id;      /* 0 for Raw Material (EPiecesType::Copper = 1) */
        int32_t amount;
        int32_t max_count;
        const char *label;
    } kFillers[] = {
        {P4_ITEM_FILLER_BASE + 0x0,  0u, 10, 9999, "Raw Material x10"},
        {P4_ITEM_FILLER_BASE + 0x1,  0u, 20, 9999, "Raw Material x20"},
        {P4_ITEM_FILLER_BASE + 0x2,  0u, 30, 9999, "Raw Material x30"},
        {P4_ITEM_FILLER_BASE + 0x3,  7u,  1,   99, "Bomb Rock"},
        {P4_ITEM_FILLER_BASE + 0x4,  9u,  1,   99, "Ice Blast"},
        {P4_ITEM_FILLER_BASE + 0x5,  4u,  1,   99, "Mine"},
        {P4_ITEM_FILLER_BASE + 0x6,  8u,  1,   99, "Trackonator"},
        {P4_ITEM_FILLER_BASE + 0x7, 10u,  1,   99, "Lightning Shock"},
        {P4_ITEM_FILLER_BASE + 0x8, 11u,  1,   99, "Pikpik Carrot"},
        {P4_ITEM_FILLER_BASE + 0x9, 12u,  1,   99, "Scrummy Bone"},
        {P4_ITEM_FILLER_BASE + 0xa, 13u,  1,   99, "Emergency Kit"},
        {P4_ITEM_FILLER_BASE + 0xb,  2u,  1,   99, "Ultra-Spicy Spray"},
        {P4_ITEM_FILLER_BASE + 0xc, 14u,  1,  999, "Glow Seed"},
    };
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    char session[4096] = {0};
    size_t count = 0;
    uint64_t root, save;
    static int live_ticks;
    static uint64_t live_save;
    if (!c || !dir || !journal || !p4ap_in_live_gameplay(controller)) {
        live_ticks = 0;
        return;
    }
    root = p4_read64(p4_main + P4_SAVE_ROOT);
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) {
        live_ticks = 0;
        return;
    }
    save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, 0xf9cu) || *(const int32_t *)(uintptr_t)(save + 0x88u) <= 0) {
        live_ticks = 0;
        return;
    }
    if (save != live_save) {
        live_save = save;
        live_ticks = 0;
    }
    /* Wait ~2-3 s in real playable AREA/CAVE so New Game / CharaEdit resets
     * (ClearPieces/ClearBag) finish before granting queued filler items. */
    if (++live_ticks < 6) return;
    if (!p4ap_read_items_cached(dir, session, sizeof session, p4_items, P4_ITEM_LIMIT, &count) || !session[0]) return;
    p4ap_load_filler_cursor(journal, session);
    int granted = 0;
    for (size_t i = 0; i < count && granted < 4; ++i) {
        if (p4_items[i].index <= p4_last_filler_idx) continue;
        int64_t iid = p4_items[i].item;
        if (iid < P4_ITEM_FILLER_BASE || iid > P4_ITEM_FILLER_BASE + 0xc) continue;
        size_t fi = (size_t)(iid - P4_ITEM_FILLER_BASE);
        if (kFillers[fi].item_id != iid) continue;
        if (kFillers[fi].bag_id == 0u) {
            uint64_t pdata = p4_read64(save + P4_SAVE_PIECES_NUM);
            int32_t pnum = *(const int32_t *)(uintptr_t)(save + P4_SAVE_PIECES_NUM + 8u);
            if (pdata && pnum >= 2 && pnum <= 16 && mem_guest_readable(pdata, 8u)) {
                int32_t prev = *(const int32_t *)(uintptr_t)(pdata + 4u);
                uint64_t saved_x[9];
                __uint128_t saved_v[8];
                uint64_t spark_mgr = mem_guest_readable(p4_main + P4_SPARK_MGR_ROOT, 8u)
                    ? p4_read64(p4_main + P4_SPARK_MGR_ROOT) : 0;
                uint64_t gmgr = mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8u)
                    ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
                int can_notify = spark_mgr && gmgr &&
                                 mem_guest_readable(gmgr + 0x560u, 8u) && p4_read64(gmgr + 0x560u) &&
                                 mem_guest_readable(root + 0x430u, 8u) && p4_read64(root + 0x430u);
                uint64_t show_hud = (can_notify && mem_guest_readable(spark_mgr + 0xa58u, 8u) &&
                                     p4_read64(spark_mgr + 0xa58u)) ? 1ull : 0ull;
                memcpy(saved_x, c->x, sizeof saved_x);
                memcpy(saved_v, c->v, sizeof saved_v);
                int32_t next;
                if (can_notify) {
                    next = (int32_t)rt_call(c, p4_main + P4_ADD_PIECES_NOTIFY, 6, spark_mgr,
                                            (uint64_t)(uint32_t)kFillers[fi].amount,
                                            1ull /* Copper */, 0ull, show_hud, 0ull);
                } else {
                    next = (int32_t)rt_call(c, p4_main + P4_ADD_PIECES, 4, save,
                                            (uint64_t)(uint32_t)kFillers[fi].amount,
                                            1ull, (uint64_t)(uint32_t)kFillers[fi].max_count);
                }
                memcpy(c->x, saved_x, sizeof saved_x);
                memcpy(c->v, saved_v, sizeof saved_v);
                rt_log("p4ap: granted filler %s -> Raw Material=%d->%d (lvl=%s tick=%d notify=%d hud=%llu idx=%lld)",
                       kFillers[fi].label, prev, next, p4_current_level, live_ticks,
                       can_notify, (unsigned long long)show_hud, (long long)p4_items[i].index);
            } else {
                break;
            }
        } else {
            uint64_t saved_x[9];
            __uint128_t saved_v[8];
            memcpy(saved_x, c->x, sizeof saved_x);
            memcpy(saved_v, c->v, sizeof saved_v);
            int32_t cur = (int32_t)rt_call(c, p4_main + P4_GET_BAG_ITEM, 2, save, (uint64_t)kFillers[fi].bag_id);
            int32_t next = cur + kFillers[fi].amount;
            if (next < 0) next = 0;
            if (next > kFillers[fi].max_count) next = kFillers[fi].max_count;
            rt_call(c, p4_main + P4_SET_BAG_ITEM, 4, save, (uint64_t)kFillers[fi].bag_id,
                    (uint64_t)(uint32_t)next, (uint64_t)(uint32_t)kFillers[fi].max_count);
            memcpy(c->x, saved_x, sizeof saved_x);
            memcpy(c->v, saved_v, sizeof saved_v);
            if (kFillers[fi].bag_id == 2u) {
                int32_t *tsuyu = (int32_t *)(uintptr_t)(save + P4_SAVE_TSUYU_NUM);
                int32_t tv = *tsuyu + kFillers[fi].amount;
                if (tv > kFillers[fi].max_count) tv = kFillers[fi].max_count;
                *tsuyu = tv;
            } else if (kFillers[fi].bag_id == 14u) {
                int32_t *pb = (int32_t *)(uintptr_t)(save + P4_SAVE_PHOTON_BALL_NUM);
                int32_t pv = *pb + kFillers[fi].amount;
                if (pv > kFillers[fi].max_count) pv = kFillers[fi].max_count;
                *pb = pv;
            }
            rt_log("p4ap: granted filler %s (bag=%u %d -> %d idx=%lld)",
                   kFillers[fi].label, (unsigned)kFillers[fi].bag_id, cur, next, (long long)p4_items[i].index);
        }
        p4ap_save_filler_cursor(journal, session, p4_items[i].index);
        ++granted;
    }
}

/* Forward declarations for helpers invoked from p4_controller_tick. */
static void p4ap_area_flush_dirty(Cpu *c);
static void p4ap_mark_creatures_for_pod(uint64_t controller);
static void p4ap_gate_cave_portals(uint64_t controller);
static void p4ap_observe_world_checks(uint64_t controller);

static int32_t p4ap_find_prop_offset(uint64_t obj, const char *prop_name) {
    if (!obj || !prop_name || !mem_guest_readable(obj + 0x10u, 8u)) return -1;
    uint64_t cls = p4_read64(obj + 0x10u);
    for (unsigned depth = 0; cls && depth < 16; ++depth) {
        if (!mem_guest_readable(cls, 0x58u)) break;
        uint64_t fld = p4_read64(cls + 0x50u);
        for (unsigned i = 0; fld && i < 512; ++i) {
            if (!mem_guest_readable(fld, 0x58u)) break;
            char fn[128] = {0};
            if (p4_name(*(const uint32_t *)(uintptr_t)(fld + 0x28u), fn, sizeof fn) && !strcmp(fn, prop_name)) {
                return *(const int32_t *)(uintptr_t)(fld + 0x4cu);
            }
            fld = p4_read64(fld + 0x20u);
        }
        cls = p4_read64(cls + 0x40u);
    }
    return -1;
}

static void p4ap_publish_player_pos(Cpu *c, uint64_t controller) {
    static int32_t off_pawn = -2, off_pcm = -2, off_vt = -2, off_root = -2, off_loc = -2;
    static int logged_ok, logged_fail;
    static float last_x = 1e30f, last_y = 1e30f;
    static char last_lvl[32];
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !*dir || !controller || !p4_current_level[0]) return;
    if (off_pawn == -2) {
        off_pawn = p4ap_find_prop_offset(controller, "AcknowledgedPawn");
        if (off_pawn < 0) off_pawn = p4ap_find_prop_offset(controller, "Pawn");
    }
    uint64_t actor = 0;
    const char *src = "pawn";
    if (off_pawn >= 0 && mem_guest_readable(controller + (uint64_t)off_pawn, 8u)) {
        actor = p4_read64(controller + (uint64_t)off_pawn);
    }
    if (!actor) {
        if (off_pcm == -2) off_pcm = p4ap_find_prop_offset(controller, "PlayerCameraManager");
        if (off_pcm >= 0 && mem_guest_readable(controller + (uint64_t)off_pcm, 8u)) {
            uint64_t pcm = p4_read64(controller + (uint64_t)off_pcm);
            if (pcm) {
                if (off_vt == -2) off_vt = p4ap_find_prop_offset(pcm, "ViewTarget");
                if (off_vt >= 0 && mem_guest_readable(pcm + (uint64_t)off_vt, 8u)) {
                    actor = p4_read64(pcm + (uint64_t)off_vt); /* FTViewTarget::Target at +0x0 */
                    src = "ViewTarget";
                }
            }
        }
    }
    if (!actor && p4_main) {
        uint64_t gmgr = mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8)
            ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
        if (gmgr && mem_guest_readable(gmgr, 0xfb0u)) {
            uint64_t saved_x[9];
            __uint128_t saved_v[8];
            uint32_t saved_nzcv = c->nzcv;
            memcpy(saved_x, c->x, sizeof saved_x);
            memcpy(saved_v, c->v, sizeof saved_v);
            uint64_t owner = rt_call(c, p4_main + P4_GET_HAPPY_OWNER, 0);
            memcpy(c->x, saved_x, sizeof saved_x);
            memcpy(c->v, saved_v, sizeof saved_v);
            c->nzcv = saved_nzcv;
            if (owner && mem_guest_readable(owner + 0x208u, 8u)) {
                actor = p4_read64(owner + 0x208u);
                src = "Happy";
            }
        }
    }
    if (!actor) {
        if (!logged_fail) {
            logged_fail = 1;
            rt_log("p4ap-pos: no actor (off_pawn=0x%x off_pcm=0x%x off_vt=0x%x lvl=%s)",
                   off_pawn, off_pcm, off_vt, p4_current_level);
        }
        return;
    }
    /* Prefer RootComponent->RelativeLocation on the active actor; cache offset once (same on all AActors). */
    if (off_root == -2) {
        off_root = p4ap_find_prop_offset(actor, "RootComponent");
        if (off_root < 0) off_root = 0x130;
    }
    if (!mem_guest_readable(actor + (uint64_t)off_root, 8u)) return;
    uint64_t root_comp = p4_read64(actor + (uint64_t)off_root);
    if (!root_comp) return;
    if (off_loc == -2) {
        off_loc = p4ap_find_prop_offset(root_comp, "RelativeLocation");
        if (off_loc < 0) off_loc = 0x11c;
    }
    if (!mem_guest_readable(root_comp + (uint64_t)off_loc, 12u)) return;
    const float *loc = (const float *)(uintptr_t)(root_comp + (uint64_t)off_loc);
    float px = loc[0], py = loc[1], pz = loc[2];
    if (!(px > -100000.0f && px < 100000.0f && py > -100000.0f && py < 100000.0f &&
          pz > -100000.0f && pz < 100000.0f)) return;
    p4_player_x = px;
    p4_player_y = py;
    p4_player_has_pos = 1;
    strncpy(p4_player_lvl, p4_current_level, sizeof p4_player_lvl - 1);
    p4_player_lvl[sizeof p4_player_lvl - 1] = 0;
    if (!logged_ok) {
        logged_ok = 1;
        char pcname[96] = "?", rcname[96] = "?";
        p4ap_object_class_name(actor, pcname, sizeof pcname);
        p4ap_object_class_name(root_comp, rcname, sizeof rcname);
        rt_log("p4ap-pos: OK src=%s actor=0x%llx(%s) root=0x%llx(%s) off_loc=0x%x pos=(%.1f, %.1f, %.1f) lvl=%s",
               src, (unsigned long long)actor, pcname, (unsigned long long)root_comp, rcname,
               off_loc, px, py, pz, p4_current_level);
    }
    float dx = px - last_x, dy = py - last_y;
    if (!strcmp(last_lvl, p4_current_level) && (dx * dx + dy * dy) < 4.0f) return;
    char path[4096], tmp[4096];
    if (snprintf(path, sizeof path, "%s/player-pos.native", dir) >= (int)sizeof path) return;
    if (snprintf(tmp, sizeof tmp, "%s/player-pos.native.tmp", dir) >= (int)sizeof tmp) return;
    FILE *f = fopen(tmp, "wb");
    if (!f) return;
    int ok = fprintf(f, "P4POS1\n%s\n%.2f %.2f %.2f\n", p4_current_level, px, py, pz) > 0;
    if (fclose(f)) ok = 0;
    if (ok) {
#ifdef _WIN32
        extern int p4ap_replace_file(const char *, const char *);
        ok = p4ap_replace_file(tmp, path);
#else
        ok = rename(tmp, path) == 0;
#endif
    }
    if (!ok) {
        remove(tmp);
        return;
    }
    last_x = px;
    last_y = py;
    strncpy(last_lvl, p4_current_level, sizeof last_lvl - 1);
    last_lvl[sizeof last_lvl - 1] = 0;
}

static int p4ap_mission_pak_present(void) {
    if (getenv("P4AP_PAK_PATCH") != NULL) return 1;
    const char *map_dir = getenv("P4AP_MAP_DIR");
    if (map_dir && *map_dir) {
        char p[4096];
        int n = snprintf(p, sizeof p, "%s/mission.pak", map_dir);
        if (n > 0 && (size_t)n < sizeof p) {
            FILE *f = fopen(p, "rb");
            if (f) { fclose(f); return 1; }
        }
    }
    return 0;
}

static void p4_controller_tick(Cpu *c) {
    static unsigned frames;
    static int pak_baked = -1;
    static unsigned pak_recheck;
    if (pak_baked < 0) pak_baked = p4ap_mission_pak_present();
    ++frames;
    p4ap_area_flush_dirty(c);
    if (!pak_baked && (frames % 120) == 0) {
        if (++pak_recheck <= 8)
            p4ap_fast_scan_mission_text(c, 1);
    }
    if ((frames % 15) == 0) {
        p4ap_publish_player_pos(c, c->x[0]);
    }
    if ((frames % 30) == 0) {
        p4ap_mark_creatures_for_pod(c->x[0]);
        p4ap_gate_cave_portals(c->x[0]);
        p4ap_observe_world_checks(c->x[0]);
        p4ap_observe_save_layout();
        p4ap_observe_collect_history(c->x[0]);
        p4_apply_area_passes(c);
        p4ap_grant_received_treasures(c);
        p4ap_grant_received_fillers(c, c->x[0]);
    }
    __attribute__((musttail)) return p4_tick_original(c);
}


/* Title flow update in the supported v2.0.0 executable. The title's state
 * machine is separate from the boot sequence, which remains in MenuTitle
 * while confirmation dialogs are open. */
/* P4_TITLE_FLOW is defined in p4ap_offsets.h. */
static GuestFn p4_flow_original;


static int p4ap_activity(void) {
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    char path[4096], header[16];
    int activity = -1, n;
    FILE *file;
    if (!dir || !*dir) return -1;
    n = snprintf(path, sizeof path, "%s/game-settings.native", dir);
    if (n < 0 || (size_t)n >= sizeof path || !(file = fopen(path, "rb"))) return -1;
    if (!fgets(header, sizeof header, file) || strcmp(header, "P4GS1\n") ||
        fscanf(file, "%d", &activity) != 1 || activity < 0 || activity > 2) activity = -1;
    fclose(file);
    return activity;
}

/* Supply the same response that the game's dialog callback supplies. */
static void p4ap_flow_answer(uint64_t machine, uint32_t next, uint64_t token, int32_t answer) {
    *(uint8_t *)(uintptr_t)(machine + 0xe8) = 1;
    memcpy((void *)(uintptr_t)(machine + 0xec), &token, sizeof token);
    if (next == 36) *(int32_t *)(uintptr_t)(machine + 0xfc) = answer;
    else *(int32_t *)(uintptr_t)(machine + 0xf4) = answer;
    *(uint32_t *)(uintptr_t)(machine + 0xd8) = next;
}

static void p4ap_flow_update(Cpu *c) {
    uint64_t machine = c->x[0];
    if (machine && mem_guest_readable(machine, 0x100)) {
        uint32_t state = *(const uint32_t *)(uintptr_t)(machine + 0xd8);
        static uint32_t last_flow_state = UINT32_MAX;
        if (state != last_flow_state) {
            last_flow_state = state;
            char sname[64] = "";
            uint64_t name_ptr = p4_read64(machine + 0x88);
            if (name_ptr && mem_guest_readable(name_ptr, 1)) {
                size_t si = 0;
                while (si < sizeof sname - 1 && mem_guest_readable(name_ptr + si, 1)) {
                    char ch = *(const char *)(uintptr_t)(name_ptr + si);
                    if (!ch) break;
                    sname[si++] = ch;
                }
                sname[si] = 0;
            }
            const char *journal = getenv("P4AP_JOURNAL_DIR");
            if (journal && *journal) {
                char path[4096];
                int n = snprintf(path, sizeof path, "%s/p4ap-flow.log", journal);
                if (n > 0 && (size_t)n < sizeof path) {
                    FILE *f = fopen(path, "ab");
                    if (f) {
                        fprintf(f, "state=%u name=%s\n", state, sname);
                        fclose(f);
                    }
                }
            }
        }
        __atomic_store_n(&p4_flow_title, state <= 5, __ATOMIC_RELAXED);
        if (state == 60 && mem_guest_readable(p4_main + P4_FLOW_TOK_A, 8)) {
            /* The choice at state 60 is the game's built-in first-day skip.
             * Default ON for AP starts; set P4AP_SKIP_FIRST_DAY=0 to let the player choose. */
            const char *skip_day_env = getenv("P4AP_SKIP_FIRST_DAY");
            if (!skip_day_env || strcmp(skip_day_env, "0") != 0) {
                p4ap_flow_answer(machine, 61, p4_read64(p4_main + P4_FLOW_TOK_A), 1);
                rt_log("p4ap: forced the game's skip-tutorial-and-first-day option");
            }
        } else if (state == 35 && mem_guest_readable(p4_main + P4_FLOW_TOK_A, 8)) {
            p4ap_flow_answer(machine, 36, p4_read64(p4_main + P4_FLOW_TOK_A), 0);
            rt_log("p4ap: selected one player");
        } else if (state == 58 && mem_guest_readable(p4_main + P4_FLOW_TOK_B, 8)) {
            int activity = p4ap_activity();
            if (activity >= 0) {
                p4ap_flow_answer(machine, 59, p4_read64(p4_main + P4_FLOW_TOK_B) ^ 1u, activity + 2);
                rt_log("p4ap: selected creature activity %d", activity);
            }
        }
        static uint32_t probed_state = UINT32_MAX;
        if (getenv("P4AP_UI_PROBE") && state != probed_state && (state == 60 || state == 62)) {
            uint64_t root = p4_read64(p4_main + P4_SAVE_ROOT);
            uint64_t manager = root && mem_guest_readable(root, 0x1f8) ? p4_read64(root + 0x1f0) : 0;
            int slot = *(const int32_t *)(uintptr_t)(machine + 0xfc);
            if (manager && mem_guest_readable(manager, 0x2e8) && slot >= 0) {
                uint64_t values = p4_read64(manager + 0x2d8);
                int count = *(const int32_t *)(uintptr_t)(manager + 0x2e0);
                if (values && slot < count && mem_guest_readable(values + slot, 1))
                    rt_log("p4ap-probe: saved slot %d difficulty %u", slot,
                           *(const uint8_t *)(uintptr_t)(values + slot));
            }
        }
        probed_state = state;
        if (getenv("P4AP_UI_PROBE")) {
            static uint32_t previous = UINT32_MAX;
            if (state != previous) {
                previous = state;
                rt_log("p4ap-flow: state %u machine %llx owner %llx next %u response %d", state,
                       (unsigned long long)machine,
                       (unsigned long long)p4_read64(machine + 0x68),
                       *(const uint32_t *)(uintptr_t)(machine + 0xdc),
                       *(const int32_t *)(uintptr_t)(machine + 0xfc));
            }
        }
    }
    __attribute__((musttail)) return p4_flow_original(c);
}

static void p4ap_install_title_flow(const RtLoaded *module) {
    static const char names[] = "OnStart, OnMenu, Menu, MenuJump";
    if (!module || strcmp(module->name, "main") || module->size <= P4_MENU_NAMES + sizeof names ||
        memcmp((const void *)(uintptr_t)(module->base + P4_MENU_NAMES), names, sizeof names - 1)) return;
    p4_main = module->base;
    uint64_t address = module->base + P4_TITLE_FLOW;
    p4_flow_original = rt_dispatch_lookup(address);
    if (!p4_flow_original || !rt_dispatch_reroute(address, p4ap_flow_update)) {
        rt_log("p4ap: title flow adapter unavailable");
        return;
    }
    rt_log("p4ap: title flow adapter installed");
}

static void p4ap_treasure_log(const char *fmt, ...) {
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    char path[4096];
    FILE *f;
    va_list args;
    if (!journal || !*journal) return;
    int n = snprintf(path, sizeof path, "%s/p4ap-treasures.log", journal);
    if (n < 0 || (size_t)n >= sizeof path || !(f = fopen(path, "ab"))) return;
    va_start(args, fmt);
    vfprintf(f, fmt, args);
    va_end(args);
    fputc('\n', f);
    fclose(f);
}

static void p4ap_give_treasure_hook(Cpu *c) {
    if (!p4_give_treasure_original) return;
    if (p4ap_give_treasure_active) {
        p4_give_treasure_original(c);
        return;
    }
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    const char *shuffle_env = getenv("P4AP_TREASURE_SHUFFLE");
    int shuffle = shuffle_env && strcmp(shuffle_env, "1") == 0;
    char name[64] = {0};
    char session[4096] = {0};
    size_t item_count = 0;
    int matched = 0;
    if (dir && p4_name((uint32_t)c->x[0], name, sizeof name)) {
        /* Cache live FName index so reverse AP delivery is instant if needed later. */
        if (p4ap_load_treasure_items(dir)) {
            for (size_t k = 0; k < p4_treasure_map_count; ++k) {
                if (!p4_treasure_map[k].fname_resolved && strcmp(p4_treasure_map[k].code, name) == 0) {
                    p4_treasure_map[k].fname_index = (uint32_t)c->x[0];
                    p4_treasure_map[k].fname_resolved = 1;
                    break;
                }
            }
        }
        if (p4ap_read_items(dir, session, sizeof session, NULL, 0, &item_count) || item_count) {
            if (session[0] && p4ap_load_locations(dir, session)) {
                int used_pos = 0;
                float dist = -1.0f;
                int64_t picked = p4ap_pick_location_by_pos(journal ? journal : "", session, 'T',
                                                           p4_current_level, name, 1, &used_pos, &dist);
                if (picked) {
                    matched = 1;
                    if (journal) p4ap_record_check(dir, journal, session, picked, 0);
                    rt_log("p4ap: GiveTreasure %s in %s (arg1=%u arg2=%u pos=%d dist=%.0f) -> loc=%lld%s",
                           name, p4_current_level[0] ? p4_current_level : "?",
                           (unsigned)c->x[1], (unsigned)c->x[2], used_pos, dist,
                           (long long)picked, shuffle ? " [BLOCKED]" : "");
                    p4ap_treasure_log("pickup %s lvl=%s arg1=%u arg2=%u loc=%lld%s",
                                      name, p4_current_level[0] ? p4_current_level : "?",
                                      (unsigned)c->x[1], (unsigned)c->x[2],
                                      (long long)picked, shuffle ? " [BLOCKED]" : "");
                }
            }
        }
        if (!matched) {
            rt_log("p4ap: GiveTreasure %s (arg1=%u arg2=%u) [unmatched]",
                   name, (unsigned)c->x[1], (unsigned)c->x[2]);
            p4ap_treasure_log("pickup %s arg1=%u arg2=%u [unmatched]",
                              name, (unsigned)c->x[1], (unsigned)c->x[2]);
        }
    }
    if (shuffle && matched) return;
    p4_give_treasure_original(c);
}

static void p4ap_give_creature_hook(Cpu *c) {
    if (!p4_give_creature_original) return;
    static int64_t sent_ids[1024];
    static size_t sent_count;
    static int log_enabled = -1;
    if (log_enabled < 0) {
        const char *env = getenv("P4AP_LOG_CREATURES");
        log_enabled = env && strcmp(env, "1") == 0;
    }
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    char name[64] = {0};
    int got_name = p4_name((uint32_t)c->x[0], name, sizeof name);
    /* Story goal trigger: defeat_louie (Ancient Sirehound = BOSSINU2 in Cavern for a King). */
    if (!p4ap_goal_sent && got_name && !strcmp(name, "BOSSINU2") && dir && journal && p4_location_session[0]) {
        const char *gtype = p4ap_read_goal_type(dir);
        if (gtype[0] && !strcmp(gtype, "defeat_louie") &&
            p4ap_record_check(dir, journal, p4_location_session, P4_GOAL_LOCATION, 1)) {
            p4ap_goal_sent = 1;
            rt_log("p4ap: story goal 'defeat_louie' triggered on BOSSINU2 defeat!");
        }
    }
    /* Creaturesanity live: award the nearest unchecked encounter check for the active level. */
    if (dir && journal && p4_location_session[0] && p4_current_level[0]) {
        int used_pos = 0;
        float tx = 0.0f, ty = 0.0f, dist = -1.0f;
        int64_t cid = p4ap_pick_creature_location(
            journal, p4_location_session, p4_current_level, got_name ? name : "",
            &used_pos, &tx, &ty, &dist);
        if (cid) {
            int already = 0;
            for (size_t s = 0; s < sent_count; ++s) {
                if (sent_ids[s] == cid) { already = 1; break; }
            }
            if (!already) {
                if (sent_count < sizeof sent_ids / sizeof sent_ids[0])
                    sent_ids[sent_count++] = cid;
                p4ap_record_check(dir, journal, p4_location_session, cid, 0);
                if (used_pos) {
                    rt_log("p4ap: Creaturesanity %s in %s pos=(%.0f,%.0f) dist=%.0f -> loc=%lld",
                           got_name ? name : "?", p4_current_level, tx, ty, dist, (long long)cid);
                } else {
                    rt_log("p4ap: Creaturesanity %s in %s -> loc=%lld",
                           got_name ? name : "?", p4_current_level, (long long)cid);
                }
            }
        }
    }
    if (log_enabled && got_name) {
        rt_log("p4ap: GiveCreature %s (arg1=%u arg2=%u)", name, (unsigned)c->x[1], (unsigned)c->x[2]);
        if (journal && *journal) {
            char path[4096];
            int n = snprintf(path, sizeof path, "%s/p4ap-creatures.log", journal);
            if (n > 0 && (size_t)n < sizeof path) {
                FILE *f = fopen(path, "ab");
                if (f) {
                    fprintf(f, "defeat %s level=%s arg1=%u arg2=%u\n",
                            name, p4_current_level, (unsigned)c->x[1], (unsigned)c->x[2]);
                    fclose(f);
                }
            }
        }
    }
    p4_give_creature_original(c);
}

static void p4ap_install_give_creature(const RtLoaded *module) {
    if (!module || strcmp(module->name, "main") || P4_GIVE_CREATURE >= module->size) return;
    uint64_t address = module->base + P4_GIVE_CREATURE;
    p4_give_creature_original = rt_dispatch_lookup(address);
    if (!p4_give_creature_original || !rt_dispatch_reroute(address, p4ap_give_creature_hook)) {
        rt_log("p4ap: GiveCreature hook unavailable");
        return;
    }
    rt_log("p4ap: GiveCreature hook installed (0x%x)", P4_GIVE_CREATURE);
}

static int p4ap_creatures_to_pod(void) {
    static int env_override = -1;
    if (env_override < 0) {
        const char *e = getenv("P4AP_CREATURES_TO_POD");
        env_override = (e && !strcmp(e, "1")) ? 1 : 0;
    }
    if (env_override) return 1;
    for (size_t i = 0; i < p4_location_count; ++i) {
        if (p4_locations[i].type == 'C') return 1;
    }
    return 0;
}

static void p4ap_mark_creatures_for_pod(uint64_t controller) {
    /* Fast O(actors_in_level) walk over UWorld->Levels -> ULevel::Actors (+0x98).
     * Never sweeps GUObjectArray (which caused VirtualQuery stalls at 1.5 FPS).
     * Sets bit 20 (0x100000) of actor+0x240 on dead Gensei actors so Pikmin 4's
     * native f_700177c3d0 routes their carcasses to the Ship/Beagle (GPod). */
    static int32_t off_levels = -2;
    static int32_t off_actors = -2;
    static char logged_lvl[32];
    static unsigned log_n;
    if (!p4_main || !controller || !p4ap_creatures_to_pod() || !p4_current_level[0]) return;
    if (!mem_guest_readable(p4_main + P4_GENSEI_NAME, 8u) ||
        !mem_guest_readable(controller + 0x20u, 8u)) return;
    uint64_t gensei_name = p4_read64(p4_main + P4_GENSEI_NAME);
    uint64_t ctrl_level = p4_read64(controller + 0x20u);
    if (!gensei_name || !ctrl_level || !mem_guest_readable(ctrl_level + 0x20u, 8u)) return;
    uint64_t world = p4_read64(ctrl_level + 0x20u);
    if (!world || !mem_guest_readable(world + 0x10u, 8u)) return;
    if (off_levels == -2) {
        off_levels = p4ap_find_prop_offset(world, "Levels");
        if (off_levels < 0) off_levels = 0x138;
    }
    uint64_t level_list[64];
    unsigned level_count = 0;
    if (off_levels >= 0 && mem_guest_readable(world + (uint64_t)off_levels, 16u)) {
        uint64_t ldata = p4_read64(world + (uint64_t)off_levels);
        int32_t lnum = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 8u);
        int32_t lmax = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 12u);
        if (ldata && lnum > 0 && lnum <= lmax && lmax <= 512 &&
            mem_guest_readable(ldata, (uint64_t)lnum * 8u)) {
            for (int32_t i = 0; i < lnum && level_count < 64; ++i) {
                uint64_t lv = p4_read64(ldata + (uint64_t)i * 8u);
                if (lv) level_list[level_count++] = lv;
            }
        }
    }
    if (level_count == 0) level_list[level_count++] = ctrl_level;

    /* Probe ULevel::Actors offset once (0x98 in UE4.27, check 0x90..0xb0 if needed). */
    if (off_actors == -2) {
        static const int32_t cands[] = {0x98, 0xa0, 0x90, 0xa8};
        off_actors = -1;
        for (unsigned ci = 0; ci < sizeof cands / sizeof cands[0]; ++ci) {
            int32_t off = cands[ci];
            if (!mem_guest_readable(ctrl_level + (uint64_t)off, 16u)) continue;
            uint64_t ad = p4_read64(ctrl_level + (uint64_t)off);
            int32_t an = *(const int32_t *)(uintptr_t)(ctrl_level + (uint64_t)off + 8u);
            int32_t am = *(const int32_t *)(uintptr_t)(ctrl_level + (uint64_t)off + 12u);
            if (ad > 0x100000000ull && an >= 1 && an <= am && am <= 16384 &&
                mem_guest_readable(ad, 8u)) {
                uint64_t first = p4_read64(ad);
                char cn[64] = {0};
                if (first && p4ap_object_class_name(first, cn, sizeof cn) && cn[0]) {
                    off_actors = off;
                    break;
                }
            }
        }
    }
    if (off_actors < 0) return;

    static char cached_lvl[32];
    static uint64_t cached_lv[64];
    static int32_t cached_an[64];
    static unsigned cached_lv_count;
    static uint64_t cached_gensei[256];
    static float cached_gensei_x[256], cached_gensei_y[256];
    static uint8_t cached_gensei_pos[256];
    static unsigned cached_gensei_count;
    static int32_t off_g_root = -2, off_g_loc = -2;

    /* Reset cache when changing area; otherwise only inspect newly appended
     * actor slots per sub-level so there are no periodic 300-frame full scans. */
    if (strcmp(cached_lvl, p4_current_level) != 0) {
        cached_lv_count = 0;
        cached_gensei_count = 0;
        strncpy(cached_lvl, p4_current_level, sizeof cached_lvl - 1);
        cached_lvl[sizeof cached_lvl - 1] = 0;
    }
    unsigned total_actors = 0, dead_count = 0;
    uint64_t next_lv[64];
    int32_t next_an[64];
    unsigned next_lv_count = 0;
    for (unsigned li = 0; li < level_count; ++li) {
        uint64_t lv = level_list[li];
        if (!mem_guest_readable(lv + (uint64_t)off_actors, 16u)) continue;
        uint64_t ad = p4_read64(lv + (uint64_t)off_actors);
        int32_t an = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 8u);
        int32_t am = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 12u);
        if (!ad || an <= 0 || an > am || am > 16384) continue;
        total_actors += (unsigned)an;
        int32_t start = 0;
        for (unsigned ci = 0; ci < cached_lv_count; ++ci) {
            if (cached_lv[ci] == lv) {
                start = cached_an[ci];
                break;
            }
        }
        if (an > start && mem_guest_readable(ad, (uint64_t)an * 8u)) {
            for (int32_t ai = start; ai < an; ++ai) {
                uint64_t actor = p4_read64(ad + (uint64_t)ai * 8u);
                if (!actor || !mem_guest_readable(actor + 0x234u, 0x10u)) continue;
                if (p4_read64(actor + 0x234u) != gensei_name) continue;
                int dup = 0;
                for (unsigned gi = 0; gi < cached_gensei_count; ++gi) {
                    if (cached_gensei[gi] == actor) { dup = 1; break; }
                }
                if (!dup && cached_gensei_count < 256) {
                    unsigned slot = cached_gensei_count++;
                    cached_gensei[slot] = actor;
                    cached_gensei_pos[slot] = 0u;
                    if (off_g_root == -2) {
                        off_g_root = p4ap_find_prop_offset(actor, "RootComponent");
                        if (off_g_root < 0) off_g_root = 0x130;
                    }
                    if (off_g_root >= 0 && mem_guest_readable(actor + (uint64_t)off_g_root, 8u)) {
                        uint64_t rc = p4_read64(actor + (uint64_t)off_g_root);
                        if (rc) {
                            if (off_g_loc == -2) {
                                off_g_loc = p4ap_find_prop_offset(rc, "RelativeLocation");
                                if (off_g_loc < 0) off_g_loc = 0x11c;
                            }
                            if (off_g_loc >= 0 && mem_guest_readable(rc + (uint64_t)off_g_loc, 12u)) {
                                const float *loc = (const float *)(uintptr_t)(rc + (uint64_t)off_g_loc);
                                if (loc[0] > -100000.0f && loc[0] < 100000.0f &&
                                    loc[1] > -100000.0f && loc[1] < 100000.0f) {
                                    cached_gensei_x[slot] = loc[0];
                                    cached_gensei_y[slot] = loc[1];
                                    cached_gensei_pos[slot] = 1u;
                                }
                            }
                        }
                    }
                }
            }
        }
        if (next_lv_count < 64) {
            next_lv[next_lv_count] = lv;
            next_an[next_lv_count] = an;
            ++next_lv_count;
        }
    }
    memcpy(cached_lv, next_lv, next_lv_count * sizeof cached_lv[0]);
    memcpy(cached_an, next_an, next_lv_count * sizeof cached_an[0]);
    cached_lv_count = next_lv_count;

    unsigned gensei_count = cached_gensei_count;
    for (unsigned gi = 0; gi < cached_gensei_count; ) {
        uint64_t actor = cached_gensei[gi];
        if (!actor || !mem_guest_readable(actor + 0x234u, 0x10u) ||
            p4_read64(actor + 0x234u) != gensei_name) {
            unsigned last = --cached_gensei_count;
            cached_gensei[gi] = cached_gensei[last];
            cached_gensei_x[gi] = cached_gensei_x[last];
            cached_gensei_y[gi] = cached_gensei_y[last];
            cached_gensei_pos[gi] = cached_gensei_pos[last];
            continue;
        }
        float sx = cached_gensei_x[gi], sy = cached_gensei_y[gi];
        uint8_t has_sp = cached_gensei_pos[gi];
        ++gi;
        if (!mem_guest_readable(actor + 0x8e7u, 1u)) continue;
        if (*(const uint8_t *)(uintptr_t)(actor + 0x8e7u) == 0u) continue;
        ++dead_count;
        uint32_t *aflags = (uint32_t *)(uintptr_t)(actor + 0x240u);
        if ((*aflags & 0x100000u) == 0u) {
            *aflags |= 0x100000u;
            char cname[96] = "?";
            if (mem_guest_readable(actor + 0x22cu, 4u))
                p4_name(*(const uint32_t *)(uintptr_t)(actor + 0x22cu), cname, sizeof cname);
            if (has_sp && cname[0] && strcmp(cname, "?"))
                p4ap_record_dead_creature(cname, p4_current_level, actor, sx, sy);
            if (log_n < 24) {
                ++log_n;
                rt_log("p4ap-pod: flagged dead creature %s (obj=0x%llx spawn=%.0f,%.0f) -> Ship/Pod (bit 20)",
                       cname, (unsigned long long)actor, sx, sy);
            }
        }
    }
    if (strcmp(logged_lvl, p4_current_level) != 0) {
        strncpy(logged_lvl, p4_current_level, sizeof logged_lvl - 1);
        logged_lvl[sizeof logged_lvl - 1] = 0;
        rt_log("p4ap-pod: lvl=%s levels=%u actors=%u gensei=%u dead=%u off_levels=0x%x off_actors=0x%x",
               p4_current_level, level_count, total_actors, gensei_count, dead_count,
               off_levels, off_actors);
    }
}

static int p4ap_read_cave_mode(const char *dir, int *out_dandori_mode) {
    static int cached_mode = 0;
    static int cached_dandori = 0;
    static unsigned check_tick = 0;
    if (!dir || !*dir) {
        if (out_dandori_mode) *out_dandori_mode = 0;
        return 0;
    }
    if ((check_tick++ % 4) != 0) {
        if (out_dandori_mode) *out_dandori_mode = cached_dandori;
        return cached_mode;
    }
    char path[4096], line[64];
    int n = snprintf(path, sizeof path, "%s/cave-mode.native", dir);
    if (n < 0 || (size_t)n >= sizeof path) {
        if (out_dandori_mode) *out_dandori_mode = cached_dandori;
        return cached_mode;
    }
    FILE *f = fopen(path, "rb");
    if (!f) {
        cached_mode = 0;
        cached_dandori = 0;
        if (out_dandori_mode) *out_dandori_mode = 0;
        return 0;
    }
    int ok = fgets(line, sizeof line, f) && !strncmp(line, "P4CV1", 5) &&
             fgets(line, sizeof line, f);
    int mode = 0, dmode = 0;
    if (ok && sscanf(line, "%d", &mode) == 1 && mode >= 0 && mode <= 2) {
        cached_mode = mode;
        if (fgets(line, sizeof line, f) && sscanf(line, "%d", &dmode) == 1 && dmode >= 0 && dmode <= 2)
            cached_dandori = dmode;
        else
            cached_dandori = 0;
    }
    fclose(f);
    if (out_dandori_mode) *out_dandori_mode = cached_dandori;
    return cached_mode;
}

static int p4ap_find_bool_prop(uint64_t obj, const char *prop_name, int32_t *out_off, uint8_t *out_byte_off, uint8_t *out_mask) {
    if (!obj || !prop_name || !mem_guest_readable(obj + 0x10u, 8u)) return 0;
    uint64_t cls = p4_read64(obj + 0x10u);
    for (unsigned depth = 0; cls && depth < 16; ++depth) {
        if (!mem_guest_readable(cls, 0x58u)) break;
        uint64_t fld = p4_read64(cls + 0x50u);
        for (unsigned i = 0; fld && i < 512; ++i) {
            if (!mem_guest_readable(fld, 0x80u)) break;
            char fn[128] = {0};
            if (p4_name(*(const uint32_t *)(uintptr_t)(fld + 0x28u), fn, sizeof fn) && !strcmp(fn, prop_name)) {
                int32_t off = *(const int32_t *)(uintptr_t)(fld + 0x4cu);
                uint8_t byte_off = *(const uint8_t *)(uintptr_t)(fld + 0x79u);
                uint8_t mask = *(const uint8_t *)(uintptr_t)(fld + 0x7bu);
                if (off < 0 || off >= 0x1000 || mask == 0u) return 0;
                *out_off = off;
                *out_byte_off = byte_off;
                *out_mask = mask;
                return 1;
            }
            fld = p4_read64(fld + 0x20u);
        }
        cls = p4_read64(cls + 0x40u);
    }
    return 0;
}

static int p4ap_parse_cave_ref(const char *s, int *out_kind, int *out_num) {
    /* out_kind: 0 = blue exploration cave (CaveNNN),
     *           1 = gray Dandori Challenge (CaveSPNNN),
     *           2 = orange Dandori Battle (CaveVSNNN). */
    if (!s) return 0;
    for (const char *p = s; *p; ++p) {
        if ((p[0] == 'C' || p[0] == 'c') && (p[1] == 'a' || p[1] == 'A') &&
            (p[2] == 'v' || p[2] == 'V') && (p[3] == 'e' || p[3] == 'E')) {
            const char *q = p + 4;
            int kind = 0;
            if ((q[0] == 'S' || q[0] == 's') && (q[1] == 'P' || q[1] == 'p')) {
                kind = 1;
                q += 2;
            } else if ((q[0] == 'V' || q[0] == 'v') && (q[1] == 'S' || q[1] == 's')) {
                kind = 2;
                q += 2;
            }
            if (q[0] >= '0' && q[0] <= '9') {
                int val = 0;
                while (*q >= '0' && *q <= '9' && val < 1000) {
                    val = val * 10 + (*q - '0');
                    ++q;
                }
                if ((kind == 0 && val >= 1 && val <= 99) ||
                    (kind == 1 && val >= 1 && val <= 31) ||
                    (kind == 2 && val >= 0 && val <= 31)) {
                    if (out_kind) *out_kind = kind;
                    if (out_num) *out_num = val;
                    return 1;
                }
            }
        }
    }
    return 0;
}

static void p4ap_gate_cave_portals(uint64_t controller) {
    /* Physical cave-key gating on surface areas (AREA001..AREA010).
     * Walks UWorld->Levels -> ULevel::Actors incrementally (zero frame spikes)
     * to find GMadoriRuins_C (blue), GMadoriPoko_C (gray), and GMadoriArena_C
     * (orange) cave entrances (skipping GMadoriRuinsForExit_C), resolves the
     * destination CaveNNN / CaveSPNNN / CaveVSNNN from each class's own
     * PortalTrigger+0x248 (FName), and enforces PortalTriggerComponent's
     * native lock flags: +0x2b2, +0x318, and +0x338. */
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !controller || !p4_current_level[0]) return;
    if (strncmp(p4_current_level, "AREA", 4) != 0) return;
    int dandori_mode = 0;
    int cave_mode = p4ap_read_cave_mode(dir, &dandori_mode);
    static char dbg_lvl[32];
    static int dbg_cm = -1, dbg_dm = -1;
    if (strcmp(dbg_lvl, p4_current_level) != 0 || dbg_cm != cave_mode || dbg_dm != dandori_mode) {
        strncpy(dbg_lvl, p4_current_level, sizeof dbg_lvl - 1);
        dbg_lvl[sizeof dbg_lvl - 1] = 0;
        dbg_cm = cave_mode;
        dbg_dm = dandori_mode;
        rt_log("p4ap-cave: entering lvl=%s cave_mode=%d dandori_mode=%d",
               p4_current_level, cave_mode, dandori_mode);
    }
    if (cave_mode == 0 && dandori_mode == 0) return;
    char session[4096] = {0};
    size_t item_count = 0;
    if (!p4ap_read_items_cached(dir, session, sizeof session, p4_items, P4_ITEM_LIMIT, &item_count) || !session[0])
        return;

    int has_global_key = 0, has_sp_group = 0, has_vs_group = 0;
    uint64_t key_mask = 0; /* bits 1..63 for Cave001..Cave063 */
    uint32_t sp_mask = 0;  /* bits 1..31 for CaveSP001..CaveSP031 */
    uint32_t vs_mask = 0;  /* bits 0..31 for CaveVS000..CaveVS031 */
    for (size_t i = 0; i < item_count; ++i) {
        int64_t iid = p4_items[i].item;
        if (iid == P4_ITEM_CAVE_ACCESS) has_global_key = 1;
        else if (iid == P4_ITEM_DANDORI_SP_GROUP) has_sp_group = 1;
        else if (iid == P4_ITEM_DANDORI_VS_GROUP) has_vs_group = 1;
        else if (iid > P4_ITEM_CAVE_KEY_BASE && iid <= P4_ITEM_CAVE_KEY_BASE + 63)
            key_mask |= 1ull << (unsigned)(iid - P4_ITEM_CAVE_KEY_BASE);
        else if (iid > P4_ITEM_DANDORI_SP_BASE && iid <= P4_ITEM_DANDORI_SP_BASE + 31)
            sp_mask |= 1u << (unsigned)(iid - P4_ITEM_DANDORI_SP_BASE);
        else if (iid >= P4_ITEM_DANDORI_VS_BASE && iid < P4_ITEM_DANDORI_VS_BASE + 32)
            vs_mask |= 1u << (unsigned)(iid - P4_ITEM_DANDORI_VS_BASE);
    }

    static char cached_lvl[32];
    static uint64_t cached_lv[64];
    static int32_t cached_an[64];
    static unsigned cached_lv_count;
    static uint64_t cached_portals[32];
    static int32_t cached_trig_off[32];
    static int cached_cave_kind[32];
    static int cached_cave_num[32];
    static int8_t cached_locked_state[32];
    static uint8_t cached_saved_flags[32];
    static uint8_t cached_orig_2b2[32], cached_orig_318[32], cached_orig_338[32];
    static uint64_t orig_world;
    static uint64_t orig_actors[64];
    static uint8_t orig_2b2_map[64], orig_318_map[64], orig_338_map[64];
    static unsigned orig_actor_count;
    static unsigned cached_portal_count;
    static int32_t off_levels = -2, off_actors = -2, off_root = -2, off_loc = -2;
    static int32_t off_disable_clr = -2;

    if (strcmp(cached_lvl, p4_current_level) != 0) {
        cached_lv_count = 0;
        cached_portal_count = 0;
        strncpy(cached_lvl, p4_current_level, sizeof cached_lvl - 1);
        cached_lvl[sizeof cached_lvl - 1] = 0;
    }

    if (!mem_guest_readable(controller + 0x20u, 8u)) return;
    uint64_t ctrl_level = p4_read64(controller + 0x20u);
    if (!ctrl_level || !mem_guest_readable(ctrl_level + 0x20u, 8u)) return;
    uint64_t world = p4_read64(ctrl_level + 0x20u);
    if (!world || !mem_guest_readable(world + 0x10u, 8u)) return;
    if (world != orig_world) {
        orig_world = world;
        orig_actor_count = 0;
    }
    if (off_levels == -2) {
        off_levels = p4ap_find_prop_offset(world, "Levels");
        if (off_levels < 0) off_levels = 0x138;
    }
    uint64_t level_list[64];
    unsigned level_count = 0;
    if (off_levels >= 0 && mem_guest_readable(world + (uint64_t)off_levels, 16u)) {
        uint64_t ldata = p4_read64(world + (uint64_t)off_levels);
        int32_t lnum = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 8u);
        int32_t lmax = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 12u);
        if (ldata && lnum > 0 && lnum <= lmax && lmax <= 512 &&
            mem_guest_readable(ldata, (uint64_t)lnum * 8u)) {
            for (int32_t i = 0; i < lnum && level_count < 64; ++i) {
                uint64_t lv = p4_read64(ldata + (uint64_t)i * 8u);
                if (lv) level_list[level_count++] = lv;
            }
        }
    }
    if (level_count == 0) level_list[level_count++] = ctrl_level;
    if (off_actors == -2) off_actors = 0x98;

    uint64_t next_lv[64];
    int32_t next_an[64];
    unsigned next_lv_count = 0;
    for (unsigned li = 0; li < level_count; ++li) {
        uint64_t lv = level_list[li];
        if (!mem_guest_readable(lv + (uint64_t)off_actors, 16u)) continue;
        uint64_t ad = p4_read64(lv + (uint64_t)off_actors);
        int32_t an = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 8u);
        int32_t am = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 12u);
        if (!ad || an <= 0 || an > am || am > 16384) continue;
        int32_t start = 0;
        for (unsigned ci = 0; ci < cached_lv_count; ++ci) {
            if (cached_lv[ci] == lv) { start = cached_an[ci]; break; }
        }
        if (an > start && mem_guest_readable(ad, (uint64_t)an * 8u)) {
            for (int32_t ai = start; ai < an; ++ai) {
                uint64_t actor = p4_read64(ad + (uint64_t)ai * 8u);
                if (!actor || !mem_guest_readable(actor + 0x10u, 8u)) continue;
                char cname[96] = {0}, aname[96] = {0}, tag22c[96] = {0}, tag234[96] = {0};
                p4ap_object_class_name(actor, cname, sizeof cname);
                if (mem_guest_readable(actor + 0x22cu, 4u))
                    p4_name(*(const uint32_t *)(uintptr_t)(actor + 0x22cu), tag22c, sizeof tag22c);
                int is_portal = ((strstr(cname, "GMadoriRuins") != NULL ||
                                  strstr(cname, "GMadoriArena") != NULL ||
                                  strstr(cname, "GMadoriPoko") != NULL ||
                                  strstr(cname, "GMadoriBase") != NULL ||
                                  !strcmp(tag22c, "MADORIRUINS") ||
                                  !strcmp(tag22c, "MADORIARENA") ||
                                  !strcmp(tag22c, "MADORIPOKO")) &&
                                 strstr(cname, "ForExit") == NULL);
                if (!is_portal) continue;
                int dup = 0;
                for (unsigned pi = 0; pi < cached_portal_count; ++pi) {
                    if (cached_portals[pi] == actor) { dup = 1; break; }
                }
                if (dup || cached_portal_count >= 32) continue;
                if (mem_guest_readable(actor + 0x18u, 4u))
                    p4_name(*(const uint32_t *)(uintptr_t)(actor + 0x18u), aname, sizeof aname);
                if (mem_guest_readable(actor + 0x234u, 4u))
                    p4_name(*(const uint32_t *)(uintptr_t)(actor + 0x234u), tag234, sizeof tag234);
                int32_t actor_sublevel_off = p4ap_find_prop_offset(actor, "SubLevelName");
                char sublvl[96] = {0};
                if (actor_sublevel_off >= 0 && mem_guest_readable(actor + (uint64_t)actor_sublevel_off, 4u))
                    p4_name(*(const uint32_t *)(uintptr_t)(actor + (uint64_t)actor_sublevel_off), sublvl, sizeof sublvl);
                float px = 0.0f, py = 0.0f;
                if (off_root == -2) {
                    off_root = p4ap_find_prop_offset(actor, "RootComponent");
                    if (off_root < 0) off_root = 0x130;
                }
                if (off_root >= 0 && mem_guest_readable(actor + (uint64_t)off_root, 8u)) {
                    uint64_t rc = p4_read64(actor + (uint64_t)off_root);
                    if (rc) {
                        if (off_loc == -2) {
                            off_loc = p4ap_find_prop_offset(rc, "RelativeLocation");
                            if (off_loc < 0) off_loc = 0x11c;
                        }
                        if (off_loc >= 0 && mem_guest_readable(rc + (uint64_t)off_loc, 8u)) {
                            const float *loc = (const float *)(uintptr_t)(rc + (uint64_t)off_loc);
                            px = loc[0]; py = loc[1];
                        }
                    }
                }
                int32_t actor_trig_off = p4ap_find_prop_offset(actor, "PortalTrigger");
                uint64_t trig = (actor_trig_off >= 0 && mem_guest_readable(actor + (uint64_t)actor_trig_off, 8u))
                    ? p4_read64(actor + (uint64_t)actor_trig_off) : 0;
                char dest[96] = {0};
                uint8_t ptype = 0, f2b2 = 0, f318 = 0, f338 = 0, f33e = 0;
                if (trig && mem_guest_readable(trig + 0x241u, 0x100u)) {
                    ptype = *(const uint8_t *)(uintptr_t)(trig + 0x241u);
                    p4_name(*(const uint32_t *)(uintptr_t)(trig + 0x248u), dest, sizeof dest);
                    if (off_disable_clr == -2) {
                        off_disable_clr = p4ap_find_prop_offset(trig, "bDisablePortalMoveUntilCleared");
                        if (off_disable_clr < 0) off_disable_clr = 0x2b2;
                    }
                    f2b2 = *(const uint8_t *)(uintptr_t)(trig + (uint64_t)off_disable_clr);
                    f318 = *(const uint8_t *)(uintptr_t)(trig + 0x318u);
                    f338 = *(const uint8_t *)(uintptr_t)(trig + 0x338u);
                    f33e = *(const uint8_t *)(uintptr_t)(trig + 0x33eu);
                }
                int ckind = 0, cnum = 0;
                int parsed_ref = p4ap_parse_cave_ref(dest, &ckind, &cnum);
                if (!parsed_ref) parsed_ref = p4ap_parse_cave_ref(sublvl, &ckind, &cnum);
                if (!parsed_ref) parsed_ref = p4ap_parse_cave_ref(aname, &ckind, &cnum);
                if (!parsed_ref) parsed_ref = p4ap_parse_cave_ref(tag22c, &ckind, &cnum);
                if (!parsed_ref) parsed_ref = p4ap_parse_cave_ref(tag234, &ckind, &cnum);
                if (!parsed_ref) { ckind = 0; cnum = -1; }
                unsigned slot = cached_portal_count++;
                cached_portals[slot] = actor;
                cached_trig_off[slot] = actor_trig_off;
                cached_cave_kind[slot] = ckind;
                cached_cave_num[slot] = cnum;
                cached_locked_state[slot] = -1;
                cached_saved_flags[slot] = 0u;
                cached_orig_2b2[slot] = f2b2;
                cached_orig_318[slot] = f318;
                cached_orig_338[slot] = f338;
                rt_log("p4ap-cave: found %s trig_off=0x%x dest=%s kind=%d num=%d pos=(%.0f,%.0f) ptype=%u b2=%u 318=%u 338=%u 33e=%u cm=%d dm=%d",
                       cname, (unsigned)actor_trig_off, dest[0] ? dest : "?", ckind, cnum, px, py,
                       (unsigned)ptype, (unsigned)f2b2, (unsigned)f318, (unsigned)f338, (unsigned)f33e,
                       cave_mode, dandori_mode);
            }
        }
        if (next_lv_count < 64) {
            next_lv[next_lv_count] = lv;
            next_an[next_lv_count] = an;
            ++next_lv_count;
        }
    }
    memcpy(cached_lv, next_lv, next_lv_count * sizeof cached_lv[0]);
    memcpy(cached_an, next_an, next_lv_count * sizeof cached_an[0]);
    cached_lv_count = next_lv_count;

    for (unsigned pi = 0; pi < cached_portal_count; ++pi) {
        uint64_t actor = cached_portals[pi];
        if (!actor || !mem_guest_readable(actor + 0x10u, 8u)) continue;
        int ckind = cached_cave_kind[pi];
        int cnum = cached_cave_num[pi];
        int unlocked = 1;
        if (ckind == 0) {
            if (cave_mode == 1) unlocked = has_global_key;
            else if (cave_mode == 2 && cnum >= 1 && cnum <= 63)
                unlocked = has_global_key || ((key_mask & (1ull << (unsigned)cnum)) != 0);
        } else if (ckind == 1) {
            if (dandori_mode == 1) unlocked = has_sp_group;
            else if (dandori_mode == 2 && cnum >= 1 && cnum <= 31)
                unlocked = has_sp_group || ((sp_mask & (1u << (unsigned)cnum)) != 0);
            else if (cave_mode == 1) unlocked = has_global_key;
        } else if (ckind == 2) {
            if (dandori_mode == 1) unlocked = has_vs_group;
            else if (dandori_mode == 2 && cnum >= 0 && cnum <= 31)
                unlocked = has_vs_group || ((vs_mask & (1u << (unsigned)cnum)) != 0);
            else if (cave_mode == 1) unlocked = has_global_key;
        }
        int want_locked = unlocked ? 0 : 1;
        int32_t toff = cached_trig_off[pi];
        uint64_t trig = (toff >= 0 && mem_guest_readable(actor + (uint64_t)toff, 8u))
            ? p4_read64(actor + (uint64_t)toff) : 0;
        if (!trig || !mem_guest_readable(trig + 0x2b2u, 0x90u)) continue;
        if (off_disable_clr == -2) {
            off_disable_clr = p4ap_find_prop_offset(trig, "bDisablePortalMoveUntilCleared");
            if (off_disable_clr < 0) off_disable_clr = 0x2b2;
        }
        uint8_t *p2b2 = (uint8_t *)(uintptr_t)(trig + (uint64_t)off_disable_clr);
        uint8_t *p318 = (uint8_t *)(uintptr_t)(trig + 0x318u);
        uint8_t *p338 = (uint8_t *)(uintptr_t)(trig + 0x338u);
        if (!cached_saved_flags[pi]) {
            int found_orig = 0;
            for (unsigned oi = 0; oi < orig_actor_count; ++oi) {
                if (orig_actors[oi] == actor) {
                    cached_orig_2b2[pi] = orig_2b2_map[oi];
                    cached_orig_318[pi] = orig_318_map[oi];
                    cached_orig_338[pi] = orig_338_map[oi];
                    found_orig = 1;
                    break;
                }
            }
            if (!found_orig) {
                cached_orig_2b2[pi] = *p2b2;
                cached_orig_318[pi] = *p318;
                cached_orig_338[pi] = *p338;
                if (orig_actor_count < 64) {
                    unsigned oi = orig_actor_count++;
                    orig_actors[oi] = actor;
                    orig_2b2_map[oi] = *p2b2;
                    orig_318_map[oi] = *p318;
                    orig_338_map[oi] = *p338;
                }
            }
            cached_saved_flags[pi] = 1u;
        }
        if (want_locked) {
            *p2b2 = 1u;
            *p318 = 1u;
            *p338 = 0u;
        } else if (cached_locked_state[pi] != 0) {
            /* Restore native state once on transition to unlocked; match f_7001b23b90(trig, false). */
            uint8_t native_338 = cached_orig_338[pi];
            uint64_t info = p4_read64(trig + 0x330u);
            if (info && mem_guest_readable(info + 0xd1u, 1u))
                native_338 = *(const uint8_t *)(uintptr_t)(info + 0xd1u);
            else if (!info)
                native_338 = 1u;
            *p2b2 = cached_orig_2b2[pi];
            *p318 = cached_orig_318[pi];
            *p338 = native_338;
        }
        if (cached_locked_state[pi] != want_locked) {
            cached_locked_state[pi] = (int8_t)want_locked;
            rt_log("p4ap-cave: %s portal idx=%u kind=%d cave=%d (2b2=%u->%u 318=%u->%u 338=%u->%u)",
                   want_locked ? "LOCKED" : "UNLOCKED", pi, ckind, cnum,
                   (unsigned)cached_orig_2b2[pi], (unsigned)*p2b2,
                   (unsigned)cached_orig_318[pi], (unsigned)*p318,
                   (unsigned)cached_orig_338[pi], (unsigned)*p338);
        }
    }
}

static int p4ap_wc_class_matches(const char *mtype, const char *cname) {
    if (!mtype || !mtype[0] || !cname || !cname[0]) return 0;
    if (!strcmp(mtype, "breakable-pot")) return strstr(cname, "CrackPot") != NULL || strstr(cname, "CrackPlanter") != NULL;
    if (!strcmp(mtype, "breakable-mound")) return strstr(cname, "Excavation") != NULL;
    if (!strcmp(mtype, "breakable-egg")) return strstr(cname, "Egg") != NULL;
    if (!strcmp(mtype, "breakable-crystal")) return strstr(cname, "Crystal") != NULL;
    if (!strcmp(mtype, "breakable-straw")) return strstr(cname, "Straw") != NULL;
    if (!strcmp(mtype, "breakable-hydrojelly")) return strstr(cname, "CrushJelly") != NULL;
    if (!strcmp(mtype, "breakable-icebox")) return strstr(cname, "IceBox") != NULL;
    if (!strcmp(mtype, "breakable-kingcapnormal")) return strstr(cname, "GMush") != NULL;
    if (!strcmp(mtype, "breakable-kingcappoison")) return strstr(cname, "PoisonMush") != NULL;
    if (!strcmp(mtype, "breakable-spotcapnormal")) return strstr(cname, "Komush") != NULL && strstr(cname, "Poison") == NULL;
    if (!strcmp(mtype, "breakable-spotcappoison")) return strstr(cname, "PoisonKomush") != NULL;
    if (!strcmp(mtype, "pile-glowpellets")) return strstr(cname, "HikariStation") != NULL;
    if (!strcmp(mtype, "pile-materials")) return strstr(cname, "BridgeStation") != NULL || strstr(cname, "KinkaiStation") != NULL;
    if (!strcmp(mtype, "gate-dirt")) return strstr(cname, "VarGateSoft") != NULL;
    if (!strcmp(mtype, "gate-electric")) return strstr(cname, "VarGateDenki") != NULL;
    if (!strcmp(mtype, "gate-bomb")) return strstr(cname, "VarGateBomb") != NULL;
    if (!strcmp(mtype, "gate-ice")) return strstr(cname, "VarGateIce") != NULL;
    if (!strcmp(mtype, "gate-crystal")) return strstr(cname, "VarGateCrystal") != NULL;
    if (!strcmp(mtype, "gate-numbered")) return strstr(cname, "Gate") != NULL;
    if (!strcmp(mtype, "structure-bridge")) return strstr(cname, "BridgeFlexible") != NULL;
    if (!strcmp(mtype, "structure-wall")) return strstr(cname, "WallFlexible") != NULL;
    if (!strcmp(mtype, "structure-slope")) return strstr(cname, "Slope") != NULL;
    if (!strcmp(mtype, "structure-valve")) return strstr(cname, "Valve") != NULL;
    if (!strncmp(mtype, "shortcut-pushbag", 16) || !strncmp(mtype, "shortcut-squashbag", 18))
        return strstr(cname, "YBox") != NULL || strstr(cname, "PaperBag") != NULL || strstr(cname, "DownWall") != NULL;
    if (!strncmp(mtype, "shortcut-pushbox", 16))
        return strstr(cname, "YBox") != NULL || strstr(cname, "PushBox") != NULL || strstr(cname, "NarrowSpace") != NULL;
    if (!strcmp(mtype, "shortcut-root")) return strstr(cname, "PullNekko") != NULL;
    if (!strncmp(mtype, "shortcut-string", 15)) return strstr(cname, "String") != NULL || strstr(cname, "Rope") != NULL;
    if (!strncmp(mtype, "shortcut-clipboard", 18)) return strstr(cname, "HandleBoard") != NULL;
    if (!strncmp(mtype, "switchable-fence", 16)) return strstr(cname, "TriggerDoor") != NULL || strstr(cname, "Fence") != NULL;
    if (!strcmp(mtype, "switchable-drain")) return strstr(cname, "Mizunuki") != NULL;
    if (!strncmp(mtype, "switchable-", 11) && strstr(mtype, "switch") != NULL) return strstr(cname, "Switch") != NULL;
    if (!strcmp(mtype, "switchable-fan")) return strstr(cname, "Circulator") != NULL;
    if (!strcmp(mtype, "switchable-conveyor")) return strstr(cname, "Conveyor") != NULL;
    if (!strncmp(mtype, "firepit-", 8))
        return strstr(cname, "Konro") != NULL || strstr(cname, "Burning") != NULL ||
               strstr(cname, "FireFloor") != NULL || strstr(cname, "Charcoal") != NULL;
    if (!strncmp(mtype, "tunnel-", 7))
        return strstr(cname, "Tunnel") != NULL || strstr(cname, "WarpCarry") != NULL || strstr(cname, "HappyDoor") != NULL;
    if (!strcmp(mtype, "ridable-geyser")) return strstr(cname, "Geyser") != NULL;
    if (!strcmp(mtype, "ridable-movefloor")) return strstr(cname, "MoveFloor") != NULL;
    if (!strcmp(mtype, "ridable-zipline")) return strstr(cname, "Zipline") != NULL;
    if (!strncmp(mtype, "candypop-", 9)) return strstr(cname, "Pongashi") != NULL;
    return 0;
}

static int p4ap_wc_is_passive_mech(const char *mtype) {
    if (!mtype) return 0;
    return !strncmp(mtype, "ridable-", 8) ||
           !strncmp(mtype, "tunnel-", 7) ||
           !strncmp(mtype, "candypop-", 9);
}

typedef struct {
    size_t loc_idx;
    uint64_t actor;
    uint64_t cls_ptr;
    char cls[64];
    float init_x, init_y;
    int32_t hidden_off;
    uint8_t hidden_byte;
    uint8_t hidden_mask;
    uint8_t init_hidden;
    int32_t state_off;
    uint8_t state_byte;
    uint8_t state_mask;
    uint8_t init_state;
    int32_t count_off;
    int32_t init_count;
    int32_t life_off;
    float init_life;
    uint8_t snapshot_done;
    uint8_t checked;
} P4WCTrack;

static void p4ap_observe_world_checks(uint64_t controller) {
    static int32_t off_levels = -2, off_actors = -2, off_root = -2, off_loc = -2;
    static char cached_lvl[32];
    static char cached_wc_session[4096];
    static int cached_has_bmd;
    static uint8_t wc_checked[8192];
    static uint64_t cached_world;
    static unsigned lvl_ticks;
    static uint64_t cached_lv[64];
    static int32_t cached_an[64];
    static unsigned cached_lv_count;
    static P4WCTrack tracked[512];
    static unsigned tracked_count;
    static size_t level_bm_idx[512];
    static unsigned level_bm_count;
    static size_t level_d_idx[512];
    static unsigned level_d_count;
    static unsigned wc_log_n;
    static int wc_log_all = -1;
    static const char *const state_props[] = {
        "bIsOpen", "bIsOpened", "bIsComplete", "bIsBuild",
        "bIsWorked", "bIsBurn", "bIsLit", "bIsActive",
        "bIsSwitchOn", "bIsDestroyed",
    };

    if (!p4_main || !controller || !p4_current_level[0] || !p4_location_count) return;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    if (!dir || !journal) return;

    if (strcmp(cached_wc_session, p4_location_session) != 0) {
        strncpy(cached_wc_session, p4_location_session, sizeof cached_wc_session - 1);
        cached_wc_session[sizeof cached_wc_session - 1] = 0;
        memset(wc_checked, 0, sizeof wc_checked);
        cached_has_bmd = 0;
        for (size_t i = 0; i < p4_location_count; ++i) {
            char t = p4_locations[i].type;
            if (t == 'B' || t == 'M' || t == 'D') { cached_has_bmd = 1; break; }
        }
        tracked_count = 0;
        cached_lv_count = 0;
    }
    if (!cached_has_bmd) return;

    if (wc_log_all < 0) {
        const char *e = getenv("P4AP_LOG_WORLD_CHECKS");
        wc_log_all = (e && !strcmp(e, "1")) ? 1 : 0;
    }

    char session[4096] = {0};
    size_t item_count = 0;
    if (!p4ap_read_items_cached(dir, session, sizeof session, NULL, 0, &item_count) && !item_count) return;
    if (!session[0] || !p4ap_load_locations(dir, session)) return;

    if (!mem_guest_readable(controller + 0x20u, 8u)) return;
    uint64_t ctrl_level = p4_read64(controller + 0x20u);
    if (!ctrl_level || !mem_guest_readable(ctrl_level + 0x20u, 8u)) return;
    uint64_t world = p4_read64(ctrl_level + 0x20u);
    if (!world || !mem_guest_readable(world + 0x10u, 8u)) return;

    if (strcmp(cached_lvl, p4_current_level) != 0 || world != cached_world) {
        strncpy(cached_lvl, p4_current_level, sizeof cached_lvl - 1);
        cached_lvl[sizeof cached_lvl - 1] = 0;
        cached_world = world;
        lvl_ticks = 0;
        cached_lv_count = 0;
        tracked_count = 0;
        level_bm_count = 0;
        level_d_count = 0;
        for (size_t i = 0; i < p4_location_count; ++i) {
            if (wc_checked[i]) continue;
            const P4Location *row = &p4_locations[i];
            if (!row->has_pos || strcmp(row->level, p4_current_level) != 0) continue;
            if ((row->type == 'B' || row->type == 'M') && level_bm_count < 512)
                level_bm_idx[level_bm_count++] = i;
            else if (row->type == 'D' && level_d_count < 512)
                level_d_idx[level_d_count++] = i;
        }
    }
    ++lvl_ticks;

    /* 1. Discoveries (proximity-based within active level; pre-filtered per level). */
    if (lvl_ticks >= 3 && level_d_count && p4_player_has_pos && !strcmp(p4_player_lvl, p4_current_level)) {
        for (unsigned di = 0; di < level_d_count; ++di) {
            size_t i = level_d_idx[di];
            if (wc_checked[i]) continue;
            const P4Location *row = &p4_locations[i];
            float dx = row->x - p4_player_x;
            float dy = row->y - p4_player_y;
            float rad = !strncmp(row->name, "cave-", 5) ? 260.0f : 420.0f;
            if (dx * dx + dy * dy <= rad * rad) {
                if (p4ap_has_check(journal, session, row->id)) {
                    wc_checked[i] = 1u;
                    continue;
                }
                if (p4ap_record_check(dir, journal, session, row->id, 0)) {
                    wc_checked[i] = 1u;
                    if (wc_log_all || wc_log_n < 48) {
                        ++wc_log_n;
                        rt_log("p4ap-wc: D %s in %s pos=(%.0f,%.0f) -> %lld",
                               row->name, p4_current_level, p4_player_x, p4_player_y, (long long)row->id);
                    }
                }
            }
        }
    }

    if (!level_bm_count) return;

    /* 2. Collect level list & incrementally bind B (breakables) / M (mechanisms) actors. */
    if (off_levels == -2) {
        off_levels = p4ap_find_prop_offset(world, "Levels");
        if (off_levels < 0) off_levels = 0x138;
    }
    uint64_t level_list[64];
    unsigned level_count = 0;
    if (off_levels >= 0 && mem_guest_readable(world + (uint64_t)off_levels, 16u)) {
        uint64_t ldata = p4_read64(world + (uint64_t)off_levels);
        int32_t lnum = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 8u);
        int32_t lmax = *(const int32_t *)(uintptr_t)(world + (uint64_t)off_levels + 12u);
        if (ldata && lnum > 0 && lnum <= lmax && lmax <= 512 &&
            mem_guest_readable(ldata, (uint64_t)lnum * 8u)) {
            for (int32_t i = 0; i < lnum && level_count < 64; ++i) {
                uint64_t lv = p4_read64(ldata + (uint64_t)i * 8u);
                if (lv) level_list[level_count++] = lv;
            }
        }
    }
    if (level_count == 0) level_list[level_count++] = ctrl_level;
    if (off_actors == -2) off_actors = 0x98;

    unsigned total_actors = 0;
    uint64_t next_lv[64];
    int32_t next_an[64];
    unsigned next_lv_count = 0;
    for (unsigned li = 0; li < level_count; ++li) {
        uint64_t lv = level_list[li];
        if (!mem_guest_readable(lv + (uint64_t)off_actors, 16u)) continue;
        uint64_t ad = p4_read64(lv + (uint64_t)off_actors);
        int32_t an = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 8u);
        int32_t am = *(const int32_t *)(uintptr_t)(lv + (uint64_t)off_actors + 12u);
        if (!ad || an <= 0 || an > am || am > 16384) continue;
        total_actors += (unsigned)an;
        int32_t start = 0;
        for (unsigned ci = 0; ci < cached_lv_count; ++ci) {
            if (cached_lv[ci] == lv) { start = cached_an[ci]; break; }
        }
        if (an > start && tracked_count < 512 && mem_guest_readable(ad, (uint64_t)an * 8u)) {
            for (int32_t ai = start; ai < an && tracked_count < 512; ++ai) {
                uint64_t actor = p4_read64(ad + (uint64_t)ai * 8u);
                if (!actor || !mem_guest_readable(actor + 0x10u, 8u)) continue;
                char cname[64] = {0};
                if (!p4ap_object_class_name(actor, cname, sizeof cname) || !cname[0]) continue;
                if (off_root == -2) {
                    off_root = p4ap_find_prop_offset(actor, "RootComponent");
                    if (off_root < 0) off_root = 0x130;
                }
                if (off_root < 0 || !mem_guest_readable(actor + (uint64_t)off_root, 8u)) continue;
                uint64_t rc = p4_read64(actor + (uint64_t)off_root);
                if (!rc) continue;
                if (off_loc == -2) {
                    off_loc = p4ap_find_prop_offset(rc, "RelativeLocation");
                    if (off_loc < 0) off_loc = 0x11c;
                }
                if (off_loc < 0 || !mem_guest_readable(rc + (uint64_t)off_loc, 8u)) continue;
                const float *loc = (const float *)(uintptr_t)(rc + (uint64_t)off_loc);
                float ax = loc[0], ay = loc[1];
                if (ax < -100000.0f || ax > 100000.0f || ay < -100000.0f || ay > 100000.0f) continue;

                size_t best_li = (size_t)-1;
                float best_d2 = 280.0f * 280.0f;
                for (unsigned bi = 0; bi < level_bm_count; ++bi) {
                    size_t j = level_bm_idx[bi];
                    if (wc_checked[j]) continue;
                    const P4Location *row = &p4_locations[j];
                    if (!p4ap_wc_class_matches(row->name, cname)) continue;
                    float dx = row->x - ax;
                    float dy = row->y - ay;
                    float d2 = dx * dx + dy * dy;
                    if (d2 >= best_d2) continue;
                    int already = 0;
                    for (unsigned ti = 0; ti < tracked_count; ++ti) {
                        if (tracked[ti].loc_idx == j || tracked[ti].actor == actor) { already = 1; break; }
                    }
                    if (already) continue;
                    if (p4ap_has_check(journal, session, row->id)) { wc_checked[j] = 1u; continue; }
                    best_d2 = d2;
                    best_li = j;
                }
                if (best_li != (size_t)-1) {
                    P4WCTrack *tr = &tracked[tracked_count++];
                    memset(tr, 0, sizeof *tr);
                    tr->loc_idx = best_li;
                    tr->actor = actor;
                    tr->cls_ptr = p4_read64(actor + 0x10u);
                    strncpy(tr->cls, cname, sizeof tr->cls - 1);
                    tr->init_x = ax;
                    tr->init_y = ay;
                    tr->hidden_off = -1;
                    tr->state_off = -1;
                    tr->count_off = -1;
                    tr->life_off = -1;
                }
            }
        }
        if (next_lv_count < 64) {
            next_lv[next_lv_count] = lv;
            next_an[next_lv_count] = an;
            ++next_lv_count;
        }
    }
    memcpy(cached_lv, next_lv, next_lv_count * sizeof cached_lv[0]);
    memcpy(cached_an, next_an, next_lv_count * sizeof cached_an[0]);
    cached_lv_count = next_lv_count;

    if (lvl_ticks < 3 || !tracked_count) return;

    /* 3. Snapshot settled baseline & detect break / harvest / activation events. */
    for (unsigned ti = 0; ti < tracked_count; ++ti) {
        P4WCTrack *tr = &tracked[ti];
        if (tr->checked) continue;
        const P4Location *row = &p4_locations[tr->loc_idx];
        if (wc_checked[tr->loc_idx]) {
            tr->checked = 1u;
            continue;
        }
        uint64_t actor = tr->actor;
        int valid = actor && mem_guest_readable(actor + 0x10u, 8u) &&
                    p4_read64(actor + 0x10u) == tr->cls_ptr;

        if (!tr->snapshot_done) {
            if (!valid) { tr->checked = 1u; continue; }
            int32_t hoff = 0;
            uint8_t hbyte = 0, hmask = 0;
            if (p4ap_find_bool_prop(actor, "bHidden", &hoff, &hbyte, &hmask) &&
                mem_guest_readable(actor + (uint64_t)hoff + (uint64_t)hbyte, 1u)) {
                tr->hidden_off = hoff;
                tr->hidden_byte = hbyte;
                tr->hidden_mask = hmask;
                tr->init_hidden = (*(const uint8_t *)(uintptr_t)(actor + (uint64_t)hoff + (uint64_t)hbyte) & hmask) ? 1u : 0u;
            }
            if (row->type == 'M') {
                for (unsigned si = 0; si < sizeof state_props / sizeof state_props[0]; ++si) {
                    int32_t soff = 0;
                    uint8_t sbyte = 0, smask = 0;
                    if (p4ap_find_bool_prop(actor, state_props[si], &soff, &sbyte, &smask) &&
                        mem_guest_readable(actor + (uint64_t)soff + (uint64_t)sbyte, 1u)) {
                        tr->state_off = soff;
                        tr->state_byte = sbyte;
                        tr->state_mask = smask;
                        tr->init_state = (*(const uint8_t *)(uintptr_t)(actor + (uint64_t)soff + (uint64_t)sbyte) & smask) ? 1u : 0u;
                        break;
                    }
                }
            }
            int32_t coff = p4ap_find_prop_offset(actor, "PieceNum");
            if (coff < 0) coff = p4ap_find_prop_offset(actor, "RemainNum");
            if (coff >= 0 && mem_guest_readable(actor + (uint64_t)coff, 4u)) {
                tr->count_off = coff;
                tr->init_count = *(const int32_t *)(uintptr_t)(actor + (uint64_t)coff);
            }
            int32_t loff = p4ap_find_prop_offset(actor, "Life");
            if (loff >= 0 && mem_guest_readable(actor + (uint64_t)loff, 4u)) {
                float lv = *(const float *)(uintptr_t)(actor + (uint64_t)loff);
                if (lv > 0.0f && lv < 1e7f) {
                    tr->life_off = loff;
                    tr->init_life = lv;
                }
            }
            tr->snapshot_done = 1u;
            continue;
        }

        const char *reason = NULL;
        if (!valid) {
            if (total_actors > 20 && p4_player_has_pos && !strcmp(p4_player_lvl, p4_current_level)) {
                float dx = tr->init_x - p4_player_x;
                float dy = tr->init_y - p4_player_y;
                if (dx * dx + dy * dy <= 2800.0f * 2800.0f) reason = "destroyed";
            }
        } else {
            if (tr->hidden_off >= 0 && tr->init_hidden == 0u) {
                uint64_t haddr = actor + (uint64_t)tr->hidden_off + (uint64_t)tr->hidden_byte;
                if (mem_guest_readable(haddr, 1u) && (*(const uint8_t *)(uintptr_t)haddr & tr->hidden_mask) != 0u)
                    reason = "hidden";
            }
            if (!reason && tr->life_off >= 0 && mem_guest_readable(actor + (uint64_t)tr->life_off, 4u)) {
                float lv = *(const float *)(uintptr_t)(actor + (uint64_t)tr->life_off);
                if (tr->init_life > 0.0f && lv <= 0.0f) reason = "life0";
            }
            if (!reason && tr->count_off >= 0 && mem_guest_readable(actor + (uint64_t)tr->count_off, 4u)) {
                int32_t cv = *(const int32_t *)(uintptr_t)(actor + (uint64_t)tr->count_off);
                if (cv < tr->init_count) reason = "count_drop";
            }
            if (!reason && row->type == 'M' && tr->state_off >= 0) {
                uint64_t saddr = actor + (uint64_t)tr->state_off + (uint64_t)tr->state_byte;
                if (mem_guest_readable(saddr, 1u)) {
                    uint8_t sv = (*(const uint8_t *)(uintptr_t)saddr & tr->state_mask) ? 1u : 0u;
                    if (sv != tr->init_state) reason = "state_flip";
                }
            }
            if (!reason && row->type == 'M' && off_root >= 0 && off_loc >= 0 &&
                mem_guest_readable(actor + (uint64_t)off_root, 8u)) {
                uint64_t rc = p4_read64(actor + (uint64_t)off_root);
                if (rc && mem_guest_readable(rc + (uint64_t)off_loc, 8u)) {
                    const float *loc = (const float *)(uintptr_t)(rc + (uint64_t)off_loc);
                    float dx = loc[0] - tr->init_x;
                    float dy = loc[1] - tr->init_y;
                    if (dx * dx + dy * dy > 60.0f * 60.0f) reason = "moved";
                }
            }
            if (!reason && row->type == 'M' && p4ap_wc_is_passive_mech(row->name) &&
                p4_player_has_pos && !strcmp(p4_player_lvl, p4_current_level)) {
                float dx = tr->init_x - p4_player_x;
                float dy = tr->init_y - p4_player_y;
                if (dx * dx + dy * dy <= 180.0f * 180.0f) reason = "proximity";
            }
        }
        if (reason) {
            if (p4ap_record_check(dir, journal, session, row->id, 0)) {
                tr->checked = 1u;
                wc_checked[tr->loc_idx] = 1u;
                if (wc_log_all || wc_log_n < 48) {
                    ++wc_log_n;
                    rt_log("p4ap-wc: %c %s (%s) in %s reason=%s -> %lld",
                           row->type, row->name, tr->cls, p4_current_level, reason, (long long)row->id);
                }
            }
        }
    }
}

/* P4_GIVE_RESCUE is defined in p4ap_offsets.h. */
static GuestFn p4_give_rescue_original;

static void p4ap_give_rescue_hook(Cpu *c) {
    if (!p4_give_rescue_original) return;
    static int64_t sent_rescue_ids[128];
    static size_t sent_rescue_count;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    const char *journal = getenv("P4AP_JOURNAL_DIR");
    char name[64] = {0};
    int got_name = p4_name((uint32_t)c->x[0], name, sizeof name);
    rt_log("p4ap: GiveRescue %s in %s", got_name ? name : "?", p4_current_level[0] ? p4_current_level : "?");
    if (dir && journal && p4_location_session[0] && p4_current_level[0]) {
        int used_pos = 0;
        float dist = -1.0f;
        int64_t picked = p4ap_pick_location_by_pos(journal, p4_location_session, 'R',
                                                   p4_current_level, got_name ? name : "",
                                                   0, &used_pos, &dist);
        if (picked) {
            int already = 0;
            for (size_t s = 0; s < sent_rescue_count; ++s) {
                if (sent_rescue_ids[s] == picked) { already = 1; break; }
            }
            if (!already) {
                if (sent_rescue_count < sizeof sent_rescue_ids / sizeof sent_rescue_ids[0])
                    sent_rescue_ids[sent_rescue_count++] = picked;
                p4ap_record_check(dir, journal, p4_location_session, picked, 0);
                rt_log("p4ap: GiveRescue check %s in %s (pos=%d dist=%.0f) -> loc=%lld",
                       got_name ? name : "?", p4_current_level, used_pos, dist, (long long)picked);
            }
        }
    }
    p4_give_rescue_original(c);
}

static uint32_t p4_find_fname(const char *target) {
    if (!p4_main || !target || !*target) return 0;
    size_t tlen = strlen(target);
    uint64_t blocks = p4_main + P4_FNAME_POOL + 0x28u;
    for (uint32_t b = 0; b < 64u; ++b) {
        if (!mem_guest_readable(blocks + (uint64_t)b * 8u, 8u)) break;
        uint64_t block = p4_read64(blocks + (uint64_t)b * 8u);
        if (!block) break;
        uint32_t off = 0;
        while (off < 0x10000u) {
            uint64_t entry = block + (uint64_t)off * 2u;
            if (!mem_guest_readable(entry, 2u)) break;
            const uint8_t *bytes = (const uint8_t *)(uintptr_t)entry;
            unsigned hdr = bytes[0] | ((unsigned)bytes[1] << 8);
            unsigned len = hdr >> 6;
            if (!len) break;
            unsigned is_wide = hdr & 1u;
            size_t blen = is_wide ? (size_t)len * 2u : (size_t)len;
            if (!mem_guest_readable(entry + 2u, blen)) break;
            if (!is_wide && len == tlen && memcmp(bytes + 2u, target, tlen) == 0)
                return (b << 16) | off;
            uint32_t stride_units = (uint32_t)((2u + blen + 1u) / 2u);
            off += stride_units ? stride_units : 1u;
        }
    }
    return 0;
}

static int p4ap_save_has_rescue_fname(uint64_t save, uint32_t fname_idx) {
    /* Scan rescue history TMap/TArray at save + 0x878 to avoid double-rescuing on reload. */
    if (!save || !mem_guest_readable(save + 0x878u, 0x18u)) return 0;
    uint64_t data = p4_read64(save + 0x878u);
    int32_t num = *(const int32_t *)(uintptr_t)(save + 0x880u);
    if (!data || num <= 0 || num > 512) return 0;
    /* Check common UE4 TMap element stride (24 bytes: uint64 fname, int32 day, int32 hash_next, int32 hash_idx, pad)
       and compact 16-byte stride just in case. */
    if (mem_guest_readable(data, (uint64_t)num * 16u)) {
        const uint8_t *raw = (const uint8_t *)(uintptr_t)data;
        size_t total = (size_t)num * (mem_guest_readable(data, (uint64_t)num * 24u) ? 24u : 16u);
        for (size_t off = 0; off + 4u <= total; off += 4u) {
            uint32_t v;
            memcpy(&v, raw + off, 4u);
            if (v == fname_idx) return 1;
        }
    }
    return 0;
}

static int p4ap_save_has_npc_rescue(uint64_t save, uint32_t fname_idx) {
    /* Scan RescuerNpcZukan (TMap<uint32, {FName, uint32}>, stride 0x1c) at save + 0x968. */
    if (!save || !mem_guest_readable(save + 0x968u, 0x18u)) return 0;
    uint64_t data = p4_read64(save + 0x968u);
    int32_t num = *(const int32_t *)(uintptr_t)(save + 0x970u);
    if (!data || num <= 0 || num > 64) return 0;
    if (!mem_guest_readable(data, (uint64_t)num * 0x1cu)) return 0;
    for (int32_t i = 0; i < num; ++i) {
        const uint8_t *e = (const uint8_t *)(uintptr_t)(data + (uint64_t)i * 0x1cu);
        uint32_t fidx = 0;
        memcpy(&fidx, e + 4u, 4u);
        if (fidx == fname_idx) return 1;
    }
    return 0;
}

static void p4ap_dump_npc_zukan(const char *tag, uint64_t save) {
    if (!save || !mem_guest_readable(save + 0x968u, 0x18u)) return;
    uint64_t data = p4_read64(save + 0x968u);
    int32_t num = *(const int32_t *)(uintptr_t)(save + 0x970u);
    int32_t npc_num = mem_guest_readable(save + 0xa14u, 4u)
        ? *(const int32_t *)(uintptr_t)(save + 0xa14u) : -1;
    rt_log("p4ap-rescue: %s RescuerNpcZukan data=0x%llx num=%d RescuerNpcNum=%d",
           tag, (unsigned long long)data, num, npc_num);
    if (!data || num <= 0 || num > 32 || !mem_guest_readable(data, (uint64_t)num * 0x1cu)) return;
    for (int32_t i = 0; i < num; ++i) {
        const uint8_t *e = (const uint8_t *)(uintptr_t)(data + (uint64_t)i * 0x1cu);
        uint32_t key = 0, fidx = 0, day = 0;
        memcpy(&key, e + 0u, 4u);
        memcpy(&fidx, e + 4u, 4u);
        memcpy(&day, e + 12u, 4u);
        char name[64] = {0};
        if (!p4_name(fidx, name, sizeof name)) strcpy(name, "?");
        rt_log("p4ap-rescue:   [%d] key=%u fname=0x%x (%s) day=%u", i, key, fidx, name, day);
    }
}

static void p4ap_apply_rescues(Cpu *c, uint64_t root, uint64_t save, const P4APItem *items, size_t count) {
    static const struct {
        int64_t item_id;
        const char *code;
        const char *label;
        uint32_t npc_key; /* Matches DT_NpcRescueTeamIcon / main_0284.c RescuerNpcZukan keys */
    } kRescues[] = {
        {P4_ITEM_RUSS_RESCUED,  "SV002", "Russ",  2u},
        {P4_ITEM_YONNY_RESCUED, "SV005", "Yonny", 3u},
        {P4_ITEM_DINGO_RESCUED, "SV008", "Dingo", 4u},
    };
    static uint32_t fnames[3];
    static uint8_t resolved[3];
    static uint8_t applied_mask;
    static int probed_map;
    if (!c || !root || !save || !p4_give_rescue_original) return;
    if (!mem_guest_readable(root, 0x478u)) return;
    uint64_t ui_mgr = p4_read64(root + 0x470u);
    if (!ui_mgr || !mem_guest_readable(ui_mgr, 0xb18u)) return;
    if (!mem_guest_readable(save, 0xfa0u)) return;
    uint64_t spark_mgr = (p4_main && mem_guest_readable(p4_main + P4_SPARK_MGR_ROOT, 8u))
        ? p4_read64(p4_main + P4_SPARK_MGR_ROOT) : 0;
    if (!spark_mgr) return;
    uint64_t gmgr = (p4_main && mem_guest_readable(p4_main + P4_GAMEPLAY_MGR, 8u))
        ? p4_read64(p4_main + P4_GAMEPLAY_MGR) : 0;
    if (!gmgr || !mem_guest_readable(gmgr + 0x560u, 8u) || !p4_read64(gmgr + 0x560u)) return;
    if (!mem_guest_readable(root + 0x430u, 8u) || !p4_read64(root + 0x430u)) return;

    for (size_t r = 0; r < sizeof kRescues / sizeof kRescues[0]; ++r) {
        if (applied_mask & (1u << (unsigned)r)) continue;
        int owned = 0;
        for (size_t i = 0; i < count; ++i) {
            if (items[i].item == kRescues[r].item_id) { owned = 1; break; }
        }
        if (!owned) continue;
        if (!resolved[r]) {
            fnames[r] = p4_find_fname(kRescues[r].code);
            resolved[r] = 1;
            rt_log("p4ap-rescue: resolved %s (%s) -> fname=0x%x npc_key=%u",
                   kRescues[r].label, kRescues[r].code, fnames[r], kRescues[r].npc_key);
        }
        if (!fnames[r]) {
            applied_mask |= (1u << (unsigned)r);
            continue;
        }
        if (!probed_map) {
            probed_map = 1;
            p4ap_dump_npc_zukan("pre", save);
        }
        int in_zukan = p4ap_save_has_rescue_fname(save, fnames[r]);
        int in_npc = p4ap_save_has_npc_rescue(save, fnames[r]);
        if (in_zukan && in_npc) {
            applied_mask |= (1u << (unsigned)r);
            rt_log("p4ap-rescue: %s (%s) already in both RescuerZukan & RescuerNpcZukan",
                   kRescues[r].label, kRescues[r].code);
            continue;
        }
        uint64_t saved_x[24];
        __uint128_t saved_v[8];
        uint64_t saved_sp = c->sp;
        memcpy(saved_x, c->x, sizeof saved_x);
        memcpy(saved_v, c->v, sizeof saved_v);
        if (!in_zukan) {
            c->x[0] = (uint64_t)fnames[r];
            p4_give_rescue_original(c);
            memcpy(c->x, saved_x, sizeof saved_x);
            memcpy(c->v, saved_v, sizeof saved_v);
            c->sp = saved_sp;
            rt_log("p4ap-rescue: added %s (%s) to RescuerZukan", kRescues[r].label, kRescues[r].code);
        }
        if (!in_npc) {
            uint64_t key_sp = (saved_sp - 16u) & ~15ull;
            if (mem_guest_readable(key_sp, 16u)) {
                uint32_t k = kRescues[r].npc_key;
                *(uint32_t *)(uintptr_t)key_sp = k;
                c->sp = key_sp;
                uint64_t elem = rt_call(c, p4_main + P4_RESCUE_ELEM, 3, save + 0x968u, (uint64_t)k, key_sp);
                if (elem && mem_guest_readable(elem, 12u)) {
                    *(uint64_t *)(uintptr_t)(elem + 0u) = (uint64_t)fnames[r];
                    *(uint32_t *)(uintptr_t)(elem + 8u) = k;
                    *(uint8_t *)(uintptr_t)(ui_mgr + 0xb11u) = 1u;
                    rt_call(c, p4_main + P4_SPARK_INC, 2, spark_mgr, 1ull);
                    rt_log("p4ap-rescue: added %s (%s) to RescuerNpcZukan (key=%u)",
                           kRescues[r].label, kRescues[r].code, k);
                }
                c->sp = saved_sp;
            }
            memcpy(c->x, saved_x, sizeof saved_x);
            memcpy(c->v, saved_v, sizeof saved_v);
        }
        applied_mask |= (1u << (unsigned)r);
        p4ap_dump_npc_zukan("post", save);
    }
    /* Sync RescuerNpcNum (save+0xa14) and apply Leafling Rescued (0x504B420B). */
    if (mem_guest_readable(save + 0x970u, 4u) && mem_guest_readable(save + 0xa14u, 4u)) {
        int32_t znum = *(const int32_t *)(uintptr_t)(save + 0x970u);
        int32_t *npc_num = (int32_t *)(uintptr_t)(save + 0xa14u);
        if (znum > *npc_num && znum <= 64) *npc_num = znum;
    }
    static int leaf_applied;
    if (!leaf_applied && mem_guest_readable(save + 0xa0cu, 4u)) {
        int has_leaf = 0;
        for (size_t i = 0; i < count; ++i) {
            if (items[i].item == P4_ITEM_LEAFLING_RESCUED) { has_leaf = 1; break; }
        }
        if (has_leaf) {
            int32_t *leaf_num = (int32_t *)(uintptr_t)(save + 0xa0cu);
            if (*leaf_num < 1) {
                int32_t prev = *leaf_num;
                *leaf_num = 1;
                rt_log("p4ap-rescue: Leafling Rescued -> RescuerLeafNum %d -> 1", prev);
            }
            leaf_applied = 1;
        }
    }
}

static void p4ap_install_give_rescue(const RtLoaded *module) {
    if (!module || strcmp(module->name, "main") || P4_GIVE_RESCUE >= module->size) return;
    uint64_t address = module->base + P4_GIVE_RESCUE;
    p4_give_rescue_original = rt_dispatch_lookup(address);
    if (!p4_give_rescue_original || !rt_dispatch_reroute(address, p4ap_give_rescue_hook)) {
        rt_log("p4ap: GiveRescue hook unavailable");
        return;
    }
    rt_log("p4ap: GiveRescue hook installed (0x%x)", P4_GIVE_RESCUE);
}

static void p4ap_install_give_treasure(const RtLoaded *module) {
    if (!module || strcmp(module->name, "main") || P4_GIVE_TREASURE >= module->size) return;
    uint64_t address = module->base + P4_GIVE_TREASURE;
    p4_give_treasure_original = rt_dispatch_lookup(address);
    if (!p4_give_treasure_original || !rt_dispatch_reroute(address, p4ap_give_treasure_hook)) {
        rt_log("p4ap: GiveTreasure hook unavailable");
        return;
    }
    rt_log("p4ap: GiveTreasure hook installed (0x%x)", P4_GIVE_TREASURE);
    p4ap_treasure_log("hook installed at 0x%x", P4_GIVE_TREASURE);
}

/* Area Select (Day Mode) hooks:
 * - Always show all 6 main areas immediately.
 * - Locked areas keep Lock icon (7), no "New" badge, and "Requires AP Area Pass" text.
 * - Cursor Up/Down can visit every row (including moving past locked Area 2 to unlocked Area 3).
 * - Pressing A/Decide on a locked area is blocked cleanly.
 */
/* Area Select offsets are defined in p4ap_offsets.h. */
#define P4_AREA_LOCK_ICON        7u
#define P4_AREA_ROW_COUNT        6

static GuestFn p4ap_area_open_original;
static GuestFn p4ap_area_focus_original;
static GuestFn p4ap_area_input_original;
static GuestFn p4ap_area_set_row_icon_original;
static GuestFn p4ap_area_icon_set_state_original;
static uint64_t p4ap_locked_icon_w[P4_AREA_ROW_COUNT];
static uint64_t p4ap_area_active_widget;
static uint64_t p4ap_area_locked_row[P4_AREA_ROW_COUNT];
static unsigned p4ap_area_dirty_mask;

static void p4ap_area_icon_set_state_hook(Cpu *c) {
    static unsigned logs;
    uint64_t icon_w = c->x[0];
    uint32_t state = (uint32_t)c->x[1];
    if (!p4ap_area_icon_set_state_original) return;
    if (!p4ap_area_active_widget || (p4_current_level[0] && strcmp(p4_current_level, "AREA500") != 0)) {
        p4ap_area_icon_set_state_original(c);
        return;
    }
    if (icon_w && state != P4_AREA_LOCK_ICON) {
        for (int i = 1; i < P4_AREA_ROW_COUNT; ++i) {
            if (p4ap_locked_icon_w[i] == icon_w) {
                if (logs++ < 16) {
                    rt_log("p4ap-area: intercepted icon_w->SetState row=%d icon=0x%llx %u -> kept 7 (queued replay)",
                           i, (unsigned long long)icon_w, state);
                }
                c->x[1] = P4_AREA_LOCK_ICON;
                __atomic_or_fetch(&p4ap_area_dirty_mask, 1u << (unsigned)i, __ATOMIC_RELEASE);
                break;
            }
        }
    }
    p4ap_area_icon_set_state_original(c);
}
static uint64_t p4ap_area_hint_ftext_row[P4_AREA_ROW_COUNT];
static char p4ap_area_hint_str_row[P4_AREA_ROW_COUNT][96];

static unsigned p4ap_area_slot_camp_id(int slot, const int order[6]) {
    static const unsigned vanilla_camps[6] = {1, 2, 3, 10, 4, 6};
    if (slot < 0 || slot >= 6) return 1;
    int orig = order ? order[slot] : slot;
    if (orig < 0 || orig >= 6) orig = slot;
    return vanilla_camps[orig];
}

static int p4ap_area_read_order(const char *directory, int out_order[6]) {
    static int cached[6] = {0, 1, 2, 3, 4, 5};
    static int have_sig;
    static uint64_t last_mtime, last_size;
    static char last_dir[4096];
    char path[4096], line[128];
    if (!out_order) return 0;
    for (int i = 0; i < 6; ++i) out_order[i] = cached[i];
    if (!directory || !*directory) return 0;
    if (snprintf(path, sizeof path, "%s/area-order.native", directory) >= (int)sizeof path) return 0;
    uint64_t mtime = 0, size = 0;
    if (!p4ap_file_sig(path, &mtime, &size)) return 1;
    if (have_sig && mtime == last_mtime && size == last_size && strcmp(last_dir, directory) == 0)
        return 1;
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    int parsed[6] = {0, 1, 2, 3, 4, 5};
    int valid = 0;
    if (fgets(line, sizeof line, f) && strncmp(line, "P4AO1", 5) == 0 && fgets(line, sizeof line, f)) {
        if (sscanf(line, "%d %d %d %d %d %d",
                   &parsed[0], &parsed[1], &parsed[2], &parsed[3], &parsed[4], &parsed[5]) == 6) {
            unsigned seen = 0;
            valid = 1;
            for (int i = 0; i < 6; ++i) {
                if (parsed[i] < 0 || parsed[i] >= 6 || (seen & (1u << (unsigned)parsed[i]))) {
                    valid = 0;
                    break;
                }
                seen |= 1u << (unsigned)parsed[i];
            }
        }
    }
    fclose(f);
    if (valid) {
        for (int i = 0; i < 6; ++i) {
            cached[i] = parsed[i];
            out_order[i] = parsed[i];
        }
        have_sig = 1;
        last_mtime = mtime;
        last_size = size;
        strncpy(last_dir, directory, sizeof last_dir - 1);
        last_dir[sizeof last_dir - 1] = 0;
    }
    return valid;
}

static int p4ap_area_read_sparklium_mode(const char *directory) {
    static int cached_mode = 0, have_sig = 0;
    static uint64_t last_mtime = 0, last_size = 0;
    static char last_dir[4096];
    char path[4096], line[32];
    if (!directory || !*directory) return 0;
    if (snprintf(path, sizeof path, "%s/area-sparklium.native", directory) >= (int)sizeof path) return 0;
    uint64_t mtime = 0, size = 0;
    if (!p4ap_file_sig(path, &mtime, &size)) return cached_mode;
    if (have_sig && mtime == last_mtime && size == last_size && strcmp(last_dir, directory) == 0)
        return cached_mode;
    FILE *f = fopen(path, "rb");
    if (!f) return cached_mode;
    int mode = 0;
    if (fgets(line, sizeof line, f) && strncmp(line, "P4AS1", 5) == 0 && fgets(line, sizeof line, f))
        mode = (atoi(line) != 0) ? 1 : 0;
    fclose(f);
    cached_mode = mode;
    have_sig = 1;
    last_mtime = mtime;
    last_size = size;
    strncpy(last_dir, directory, sizeof last_dir - 1);
    last_dir[sizeof last_dir - 1] = 0;
    return cached_mode;
}

static int32_t p4ap_area_required_sparklium(int slot, int spark_mode) {
    static const int32_t vanilla_req[6] = {0, 1500, 4000, 7000, 11000, 13000};
    if (spark_mode != 0 || slot <= 0 || slot >= 6) return 0;
    return vanilla_req[slot];
}

static int32_t p4ap_area_current_sparklium(uint64_t save) {
    if (!save || !mem_guest_readable(save, 0xad0u)) return 0;
    int32_t fame = *(const int32_t *)(uintptr_t)(save + P4_SAVE_FAME_POINT);
    int32_t kira = *(const int32_t *)(uintptr_t)(save + P4_SAVE_TOTAL_KIRA);
    int32_t val = fame >= kira ? fame : kira;
    return val > 0 ? val : 0;
}

static void p4ap_area_apply_order_table(const int order[6]) {
    static int32_t *order_buf;
    static int last_applied[6] = {0, 1, 2, 3, 4, 5};
    static int applied_any;
    if (!p4_main || !order) return;
    if (!mem_guest_readable(p4_main + P4_AREA_TABLE_PTR, 8) ||
        !mem_guest_readable(p4_main + P4_AREA_TABLE_COUNT, 4)) return;
    int32_t count = *(const int32_t *)(uintptr_t)(p4_main + P4_AREA_TABLE_COUNT);
    if (count < 6) return;
    int is_vanilla = 1;
    int same = applied_any;
    for (int i = 0; i < 6; ++i) {
        if (order[i] != i) is_vanilla = 0;
        if (order[i] != last_applied[i]) same = 0;
    }
    if (same || (!applied_any && is_vanilla)) return;
    if (!order_buf) order_buf = mem_kernel_alloc(24, 16);
    if (!order_buf) return;
    for (int i = 0; i < 6; ++i) {
        order_buf[i] = (int32_t)p4ap_area_slot_camp_id(i, order);
        last_applied[i] = order[i];
    }
    *(uint64_t *)(uintptr_t)(p4_main + P4_AREA_TABLE_PTR) = (uint64_t)(uintptr_t)order_buf;
    applied_any = 1;
    rt_log("p4ap-area: applied area order table [%d,%d,%d,%d,%d,%d] -> camps [%d,%d,%d,%d,%d,%d]",
           order[0], order[1], order[2], order[3], order[4], order[5],
           order_buf[0], order_buf[1], order_buf[2], order_buf[3], order_buf[4], order_buf[5]);
}

typedef struct {
    uint64_t camps;
    int32_t camp_count;
    int order[6];
    uint8_t valid[5];
    uint8_t b0[5];
    uint8_t b1[5];
    int active;
} P4AreaRevealGuard;

static int p4ap_area_is_spanish(void) {
    const char *lang = getenv("P4AP_LANG");
    return lang && (lang[0] == 'e' || lang[0] == 'E') && (lang[1] == 's' || lang[1] == 'S');
}

static int p4ap_area_get_state(unsigned *out_mask, int out_order[6], int *out_spark_mode, int32_t *out_spark) {
    const char *directory = getenv("P4AP_BRIDGE_DIR");
    char session[sizeof p4_session] = {0};
    size_t count = 0;
    if (!directory || !out_mask) return 0;
    if (!p4ap_read_items_cached(directory, session, sizeof session,
                                p4_items, P4_ITEM_LIMIT, &count) || !session[0]) return 0;
    if (p4_session[0] && strcmp(p4_session, session)) return 0;
    if (!p4_session[0]) memcpy(p4_session, session, strlen(session) + 1);
    *out_mask = p4ap_area_mask(p4_items, count);
    if (out_order) p4ap_area_read_order(directory, out_order);
    if (out_spark_mode) *out_spark_mode = p4ap_area_read_sparklium_mode(directory);
    if (out_spark) {
        *out_spark = 0;
        uint64_t root = (p4_main && mem_guest_readable(p4_main + P4_SAVE_ROOT, 8))
            ? p4_read64(p4_main + P4_SAVE_ROOT) : 0;
        uint64_t save = (root && mem_guest_readable(root, P4_SAVE_AT + 8))
            ? p4_read64(root + P4_SAVE_AT) : 0;
        *out_spark = p4ap_area_current_sparklium(save);
    }
    return 1;
}

static int p4ap_area_row_is_locked(int32_t row_idx, unsigned unlocked, int spark_mode, int32_t cur_spark) {
    if (row_idx < 1 || row_idx >= P4_AREA_ROW_COUNT) return 0;
    int has_pass = (unlocked & (1u << (unsigned)(row_idx - 1))) != 0;
    int32_t req_spark = p4ap_area_required_sparklium(row_idx, spark_mode);
    return !has_pass || (cur_spark < req_spark);
}

static void p4ap_area_reveal_begin(P4AreaRevealGuard *g, unsigned unlocked, int spark_mode, int32_t cur_spark,
                                   const int order[6]) {
    memset(g, 0, sizeof *g);
    for (int i = 0; i < 6; ++i) g->order[i] = order ? order[i] : i;
    uint64_t root = (p4_main && mem_guest_readable(p4_main + P4_SAVE_ROOT, 8))
        ? p4_read64(p4_main + P4_SAVE_ROOT) : 0;
    if (!root || !mem_guest_readable(root, P4_SAVE_AT + 8)) return;
    uint64_t save = p4_read64(root + P4_SAVE_AT);
    if (!save || !mem_guest_readable(save, P4_CAMPS_AT + 16)) return;
    uint64_t camps = p4_read64(save + P4_CAMPS_AT);
    int32_t camp_count = *(const int32_t *)(uintptr_t)(save + P4_CAMPS_AT + 8);
    if (!camps || camp_count < 12 || camp_count > 64 ||
        !mem_guest_readable(camps, (uint64_t)camp_count * P4_CAMP_SIZE)) return;
    g->camps = camps;
    g->camp_count = camp_count;
    g->active = 1;
    __atomic_add_fetch(&p4ap_area_ui_reveal, 1, __ATOMIC_RELEASE);
    for (int slot = 1; slot < 6; ++slot) {
        if (!p4ap_area_row_is_locked(slot, unlocked, spark_mode, cur_spark)) continue;
        unsigned camp_id = p4ap_area_slot_camp_id(slot, g->order);
        if (camp_id >= (unsigned)camp_count) continue;
        uint8_t *entry = (uint8_t *)(uintptr_t)(camps + camp_id * P4_CAMP_SIZE);
        g->b0[slot - 1] = entry[0];
        g->b1[slot - 1] = entry[1];
        g->valid[slot - 1] = 1;
        /* Temporarily mark as Current(3) + Visited(1) so f_7001c56ad0 returns 2 (no "New" cutscene). */
        entry[0] = 3;
        entry[1] = 1;
    }
}

static void p4ap_area_reveal_end(P4AreaRevealGuard *g) {
    if (!g || !g->active) return;
    for (int slot = 1; slot < 6; ++slot) {
        if (!g->valid[slot - 1]) continue;
        unsigned camp_id = p4ap_area_slot_camp_id(slot, g->order);
        if (camp_id >= (unsigned)g->camp_count) continue;
        uint8_t *entry = (uint8_t *)(uintptr_t)(g->camps + camp_id * P4_CAMP_SIZE);
        entry[0] = g->b0[slot - 1];
        entry[1] = g->b1[slot - 1];
    }
    g->active = 0;
    __atomic_sub_fetch(&p4ap_area_ui_reveal, 1, __ATOMIC_RELEASE);
}

static uint64_t p4ap_resolve_weak(uint64_t weak_addr) {
    if (!p4_main || !weak_addr || !mem_guest_readable(weak_addr, 8)) return 0;
    int32_t index = *(const int32_t *)(uintptr_t)weak_addr;
    int32_t serial = *(const int32_t *)(uintptr_t)(weak_addr + 4);
    if (serial == 0 || index < 0) return 0;
    if (!mem_guest_readable(p4_main + P4_AREA_GUOBJ_CHUNKS, 8) ||
        !mem_guest_readable(p4_main + P4_AREA_GUOBJ_COUNT, 4)) return 0;
    int32_t count = *(const int32_t *)(uintptr_t)(p4_main + P4_AREA_GUOBJ_COUNT);
    if (index >= count) return 0;
    uint64_t chunks = p4_read64(p4_main + P4_AREA_GUOBJ_CHUNKS);
    if (!chunks || !mem_guest_readable(chunks + (uint64_t)(index >> 16) * 8, 8)) return 0;
    uint64_t chunk = p4_read64(chunks + (uint64_t)(index >> 16) * 8);
    uint64_t item = chunk ? chunk + (uint64_t)(index & 0xffff) * 0x18u : 0;
    if (!item || !mem_guest_readable(item, 0x14u)) return 0;
    if (*(const int32_t *)(uintptr_t)(item + 0x10u) != serial) return 0;
    if (*(const uint8_t *)(uintptr_t)(item + 0x0bu) & 0x30u) return 0;
    return p4_read64(item);
}

static void p4ap_area_log(const char *fmt, ...) {
    static unsigned count;
    const char *enabled = getenv("P4AP_AREA_LOG");
    if (!enabled || strcmp(enabled, "1") != 0 || count >= 32) return;
    const char *dir = getenv("P4AP_BRIDGE_DIR");
    if (!dir || !*dir) return;
    char path[4096];
    int n = snprintf(path, sizeof path, "%s/area-select.log", dir);
    if (n <= 0 || (size_t)n >= sizeof path) return;
    FILE *file = fopen(path, count == 0 ? "wb" : "ab");
    if (!file) return;
    ++count;
    va_list args;
    va_start(args, fmt);
    vfprintf(file, fmt, args);
    va_end(args);
    fputc('\n', file);
    fclose(file);
}

static void p4ap_area_style_locked_row(Cpu *c, uint64_t widget, int32_t row_idx,
                                       unsigned unlocked, int spark_mode, int32_t cur_spark) {
    static unsigned logged_mask;
    if (!p4_main || !widget || !mem_guest_readable(widget, 0x6d0u)) return;
    if (row_idx < 1 || row_idx >= P4_AREA_ROW_COUNT) return;
    uint64_t saved_x[9];
    __uint128_t saved_v[8];
    uint32_t saved_nzcv = c->nzcv;
    memcpy(saved_x, c->x, sizeof saved_x);
    memcpy(saved_v, c->v, sizeof saved_v);

    uint64_t list = p4_read64(widget + 0x6c8u);
    uint64_t row = list ? rt_call(c, p4_main + P4_AREA_GET_ROW, 2, list, (uint64_t)(uint32_t)row_idx) : 0;
    if (row && mem_guest_readable(row, 0xa20u)) {
        uint8_t vis_before = mem_guest_readable(row + 0xc3u, 1) ? *(const uint8_t *)(uintptr_t)(row + 0xc3u) : 0xff;
        uint64_t vt = p4_read64(row);
        uint64_t set_vis = (vt && mem_guest_readable(vt + 0x288u, 8)) ? p4_read64(vt + 0x288u) : 0;
        if (set_vis) {
            /* Match Hero Story visibility (3 = HitTestInvisible) instead of Day Mode Collapsed(1). */
            rt_call(c, set_vis, 2, row, 3ull);
        }
        rt_call(c, p4_main + P4_AREA_SET_ROW_ICON, 3, widget, (uint64_t)(uint32_t)row_idx, (uint64_t)P4_AREA_LOCK_ICON);
        rt_call(c, p4_main + P4_AREA_ROW_SET_NEW, 2, row, 0ull);
        int is_es = p4ap_area_is_spanish();
        int has_pass = (unlocked & (1u << (unsigned)(row_idx - 1))) != 0;
        int32_t req_spark = p4ap_area_required_sparklium(row_idx, spark_mode);
        int need_spark = req_spark > 0 && cur_spark < req_spark;
        char hint[96];
        /* Keep locked rows spoiler-free (no area name) so randomized area order stays a surprise. */
        if (!has_pass && need_spark) {
            snprintf(hint, sizeof hint, is_es ? "Pase AP y %d Sparklium" : "AP Pass & %d Sparklium", req_spark);
        } else if (!has_pass) {
            snprintf(hint, sizeof hint, "%s", is_es ? "Requiere Pase AP" : "Requires AP Area Pass");
        } else {
            snprintf(hint, sizeof hint, is_es ? "Requiere %d Sparklium" : "Requires %d Sparklium", req_spark);
        }
        uint64_t icon_w = p4_read64(row + 0x500u);
        uint64_t name_w = p4_read64(row + 0x508u);
        uint64_t hint_w = p4_read64(row + 0x510u);
        p4ap_area_active_widget = widget;
        p4ap_area_locked_row[row_idx] = row;
        p4ap_locked_icon_w[row_idx] = icon_w;
        if (icon_w && !p4ap_area_icon_set_state_original && mem_guest_readable(icon_w, 8)) {
            uint64_t ivt = p4_read64(icon_w);
            uint64_t fn = (ivt && mem_guest_readable(ivt + 0x590u, 8)) ? p4_read64(ivt + 0x590u) : 0;
            if (fn) {
                GuestFn orig = rt_dispatch_lookup(fn);
                if (orig && rt_dispatch_reroute(fn, p4ap_area_icon_set_state_hook)) {
                    p4ap_area_icon_set_state_original = orig;
                    rt_log("p4ap-area: hooked icon_w->SetState at 0x%llx (offset 0x%llx)",
                           (unsigned long long)fn, (unsigned long long)(fn - p4_main));
                }
            }
        }
        /* Stop any competing state-0 ("ToNormal") animation before replaying state-7 ("Lock"),
         * because f_7002203440 does not call StopAllAnimations itself and anim_0 overwrites anim_7.
         * Also persist icon_w+0x4f8 = 7 since f_700273c550's mask (0x4b) ignores state 7. */
        rt_call(c, p4_main + P4_AREA_STOP_ALL_ANIMS, 1, row);
        if (icon_w && mem_guest_readable(icon_w, 8))
            rt_call(c, p4_main + P4_AREA_STOP_ALL_ANIMS, 1, icon_w);
        rt_call(c, p4_main + P4_AREA_ROW_APPLY_ICON, 2, row, (uint64_t)P4_AREA_LOCK_ICON);
        if (icon_w && mem_guest_readable(icon_w + 0x4f8u, 1))
            *(uint8_t *)(uintptr_t)(icon_w + 0x4f8u) = (uint8_t)P4_AREA_LOCK_ICON;
        if (icon_w && mem_guest_readable(icon_w, 8)) {
            uint64_t ivt = p4_read64(icon_w);
            uint64_t isv = (ivt && mem_guest_readable(ivt + 0x288u, 8)) ? p4_read64(ivt + 0x288u) : 0;
            if (isv) rt_call(c, isv, 2, icon_w, 3ull);
        }
        if (name_w && mem_guest_readable(name_w, 8)) {
            uint64_t nvt = p4_read64(name_w);
            uint64_t nsv = (nvt && mem_guest_readable(nvt + 0x288u, 8)) ? p4_read64(nvt + 0x288u) : 0;
            if (nsv) rt_call(c, nsv, 2, name_w, 1ull);
        }
        if (hint_w && mem_guest_readable(hint_w, 8)) {
            uint64_t hvt = p4_read64(hint_w);
            uint64_t hsv = (hvt && mem_guest_readable(hvt + 0x288u, 8)) ? p4_read64(hvt + 0x288u) : 0;
            if (hsv) rt_call(c, hsv, 2, hint_w, 3ull);
        }
        if (strcmp(p4ap_area_hint_str_row[row_idx], hint) != 0) {
            strncpy(p4ap_area_hint_str_row[row_idx], hint, sizeof p4ap_area_hint_str_row[row_idx] - 1);
            p4ap_area_hint_str_row[row_idx][sizeof p4ap_area_hint_str_row[row_idx] - 1] = 0;
            p4ap_area_hint_ftext_row[row_idx] = 0;
        }
        uint64_t hint_ft = p4ap_make_ftext(c, hint, &p4ap_area_hint_ftext_row[row_idx]);
        if (hint_w && hint_ft) {
            /* Do NOT call P4_AREA_ROW_SET_HINT_A (0x2202f10): it expects a TArray<uint32_t>
             * parameter list, not an FText*, and aborts inside f_7000b71000. OnOpen already
             * calls it natively, and SET_HINT_B (0x2202d70) sets row+0x510 FText + marquee. */
            rt_call(c, p4_main + P4_AREA_ROW_SET_HINT_B, 3, row, hint_ft, 10ull);
        }
        if (!(logged_mask & (1u << (unsigned)row_idx))) {
            logged_mask |= 1u << (unsigned)row_idx;
            char cname[96] = "?";
            p4ap_object_class_name(row, cname, sizeof cname);
            rt_log("p4ap-area: styled locked row=%d cls=%s vis=%u icon_w=0x%llx name_w=0x%llx hint_w=0x%llx hint=\"%s\" lang=%s",
                   row_idx, cname, vis_before, (unsigned long long)icon_w,
                   (unsigned long long)name_w, (unsigned long long)hint_w, hint, is_es ? "es" : "en");
            p4ap_area_log("row=%d cls=%s vis_before=%u icon_w=0x%llx name_w=0x%llx hint_w=0x%llx hint=\"%s\" lang=%s",
                          row_idx, cname, vis_before, (unsigned long long)icon_w,
                          (unsigned long long)name_w, (unsigned long long)hint_w, hint, is_es ? "es" : "en");
        }
    }

    memcpy(c->x, saved_x, sizeof saved_x);
    memcpy(c->v, saved_v, sizeof saved_v);
    c->nzcv = saved_nzcv;
}

static void p4ap_area_select_open_hook(Cpu *c) {
    uint64_t widget = c->x[0];
    unsigned unlocked = 0;
    int order[6] = {0, 1, 2, 3, 4, 5};
    int spark_mode = 0;
    int32_t cur_spark = 0;
    if (!p4ap_area_open_original) return;
    if (!widget || !mem_guest_readable(widget, 0x700u) ||
        *(const uint8_t *)(uintptr_t)(widget + 0x509u) != 0 ||
        !p4ap_area_get_state(&unlocked, order, &spark_mode, &cur_spark)) {
        p4ap_area_open_original(c);
        return;
    }
    p4ap_area_apply_order_table(order);
    /* Let OnOpen build locked rows natively with the locked widget template (0x598)
     * so they get the real lock icon, native AreaUnlockHint layout, and no 0% overlap,
     * then un-collapse them right after so all 6 areas are visible and navigable. */
    p4ap_area_open_original(c);
    memset(p4ap_locked_icon_w, 0, sizeof p4ap_locked_icon_w);
    memset(p4ap_area_locked_row, 0, sizeof p4ap_area_locked_row);
    __atomic_store_n(&p4ap_area_dirty_mask, 0u, __ATOMIC_RELEASE);
    p4ap_area_active_widget = widget;
    for (int32_t i = 1; i < P4_AREA_ROW_COUNT; ++i) {
        if (p4ap_area_row_is_locked(i, unlocked, spark_mode, cur_spark))
            p4ap_area_style_locked_row(c, widget, i, unlocked, spark_mode, cur_spark);
    }
    rt_log("p4ap-area: open revealed all 6 areas natively (unlocked_mask=0x%x spark=%d mode=%d)",
           unlocked, cur_spark, spark_mode);
    p4ap_area_log("open unlocked_mask=0x%x spark=%d mode=%d order=[%d,%d,%d,%d,%d,%d]",
                  unlocked, cur_spark, spark_mode,
                  order[0], order[1], order[2], order[3], order[4], order[5]);
}

static void p4ap_area_clear_cache(void) {
    memset(p4ap_locked_icon_w, 0, sizeof p4ap_locked_icon_w);
    memset(p4ap_area_locked_row, 0, sizeof p4ap_area_locked_row);
    p4ap_area_active_widget = 0;
    __atomic_store_n(&p4ap_area_dirty_mask, 0u, __ATOMIC_RELEASE);
}

static void p4ap_area_flush_dirty(Cpu *c) {
    static unsigned flush_logs;
    unsigned mask = __atomic_exchange_n(&p4ap_area_dirty_mask, 0u, __ATOMIC_ACQ_REL);
    if (!mask) return;
    if (p4_current_level[0] && strcmp(p4_current_level, "AREA500") != 0) {
        p4ap_area_clear_cache();
        return;
    }
    uint64_t widget = p4ap_area_active_widget;
    if (!widget || !mem_guest_readable(widget, 0x700u) ||
        *(const uint8_t *)(uintptr_t)(widget + 0x509u) != 0) {
        p4ap_area_clear_cache();
        return;
    }
    unsigned unlocked = 0;
    int spark_mode = 0;
    int32_t cur_spark = 0;
    if (!p4ap_area_get_state(&unlocked, NULL, &spark_mode, &cur_spark)) return;
    unsigned replayed = 0;
    for (int32_t i = 1; i < P4_AREA_ROW_COUNT; ++i) {
        if (!(mask & (1u << (unsigned)i))) continue;
        if (!p4ap_area_row_is_locked(i, unlocked, spark_mode, cur_spark)) continue;
        uint64_t row = p4ap_area_locked_row[i];
        if (!row || !mem_guest_readable(row, 0xa20u)) continue;
        if (p4_read64(row + 0x500u) != p4ap_locked_icon_w[i]) continue;
        p4ap_area_style_locked_row(c, widget, i, unlocked, spark_mode, cur_spark);
        replayed |= 1u << (unsigned)i;
    }
    if (flush_logs++ < 12) {
        rt_log("p4ap-area: flushed dirty mask=0x%x replayed=0x%x", mask, replayed);
    }
}

static void p4ap_area_select_focus_hook(Cpu *c) {
    uint64_t widget = c->x[0];
    uint64_t idx_ptr = c->x[1];
    int32_t idx = (idx_ptr && mem_guest_readable(idx_ptr, 4))
        ? *(const int32_t *)(uintptr_t)idx_ptr : -1;
    if (!p4ap_area_focus_original) return;
    if (p4ap_area_focus_original) p4ap_area_focus_original(c);
    unsigned unlocked = 0;
    int spark_mode = 0;
    int32_t cur_spark = 0;
    if (widget && mem_guest_readable(widget, 0x700u) &&
        *(const uint8_t *)(uintptr_t)(widget + 0x509u) == 0 &&
        p4ap_area_get_state(&unlocked, NULL, &spark_mode, &cur_spark)) {
        p4ap_area_flush_dirty(c);
        if (p4ap_area_row_is_locked(idx, unlocked, spark_mode, cur_spark))
            p4ap_area_style_locked_row(c, widget, idx, unlocked, spark_mode, cur_spark);
    }
}

static void p4ap_area_select_input_hook(Cpu *c) {
    uint64_t ctrl = c->x[0];
    uint32_t action = (uint32_t)c->x[1];
    if (!p4ap_area_input_original) return;
    if (!ctrl || !mem_guest_readable(ctrl, 0xd0u)) {
        p4ap_area_input_original(c);
        p4ap_area_flush_dirty(c);
        return;
    }
    uint64_t widget = p4ap_resolve_weak(ctrl + 0xa0u);
    unsigned unlocked = 0;
    int order[6] = {0, 1, 2, 3, 4, 5};
    int spark_mode = 0;
    int32_t cur_spark = 0;
    if (!widget || !mem_guest_readable(widget, 0x700u) ||
        *(const uint8_t *)(uintptr_t)(widget + 0x509u) != 0 ||
        !p4ap_area_get_state(&unlocked, order, &spark_mode, &cur_spark)) {
        p4ap_area_input_original(c);
        p4ap_area_flush_dirty(c);
        return;
    }
    uint8_t state = *(const uint8_t *)(uintptr_t)(ctrl + 0x80u);
    uint8_t on_back = *(const uint8_t *)(uintptr_t)(ctrl + 0xb8u);
    int32_t cur_idx = *(const int32_t *)(uintptr_t)(ctrl + 0xb4u);
    if ((state == 1 || state == 2) && !on_back && action == 22u &&
        p4ap_area_row_is_locked(cur_idx, unlocked, spark_mode, cur_spark)) {
        rt_log("p4ap-area: blocked entering locked row %d (state=%u unlocked_mask=0x%x spark=%d/%d)",
               cur_idx, state, unlocked, cur_spark, p4ap_area_required_sparklium(cur_idx, spark_mode));
        c->x[0] = 1u;
        return;
    }
    if ((state == 1 || state == 2) && !on_back && action == 22u) {
        /* Accepting an unlocked area begins unloading AREA500; clear cached widget/row
         * pointers immediately so neither icon_w->SetState nor flush_dirty touch freed UI. */
        p4ap_area_clear_cache();
        p4ap_area_input_original(c);
        return;
    }
    if (state == 1 && !on_back && (action == 0u || action == 1u) &&
        cur_idx >= 0 && cur_idx < P4_AREA_ROW_COUNT) {
        int32_t new_idx = cur_idx + (action == 1u ? 1 : -1);
        if (new_idx >= 0 && new_idx < P4_AREA_ROW_COUNT) {
            uint64_t vt = p4_read64(widget);
            uint64_t on_focus = (vt && mem_guest_readable(vt + 0x5a8u, 8)) ? p4_read64(vt + 0x5a8u) : 0;
            if (on_focus) {
                uint64_t saved_x[9];
                __uint128_t saved_v[8];
                uint32_t saved_nzcv = c->nzcv;
                memcpy(saved_x, c->x, sizeof saved_x);
                memcpy(saved_v, c->v, sizeof saved_v);
                *(int32_t *)(uintptr_t)(ctrl + 0xb4u) = new_idx;
                rt_call(c, on_focus, 2, widget, ctrl + 0xb4u);
                rt_call(c, p4_main + P4_AREA_CTRL_CALL, 1, ctrl);
                p4ap_area_flush_dirty(c);
                memcpy(c->x, saved_x, sizeof saved_x);
                memcpy(c->v, saved_v, sizeof saved_v);
                c->nzcv = saved_nzcv;
                c->x[0] = 1u;
                return;
            }
        } else if (action == 0u) {
            c->x[0] = 1u;
            return;
        }
    }
    if ((state == 1 || state == 2) && on_back && action == 22u) {
        p4ap_area_clear_cache();
        p4ap_area_input_original(c);
        return;
    }
    p4ap_area_input_original(c);
    p4ap_area_flush_dirty(c);
}

static void p4ap_area_set_row_icon_hook(Cpu *c) {
    static unsigned blocked_logs;
    uint64_t widget = c->x[0];
    int32_t row_idx = (int32_t)c->x[1];
    uint32_t icon = (uint32_t)c->x[2];
    if (!p4ap_area_set_row_icon_original) return;
    if (widget && mem_guest_readable(widget, 0x700u) &&
        *(const uint8_t *)(uintptr_t)(widget + 0x509u) == 0 &&
        icon != P4_AREA_LOCK_ICON) {
        unsigned unlocked = 0;
        int spark_mode = 0;
        int32_t cur_spark = 0;
        if (p4ap_area_get_state(&unlocked, NULL, &spark_mode, &cur_spark) &&
            p4ap_area_row_is_locked(row_idx, unlocked, spark_mode, cur_spark)) {
            if (blocked_logs++ < 16) {
                rt_log("p4ap-area: prevented locked row=%d icon state %u -> kept 7", row_idx, icon);
            }
            c->x[2] = P4_AREA_LOCK_ICON;
        }
    }
    p4ap_area_set_row_icon_original(c);
}

static void p4ap_install_area_select(const RtLoaded *module) {
    if (!module || strcmp(module->name, "main")) return;
    if (P4_AREA_SELECT_INPUT >= module->size || P4_AREA_SELECT_OPEN >= module->size ||
        P4_AREA_SELECT_FOCUS >= module->size || P4_AREA_SET_ROW_ICON >= module->size) return;
    p4ap_area_open_original = rt_dispatch_lookup(module->base + P4_AREA_SELECT_OPEN);
    p4ap_area_focus_original = rt_dispatch_lookup(module->base + P4_AREA_SELECT_FOCUS);
    p4ap_area_input_original = rt_dispatch_lookup(module->base + P4_AREA_SELECT_INPUT);
    p4ap_area_set_row_icon_original = rt_dispatch_lookup(module->base + P4_AREA_SET_ROW_ICON);
    int ok = 0;
    if (p4ap_area_open_original && rt_dispatch_reroute(module->base + P4_AREA_SELECT_OPEN, p4ap_area_select_open_hook))
        ok |= 1;
    if (p4ap_area_focus_original && rt_dispatch_reroute(module->base + P4_AREA_SELECT_FOCUS, p4ap_area_select_focus_hook))
        ok |= 2;
    if (p4ap_area_input_original && rt_dispatch_reroute(module->base + P4_AREA_SELECT_INPUT, p4ap_area_select_input_hook))
        ok |= 4;
    if (p4ap_area_set_row_icon_original && rt_dispatch_reroute(module->base + P4_AREA_SET_ROW_ICON, p4ap_area_set_row_icon_hook))
        ok |= 8;
    rt_log("p4ap-area: hooks installed mask=0x%x (open=0x%x focus=0x%x input=0x%x icon=0x%x)",
           ok, P4_AREA_SELECT_OPEN, P4_AREA_SELECT_FOCUS, P4_AREA_SELECT_INPUT, P4_AREA_SET_ROW_ICON);
}

void p4ap_install_game_adapter(void) {
    const char *enabled = getenv("P4AP_APPLY_AREA_PASSES");
    const RtLoaded *module;
    static const char expected[] = "MyPlayerController";
    uint64_t address;
    module = ldr_module(0);
    if (getenv("P4AP_BRIDGE_DIR")) {
        p4ap_install_title_flow(module);
        p4ap_install_briefing_text(module);
    }
    if (!enabled || strcmp(enabled, "1") || !getenv("P4AP_BRIDGE_DIR")) return;
    if (!module || strcmp(module->name, "main") || P4_CHECK_TEXT + 64 >= module->size ||
        P4_SAVE_ROOT + 8 >= module->size || P4_PC_TICK >= module->size) return;
    for (size_t i = 0; i < sizeof expected; ++i)
        if (((const uint16_t *)(uintptr_t)(module->base + P4_CHECK_TEXT))[i] != (uint8_t)expected[i]) return;
    p4_main = module->base;
    p4ap_install_give_treasure(module);
    p4ap_install_give_creature(module);
    p4ap_install_give_rescue(module);
    p4ap_install_area_select(module);
    address = p4_main + P4_PC_TICK;
    p4_tick_original = rt_dispatch_lookup(address);
    if (!p4_tick_original || !rt_dispatch_reroute(address, p4_controller_tick)) {
        rt_log("p4ap: area-pass adapter could not be installed");
        return;
    }
    rt_log("p4ap: experimental area-pass adapter installed");
}


#include "p4ap_title_menu.inc"
