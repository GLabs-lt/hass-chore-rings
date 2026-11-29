/**
 * Tile card feature "chore-rings-complete": a mini ring and a Complete button
 * under Home Assistant's built-in tile card, for a chore's entities. After
 * completing, the button offers Undo for as long as the server allows it.
 */

import { LitElement, css, html, nothing, type PropertyValues } from "lit";
import { property, state } from "lit/decorators.js";

import { complete, undo } from "./actions";
import { defineElement } from "./define";
import { liveProgress, liveStatus, overdueBadge, relativeTime } from "./logic";
import { t } from "./localize";
import "./ring";
import { resolveAnimations } from "./ring";
import { subscribeChores } from "./store";
import { choreForEntity } from "./tile-feature-logic";
import type { Chore, HomeAssistant } from "./types";

export const FEATURE_TYPE = "chore-rings-complete";

type StateObj = { entity_id: string; attributes: Record<string, unknown> };

@defineElement("chore-rings-complete-feature")
export class ChoreRingsCompleteFeature extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  /** Newer frontends pass a context with the entity id... */
  @property({ attribute: false }) context?: { entity_id?: string };
  /** ...older ones the state object. */
  @property({ attribute: false }) stateObj?: StateObj;
  @state() private _chores: Chore[] = [];
  @state() private _now = Date.now();
  private _unsub?: () => void;
  private _timer?: number;

  static getStubConfig() {
    return { type: `custom:${FEATURE_TYPE}` };
  }

  setConfig(config: { type: string }): void {
    if (!config) throw new Error("Invalid configuration");
  }

  private get _entityId(): string | undefined {
    return this.context?.entity_id ?? this.stateObj?.entity_id;
  }

  private get _chore(): Chore | undefined {
    const id = this._entityId;
    return choreForEntity(this._chores, id, id ? this.hass?.states[id]?.attributes : undefined);
  }

  private get _lang(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? "en";
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._timer = window.setInterval(() => (this._now = Date.now()), 30_000);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unsub?.();
    this._unsub = undefined;
    window.clearInterval(this._timer);
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    if (changed.has("hass") && this.hass && !this._unsub) {
      this._unsub = subscribeChores(this.hass, (snapshot) => {
        this._chores = snapshot?.chores ?? [];
        this._now = Date.now();
      });
    }
  }

  private async _press(ev: Event, chore: Chore, canUndo: boolean): Promise<void> {
    ev.stopPropagation();
    if (!this.hass) return;
    if (canUndo) await undo(this, this.hass, chore.chore_id);
    else {
      window.dispatchEvent(new CustomEvent("haptic", { detail: "success" }));
      await complete(this, this.hass, chore.chore_id);
    }
  }

  protected render() {
    const chore = this._chore;
    if (!chore) return nothing;
    const l = (key: string) => t(this._lang, key);
    const status = liveStatus(chore, this._now);
    const canUndo = chore.undo_until !== null && Date.parse(chore.undo_until) > this._now;
    const when =
      status === "done" || status === "paused" || status === "snoozed"
        ? l(`status.${status}`)
        : relativeTime(chore.next_due, this._now, this._lang);
    return html`<div class="feature">
      <chore-rings-ring
        .progress=${liveProgress(chore, this._now)}
        .status=${status}
        .emoji=${null}
        .icon=${null}
        .badge=${overdueBadge(chore, this._now)}
        .size=${28}
        .animations=${resolveAnimations(undefined)}
        .interactive=${false}
        .tappable=${false}
        .label=${`${chore.name}: ${l(`status.${status}`)}`}
      ></chore-rings-ring>
      <span class="when">${when}</span>
      ${status !== "done" || canUndo
        ? html`<button class=${canUndo ? "undo" : ""} @click=${(ev: Event) => this._press(ev, chore, canUndo)}>
            ${canUndo ? l("action.undo") : l("action.complete")}
          </button>`
        : nothing}
    </div>`;
  }

  static styles = css`
    :host {
      --chore-rings-on-track: var(--success-color, #43a047);
      --chore-rings-due-soon: var(--warning-color, #ffa600);
      --chore-rings-due: var(--accent-color, #ff9800);
      --chore-rings-overdue: var(--error-color, #db4437);
      --chore-rings-idle: var(--disabled-text-color, #9e9e9e);
      display: block;
    }
    .feature {
      display: flex;
      align-items: center;
      gap: 8px;
      height: var(--feature-height, 42px);
      padding: 0 var(--feature-padding, 12px) var(--feature-padding, 12px);
      box-sizing: border-box;
    }
    .when {
      flex: 1;
      min-width: 0;
      font-size: 13px;
      color: var(--secondary-text-color);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    button {
      font: inherit;
      font-size: 14px;
      font-weight: 500;
      height: 100%;
      max-height: 36px;
      padding: 0 14px;
      border: none;
      border-radius: var(--feature-border-radius, 12px);
      cursor: pointer;
      color: var(--text-primary-color, #fff);
      background: var(--chore-rings-on-track);
      transition: background-color 200ms ease;
    }
    button.undo {
      color: var(--primary-text-color);
      background: var(--secondary-background-color, #e0e0e0);
    }
    @media (prefers-reduced-motion: reduce) {
      button {
        transition: none;
      }
    }
  `;
}

interface FeatureEntry {
  type: string;
  name: string;
  configurable?: boolean;
  supported?: (...args: unknown[]) => boolean;
}

declare global {
  interface Window {
    customCardFeatures?: FeatureEntry[];
  }
}

/** Offer the feature in the tile card editor for Chore Rings chore entities. */
export function registerTileFeature(language: string): void {
  window.customCardFeatures = window.customCardFeatures ?? [];
  if (window.customCardFeatures.some((f) => f.type === FEATURE_TYPE)) return;
  window.customCardFeatures.push({
    type: FEATURE_TYPE,
    name: t(language, "card.tile_feature"),
    configurable: false,
    // (stateObj) on older frontends, (hass, context) on newer ones.
    supported: (...args: unknown[]) => {
      const [first, second] = args as [Record<string, unknown> | undefined, { entity_id?: string } | undefined];
      if (second?.entity_id) {
        const hass = first as unknown as HomeAssistant;
        return isChoreEntity(second.entity_id, hass.states?.[second.entity_id]?.attributes);
      }
      const stateObj = first as StateObj | undefined;
      return stateObj ? isChoreEntity(stateObj.entity_id, stateObj.attributes) : false;
    },
  });
}

/** Chore entities carry a chore_id attribute (the status sensor does). */
function isChoreEntity(entityId: string, attributes?: Record<string, unknown>): boolean {
  return entityId.startsWith("sensor.") && typeof attributes?.chore_id === "string";
}
