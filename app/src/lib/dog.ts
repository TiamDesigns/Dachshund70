export interface DogCoatOption {
  id: string;
  name: string;
  coat: string;
  shade: string;
  tan: string;
}

export type DogPatternId = "solid" | "tan-points" | "dapple" | "piebald" | "tuxedo";
export type DogNeckId = "none" | "collar" | "bandana" | "bowtie";
export type DogHeadId = "none" | "glasses" | "goggles" | "crown";

export interface DogAccentOption {
  id: string;
  name: string;
  hex: string;
  darkHex: string;
}

export interface DogStyle {
  coatId: string;
  pattern: DogPatternId;
  neck: DogNeckId;
  head: DogHeadId;
  accentId: string;
}

export const DOG_COATS: readonly DogCoatOption[] = [
  { id: "chestnut", name: "Chestnut", coat: "#C27A4A", shade: "#8E5432", tan: "#E3B585" },
  { id: "black-tan", name: "Black & Tan", coat: "#3B2A22", shade: "#22160F", tan: "#C98E54" },
  { id: "chocolate", name: "Chocolate", coat: "#7A4930", shade: "#54301E", tan: "#C59162" },
  { id: "cream", name: "Cream", coat: "#EBD2AA", shade: "#CBAC7E", tan: "#F7EBD6" },
  { id: "red", name: "Red", coat: "#B44C2D", shade: "#82341D", tan: "#DFA274" },
  { id: "silver", name: "Silver", coat: "#8D949D", shade: "#626972", tan: "#D2CEC6" },
];

export const DOG_PATTERNS: readonly { id: DogPatternId; name: string }[] = [
  { id: "solid", name: "Solid" },
  { id: "tan-points", name: "Tan Points" },
  { id: "dapple", name: "Dapple" },
  { id: "piebald", name: "Piebald" },
  { id: "tuxedo", name: "Tuxedo" },
];

export const DOG_NECK_ACCESSORIES: readonly { id: DogNeckId; name: string }[] = [
  { id: "none", name: "None" },
  { id: "collar", name: "Collar" },
  { id: "bandana", name: "Bandana" },
  { id: "bowtie", name: "Bowtie" },
];

export const DOG_HEAD_ACCESSORIES: readonly { id: DogHeadId; name: string }[] = [
  { id: "none", name: "None" },
  { id: "glasses", name: "Glasses" },
  { id: "goggles", name: "Goggles" },
  { id: "crown", name: "Crown" },
];

export const DOG_ACCENTS: readonly DogAccentOption[] = [
  { id: "terracotta", name: "Terracotta", hex: "#E07A3F", darkHex: "#A84A26" },
  { id: "ochre", name: "Ochre", hex: "#F2B544", darkHex: "#B57D1B" },
  { id: "sage", name: "Sage", hex: "#8DB360", darkHex: "#56693F" },
  { id: "teal", name: "Teal", hex: "#5FA8A0", darkHex: "#39726C" },
  { id: "periwinkle", name: "Periwinkle", hex: "#7A8FD0", darkHex: "#495B96" },
  { id: "plum", name: "Plum", hex: "#C77BB0", darkHex: "#874775" },
];

export const DEFAULT_DOG_STYLE: DogStyle = {
  coatId: "chestnut",
  pattern: "tan-points",
  neck: "collar",
  head: "none",
  accentId: "terracotta",
};

export function resolveDogCoat(coatId?: string): DogCoatOption {
  return DOG_COATS.find((c) => c.id === coatId) ?? DOG_COATS[0]!;
}

export function resolveDogAccent(accentId?: string): DogAccentOption {
  return DOG_ACCENTS.find((a) => a.id === accentId) ?? DOG_ACCENTS[0]!;
}

export function sanitizeDogStyle(raw: Partial<DogStyle> | undefined | null): DogStyle {
  if (!raw || typeof raw !== "object") return { ...DEFAULT_DOG_STYLE };
  return {
    coatId: resolveDogCoat(raw.coatId).id,
    pattern: DOG_PATTERNS.some((p) => p.id === raw.pattern) ? raw.pattern! : DEFAULT_DOG_STYLE.pattern,
    neck: DOG_NECK_ACCESSORIES.some((n) => n.id === raw.neck) ? raw.neck! : DEFAULT_DOG_STYLE.neck,
    head: DOG_HEAD_ACCESSORIES.some((h) => h.id === raw.head) ? raw.head! : DEFAULT_DOG_STYLE.head,
    accentId: resolveDogAccent(raw.accentId).id,
  };
}

export function shuffleDogStyle(current?: DogStyle, rng = Math.random): DogStyle {
  const pick = <T,>(list: readonly T[], exclude?: T): T => {
    const pool = exclude !== undefined && list.length > 1 ? list.filter((x) => x !== exclude) : list;
    return pool[Math.floor(rng() * pool.length) % pool.length]!;
  };
  return {
    coatId: pick(DOG_COATS, current ? resolveDogCoat(current.coatId) : undefined).id,
    pattern: pick(DOG_PATTERNS.map((p) => p.id), current?.pattern),
    neck: pick(DOG_NECK_ACCESSORIES.filter((n) => n.id !== "none").map((n) => n.id), current?.neck),
    head: pick(DOG_HEAD_ACCESSORIES.map((h) => h.id), current?.head),
    accentId: pick(DOG_ACCENTS, current ? resolveDogAccent(current.accentId) : undefined).id,
  };
}
