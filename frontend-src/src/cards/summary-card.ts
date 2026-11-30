/**
 * chore-rings-summary-card: the household score ring with overdue, due today
 * and due soon counts. Each count is a chip that opens the chores behind it.
 */

import { css, html, nothing } from "lit";
import { state } from "lit/decorators.js";

import { ChoreCardBase } from "../base";
import { defineElement } from "../define";
import { bucket, relativeTime, sortChores } from "../logic";
import type { CardConfig, Chore, Status } from "../types";

type Bucket = "overdue" | "due_today" | "due_soon";
const BUCKETS: Bucket[] = ["overdue", "due_today", "due_soon"];
const CHIP_STATUS: Record<Bucket, Status> = { overdue: "overdue", due_today: "due", due_soon: "due_soon" };

@defineElement("chore-rings-summary-card")
export class ChoreRingsSummaryCard extends ChoreCardBase {
  @state() private _open?: Bucket;

  static getConfigElement() {
    return document.createElement("chore-rings-summary-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return {};
  }

  getCardSize(): number {
    return this._open ? 5 : 2;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    const snapshot = this.snapshot!;
    const lists = Object.fromEntries(
      BUCKETS.map((key) => [key, sortChores(bucket(snapshot.chores, key, this.now), "urgency", this.now)]),
    ) as Record<Bucket, Chore[]>;
    const open = this._open && lists[this._open].length ? this._open : undefined;
    const score = snapshot.summary.score;
    const scoreStatus: Status = score >= 80 ? "on_track" : score >= 50 ? "due_soon" : "overdue";
    return html`<ha-card>
      <div class="top">
        <chore-rings-ring
          .progress=${score}
          .status=${scoreStatus}
          .size=${this.config.ring_size ?? 72}
          .animations=${this.animations}
          .interactive=${false}
          .tappable=${false}
          .label=${`${this.l("summary.score")}: ${score}%`}
        ></chore-rings-ring>
        <div class="score">
          <div class="value">${score}<span>%</span></div>
          <div class="sub">${this.config.title ?? this.l("summary.score")}</div>
        </div>
        <div class="chips" role="group">
          ${BUCKETS.map(
            (key) => html`<button
              class="chip ${CHIP_STATUS[key]} ${open === key ? "on" : ""}"
              aria-expanded=${open === key ? "true" : "false"}
              ?disabled=${!lists[key].length}
              @click=${() => (this._open = open === key ? undefined : key)}
            >
              <b>${lists[key].length}</b> ${this.l(`summary.${key}`)}
            </button>`,
          )}
        </div>
      </div>
      ${snapshot.household_paused ? html`<div class="banner">${this.l("info.vacation")}</div>` : nothing}
      ${open
        ? html`<div class="list">
            ${lists[open].map(
              (chore, index) => html`<div class="row" @click=${(ev: Event) => this._details(ev, chore)}>
                ${this.renderRing(chore, 36, index)}
                <div class="text">
                  <div class="name-line">${chore.name}</div>
                  <div class="sub">${relativeTime(chore.next_due, this.now, this.uiLang)}</div>
                </div>
              </div>`,
            )}
          </div>`
        : nothing}
      ${this.renderDialog()}
    </ha-card>`;
  }

  private _details(ev: Event, chore: Chore): void {
    if ((ev.target as HTMLElement).closest("chore-rings-ring, chore-rings-menu")) return;
    this.openDialog("details", chore.chore_id);
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      .top {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px 16px;
        padding: 16px;
      }
      .score .value {
        font-size: 32px;
        font-weight: 500;
        line-height: 1;
      }
      .score .value span {
        font-size: 16px;
        color: var(--secondary-text-color);
      }
      .score .sub {
        text-align: left;
      }
      .chips {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-left: auto;
      }
      .chip {
        font: inherit;
        font-size: 14px;
        padding: 6px 12px;
        border-radius: 16px;
        border: 1px solid var(--divider-color, #e0e0e0);
        background: none;
        color: var(--primary-text-color);
        cursor: pointer;
        transition: background-color 200ms ease, opacity 200ms ease;
      }
      .chip b {
        font-weight: 600;
      }
      .chip.overdue b {
        color: var(--chore-rings-overdue);
      }
      .chip.due b {
        color: var(--chore-rings-due);
      }
      .chip.due_soon b {
        color: var(--chore-rings-due-soon);
      }
      .chip.on {
        background: var(--secondary-background-color, #f5f5f5);
      }
      .chip:disabled {
        opacity: 0.5;
        cursor: default;
      }
      .banner {
        margin: 0 16px 12px;
        font-size: 13px;
        color: var(--secondary-text-color);
      }
      .list {
        padding: 0 0 12px;
        border-top: 1px solid var(--divider-color, #e0e0e0);
      }
      .row {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 6px 16px;
        cursor: pointer;
      }
      .text {
        min-width: 0;
        flex: 1;
      }
      .name-line {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .sub {
        text-align: left;
      }
      .menu {
        left: 0;
      }
      @media (prefers-reduced-motion: reduce) {
        .chip {
          transition: none;
        }
      }
    `,
  ];
}
