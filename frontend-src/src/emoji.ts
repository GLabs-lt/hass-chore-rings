/**
 * The emoji offered in the chore form, grouped by room or kind of chore, and
 * a guess at a fitting emoji from a chore's name.
 */

export interface EmojiGroup {
  key: string;
  emoji: { char: string; words: string[] }[];
}

const e = (char: string, ...words: string[]) => ({ char, words });

export const EMOJI_GROUPS: EmojiGroup[] = [
  {
    key: "cleaning",
    emoji: [
      e("🧹", "sweep", "vacuum", "hoover", "floor", "clean", "tidy", "dust"),
      e("🧽", "wipe", "wiping", "scrub", "sponge", "surface", "counter"),
      e("🧼", "soap", "wash hands"),
      e("🪣", "mop", "bucket"),
      e("🧴", "lotion", "refill", "restock"),
      e("🪟", "window", "glass"),
      e("🛏️", "bed", "sheets", "bedding", "linen", "mattress"),
      e("🛋️", "sofa", "couch", "cushion", "living room"),
      e("🗑️", "bin", "trash", "rubbish", "garbage", "waste"),
      e("♻️", "recycle", "recycling", "compost", "bottles"),
    ],
  },
  {
    key: "kitchen",
    emoji: [
      e("🍽️", "dish", "plates", "dishwasher", "table"),
      e("🍳", "cook", "cooking", "pan", "oven", "stove", "hob", "breakfast"),
      e("🧊", "fridge", "freezer", "defrost", "ice"),
      e("☕", "coffee", "kettle", "descale", "descaling", "espresso"),
      e("🛒", "shop", "groceries", "grocery", "shopping", "buy", "supermarket"),
      e("🥗", "meal", "lunch", "dinner", "food", "prep"),
    ],
  },
  {
    key: "bathroom",
    emoji: [
      e("🚽", "toilet", "loo", "wc"),
      e("🛁", "bath", "tub"),
      e("🚿", "shower", "drain"),
      e("🪥", "toothbrush", "teeth", "brush head"),
      e("🧻", "toilet paper", "tissue"),
    ],
  },
  {
    key: "laundry",
    emoji: [
      e("🧺", "laundry", "washing", "clothes", "load"),
      e("👕", "iron", "fold", "shirt"),
      e("🧦", "socks", "sort"),
    ],
  },
  {
    key: "outdoor",
    emoji: [
      e("🌱", "plant", "water", "seed", "herb"),
      e("🪴", "pot", "repot", "houseplant", "fern"),
      e("🌿", "garden", "weed", "lawn", "mow", "grass", "hedge"),
      e("🍂", "leaves", "rake", "gutter"),
      e("❄️", "snow", "grit", "winter"),
      e("🏊", "pool", "hot tub"),
    ],
  },
  {
    key: "pets",
    emoji: [
      e("🐶", "dog", "walk"),
      e("🐱", "cat", "litter"),
      e("🐟", "fish", "aquarium", "tank"),
      e("🐦", "bird", "cage"),
      e("🐾", "pet", "feed", "flea", "worm", "vet"),
    ],
  },
  {
    key: "home",
    emoji: [
      e("🔧", "fix", "repair", "maintain", "service", "boiler"),
      e("🌬️", "filter", "air", "vent", "hvac", "purifier"),
      e("🔋", "battery", "batteries", "charge"),
      e("💡", "light", "bulb", "lamp"),
      e("🔥", "smoke", "alarm", "fireplace", "chimney"),
      e("🚗", "car", "tyre", "tire", "oil"),
      e("🚲", "bike", "bicycle", "chain"),
    ],
  },
  {
    key: "personal",
    emoji: [
      e("💊", "pill", "medicine", "vitamin", "meds"),
      e("💧", "drink water", "hydrate"),
      e("🏃", "run", "exercise", "workout", "gym"),
      e("📚", "read", "homework", "study", "book"),
      e("💸", "bill", "pay", "rent", "budget", "tax", "bank"),
      e("📬", "mail", "post", "letter", "parcel"),
      e("📞", "call", "phone"),
      e("🎂", "birthday", "gift", "present"),
      e("⭐", "other"),
    ],
  },
];

/** Every emoji in the picker, in order. */
export const ALL_EMOJI = EMOJI_GROUPS.flatMap((g) => g.emoji.map((x) => x.char));

const escape = (word: string) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const MATCHERS = EMOJI_GROUPS.flatMap((g) =>
  g.emoji.flatMap(({ char, words }) =>
    words.map((word) => ({ char, length: word.length, re: new RegExp(`\\b${escape(word)}(s|es|ing|ed)?\\b`) })),
  ),
);

/**
 * Guess an emoji from a chore's name: the emoji with a whole word (or its
 * plural or -ing form) found in the name. Longer words win, so "toilet paper"
 * beats "toilet"; "carpet" matches neither "car" nor "pet".
 */
export function suggestEmoji(name: string): string | null {
  const text = name.toLocaleLowerCase();
  if (!text.trim()) return null;
  let best: { char: string; length: number } | null = null;
  for (const m of MATCHERS) {
    if (m.re.test(text) && (!best || m.length > best.length)) best = m;
  }
  return best?.char ?? null;
}

/** A grapheme that draws as an emoji: a pictograph, a flag or a keycap. */
const EMOJI_GRAPHEME = /^(?:\p{Extended_Pictographic}|\p{Regional_Indicator}{2}|[0-9#*]️?⃣)/u;
const segmenter = new Intl.Segmenter(undefined, { granularity: "grapheme" });

/** Whether `text` is exactly one emoji, including ZWJ sequences and flags. */
export function isSingleEmoji(text: string): boolean {
  const parts = [...segmenter.segment(text)];
  return parts.length === 1 && EMOJI_GRAPHEME.test(parts[0].segment);
}

/**
 * Reduce typed or pasted text to one emoji: the last emoji grapheme in it,
 * so a newly typed emoji replaces the old one and other text is dropped.
 * Returns "" when there is no emoji.
 */
export function singleEmoji(text: string): string {
  let found = "";
  for (const { segment } of segmenter.segment(text)) {
    if (EMOJI_GRAPHEME.test(segment)) found = segment;
  }
  return found;
}
