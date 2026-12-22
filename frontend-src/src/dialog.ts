/**
 * <chore-rings-dialog>: details of one chore (history chart, notes, complete,
 * snooze, skip, undo, pause, edit, delete) or the create form. Uses a native
 * <dialog> so it sits above the dashboard without leaving the card.
 */

import { LitElement, css, html, nothing, svg } from "lit";
import { property, query, state } from "lit/decorators.js";

import { callChore, complete, skip, snoozeUntil, undo } from "./actions";
import { defineElement } from "./define";
import "./form";
import {
  intervalsInDays,
  liveProgress,
  liveStatus,
  overdueBadge,
  plannedDays,
  relativeTime,
  snoozePresets,
  fromLocalInput,
  usageText,
} from "./logic";
import { t, uiLanguage } from "./localize";
import "./ring";
import type { AnimationMode, Chore, Completion, HomeAssistant } from "./types";

export type DialogMode = "details" | "edit" | "create";

export function personName(hass: HomeAssistant | undefined, id: string | null): string | null {
  if (!id) return null;
  const name = hass?.states[id]?.attributes.friendly_name;
  return typeof name === "string" ? name : id;
}

@defineElement("chore-rings-dialog")
export class ChoreRingsDialog extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ attribute: false }) chore?: Chore;
  @property({ type: Number }) now = Date.now();
  @property() animations: AnimationMode = "full";
  @property() mode: DialogMode = "details";
  @state() private _history?: Completion[];
  @state() private _snoozing = false;
  @state() private _confirmDelete = false;
  @state() private _moreActions = false;
  @state() private _customSnooze = "";
  @query("dialog") private _dialog?: HTMLDialogElement;
  /** Whether the current press started on the backdrop. */
  private _pressOnBackdrop = false;

  private get _lang(): string {
    return uiLanguage(this.hass);
  }

  async open(mode: DialogMode): Promise<void> {
    this.mode = mode;
    this._snoozing = false;
    this._confirmDelete = false;
    this._moreActions = false;
    this._history = undefined;
    await this.updateComplete;
    if (!this._dialog?.open) this._dialog?.showModal();
    if (mode === "details") void this._loadHistory();
  }

  close(): void {
    this._dialog?.close();
  }

  private async _loadHistory(): Promise<void> {
    if (!this.hass || !this.chore) return;
    const id = this.chore.chore_id;
    let items: Completion[] = [];
    try {
      const result = await this.hass.callWS<{ completions: Completion[] }>({
        type: "chore_rings/history",
        chore_id: id,
      });
      items = result.completions;
    } catch {
      // Shown as no history.
    }
    // The dialog may show another chore by the time the answer arrives.
    if (this.chore?.chore_id === id) this._history = items;
  }

  protected updated(changed: Map<string, unknown>): void {
    // A completion or undo elsewhere changes last_completed: reload history.
    const previous = changed.get("chore") as Chore | undefined;
    if (
      this._dialog?.open &&
      this.mode === "details" &&
      previous &&
      this.chore &&
      previous.last_completed !== this.chore.last_completed
    ) {
      void this._loadHistory();
    }
  }

  private async _run(action: Promise<boolean>, close = false): Promise<void> {
    if ((await action) && close) this.close();
  }

  private async _submit(ev: CustomEvent<Record<string, unknown>>): Promise<void> {
    if (!this.hass) return;
    if (this.mode === "create") {
      await this._run(callChore(this, this.hass, "create_chore", ev.detail), true);
    } else if (this.chore) {
      const ok = await callChore(this, this.hass, "update_chore", { chore_id: this.chore.chore_id, ...ev.detail });
      if (ok) this.mode = "details";
    }
  }

  protected render() {
    return html`<dialog
      aria-labelledby="dialog-title"
      @close=${() => this.dispatchEvent(new CustomEvent("chore-rings-dialog-closed", { bubbles: true, composed: true }))}
      @pointerdown=${(ev: Event) => (this._pressOnBackdrop = ev.target === this._dialog)}
      @click=${this._backdropClick}
    >
      <div class="content">${this._renderContent()}</div>
    </dialog>`;
  }

  /**
   * Close on a click on the backdrop, but only when the press started there
   * too. On a touch screen the click from the tap that opened the dialog
   * arrives after it opened, on the backdrop, and must not close it again.
   */
  private _backdropClick(ev: Event): void {
    const onBackdrop = ev.target === this._dialog && this._pressOnBackdrop;
    this._pressOnBackdrop = false;
    if (onBackdrop) this.close();
  }

  private _renderContent() {
    const l = (key: string) => t(this._lang, key);
    if (this.mode === "create") {
      return html`<h2 id="dialog-title">${l("action.create")}</h2>
        <chore-rings-form .hass=${this.hass} @form-submit=${this._submit} @form-cancel=${this.close}></chore-rings-form>`;
    }
    const chore = this.chore;
    if (!chore) return html`<p>${l("info.unknown_chore")}</p>`;
    if (this.mode === "edit") {
      return html`<h2 id="dialog-title">${l("action.edit")}: ${chore.name}</h2>
        <chore-rings-form
          .hass=${this.hass}
          .chore=${chore}
          @form-submit=${this._submit}
          @form-cancel=${() => (this.mode = "details")}
        ></chore-rings-form>`;
    }
    return this._renderDetails(chore, l);
  }

  private _renderDetails(chore: Chore, l: (key: string) => string) {
    const hass = this.hass!;
    const status = liveStatus(chore, this.now);
    const progress = liveProgress(chore, this.now);
    const by = personName(hass, chore.last_completed_by);
    const canUndo = chore.undo_until !== null && Date.parse(chore.undo_until) > this.now;
    const repeating = chore.type === "interval" && chore.repeats;
    const paused = chore.paused;
    return html`
      <header>
        <chore-rings-ring
          .progress=${progress}
          .status=${status}
          .emoji=${chore.emoji}
          .icon=${chore.icon}
          .badge=${overdueBadge(chore, this.now)}
          .size=${88}
          .animations=${this.animations}
          .label=${chore.name}
          @ring-complete=${() => complete(this, hass, chore.chore_id)}
        ></chore-rings-ring>
        <div>
          <h2 id="dialog-title">${chore.name}</h2>
          <div class="status ${status}">${l(`status.${status}`)}</div>
        </div>
        <button class="icon" aria-label=${l("action.close")} @click=${this.close}>✕</button>
      </header>
      <dl>
        ${status !== "done" && chore.next_due
          ? html`<dt>${l("info.next_due")}</dt>
              <dd>${relativeTime(chore.next_due, this.now, this._lang)} · ${new Date(chore.next_due).toLocaleString(this._lang, { dateStyle: "medium", timeStyle: "short" })}${chore.marked_due_reason === "action" ? html` · ${l("info.marked_due")}` : nothing}</dd>`
          : nothing}
        ${chore.usage_limit != null && status !== "done"
          ? html`<dt>${l("info.usage")}</dt>
              <dd class="usage">
                ${usageText(chore, this._lang)} · ${Math.round(chore.usage_progress ?? 0)}%${chore.usage_available === false
                  ? html` · <span class="warn">${l("info.usage_unavailable")}</span>`
                  : nothing}
              </dd>`
          : nothing}
        <dt>${l("info.last_done")}</dt>
        <dd>
          ${chore.last_completed
            ? html`${relativeTime(chore.last_completed, this.now, this._lang)}${by ? html` ${l("info.by")} ${by}` : nothing}`
            : l("info.never")}
        </dd>
        <dt>${l("info.streak")}</dt>
        <dd>${chore.streak}</dd>
        ${chore.assignees.length ? this._renderAssignee(chore, l) : nothing}
      </dl>
      ${chore.notes ? html`<p class="notes">${chore.notes}</p>` : nothing}
      <div class="actions">
        ${canUndo
          ? html`<button class="primary" @click=${() => this._run(undo(this, hass, chore.chore_id))}>${l("action.undo")}</button>`
          : nothing}
        ${status !== "done" && !canUndo
          ? html`<button class="primary" @click=${() => this._run(complete(this, hass, chore.chore_id))}>
              ${l("action.complete")}
            </button>`
          : nothing}
        ${status !== "done" ? html`<button @click=${() => (this._snoozing = !this._snoozing)}>${l("action.snooze")}</button>` : nothing}
        <button @click=${() => (this.mode = "edit")}>${l("action.edit")}</button>
        <button
          class="more"
          aria-expanded=${this._moreActions ? "true" : "false"}
          aria-label=${l("action.more_actions")}
          title=${l("action.more_actions")}
          @click=${() => {
            this._moreActions = !this._moreActions;
            this._confirmDelete = false;
          }}
        >
          ⋯
        </button>
      </div>
      ${this._moreActions
        ? html`<div class="actions secondary">
            ${repeating ? html`<button @click=${() => this._run(skip(this, hass, chore.chore_id))}>${l("action.skip")}</button>` : nothing}
            <button
              @click=${() => this._run(callChore(this, hass, paused ? "resume" : "pause", { chore_id: chore.chore_id }))}
            >
              ${paused ? l("action.resume") : l("action.pause")}
            </button>
            ${this._confirmDelete
              ? html`<button
                  class="danger"
                  @click=${() => this._run(callChore(this, hass, "delete_chore", { chore_id: chore.chore_id }), true)}
                >
                  ${l("action.confirm_delete")}
                </button>`
              : html`<button class="danger-text" @click=${() => (this._confirmDelete = true)}>${l("action.delete")}</button>`}
          </div>`
        : nothing}
      ${this._snoozing ? this._renderSnooze(chore, l) : nothing}
      ${this._renderHistory(chore, l)}
    `;
  }

  /** Who is responsible now, with a picker to reassign. */
  private _renderAssignee(chore: Chore, l: (key: string) => string) {
    const hass = this.hass!;
    const reassign = (person: string) =>
      this._run(
        callChore(this, hass, "reassign", person ? { chore_id: chore.chore_id, person } : { chore_id: chore.chore_id }),
      );
    const label = chore.rotation === "none" ? "" : ` · ${l(`rotation.${chore.rotation}`)}`;
    return html`<dt>${l("info.assignee")}</dt>
      <dd>
        <select
          aria-label=${l("action.reassign")}
          @change=${(e: Event) => reassign((e.target as HTMLSelectElement).value)}
        >
          ${chore.rotation === "none"
            ? html`<option value="" ?selected=${!chore.assignee}>${l("info.every_assignee")}</option>`
            : nothing}
          ${chore.assignees.map(
            (p) => html`<option value=${p} ?selected=${chore.assignee === p}>${personName(hass, p)}</option>`,
          )}
        </select>
        <span class="hint">${label}</span>
      </dd>`;
  }

  private _renderSnooze(chore: Chore, l: (key: string) => string) {
    const hass = this.hass!;
    const pick = (until: Date) => {
      this._snoozing = false;
      void this._run(snoozeUntil(this, hass, chore.chore_id, until));
    };
    return html`<div class="snooze">
      ${snoozePresets(this.now).map(
        (p) => html`<button @click=${() => pick(p.until)}>${l(`snooze.${p.key}`)}</button>`,
      )}
      <label>
        ${l("field.snooze_until")}
        <input type="datetime-local" .value=${this._customSnooze} @input=${(e: Event) => (this._customSnooze = (e.target as HTMLInputElement).value)} />
      </label>
      <button
        ?disabled=${!this._customSnooze}
        @click=${() => {
          const iso = fromLocalInput(this._customSnooze);
          if (iso) pick(new Date(iso));
        }}
      >
        ${l("snooze.custom")}
      </button>
    </div>`;
  }

  private _renderHistory(chore: Chore, l: (key: string) => string) {
    if (this._history === undefined) return html`<h3>${l("info.history")}</h3><p class="hint">…</p>`;
    if (!this._history.length) return html`<h3>${l("info.history")}</h3><p class="hint">${l("info.no_history")}</p>`;
    const intervals = intervalsInDays(this._history.map((c) => c.completed_at)).slice(-20);
    const planned = plannedDays(chore);
    return html`<h3>${l("info.history")}</h3>
      ${intervals.length ? this._renderChart(intervals, planned, l) : nothing}
      <ul class="history">
        ${this._history.slice(0, 10).map(
          (c) => html`<li>
            <span>${new Date(c.completed_at).toLocaleString(this._lang, { dateStyle: "medium", timeStyle: "short" })}</span>
            <span class="hint">${personName(this.hass, c.completed_by) ?? ""}</span>
            ${c.was_overdue_by > 0 ? html`<span class="late">+${Math.ceil(c.was_overdue_by / 86400)}d</span>` : nothing}
            ${c.note ? html`<div class="hint">${c.note}</div>` : nothing}
          </li>`,
        )}
      </ul>`;
  }

  private _renderChart(intervals: number[], planned: number | null, l: (key: string) => string) {
    const max = Math.max(...intervals, planned ?? 0, 1);
    const w = 100 / intervals.length;
    const plannedY = planned ? 40 - (planned / max) * 36 : null;
    return html`<figure>
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" role="img" aria-label=${l("info.days_between")}>
        ${intervals.map((days, i) => {
          const h = (days / max) * 36;
          const late = planned !== null && days > planned * 1.05;
          return svg`<rect x=${i * w + w * 0.15} y=${40 - h} width=${w * 0.7} height=${h} rx="0.8" class=${late ? "late" : ""}>
            <title>${days.toFixed(1)}</title></rect>`;
        })}
        ${plannedY !== null ? svg`<line x1="0" x2="100" y1=${plannedY} y2=${plannedY}></line>` : nothing}
      </svg>
      <figcaption class="hint">
        ${l("info.days_between")}${planned ? html` (${l("info.planned")} ${planned.toFixed(planned < 2 ? 1 : 0)})` : nothing}
      </figcaption>
    </figure>`;
  }

  static styles = css`
    dialog {
      border: none;
      border-radius: var(--ha-card-border-radius, 16px);
      padding: 0;
      width: min(480px, calc(100vw - 32px));
      max-height: calc(100vh - 48px);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }
    dialog::backdrop {
      background: rgba(0, 0, 0, 0.4);
    }
    .content {
      padding: 20px;
    }
    header {
      display: flex;
      gap: 16px;
      align-items: center;
    }
    header > div {
      flex: 1;
    }
    h2 {
      margin: 0;
      font-size: 20px;
      font-weight: 500;
    }
    h3 {
      margin: 16px 0 8px;
      font-size: 15px;
      font-weight: 500;
    }
    .status {
      font-weight: 500;
      color: var(--chore-rings-on-track);
    }
    .status.due_soon {
      color: var(--chore-rings-due-soon);
    }
    .status.due {
      color: var(--chore-rings-due);
    }
    .status.overdue {
      color: var(--chore-rings-overdue);
    }
    .status.scheduled,
    .status.paused,
    .status.out_of_season,
    .status.snoozed,
    .status.done {
      color: var(--secondary-text-color);
    }
    .hint {
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    dl {
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 4px 12px;
      margin: 16px 0;
      font-size: 14px;
    }
    dt {
      color: var(--secondary-text-color);
    }
    dd {
      margin: 0;
    }
    .warn {
      color: var(--warning-color, #ffa600);
    }
    .notes {
      white-space: pre-wrap;
      font-size: 14px;
      padding: 8px 12px;
      border-radius: 8px;
      background: var(--secondary-background-color, #f5f5f5);
    }
    .actions,
    .snooze {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .snooze {
      margin-top: 8px;
      align-items: flex-end;
    }
    .snooze label {
      display: flex;
      flex-direction: column;
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    input {
      font: inherit;
      padding: 6px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
    }
    button {
      font: inherit;
      font-size: 14px;
      padding: 8px 14px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      color: var(--primary-text-color);
      background: var(--secondary-background-color, #eee);
    }
    button.primary {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
    }
    button.danger {
      background: var(--error-color, #db4437);
      color: #fff;
    }
    .actions.secondary {
      margin-top: 8px;
    }
    button.more {
      margin-left: auto;
      padding: 8px 12px;
    }
    button.danger-text {
      color: var(--error-color, #db4437);
    }
    button.icon {
      align-self: flex-start;
      background: none;
      padding: 4px 8px;
    }
    button:disabled {
      opacity: 0.5;
      cursor: default;
    }
    figure {
      margin: 0 0 8px;
    }
    svg {
      width: 100%;
      height: 64px;
    }
    rect {
      fill: var(--chore-rings-on-track);
    }
    rect.late {
      fill: var(--chore-rings-overdue);
    }
    line {
      stroke: var(--secondary-text-color);
      stroke-width: 0.4;
      stroke-dasharray: 2 1;
      vector-effect: non-scaling-stroke;
    }
    .history {
      list-style: none;
      margin: 0;
      padding: 0;
      font-size: 14px;
    }
    .history li {
      padding: 6px 0;
      border-bottom: 1px solid var(--divider-color, #eee);
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .history .late {
      color: var(--chore-rings-overdue);
      font-size: 12px;
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "chore-rings-dialog": ChoreRingsDialog;
  }
}
