/*
 * Small anti-aliased 2D renderer for colour screens (RGB565), independent of
 * the panel and of Zephyr, so the host tests and the screen simulator draw
 * exactly what the keyboard draws.
 *
 * Drawing goes into a band: a horizontal strip of the screen (or the whole
 * screen). The UI draws every frame once per band and the firmware sends
 * each band to the panel, so a 240 x 320 screen needs only a strip of RAM.
 * Every primitive clips to the band and to the clip rectangle.
 *
 * Colours are 0xRRGGBB; alpha is 0 (transparent) to 255 (opaque).
 */
#ifndef KB_GFX_H
#define KB_GFX_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct kb_rect {
    int16_t x, y, w, h;
};

struct kb_gfx {
    uint16_t *buf; /* w x h pixels, row-major, native-endian RGB565 */
    int16_t w;     /* screen (and band) width */
    int16_t y0;    /* the screen row of the band's first row */
    int16_t h;     /* band height */
    struct kb_rect clip; /* in screen coordinates */
};

/* A glyph: 4-bit alpha rows, two pixels a byte, high nibble first. */
struct kb_glyph {
    uint32_t offset; /* into the font's bitmap */
    uint8_t w, h;
    int8_t xoff;  /* from the pen position */
    int8_t yoff;  /* from the top of the line */
    uint8_t adv;
};

struct kb_font {
    const uint8_t *bitmap;
    const struct kb_glyph *glyphs;
    uint8_t first, last; /* character codes covered */
    uint8_t ascent;      /* top of the line to the baseline */
    uint8_t line;        /* line height */
};

/* An icon: 4-bit alpha (as glyphs), plus RGB565 pixels for colour icons. */
struct kb_image {
    uint16_t w, h;
    const uint8_t *alpha;
    const uint16_t *rgb; /* NULL: a mask, drawn in the colour given */
    const uint8_t *idx;  /* paletted: a 4-bit palette slot per pixel (rgb is NULL) */
};

/* Set up g for the band starting at screen row y0, clip = the whole band. */
void kb_gfx_band(struct kb_gfx *g, uint16_t *buf, int16_t w, int16_t y0, int16_t h);
void kb_gfx_set_clip(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h);
void kb_gfx_reset_clip(struct kb_gfx *g);

uint16_t kb_gfx_rgb565(uint32_t rgb);
/* Mix two 0xRRGGBB colours: t = 0 gives a, 255 gives b. */
uint32_t kb_gfx_mix(uint32_t a, uint32_t b, uint8_t t);

void kb_gfx_clear(struct kb_gfx *g, uint32_t rgb);
void kb_gfx_fill(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, uint32_t rgb,
                 uint8_t alpha);
/* Vertical gradient from top to bottom colour. */
void kb_gfx_vgradient(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                      uint32_t top, uint32_t bottom, uint8_t alpha);
/* Rounded rectangle; r is clamped to half the shorter side. */
void kb_gfx_round_rect(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t r,
                       uint32_t rgb, uint8_t alpha);
/* Only the top corners rounded (sheets that slide up from the bottom). */
void kb_gfx_round_rect_top(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                           int16_t r, uint32_t rgb, uint8_t alpha);
void kb_gfx_round_outline(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h,
                          int16_t r, int16_t thickness, uint32_t rgb, uint8_t alpha);
void kb_gfx_circle(struct kb_gfx *g, int16_t cx, int16_t cy, int16_t r, uint32_t rgb,
                   uint8_t alpha);
/* A soft drop shadow under a rounded rectangle. */
void kb_gfx_shadow(struct kb_gfx *g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t r,
                   int16_t spread, uint32_t rgb, uint8_t alpha);

/* An anti-aliased line with round caps, w pixels thick. Coordinates in 1/16 px. */
void kb_gfx_line(struct kb_gfx *g, int32_t x0, int32_t y0, int32_t x1, int32_t y1, int16_t w,
                 uint32_t rgb, uint8_t alpha);

void kb_gfx_image(struct kb_gfx *g, const struct kb_image *img, int16_t x, int16_t y,
                  uint32_t tint, uint8_t alpha);
/*
 * A paletted image, its 16 slots coloured from pal: 0xAARRGGBB, where AA
 * scales the slot's alpha (0 hides it). flip mirrors it left to right.
 */
void kb_gfx_image_pal(struct kb_gfx *g, const struct kb_image *img, int16_t x, int16_t y,
                      const uint32_t pal[16], bool flip, uint8_t alpha);

/*
 * Text. y is the top of the line. Characters outside the font draw as '?'.
 * n is the byte count (or SIZE_MAX for up to the NUL). Returns the pen's x
 * after the text.
 */
int16_t kb_gfx_text(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                    const char *s, size_t n, uint32_t rgb, uint8_t alpha);
int16_t kb_gfx_text_width(const struct kb_font *f, const char *s, size_t n);
/* Draw text centred on cx. */
void kb_gfx_text_center(struct kb_gfx *g, const struct kb_font *f, int16_t cx, int16_t y,
                        const char *s, uint32_t rgb, uint8_t alpha);
/* Draw text, cut with an ellipsis to fit max_w. Returns the end x. */
int16_t kb_gfx_text_fit(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                        const char *s, int16_t max_w, uint32_t rgb, uint8_t alpha);

/*
 * Word wrap: the length of the next line of s that fits max_w (breaking at a
 * space, or mid-word for a word longer than the line, and always at '\n').
 * *next is where the line after it starts. Returns 0 at the end of s.
 */
size_t kb_gfx_wrap(const struct kb_font *f, const char *s, int16_t max_w, const char **next);
/* How many lines s takes at max_w. */
int kb_gfx_wrap_count(const struct kb_font *f, const char *s, int16_t max_w);
/*
 * Draw wrapped text from line `skip`, at most max_lines lines; the last
 * drawn line ends with an ellipsis if text remains. Returns lines drawn.
 */
int kb_gfx_text_wrapped(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                        const char *s, int16_t max_w, int skip, int max_lines, int16_t line_h,
                        uint32_t rgb, uint8_t alpha);

/* Integer square root (no libm on the host fuzz build). */
uint32_t kb_gfx_isqrt(uint32_t v);

#endif /* KB_GFX_H */
