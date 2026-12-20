#include "kb/gfx.h"

#include <string.h>

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))

uint32_t kb_gfx_isqrt(uint32_t v)
{
    uint32_t r = 0;
    uint32_t bit = 1u << 30;

    while (bit > v) {
        bit >>= 2;
    }
    while (bit) {
        if (v >= r + bit) {
            v -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return r;
}

void kb_gfx_band(struct kb_gfx *g, uint16_t *buf, int16_t w, int16_t y0, int16_t h)
{
    g->buf = buf;
    g->w = w;
    g->y0 = y0;
    g->h = h;
    kb_gfx_reset_clip(g);
}

void kb_gfx_reset_clip(struct kb_gfx *g)
{
    g->clip.x = 0;
    g->clip.y = g->y0;
    g->clip.w = g->w;
    g->clip.h = g->h;
}

void kb_gfx_set_clip(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h)
{
    int x0 = MAX(x, 0);
    int y0 = MAX(y, g->y0);
    int x1 = MIN(x + w, g->w);
    int y1 = MIN(y + h, g->y0 + g->h);

    g->clip.x = (int16_t)x0;
    g->clip.y = (int16_t)y0;
    g->clip.w = (int16_t)MAX(0, x1 - x0);
    g->clip.h = (int16_t)MAX(0, y1 - y0);
}

uint16_t kb_gfx_rgb565(uint32_t rgb)
{
    return (uint16_t)(((rgb >> 8) & 0xF800u) | ((rgb >> 5) & 0x07E0u) | ((rgb >> 3) & 0x001Fu));
}

uint32_t kb_gfx_mix(uint32_t a, uint32_t b, uint8_t t)
{
    uint32_t out = 0;
    for (int shift = 0; shift <= 16; shift += 8) {
        int ca = (int)((a >> shift) & 0xFFu);
        int cb = (int)((b >> shift) & 0xFFu);
        int c = ca + ((cb - ca) * t + 127) / 255;
        out |= (uint32_t)c << shift;
    }
    return out;
}

static inline void blend(uint16_t *dst, uint32_t rgb, unsigned a)
{
    if (a == 0) {
        return;
    }
    if (a >= 255) {
        *dst = kb_gfx_rgb565(rgb);
        return;
    }
    unsigned d = *dst;
    int dr = (int)((d >> 11) & 31u);
    int dg = (int)((d >> 5) & 63u);
    int db = (int)(d & 31u);
    dr = (dr << 3) | (dr >> 2);
    dg = (dg << 2) | (dg >> 4);
    db = (db << 3) | (db >> 2);
    int sr = (int)((rgb >> 16) & 0xFFu);
    int sg = (int)((rgb >> 8) & 0xFFu);
    int sb = (int)(rgb & 0xFFu);
    int r = (dr * (255 - (int)a) + sr * (int)a + 127) / 255;
    int gg = (dg * (255 - (int)a) + sg * (int)a + 127) / 255;
    int b = (db * (255 - (int)a) + sb * (int)a + 127) / 255;
    unsigned r5 = (unsigned)MIN(31, (r + 4) >> 3);
    unsigned g6 = (unsigned)MIN(63, (gg + 2) >> 2);
    unsigned b5 = (unsigned)MIN(31, (b + 4) >> 3);
    *dst = (uint16_t)((r5 << 11) | (g6 << 5) | b5);
}

/* Clip a rectangle to the clip area; false if nothing is left. */
static bool clip_rect(const struct kb_gfx *g, int *x0, int *y0, int *x1, int *y1)
{
    *x0 = MAX(*x0, g->clip.x);
    *y0 = MAX(*y0, g->clip.y);
    *x1 = MIN(*x1, g->clip.x + g->clip.w);
    *y1 = MIN(*y1, g->clip.y + g->clip.h);
    return *x0 < *x1 && *y0 < *y1;
}

static inline uint16_t *px(const struct kb_gfx *g, int x, int y)
{
    return &g->buf[(size_t)(y - g->y0) * (size_t)g->w + (size_t)x];
}

void kb_gfx_clear(struct kb_gfx *g, uint32_t rgb)
{
    uint16_t c = kb_gfx_rgb565(rgb);
    size_t n = (size_t)g->w * (size_t)g->h;
    for (size_t i = 0; i < n; i++) {
        g->buf[i] = c;
    }
}

void kb_gfx_fill(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, uint32_t rgb,
                 uint8_t alpha)
{
    int x0 = x, y0 = y, x1 = x + w, y1 = y + h;
    if (alpha == 0 || !clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++) {
            blend(p++, rgb, alpha);
        }
    }
}

void kb_gfx_vgradient(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                      uint32_t top, uint32_t bottom, uint8_t alpha)
{
    int x0 = x, y0 = y, x1 = x + w, y1 = y + h;
    if (h <= 0 || alpha == 0 || !clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        uint32_t c = kb_gfx_mix(top, bottom, (uint8_t)((yy - y) * 255 / MAX(1, h - 1)));
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++) {
            blend(p++, c, alpha);
        }
    }
}

/*
 * Coverage (0-16) of pixel (px, py) by a rounded rectangle. corners: bit 0
 * top-left, 1 top-right, 2 bottom-left, 3 bottom-right.
 */
static int rr_cov(int pxx, int pyy, int x, int y, int w, int h, int r, unsigned corners)
{
    if (pxx < x || pyy < y || pxx >= x + w || pyy >= y + h) {
        return 0;
    }
    if (r <= 0) {
        return 16;
    }
    int cx, cy;
    bool left = pxx < x + r, right = pxx >= x + w - r;
    bool top = pyy < y + r, bottom = pyy >= y + h - r;

    if (top && left && (corners & 1u)) {
        cx = x + r;
        cy = y + r;
    } else if (top && right && (corners & 2u)) {
        cx = x + w - r;
        cy = y + r;
    } else if (bottom && left && (corners & 4u)) {
        cx = x + r;
        cy = y + h - r;
    } else if (bottom && right && (corners & 8u)) {
        cx = x + w - r;
        cy = y + h - r;
    } else {
        return 16;
    }
    int dx = pxx * 16 + 8 - cx * 16;
    int dy = pyy * 16 + 8 - cy * 16;
    int d = (int)kb_gfx_isqrt((uint32_t)(dx * dx + dy * dy));
    int cov = r * 16 - d + 8;
    return cov < 0 ? 0 : (cov > 16 ? 16 : cov);
}

static void rrect(struct kb_gfx *g, int x, int y, int w, int h, int r, unsigned corners,
                  uint32_t rgb, uint8_t alpha)
{
    if (w <= 0 || h <= 0 || alpha == 0) {
        return;
    }
    r = MIN(r, MIN(w, h) / 2);
    int x0 = x, y0 = y, x1 = x + w, y1 = y + h;
    if (!clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        bool edge_row = yy < y + r || yy >= y + h - r;
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++, p++) {
            if (!edge_row || (xx >= x + r && xx < x + w - r)) {
                blend(p, rgb, alpha);
                continue;
            }
            int cov = rr_cov(xx, yy, x, y, w, h, r, corners);
            blend(p, rgb, (unsigned)(cov * alpha) >> 4);
        }
    }
}

void kb_gfx_round_rect(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t r,
                       uint32_t rgb, uint8_t alpha)
{
    rrect(g, x, y, w, h, r, 0xFu, rgb, alpha);
}

void kb_gfx_round_rect_top(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                           int16_t r, uint32_t rgb, uint8_t alpha)
{
    rrect(g, x, y, w, h, r, 0x3u, rgb, alpha);
}

void kb_gfx_round_outline(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                          int16_t r, int16_t t, uint32_t rgb, uint8_t alpha)
{
    if (w <= 0 || h <= 0 || alpha == 0 || t <= 0) {
        return;
    }
    r = (int16_t)MIN(r, MIN(w, h) / 2);
    int ir = MAX(0, r - t);
    int x0 = x, y0 = y, x1 = x + w, y1 = y + h;
    if (!clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        uint16_t *p = px(g, x0, yy);
        bool band_row = yy < y + MAX(r, t) || yy >= y + h - MAX(r, t);
        for (int xx = x0; xx < x1; xx++, p++) {
            if (!band_row && xx >= x + t && xx < x + w - t) {
                continue;
            }
            int cov = rr_cov(xx, yy, x, y, w, h, r, 0xFu) -
                      rr_cov(xx, yy, x + t, y + t, w - 2 * t, h - 2 * t, ir, 0xFu);
            if (cov > 0) {
                blend(p, rgb, (unsigned)(cov * alpha) >> 4);
            }
        }
    }
}

void kb_gfx_circle(struct kb_gfx *g, int16_t cx, int16_t cy, int16_t r, uint32_t rgb,
                   uint8_t alpha)
{
    rrect(g, cx - r, cy - r, 2 * r, 2 * r, r, 0xFu, rgb, alpha);
}

void kb_gfx_shadow(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t r,
                   int16_t spread, uint32_t rgb, uint8_t alpha)
{
    if (spread <= 0 || w <= 0 || h <= 0 || alpha == 0) {
        return;
    }
    int sy = y + spread / 2;
    r = (int16_t)MIN(r, MIN(w, h) / 2);
    int x0 = x - spread, y0 = sy - spread;
    int x1 = x + w + spread, y1 = sy + h + spread;
    if (!clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    int ix0 = (x + r) * 16, iy0 = (sy + r) * 16;
    int ix1 = (x + w - r) * 16, iy1 = (sy + h - r) * 16;
    int r16 = r * 16, spread16 = spread * 16;
    for (int yy = y0; yy < y1; yy++) {
        int py16 = yy * 16 + 8;
        int dy = py16 < iy0 ? iy0 - py16 : (py16 > iy1 ? py16 - iy1 : 0);
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++, p++) {
            int px16 = xx * 16 + 8;
            int dx = px16 < ix0 ? ix0 - px16 : (px16 > ix1 ? px16 - ix1 : 0);
            int d = (int)kb_gfx_isqrt((uint32_t)(dx * dx + dy * dy)) - r16;
            if (d >= spread16) {
                continue;
            }
            unsigned a;
            if (d <= 0) {
                a = alpha;
            } else {
                int rem = spread16 - d;
                a = (unsigned)((int64_t)alpha * rem * rem / ((int64_t)spread16 * spread16));
            }
            blend(p, rgb, a);
        }
    }
}

void kb_gfx_line(struct kb_gfx *g, int32_t x0, int32_t y0, int32_t x1, int32_t y1, int16_t w,
                 uint32_t rgb, uint8_t alpha)
{
    /* Everything in 1/16 px. */
    int32_t half = (int32_t)w * 8;
    int bx0 = (int)((MIN(x0, x1) - half - 16) >> 4), bx1 = (int)((MAX(x0, x1) + half + 31) >> 4);
    int by0 = (int)((MIN(y0, y1) - half - 16) >> 4), by1 = (int)((MAX(y0, y1) + half + 31) >> 4);
    if (!clip_rect(g, &bx0, &by0, &bx1, &by1)) {
        return;
    }
    int64_t dx = x1 - x0, dy = y1 - y0;
    int64_t len2 = dx * dx + dy * dy;
    for (int y = by0; y < by1; y++) {
        uint16_t *p = px(g, bx0, y);
        for (int x = bx0; x < bx1; x++, p++) {
            int64_t qx = (int64_t)x * 16 + 8 - x0, qy = (int64_t)y * 16 + 8 - y0;
            int64_t t = len2 ? (qx * dx + qy * dy) * 4096 / len2 : 0;
            t = t < 0 ? 0 : (t > 4096 ? 4096 : t);
            int64_t ex = qx - dx * t / 4096, ey = qy - dy * t / 4096;
            int32_t d = (int32_t)kb_gfx_isqrt((uint32_t)MIN(ex * ex + ey * ey, (int64_t)0xFFFFFFFF));
            int32_t cov = half + 8 - d; /* 1/16 px inside the edge, with a 1 px ramp */
            if (cov <= 0) {
                continue;
            }
            unsigned a = cov >= 16 ? alpha : (unsigned)(cov * alpha / 16);
            blend(p, rgb, a);
        }
    }
}

static inline unsigned nib(const uint8_t *rows, int w, int xx, int yy)
{
    uint8_t b = rows[(size_t)yy * (size_t)((w + 1) / 2) + (size_t)(xx / 2)];
    return (xx & 1) ? (b & 0x0Fu) : (b >> 4);
}

void kb_gfx_image(struct kb_gfx *g, const struct kb_image *img, int16_t x, int16_t y,
                  uint32_t tint, uint8_t alpha)
{
    int x0 = x, y0 = y, x1 = x + img->w, y1 = y + img->h;
    if (alpha == 0 || !clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++, p++) {
            int ix = xx - x, iy = yy - y;
            unsigned a = nib(img->alpha, img->w, ix, iy) * 17u * alpha / 255u;
            if (a == 0) {
                continue;
            }
            uint32_t c = tint;
            if (img->rgb) {
                uint16_t v = img->rgb[(size_t)iy * img->w + (size_t)ix];
                unsigned r5 = (v >> 11) & 31u, g6 = (v >> 5) & 63u, b5 = v & 31u;
                c = (((r5 << 3) | (r5 >> 2)) << 16) | (((g6 << 2) | (g6 >> 4)) << 8) |
                    ((b5 << 3) | (b5 >> 2));
            }
            blend(p, c, a);
        }
    }
}

void kb_gfx_image_pal(struct kb_gfx *g, const struct kb_image *img, int16_t x, int16_t y,
                      const uint32_t pal[16], bool flip, uint8_t alpha)
{
    int x0 = x, y0 = y, x1 = x + img->w, y1 = y + img->h;
    if (alpha == 0 || !img->idx || !clip_rect(g, &x0, &y0, &x1, &y1)) {
        return;
    }
    for (int yy = y0; yy < y1; yy++) {
        uint16_t *p = px(g, x0, yy);
        for (int xx = x0; xx < x1; xx++, p++) {
            int ix = flip ? img->w - 1 - (xx - x) : xx - x, iy = yy - y;
            unsigned a = nib(img->alpha, img->w, ix, iy) * 17u;
            if (a == 0) {
                continue;
            }
            uint32_t c = pal[nib(img->idx, img->w, ix, iy)];
            a = a * (c >> 24) / 255u * alpha / 255u;
            if (a) {
                blend(p, c & 0xFFFFFFu, a);
            }
        }
    }
}

static const struct kb_glyph *glyph(const struct kb_font *f, unsigned char ch)
{
    if (ch < f->first || ch > f->last) {
        ch = '?';
    }
    return &f->glyphs[ch - f->first];
}

static size_t text_len(const char *s, size_t n)
{
    size_t len = 0;
    while (len < n && s[len] != '\0') {
        len++;
    }
    return len;
}

int16_t kb_gfx_text_width(const struct kb_font *f, const char *s, size_t n)
{
    int w = 0;
    n = text_len(s, n);
    for (size_t i = 0; i < n; i++) {
        w += glyph(f, (unsigned char)s[i])->adv;
    }
    return (int16_t)w;
}

int16_t kb_gfx_text(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                    const char *s, size_t n, uint32_t rgb, uint8_t alpha)
{
    int pen = x;
    n = text_len(s, n);
    /* Skip whole lines outside the band cheaply. */
    if (y >= g->clip.y + g->clip.h || y + f->line <= g->clip.y) {
        return (int16_t)(x + kb_gfx_text_width(f, s, n));
    }
    for (size_t i = 0; i < n; i++) {
        const struct kb_glyph *gl = glyph(f, (unsigned char)s[i]);
        int gx = pen + gl->xoff, gy = y + gl->yoff;
        int x0 = gx, y0 = gy, x1 = gx + gl->w, y1 = gy + gl->h;
        if (gl->w && clip_rect(g, &x0, &y0, &x1, &y1)) {
            const uint8_t *rows = &f->bitmap[gl->offset];
            for (int yy = y0; yy < y1; yy++) {
                uint16_t *p = px(g, x0, yy);
                for (int xx = x0; xx < x1; xx++, p++) {
                    unsigned a = nib(rows, gl->w, xx - gx, yy - gy) * 17u * alpha / 255u;
                    blend(p, rgb, a);
                }
            }
        }
        pen += gl->adv;
    }
    return (int16_t)pen;
}

void kb_gfx_text_center(struct kb_gfx *g, const struct kb_font *f, int16_t cx, int16_t y,
                        const char *s, uint32_t rgb, uint8_t alpha)
{
    int16_t w = kb_gfx_text_width(f, s, SIZE_MAX);
    kb_gfx_text(g, f, (int16_t)(cx - w / 2), y, s, SIZE_MAX, rgb, alpha);
}

int16_t kb_gfx_text_fit(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                        const char *s, int16_t max_w, uint32_t rgb, uint8_t alpha)
{
    size_t n = text_len(s, SIZE_MAX);
    if (kb_gfx_text_width(f, s, n) <= max_w) {
        return kb_gfx_text(g, f, x, y, s, n, rgb, alpha);
    }
    static const char ell[] = {(char)127, 0}; /* KB_CHAR_U2026 */
    int16_t ew = kb_gfx_text_width(f, ell, 1);
    while (n > 0 && kb_gfx_text_width(f, s, n) + ew > max_w) {
        n--;
    }
    while (n > 0 && s[n - 1] == ' ') {
        n--;
    }
    int16_t end = kb_gfx_text(g, f, x, y, s, n, rgb, alpha);
    return kb_gfx_text(g, f, end, y, ell, 1, rgb, alpha);
}

size_t kb_gfx_wrap(const struct kb_font *f, const char *s, int16_t max_w, const char **next)
{
    size_t len = text_len(s, SIZE_MAX);
    size_t i = 0, last_space = 0;
    int w = 0;

    if (len == 0) {
        *next = s;
        return 0;
    }
    while (i < len) {
        if (s[i] == '\n') {
            *next = s + i + 1;
            return i == 0 ? 0 : i; /* an empty line still advances */
        }
        int gw = glyph(f, (unsigned char)s[i])->adv;
        if (s[i] == ' ') {
            last_space = i;
        }
        if (w + gw > max_w && i > 0) {
            if (last_space > 0) {
                const char *n = s + last_space + 1;
                *next = n;
                return last_space;
            }
            *next = s + i;
            return i;
        }
        w += gw;
        i++;
    }
    *next = s + len;
    return len;
}

int kb_gfx_wrap_count(const struct kb_font *f, const char *s, int16_t max_w)
{
    int lines = 0;
    while (*s) {
        const char *next;
        (void)kb_gfx_wrap(f, s, max_w, &next);
        if (next == s) {
            break;
        }
        s = next;
        lines++;
    }
    return lines;
}

int kb_gfx_text_wrapped(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                        const char *s, int16_t max_w, int skip, int max_lines, int16_t line_h,
                        uint32_t rgb, uint8_t alpha)
{
    int drawn = 0;
    int line = 0;
    while (*s && drawn < max_lines) {
        const char *next;
        size_t n = kb_gfx_wrap(f, s, max_w, &next);
        if (next == s) {
            break;
        }
        if (line >= skip) {
            int16_t ly = (int16_t)(y + drawn * line_h);
            bool last = drawn == max_lines - 1 && *next != '\0';
            if (last) {
                char tmp[160];
                size_t m = n < sizeof(tmp) - 1 ? n : sizeof(tmp) - 1;
                memcpy(tmp, s, m);
                tmp[m] = '\0';
                /* Force the ellipsis: fit into a width just under the line's. */
                int16_t tw = kb_gfx_text_width(f, tmp, m);
                kb_gfx_text_fit(g, f, x, ly, tmp, (int16_t)(tw < max_w - 8 ? tw : max_w - 8), rgb,
                                alpha);
                if (tw < max_w - 8) {
                    static const char ell[] = {(char)127, 0};
                    kb_gfx_text(g, f, (int16_t)(x + tw), ly, ell, 1, rgb, alpha);
                }
            } else {
                kb_gfx_text(g, f, x, ly, s, n, rgb, alpha);
            }
            drawn++;
        }
        line++;
        s = next;
    }
    return drawn;
}
