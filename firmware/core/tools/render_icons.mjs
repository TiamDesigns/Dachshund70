// Rasterise the screen UI's icons to PNG with headless Chromium (Playwright).
//
//   node firmware/core/tools/render_icons.mjs
//
// Writes firmware/core/assets/icons/*.png. gen_ui_assets.py then packs them
// (and the fonts) into firmware/core/src/ui_assets.c. The PNGs are committed,
// so only run this after changing an icon here.
//
// Mask icons are drawn in white and tinted when drawn; colour icons keep the
// Doghouse palette (the house logo and the dachshund from app/src/lib).

import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "assets", "icons");

const STROKE = 'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"';

// name, size in pixels, viewBox, body. Mask icons use a 24 x 24 box.
const MASKS = {
  home: `<path ${STROKE} d="M3.5 11 12 3.5l8.5 7.5"/><path ${STROKE} d="M6 9.5V20h12V9.5"/><path fill="#fff" d="M10 20v-4.5a2 2 0 0 1 4 0V20z"/>`,
  lights: `<path ${STROKE} d="M9 17.5h6M10 21h4"/><path ${STROKE} d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>`,
  settings: `<circle ${STROKE} cx="12" cy="12" r="3.2"/><path ${STROKE} d="M12 2.8v2.6M12 18.6v2.6M2.8 12h2.6M18.6 12h2.6M5.5 5.5l1.8 1.8M16.7 16.7l1.8 1.8M5.5 18.5l1.8-1.8M16.7 7.3l1.8-1.8"/>`,
  inbox: `<path ${STROKE} d="M6 16V11a6 6 0 0 1 12 0v5l1.8 2.2H4.2z"/><path ${STROKE} d="M10 21h4"/>`,
  check: `<path fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="M5 12.5 10 17.5 19.5 7"/>`,
  check_lg: `<path fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="M5 12.5 10 17.5 19.5 7"/>`,
  cross_lg: `<path fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>`,
  cross: `<path fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>`,
  chev_r: `<path fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7"/>`,
  chev_l: `<path fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M15 5l-7 7 7 7"/>`,
  paw: `<ellipse fill="#fff" cx="12" cy="16" rx="5" ry="4.2"/><ellipse fill="#fff" cx="5.2" cy="10.4" rx="2.1" ry="2.6"/><ellipse fill="#fff" cx="9.2" cy="6.2" rx="2.1" ry="2.7"/><ellipse fill="#fff" cx="14.8" cy="6.2" rx="2.1" ry="2.7"/><ellipse fill="#fff" cx="18.8" cy="10.4" rx="2.1" ry="2.6"/>`,
  bolt: `<path fill="#fff" d="M13.5 2 5 13.5h6L9.5 22 19 9.5h-6z"/>`,
  lock: `<rect fill="#fff" x="5" y="10.5" width="14" height="10.5" rx="2.5"/><path ${STROKE} d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>`,
  clock: `<circle ${STROKE} cx="12" cy="12" r="8.5"/><path ${STROKE} d="M12 7.5V12l3 2"/>`,
  clock_lg: `<circle fill="none" stroke="#fff" stroke-width="2.4" cx="12" cy="12" r="8.5"/><path fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M12 7.5V12l3 2"/>`,
  terminal_lg: `<rect fill="none" stroke="#fff" stroke-width="2.2" x="3" y="4.5" width="18" height="15" rx="3"/><path fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M7 10l3 2.5L7 15M12.5 15.5H17"/>`,
  layers: `<path ${STROKE} d="M12 4 3.5 8.5 12 13l8.5-4.5z"/><path ${STROKE} d="M3.5 12.5 12 17l8.5-4.5"/><path ${STROKE} d="M3.5 16.5 12 21l8.5-4.5"/>`,
  sun: `<circle fill="#fff" cx="12" cy="12" r="4"/><path ${STROKE} d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>`,
  terminal: `<rect ${STROKE} x="3" y="4.5" width="18" height="15" rx="3"/><path ${STROKE} d="M7 10l3 2.5L7 15M12.5 15.5H17"/>`,
  minus: `<path fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round" d="M6 12h12"/>`,
  plus: `<path fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round" d="M6 12h12M12 6v12"/>`,
  warn: `<mask id="w"><rect width="24" height="24" fill="#fff"/><path stroke="#000" stroke-width="2.4" stroke-linecap="round" d="M12 9v4.4"/><circle cx="12" cy="16.9" r="1.4" fill="#000"/></mask><path mask="url(#w)" fill="#fff" d="M10.3 3.6a2 2 0 0 1 3.4 0l8 13.9A2 2 0 0 1 20 20.5H4a2 2 0 0 1-1.7-3z"/>`,
  knob: `<circle ${STROKE} cx="12" cy="12" r="8.5"/><path ${STROKE} d="M12 3.5V8"/>`,
  bell: `<path ${STROKE} d="M6 16V11a6 6 0 0 1 12 0v5l1.8 2.2H4.2z"/><path ${STROKE} d="M10 21h4"/>`,
  usb: `<path ${STROKE} d="M12 3v15"/><circle fill="#fff" cx="12" cy="19.5" r="2.3"/><path ${STROKE} d="M12 13 7 10V7.5M12 11l5-3V5.5"/><rect fill="#fff" x="15.5" y="3" width="3" height="3" rx=".5"/><circle fill="#fff" cx="7" cy="6.5" r="1.6"/>`,
  // Source badges: generic marks, drawn white on a coloured disc.
  src_claude: `<path fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" d="M12 4v16M5.1 8l13.8 8M5.1 16l13.8-8"/>`,
  src_codex: `<path fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M8.5 7.5 4 12l4.5 4.5M15.5 7.5 20 12l-4.5 4.5M13.2 5.5l-2.4 13"/>`,
  src_antigravity: `<path fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" d="M5 18.5 12 5l7 13.5"/><path fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" d="M8.8 14.2h6.4"/>`,
};

const MASK_SIZES = { default: 20, home: 24, lights: 24, settings: 24, inbox: 24, warn: 18, knob: 16, clock: 16, usb: 16, bell: 20, minus: 22, plus: 22, check: 22, cross: 22, check_lg: 40, cross_lg: 40, clock_lg: 40, terminal_lg: 40, src_claude: 18, src_codex: 18, src_antigravity: 18, paw: 18 };

const LOGO = `
  <path d="M8 30 32 8l24 22" fill="none" stroke="#913d1d" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M14 28v28h36V28L32 12z" fill="#a84a26"/>
  <path d="M24 56V44a8 8 0 0 1 16 0v12z" fill="#3a2a1f"/>
  <circle cx="32" cy="30" r="3.5" fill="#f3e2bb"/>`;

const DOG = (coat, ear, shadow) => `
  <path d="M26 31C17 27 11 21 7 12" fill="none" stroke="${coat}" stroke-width="5" stroke-linecap="round"/>
  <rect x="38" y="40" width="7" height="14" rx="3" fill="${shadow}"/>
  <rect x="70" y="40" width="7" height="14" rx="3" fill="${shadow}"/>
  <rect x="20" y="24" width="76" height="22" rx="11" fill="${coat}"/>
  <rect x="27" y="40" width="8" height="16" rx="3" fill="${coat}"/>
  <rect x="80" y="40" width="8" height="16" rx="3" fill="${coat}"/>
  <path d="M82 32C86 19 93 12 104 12c8 0 14 5 19 9 3 2 2 7-2 7l-13 2c-8 2-14 6-18 10z" fill="${coat}"/>
  <path d="M99 14c-6 3-8 13-4 21 5 0 8-9 9-17z" fill="${ear}"/>
  <ellipse cx="110.4" cy="18.4" rx="2.9" ry="2.6" fill="#fffaf3"/>
  <circle cx="111.1" cy="18.6" r="1.7" fill="#2a1a10"/>
  <circle cx="111.7" cy="17.8" r="0.55" fill="#fffaf3"/>
  <circle cx="123" cy="23.5" r="2.3" fill="${ear}"/>`;

const DOG_SLEEP = (coat, ear, shadow) =>
  DOG(coat, ear, shadow)
    .replace(/<ellipse cx="110.4"[^>]*\/>\s*<circle cx="111.1"[^>]*\/>\s*<circle cx="111.7"[^>]*\/>/,
      `<path d="M107.4 18.6q2.6 2.2 5.2 0" fill="none" stroke="#2a1a10" stroke-width="1.5" stroke-linecap="round"/>`);

// Trotting frames: the near legs and far legs swap.
const DOG_TROT = (coat, ear, shadow, k) =>
  DOG(coat, ear, shadow)
    .replace('<rect x="38" y="40"', `<rect x="${k ? 34 : 42}" y="40"`)
    .replace('<rect x="70" y="40"', `<rect x="${k ? 74 : 66}" y="40"`)
    .replace('<rect x="27" y="40"', `<rect x="${k ? 31 : 23}" y="40"`)
    .replace('<rect x="80" y="40"', `<rect x="${k ? 76 : 84}" y="40"`);


// The house dachshund (Home, splash, Settings).
const C = { coat: "#8a5a3b", ear: "#5c3822", shadow: "#5f3d27" };
const SLEEPY = DOG_SLEEP(C.coat, C.ear, C.shadow)
  .replace('<path d="M26 31C17 27 11 21 7 12"', '<path d="M24 34C17 38 18 44 26 45"');
const PEEK = `<path d="M82 40C86 19 93 12 104 12c8 0 14 5 19 9 3 2 2 7-2 7l-13 2c-8 2-14 6-18 10z" fill="${C.coat}"/>
  <path d="M99 14c-6 3-8 13-4 21 5 0 8-9 9-17z" fill="${C.ear}"/>
  <ellipse cx="110.4" cy="18.4" rx="2.9" ry="2.6" fill="#fffaf3"/><circle cx="111.1" cy="18.6" r="1.7" fill="#2a1a10"/>
  <circle cx="111.7" cy="17.8" r="0.55" fill="#fffaf3"/><circle cx="123" cy="23.5" r="2.3" fill="${C.ear}"/>
  <rect x="78" y="36" width="34" height="8" rx="4" fill="${C.shadow}" opacity=".0"/>`;
// Each agent's own dachshund. Keep in step with the agent palettes in ui.c.
const DOGS = {
  claude: { coat: "#c27a4a", shade: "#8e5432", tan: "#e3b585", dark: "#2a1a10", bg: "#f2d4c0" },
  codex: { coat: "#3b2a22", shade: "#22160f", tan: "#b9814f", dark: "#140d09", bg: "#e2d3bf" },
  antigravity: { coat: "#d4a565", shade: "#a5763f", tan: "#ecd09e", dark: "#2a1a10", bg: "#d3dfc0" },
  other: { coat: "#8a5a3b", shade: "#5c3822", tan: "#a8754f", dark: "#2a1a10", bg: "#efdcae" },
};
const ACC = {
  bandana: "#fffaf3", dot: "#c4643a", glasses: "#e8d9c4", strap: "#3a2a1f", lens: "#9fd0e0",
  light: "#fffaf3", tongue: "#e8796b", lines: "#c9b79c",
};

// The head, in the body's coordinates (neck at about 88, 32).
const HEAD_PARTS = (k, eyes) => `
  <path d="M82 32C86 19 93 12 104 12c8 0 14 5 19 9 3 2 2 7-2 7l-13 2c-8 2-14 6-18 10z" fill="${k.coat}"/>
  <path d="M112 21c4 0 8 1 10 3s0 5-3 5l-8 1z" fill="${k.tan}"/>
  <circle cx="107" cy="15" r="1.7" fill="${k.tan}"/>
  <path d="M99 14c-6 3-8 13-4 21 5 0 8-9 9-17z" fill="${k.shade}"/>
  ${eyes}
  <circle cx="123" cy="23.5" r="2.3" fill="${k.dark}"/>`;
const EYES = {
  open: (k) => `<ellipse cx="110.4" cy="18.4" rx="2.9" ry="2.6" fill="${k.light}"/><circle cx="111.1" cy="18.6" r="1.7" fill="${k.dark}"/><circle cx="111.7" cy="17.8" r="0.55" fill="${k.light}"/>`,
  happy: (k) => `<path d="M107.4 19.2q2.8-2.8 5.6 0" fill="none" stroke="${k.dark}" stroke-width="1.7" stroke-linecap="round"/>`,
  shut: (k) => `<path d="M107.4 18.4q2.6 2.4 5.2 0" fill="none" stroke="${k.dark}" stroke-width="1.6" stroke-linecap="round"/>`,
  cross: (k) => `<ellipse cx="110.6" cy="19" rx="2.7" ry="1.9" fill="${k.light}"/><circle cx="111.3" cy="19.4" r="1.4" fill="${k.dark}"/><path d="M106.6 16.4l7.6 1.2" stroke="${k.dark}" stroke-width="1.8" stroke-linecap="round"/>`,
};
const ACCESSORIES = (k) => `
  <path d="M83 30q8 5 17 2l-1 4q-4 1-6 9-6-4-10-11z" fill="${k.bandana}"/><circle cx="90.5" cy="36" r="1.5" fill="${k.dot}"/>
  <circle cx="110.6" cy="18.6" r="4.3" fill="none" stroke="${k.glasses}" stroke-width="1.3"/><path d="M106.4 17.6 99.6 16.4" stroke="${k.glasses}" stroke-width="1.2" stroke-linecap="round"/>
  <path d="M96.6 15.2C99 11 103 9.4 106 9.8" fill="none" stroke="${k.strap}" stroke-width="2.4" stroke-linecap="round"/><circle cx="106.6" cy="10.2" r="3" fill="${k.lens}" stroke="${k.strap}" stroke-width="1.3"/>`;

// A pose: body parts, then the head group (with its tilt), and what the mouth carries.
function pose(k, p, accessoriesOnly) {
  const legs = p.lying
    ? `<rect x="30" y="46" width="12" height="6" rx="3" fill="${k.shade}"/><rect x="88" y="46" width="14" height="6" rx="3" fill="${k.coat}"/><rect x="96" y="47" width="6" height="5" rx="2" fill="${k.tan}"/>`
    : `<rect x="38" y="40" width="7" height="14" rx="3" fill="${k.shade}"/><rect x="70" y="40" width="7" height="14" rx="3" fill="${k.shade}"/>`;
  const near = p.lying ? "" : `<rect x="27" y="40" width="8" height="16" rx="3" fill="${k.coat}"/><rect x="80" y="40" width="8" height="16" rx="3" fill="${k.coat}"/>
    <rect x="27" y="51" width="8" height="5" rx="2" fill="${k.tan}"/><rect x="80" y="51" width="8" height="5" rx="2" fill="${k.tan}"/>`;
  const by = p.lying ? 8 : 0;
  const head = `<g transform="translate(0 ${p.headY ?? 0}) rotate(${p.tilt ?? 0} 88 32)">`;
  if (accessoriesOnly) return `<g transform="translate(0 ${by})">${head}${ACCESSORIES(k)}</g></g>`;
  return `<g transform="translate(0 ${by})">
    <path d="${p.tail}" fill="none" stroke="${k.coat}" stroke-width="5" stroke-linecap="round"/>
    ${legs}
    <rect x="20" y="24" width="76" height="22" rx="11" fill="${k.coat}"/>
    ${near}
    ${head}${HEAD_PARTS(k, EYES[p.eyes](k))}${p.mouth ? p.mouth(k) : ""}</g></g>`;
}
const POSES = {
  happy: { tail: "M24 30C15 23 12 13 15 3", tilt: -6, eyes: "happy",
    mouth: (k) => `<path d="M110 27.5q5 6 11 1.5" fill="${k.dark}"/><ellipse cx="115.5" cy="31.6" rx="2.6" ry="3.4" fill="${k.tongue}"/>` },
  grumpy: { tail: "M24 32C16 34 10 38 6 44", tilt: 9, headY: 2, eyes: "cross",
    mouth: (k) => `<path d="M112 28.4q4 -1.6 8 0.4" fill="none" stroke="${k.dark}" stroke-width="1.3" stroke-linecap="round"/>` },
  letter: { tail: "M24 30C16 26 12 19 11 11", tilt: -3, eyes: "open",
    mouth: (k) => `<g transform="rotate(-10 126 30)"><rect x="115" y="24" width="18" height="12" rx="1.8" fill="${k.light}" stroke="${k.lines}" stroke-width="1.2"/><path d="M115.6 24.6l8.4 6.4 8.4-6.4" fill="none" stroke="${k.lines}" stroke-width="1.2"/></g>` },
  sleepy: { tail: "M24 34C17 38 18 44 26 45", tilt: 12, headY: 6, eyes: "shut", lying: true },
};
// Key colours for paletted art (gen_ui_assets.py PAL_KEYS).
const KEY = { coat: "#ff0000", shade: "#00ff00", tan: "#0000ff", dark: "#ffff00", light: "#ff00ff", tongue: "#00ffff",
  lines: "#804000", bandana: "#8000ff", dot: "#0080ff", glasses: "#008040", strap: "#ff8000", lens: "#80ff80" };

const AVATAR = (d, extra) => `<defs><clipPath id="c"><circle cx="104" cy="34" r="30"/></clipPath></defs>
  <circle cx="104" cy="34" r="30" fill="${d.bg}"/><g clip-path="url(#c)"><g transform="translate(-6 10)">
  <path d="M84 60V40c2-14 9-24 20-26 8 0 14 4 19 8 3 2 2 7-2 7l-12 2c-4 1-7 4-8 8l2 21z" fill="${d.coat}"/>
  <path d="M112 23c4 0 8 1 10 3s0 5-3 5l-8 1z" fill="${d.tan}"/><circle cx="107" cy="16.6" r="1.7" fill="${d.tan}"/>
  <path d="M99 16c-6 3-8 13-4 21 5 0 8-9 9-17z" fill="${d.shade}"/>
  <ellipse cx="110.4" cy="20.4" rx="3" ry="2.7" fill="#fffaf3"/><circle cx="111.1" cy="20.6" r="1.8" fill="${d.dark}"/>
  <circle cx="111.8" cy="19.8" r="0.6" fill="#fffaf3"/><circle cx="122.5" cy="25.2" r="2.4" fill="${d.dark}"/>${extra}</g></g>`;
const AV = {
  claude: AVATAR(DOGS.claude, `<path d="M85 44q12 6 24 1l-2 7q-6 2-9 9-8-6-13-17z" fill="${ACC.bandana}"/><circle cx="96" cy="51" r="2.2" fill="${ACC.dot}"/>`),
  codex: AVATAR(DOGS.codex, `<circle cx="110.6" cy="20.6" r="4.6" fill="none" stroke="${ACC.glasses}" stroke-width="1.5"/><path d="M106 19.6 99 18.4" stroke="${ACC.glasses}" stroke-width="1.4" stroke-linecap="round"/>`),
  antigravity: AVATAR(DOGS.antigravity, `<path d="M96 17C98.5 12.6 102.6 11 106 11.4" fill="none" stroke="${ACC.strap}" stroke-width="2.6" stroke-linecap="round"/><circle cx="106.8" cy="11.8" r="3.3" fill="${ACC.lens}" stroke="${ACC.strap}" stroke-width="1.4"/>`),
  other: AVATAR(DOGS.other, ""),
};

const PALETTED = Object.entries(POSES).flatMap(([n, p]) => [
  { name: `res_${n}`, w: 112, h: 60, box: "0 -2 136 72", body: pose(KEY, p, false) },
  { name: `res_${n}_acc`, w: 112, h: 60, box: "0 -2 136 72", body: pose(KEY, p, true) },
]);

const COLOUR = [
  { name: "logo_28", w: 28, h: 28, box: "0 0 64 64", body: LOGO },
  { name: "logo_64", w: 64, h: 64, box: "0 0 64 64", body: LOGO },
  { name: "dog_120", w: 120, h: 62, box: "0 -1 128 66", body: DOG("#8a5a3b", "#5c3822", "#5f3d27") },
  { name: "dog_sleep_120", w: 120, h: 62, box: "0 -1 128 66", body: DOG_SLEEP("#8a5a3b", "#5c3822", "#5f3d27") },
  { name: "dog_trot_a", w: 44, h: 24, box: "0 -1 128 70", body: DOG_TROT("#8a5a3b", "#5c3822", "#5f3d27", 0) },
  { name: "dog_trot_b", w: 44, h: 24, box: "0 -1 128 70", body: DOG_TROT("#8a5a3b", "#5c3822", "#5f3d27", 1) },
  { name: "dog_sleep_44", w: 44, h: 24, box: "0 -1 128 70", body: DOG_SLEEP("#8a5a3b", "#5c3822", "#5f3d27") },
  { name: "dog_run_a", w: 72, h: 38, box: "0 -1 128 68", body: DOG_TROT(C.coat, C.ear, C.shadow, 0).replace('<path d="M26 31C17 27 11 21 7 12"', '<path d="M24 30C16 28 10 24 5 20"') },
  { name: "dog_run_b", w: 72, h: 38, box: "0 -1 128 68", body: DOG_TROT(C.coat, C.ear, C.shadow, 1).replace('<path d="M26 31C17 27 11 21 7 12"', '<path d="M24 30C16 30 10 28 5 26"') },
  { name: "dog_sit_72", w: 72, h: 38, box: "0 -1 128 68", body: SLEEPY },
  { name: "peek_40", w: 40, h: 28, box: "80 8 50 35", body: PEEK },
  ...Object.entries(AV).flatMap(([n, b]) => [
    { name: `av_${n}_40`, w: 40, h: 40, box: "74 4 60 60", body: b },
    { name: `av_${n}_30`, w: 30, h: 30, box: "74 4 60 60", body: b },
  ]),
  { name: "dog_64", w: 64, h: 34, box: "0 -1 128 68", body: DOG("#8a5a3b", "#5c3822", "#5f3d27") },
];

function svg(w, h, box, body) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="${box}">${body}</svg>`;
}

mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 1 });

async function render(name, w, h, markup) {
  await page.setContent(
    `<html><body style="margin:0;background:transparent">${markup}</body></html>`,
  );
  const el = await page.$("svg");
  await el.screenshot({ path: join(OUT, `${name}.png`), omitBackground: true });
}

for (const [name, body] of Object.entries(MASKS)) {
  const s = MASK_SIZES[name] ?? MASK_SIZES.default;
  await render(`m_${name}`, s, s, svg(s, s, "0 0 24 24", body));
}
for (const c of COLOUR) {
  await render(`c_${c.name}`, c.w, c.h, svg(c.w, c.h, c.box, c.body));
}
// Paletted art at 4x, in key colours; gen_ui_assets.py brings it down to size.
for (const c of PALETTED) {
  await render(`p_${c.name}`, c.w * 4, c.h * 4, svg(c.w * 4, c.h * 4, c.box, c.body));
}
await browser.close();
console.log(`wrote ${Object.keys(MASKS).length + COLOUR.length + PALETTED.length} icons to ${OUT}`);
