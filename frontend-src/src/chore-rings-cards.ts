/**
 * Entry point for the Chore Rings Lovelace cards, the tile card feature and
 * the "Chores" sidebar panel. The integration serves this bundle and loads it
 * on every dashboard, so no resource needs adding.
 */

import "./cards/agenda-card";
import "./cards/grid-card";
import "./cards/history-card";
import "./cards/person-card";
import "./cards/ring-card";
import "./cards/summary-card";
import "./editor";
import "./panel";
import { registerTileFeature } from "./tile-feature";
import { t } from "./localize";

export const CARD_VERSION = "0.8.0";

interface CustomCardEntry {
  type: string;
  name: string;
  description: string;
  preview?: boolean;
  documentationURL?: string;
}

declare global {
  interface Window {
    customCards?: CustomCardEntry[];
  }
}

const language = navigator.language;
window.customCards = window.customCards ?? [];
for (const [type, key] of [
  ["chore-rings-card", "ring"],
  ["chore-rings-grid-card", "grid"],
  ["chore-rings-agenda-card", "agenda"],
  ["chore-rings-person-card", "person"],
  ["chore-rings-summary-card", "summary"],
  ["chore-rings-history-card", "history"],
] as const) {
  if (!window.customCards.some((card) => card.type === type)) {
    window.customCards.push({
      type,
      name: t(language, `card.${key}`),
      description: t(language, `card.${key}_description`),
      preview: true,
      documentationURL: "https://github.com/GLabs-lt/hass-chore-rings",
    });
  }
}

registerTileFeature(language);

console.info(`%c CHORE-RINGS-CARDS %c ${CARD_VERSION} `, "color: white; background: #2e7d32", "");
