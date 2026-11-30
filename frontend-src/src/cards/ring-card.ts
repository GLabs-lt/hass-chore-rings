/** chore-rings-card: one chore with a big ring, emoji, next due and who did it last. */

import { css, html, nothing } from "lit";

import { ChoreCardBase } from "../base";
import { defineElement } from "../define";
import { personName } from "../dialog";
import { liveStatus, relativeTime, dueText } from "../logic";
import type { CardConfig } from "../types";

@defineElement("chore-rings-card")
export class ChoreRingsCard extends ChoreCardBase {
  static getConfigElement() {
    return document.createElement("chore-rings-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return { chore_id: "" };
  }

  getCardSize(): number {
    return 4;
  }

  getGridOptions() {
    return { columns: 6, rows: 4, min_columns: 3, min_rows: 2 };
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    if (!this.config.chore_id) return html`<ha-card><div class="empty">${this.l("info.choose_chore")}</div></ha-card>`;
    const chore = this.chore(this.config.chore_id);
    if (!chore) return html`<ha-card><div class="empty">${this.l("info.unknown_chore")}</div></ha-card>`;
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
