/**
 * Shared behaviour for every Chore Rings card: the chore subscription, the
 * 30 s clock (paused off screen and in hidden tabs), the Undo toast after a
 * completion, the details dialog and colour overrides.
 */

import { LitElement, css, html, nothing, type PropertyValues } from "lit";
import { property, query, state } from "lit/decorators.js";

import { complete, toast, undo } from "./actions";
import "./dialog";
import type { ChoreRingsDialog, DialogMode } from "./dialog";
import { doneMessage, dueText, liveProgress, liveStatus, overdueBadge } from "./logic";
import { t, uiLanguage } from "./localize";
import { resolveAnimations } from "./ring";
import "./ring";
import { subscribeChores } from "./store";
import { ringColors } from "./styles";
import type { AnimationMode, CardConfig, Chore, HomeAssistant, Snapshot } from "./types";

const TICK_MS = 30_000;
/** How long the toast after a completion offers Undo. */
const UNDO_TOAST_MS = 8_000;

export abstract class ChoreCardBase extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @state() protected config!: CardConfig;
  @state() protected snapshot?: Snapshot;
  @state() protected error?: string;
  @state() protected now = Date.now();
  @state() protected dialogChore?: string;
  @query("chore-rings-dialog") protected dialog?: ChoreRingsDialog;

  private _unsub?: () => void;
  private _timer?: number;
  private _visible = true;
  private _observer?: IntersectionObserver;
  private _onVisibility = () => this._syncClock();

  setConfig(config: CardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    this.config = { ...config };
  }

  protected get uiLang(): string {
    return uiLanguage(this.hass);
  }

  protected l(key: string): string {
    return t(this.uiLang, key);
  }

  protected get animations(): AnimationMode {
    return resolveAnimations(this.config?.animations);
  }

  connectedCallback(): void {
    super.connectedCallback();
    document.addEventListener("visibilitychange", this._onVisibility);
    if ("IntersectionObserver" in window) {
      this._observer = new IntersectionObserver((entries) => {
        this._visible = entries.some((e) => e.isIntersecting);
        this._syncClock();
      });
      this._observer.observe(this);
    }
    this._subscribe();
    this._syncClock();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    document.removeEventListener("visibilitychange", this._onVisibility);
    this._observer?.disconnect();
    this._unsub?.();
    this._unsub = undefined;
    window.clearInterval(this._timer);
    this._timer = undefined;
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    if (changed.has("hass")) this._subscribe();
  }

  protected updated(): void {
    const colors = this.config?.colors ?? {};
    for (const key of ["on_track", "due_soon", "due", "overdue"] as const) {
      const value = colors[key];
      const name = `--chore-rings-${key.replace("_", "-")}`;
      if (value) this.style.setProperty(name, value);
      else this.style.removeProperty(name);
    }
  }

  private _subscribe(): void {
    if (this._unsub || !this.hass || !this.isConnected) return;
    this._unsub = subscribeChores(this.hass, (snapshot, error) => {
      this.snapshot = snapshot;
      this.error = error;
      this.now = Date.now();
    });
  }

  /** Run the 30 s clock only while the card is on screen and the tab visible. */
  private _syncClock(): void {
    const run = this._visible && !document.hidden && this.isConnected;
    if (run && this._timer === undefined) {
      this.now = Date.now();
      this._timer = window.setInterval(() => (this.now = Date.now()), TICK_MS);
    } else if (!run && this._timer !== undefined) {
      window.clearInterval(this._timer);
      this._timer = undefined;
    }
  }

  protected chore(id: string | undefined): Chore | undefined {
    return id ? this.snapshot?.chores.find((c) => c.chore_id === id) : undefined;
  }

  // --- interactions ----------------------------------------------------

  protected async completeChore(chore: Chore): Promise<void> {
    if (!this.hass) return;
    const id = chore.chore_id;
    if (!(await complete(this, this.hass, id))) return;
    // The update with the new due date normally arrives before the action
    // returns; if it hasn't, leave the date out rather than show the old one.
    const after = this.chore(id);
    const updated = after && after.last_completed !== chore.last_completed;
    const message = doneMessage(updated ? after : { ...chore, next_due: null }, Date.now(), this.uiLang);
    toast(this, message, {
      id: `chore-rings-done-${id}`,
      duration: UNDO_TOAST_MS,
      dismissable: true,
      action: { text: this.l("action.undo"), action: () => void undo(this, this.hass!, id) },
    });
  }

  protected async openDialog(mode: DialogMode, choreId?: string): Promise<void> {
    this.dialogChore = choreId;
    await this.updateComplete;
    await this.dialog?.open(mode);
  }

  /** Open a chore's details from its row; the ring in it handles its own presses. */
  private _rowClick(ev: Event, chore: Chore): void {
    if ((ev.target as HTMLElement).closest("chore-rings-ring")) return;
    void this.openDialog("details", chore.chore_id);
  }

  protected areaName(area: string | null): string {
    return area ? (this.hass?.areas?.[area]?.name ?? area) : this.l("info.no_area");
  }

  // --- rendering helpers -----------------------------------------------

  /** A chore's ring; `badge: false` leaves off the "+3d" badge. */
  protected renderRing(chore: Chore, size: number, index = 0, badge = true) {
    const status = liveStatus(chore, this.now);
    return html`<div class="ring-wrap">
      <chore-rings-ring
        .progress=${liveProgress(chore, this.now)}
        .status=${status}
        .emoji=${chore.emoji}
        .icon=${chore.icon ?? (chore.emoji ? null : "mdi:broom")}
        .badge=${badge ? overdueBadge(chore, this.now) : null}
        .size=${size}
        .index=${index}
        .animations=${this.animations}
        .holdTime=${this.config.hold_time ?? 500}
        .pulse=${Boolean(this.config.overdue_pulse)}
        .label=${`${chore.name}: ${this.l(`status.${status}`)}`}
        .interactive=${status !== "done"}
        .hint=${status !== "done" ? `${chore.name}: ${this.l("info.ring_tip")}` : chore.name}
        @ring-complete=${() => this.completeChore(chore)}
        @ring-tap=${() => this.openDialog("details", chore.chore_id)}
      ></chore-rings-ring>
    </div>`;
  }

  /**
   * A ring with the chore's name and when it's due under it: one tile of the
   * grid card, and of the panel's rings view.
   */
  protected renderTile(chore: Chore, size: number, index: number, options: { labels?: boolean; compact?: boolean } = {}) {
    const status = liveStatus(chore, this.now);
    const idle = ["scheduled", "paused", "out_of_season", "done"].includes(status);
    return html`<div class="tile">
      ${this.renderRing(chore, size, index)}
      ${options.labels === false
        ? nothing
        : html`<div class="name">${chore.name}</div>
            ${options.compact
              ? nothing
              : html`<div class="sub">${idle ? this.l(`status.${status}`) : dueText(chore, this.now, this.uiLang)}</div>`}`}
    </div>`;
  }

  /** Tiles in a responsive grid sized to the ring. */
  protected renderTiles(chores: Chore[], size: number, start = 0, options: { labels?: boolean; compact?: boolean } = {}) {
    return html`<div class="grid ${options.compact ? "compact" : ""}" style="--ring-size:${size}px">
      ${chores.map((chore, i) => this.renderTile(chore, size, start + i, options))}
    </div>`;
  }

  /** One row of a list: a small ring, the name and a line under it; tap opens details. */
  protected renderRow(chore: Chore, size: number, index: number, sub: unknown, end: unknown = nothing) {
    return html`<div class="row" @click=${(ev: Event) => this._rowClick(ev, chore)}>
      ${this.renderRing(chore, size, index)}
      <div class="text">
        <div class="name-line">${chore.name}</div>
        <div class="sub">${sub}</div>
      </div>
      ${end}
    </div>`;
  }

  /** The card's title and "add chore" button, when either is on. */
  protected renderHeader() {
    if (!this.config.title && !this.config.show_add) return nothing;
    return html`<div class="card-header">
      <span>${this.config.title ?? ""}</span>
      ${this.config.show_add
        ? html`<button class="add" aria-label=${this.l("action.create")} @click=${() => this.openDialog("create")}>+</button>`
        : nothing}
    </div>`;
  }

  protected renderDialog() {
    return html`<chore-rings-dialog
      .hass=${this.hass}
      .chore=${this.chore(this.dialogChore)}
      .now=${this.now}
      .animations=${this.animations}
      @chore-rings-dialog-closed=${() => (this.dialogChore = undefined)}
    ></chore-rings-dialog>`;
  }

  /**
   * The message when a card has nothing to show. With no chores at all, it
   * invites the user to add the first one instead.
   */
  protected renderEmpty(filtered: string = this.config.hide_on_track ? "info.all_done" : "info.no_chores") {
    if (this.snapshot && !this.snapshot.chores.length) {
      return html`<div class="empty">
        <p>${this.l("info.first_chore")}</p>
        <button class="first" @click=${() => this.openDialog("create")}>${this.l("action.create")}</button>
      </div>`;
    }
    return html`<div class="empty">${this.l(filtered)}</div>`;
  }

  /** Placeholder while loading, or when the integration isn't set up. */
  protected renderState() {
    if (this.error) return html`<div class="empty">${this.l("info.not_set_up")}</div>`;
    if (!this.snapshot) return html`<div class="empty">${this.l("info.loading")}</div>`;
    return null;
  }

  static baseStyles = [ringColors, css`
    ha-card {
      overflow: visible;
    }
    .card-header {
      padding: 16px 16px 0;
      font-size: 20px;
      font-weight: 500;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .ring-wrap {
      position: relative;
      display: inline-flex;
      justify-content: center;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
      text-align: center;
    }
    .empty p {
      margin: 0 0 12px;
    }
    .first {
      font: inherit;
      padding: 8px 16px;
      border: none;
      border-radius: 8px;
      cursor: pointer;
      color: var(--text-primary-color, #fff);
      background: var(--primary-color, #03a9f4);
    }
    .add {
      font: inherit;
      border: none;
      border-radius: 50%;
      width: 36px;
      height: 36px;
      font-size: 22px;
      line-height: 1;
      cursor: pointer;
      color: var(--text-primary-color, #fff);
      background: var(--primary-color, #03a9f4);
    }
    .name {
      font-size: 14px;
      line-height: 1.2;
      text-align: center;
      overflow-wrap: anywhere;
    }
    .sub {
      font-size: 12px;
      color: var(--secondary-text-color);
      text-align: center;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(calc(var(--ring-size) + 24px), 1fr));
      gap: 16px 8px;
    }
    .grid.compact {
      gap: 8px 4px;
    }
    .tile {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      min-width: 0;
    }
  `];
}
