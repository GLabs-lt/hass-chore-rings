/**
 * chore-rings-card: one chore with a big ring, emoji, next due and who did it
 * last. With `compact: true` it is one short row instead: a small ring, the
 * name and a one-line status.
 */

import { css, html, nothing } from "lit";

import { ChoreCardBase } from "../base";
import { defineElement } from "../define";
import { personName } from "../dialog";
import { liveStatus, relativeTime, dueText, statusLine } from "../logic";
import type { CardConfig, Chore } from "../types";

/** Ring size of the compact layout: one 56 px row of a sections view. */
export const COMPACT_RING = 40;

@defineElement("chore-rings-card")
export class ChoreRingsCard extends ChoreCardBase {
  static getConfigElement() {
    return document.createElement("chore-rings-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return { chore_id: "" };
  }

  getCardSize(): number {
    if (this.config?.compact) return this.config.title ? 2 : 1;
    return 4;
  }

  getGridOptions() {
    if (this.config?.compact) return { columns: 6, rows: this.config.title ? 2 : 1, min_columns: 3, min_rows: 1 };
    return { columns: 6, rows: 4, min_columns: 3, min_rows: 2 };
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    if (!this.config.chore_id) return html`<ha-card><div class="empty">${this.l("info.choose_chore")}</div></ha-card>`;
    const chore = this.chore(this.config.chore_id);
    if (!chore) return html`<ha-card><div class="empty">${this.l("info.unknown_chore")}</div></ha-card>`;
    if (this.config.compact) return this._compact(chore);
    const status = liveStatus(chore, this.now);
    const by = personName(this.hass, chore.last_completed_by);
    return html`<ha-card>
      ${this.config.title ? html`<div class="card-header">${this.config.title}</div>` : nothing}
      <div class="body">
        ${this.renderRing(chore, this.config.ring_size ?? 140)}
        ${this.config.show_labels === false ? nothing : html`<div class="title">${chore.name}</div>`}
        <div class="status ${status}">${this.l(`status.${status}`)}</div>
        ${status !== "done"
          ? html`<div class="sub">${this.l(chore.next_due ? "info.next_due" : "info.usage")}: ${dueText(chore, this.now, this.uiLang)}</div>`
          : nothing}
        <div class="sub">
          ${this.l("info.last_done")}:
          ${chore.last_completed
            ? html`${relativeTime(chore.last_completed, this.now, this.uiLang)}${by ? ` ${this.l("info.by")} ${by}` : ""}`
            : this.l("info.never")}
        </div>
      </div>
      ${this.renderDialog()}
    </ha-card>`;
  }

  /** One row: a small ring (hold to complete), then the name and status; tap opens details. */
  private _compact(chore: Chore) {
    const status = liveStatus(chore, this.now);
    return html`<ha-card class="compact">
      ${this.config.title ? html`<div class="card-header">${this.config.title}</div>` : nothing}
      <div class="row">
        ${this.renderRing(chore, this.config.ring_size ?? COMPACT_RING, 0, false)}
        <div class="text" @click=${() => this.openDialog("details", chore.chore_id)}>
          ${this.config.show_labels === false ? nothing : html`<div class="name">${chore.name}</div>`}
          <div class="status ${status}">${statusLine(chore, this.now, this.uiLang)}</div>
        </div>
      </div>
      ${this.renderDialog()}
    </ha-card>`;
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      .body {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
        padding: 16px;
      }
      .title {
        margin-top: 8px;
        font-size: 18px;
        font-weight: 500;
        text-align: center;
      }
      .status {
        font-size: 14px;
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
      ha-card.compact {
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: center;
      }
      .compact .card-header {
        padding: 8px 12px 0;
        font-size: 16px;
      }
      .row {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px 12px;
        min-width: 0;
      }
      .row .menu {
        left: 0;
      }
      .row .text {
        flex: 1;
        min-width: 0;
        cursor: pointer;
      }
      .row .name {
        font-size: 14px;
        font-weight: 500;
        text-align: left;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .row .status {
        font-size: 12px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .status.scheduled,
      .status.paused,
      .status.out_of_season,
      .status.snoozed,
      .status.done {
        color: var(--secondary-text-color);
      }
    `,
  ];
}
