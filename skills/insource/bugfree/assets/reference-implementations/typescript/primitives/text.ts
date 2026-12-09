/**
 * primitives/text.ts : PRIMITIVE. Mechanics of ONE raw kind (text); no product opinion.
 * Layer rule: may import conventions and other primitives only.
 *
 * Two different operations, two different names:
 *   trimText      : for STORING/DISPLAYING. Light cleanup, keeps the user's text recognizable.
 *   normalizeText : for MATCHING/SEARCH/DEDUP. Aggressive canonical form. NEVER store it over
 *                   the user's original; apply it to BOTH needle and haystack, via this function.
 *
 * Both are total: non-strings become "".
 *
 * Every fold in normalizeText is a project decision. Confirm each one and record it in
 * CONTRACTS.md. Defaults below:
 *   NFC -> trim -> lowercase -> collapse whitespace runs to one space
 *   -> remove zero-width chars and tatweel -> remove Arabic diacritics (tashkeel)
 *   -> fold Alef variants to bare Alef, Alef Maqsura to Ya
 *   -> fold Arabic-Indic and Persian digits to ASCII
 *   NOT folded by default: Ta Marbuta -> Ha (changes meaning of some words; opt in explicitly)
 */

/** Light cleanup for storage/display: coerce to string, NFC, trim. */
export function trimText(input: unknown): string {
  return typeof input === "string" ? input.normalize("NFC").trim() : "";
}

const ZERO_WIDTH = /[\u200B-\u200D\u2060\uFEFF]/gu;
const TATWEEL = /\u0640/gu;
const TASHKEEL = /[\u064B-\u065F\u0670]/gu; // fathatan..sukun, superscript alef
const ALEF_VARIANTS = /[\u0622\u0623\u0625\u0671]/gu; // آ أ إ ٱ -> ا
const ALEF_MAQSURA = /\u0649/gu; // ى -> ي
const ARABIC_INDIC_DIGITS = /[\u0660-\u0669]/gu;
const EXT_ARABIC_INDIC_DIGITS = /[\u06F0-\u06F9]/gu;

export function normalizeText(input: unknown): string {
  if (typeof input !== "string") return "";
  let s = input.normalize("NFC").trim().toLowerCase();
  s = s.replace(ZERO_WIDTH, "").replace(TATWEEL, "").replace(TASHKEEL, "");
  s = s.replace(ALEF_VARIANTS, "\u0627").replace(ALEF_MAQSURA, "\u064A");
  s = s.replace(ARABIC_INDIC_DIGITS, (d) => String(d.charCodeAt(0) - 0x0660));
  s = s.replace(EXT_ARABIC_INDIC_DIGITS, (d) => String(d.charCodeAt(0) - 0x06f0));
  s = s.replace(/\s+/gu, " ").trim();
  return s.normalize("NFC");
}
