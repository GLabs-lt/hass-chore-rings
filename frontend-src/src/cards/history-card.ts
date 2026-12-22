/**
 * chore-rings-history-card: a timeline of recent completions with who did
 * what and when, grouped by day. Optionally one chore or one person.
 */

import { css, html, nothing, type PropertyValues } from "lit";
import { state } from "lit/decorators.js";

import { defineElement } from "../define";
import { personName } from "../dialog";
import { groupByDay, relativeTime } from "../logic";
import { ChoreCardBase } from "../base";
import type { CardConfig, Completion } from "../types";

@defineElement("chore-rings-history-card")
export class ChoreRingsHistoryCard extends ChoreCardBase {
  @state() private _items?: Completion[];
  private _key = "";

  static getConfigElement() {
    return document.createElement("chore-rings-history-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return { limit: 20 };
  }

  getCardSize(): number {
    return 5;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4 };
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    super.willUpdate(changed);
    if (!this.hass || !this.snapshot) return;
    // Refetch when a completion is added or undone anywhere, or the config changes.
    const latest = this.snapshot.chores.map((c) => `${c.chore_id}:${c.last_completed}:${c.undo_until}`).join("|");
    const key = `${latest}#${this.config.chore_id}#${this.config.person_entity}#${this.config.limit}`;
    if (key !== this._key) {
      this._key = key;
      void this._fetch();
    }
  }

  private async _fetch(): Promise<void> {
    const message: Record<string, unknown> = { type: "chore_rings/history", limit: this.config.limit ?? 20 };
    if (this.config.chore_id) message.chore_id = this.config.chore_id;
    if (this.config.person_entity) message.person = this.config.person_entity;
    const key = this._key;
    let items: Completion[] = [];
    try {
      const result = await this.hass!.callWS<{ completions: Completion[] }>(message);
      items = result.completions;
    } catch {
      // Shown as no history.
    }
    // A newer request may have started meanwhile; its answer is the right one.
    if (this._key === key) this._items = items;
  }

  private _day(key: string): string {
    const [y, m, d] = key.split("-").map(Number);
    const day = new Date(y, m - 1, d);
    const today = new Date(this.now);
    today.setHours(0, 0, 0, 0);
    const diff = Math.round((today.getTime() - day.getTime()) / 86_400_000);
    if (diff === 0) return this.l("history.today");
    if (diff === 1) return this.l("history.yesterday");
    return day.toLocaleDateString(this.uiLang, { weekday: "long", month: "short", day: "numeric" });
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    const items = this._items;
    return html`<ha-card>
      ${this.config.title ? html`<div class="card-header"><span>${this.config.title}</span></div>` : nothing}
      <div class="content">
        ${items === undefined
          ? html`<div class="empty">${this.l("info.loading")}</div>`
          : items.length
            ? groupByDay(items).map(
                ([day, list]) => html`<section>
                  <h3>${this._day(day)}</h3>
                  <ol>
                    ${list.map((c) => this._item(c))}
                  </ol>
                </section>`,
              )
            : html`<div class="empty">${this.l("info.no_history")}</div>`}
      </div>
    </ha-card>`;
  }

  private _item(c: Completion) {
    const chore = this.chore(c.chore_id);
    const emoji = c.emoji ?? chore?.emoji;
    const name = c.name ?? chore?.name ?? c.chore_id;
    const who = personName(this.hass, c.completed_by) ?? this.l("history.someone");
    const time = new Date(c.completed_at).toLocaleTimeString(this.uiLang, { hour: "2-digit", minute: "2-digit" });
    return html`<li>
      <span class="dot ${c.was_overdue_by > 0 ? "late" : ""}" aria-hidden="true"></span>
      <span class="emoji" aria-hidden="true">${emoji ?? "✓"}</span>
      <div class="text">
        <div><b>${who}</b> ${name}</div>
        <div class="sub" title=${relativeTime(c.completed_at, this.now, this.uiLang)}>
          ${time}${c.was_overdue_by > 0 ? html` · <span class="late">${this.l("history.late")}</span>` : nothing}
          ${c.note ? html` · ${c.note}` : nothing}
        </div>
      </div>
    </li>`;
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      .content {
        padding: 4px 16px 12px;
      }
      h3 {
        margin: 12px 0 4px;
        font-size: 13px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--secondary-text-color);
      }
      ol {
        list-style: none;
        margin: 0;
        padding: 0 0 0 6px;
        border-left: 2px solid var(--divider-color, #e0e0e0);
      }
      li {
        position: relative;
        display: flex;
        align-items: flex-start;
        gap: 8px;
        padding: 6px 0 6px 12px;
      }
      .dot {
        position: absolute;
        left: -6px;
        top: 12px;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        background: var(--chore-rings-on-track);
      }
      .dot.late {
        background: var(--chore-rings-overdue);
      }
      .emoji {
        width: 1.5em;
        text-align: center;
        overflow: hidden;
        white-space: nowrap;
      }
      .text {
        min-width: 0;
        flex: 1;
      }
      .sub {
        text-align: left;
      }
      .late {
        color: var(--chore-rings-overdue);
      }
    `,
  ];
}
