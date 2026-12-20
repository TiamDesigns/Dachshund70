import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_DOG_STYLE,
  DOG_ACCENTS,
  DOG_COATS,
  DOG_HEAD_ACCESSORIES,
  DOG_NECK_ACCESSORIES,
  DOG_PATTERNS,
  sanitizeDogStyle,
  shuffleDogStyle,
} from "./dog.ts";

describe("dog mascot customization", () => {
  it("matches the firmware customizer option counts", () => {
    assert.equal(DOG_COATS.length, 6);
    assert.equal(DOG_PATTERNS.length, 5);
    assert.equal(DOG_NECK_ACCESSORIES.length, 4);
    assert.equal(DOG_HEAD_ACCESSORIES.length, 4);
    assert.equal(DOG_ACCENTS.length, 6);
  });

  it("sanitizes invalid or partial stored styles", () => {
    assert.deepEqual(sanitizeDogStyle(undefined), DEFAULT_DOG_STYLE);
    const fixed = sanitizeDogStyle({ coatId: "silver", head: "crown", pattern: "bogus" as never });
    assert.equal(fixed.coatId, "silver");
    assert.equal(fixed.head, "crown");
    assert.equal(fixed.pattern, DEFAULT_DOG_STYLE.pattern);
  });

  it("shuffles into a valid, distinct style", () => {
    const next = shuffleDogStyle(DEFAULT_DOG_STYLE, () => 0.35);
    assert.ok(DOG_COATS.some((c) => c.id === next.coatId));
    assert.ok(DOG_PATTERNS.some((p) => p.id === next.pattern));
    assert.ok(DOG_NECK_ACCESSORIES.some((n) => n.id === next.neck));
    assert.ok(DOG_HEAD_ACCESSORIES.some((h) => h.id === next.head));
    assert.ok(DOG_ACCENTS.some((a) => a.id === next.accentId));
    assert.notEqual(next.coatId, DEFAULT_DOG_STYLE.coatId);
  });
});
