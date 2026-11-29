/**
 * chore-rings-agenda-card: chores grouped Overdue / Today / This week / Later,
 * with small rings. Swipe right to complete (with the Undo menu), left to
 * snooze by the chore's default duration.
 */

import { css, html, nothing } from "lit";
import { state } from "lit/decorators.js";

import { ChoreCardBase } from "../base";
import { defineElement } from "../define";
import { agendaGroups, filterChores, liveStatus, relativeTime, type AgendaGroup } from "../logic";
import type { CardConfig, Chore } from "../types";

const SWIPE_PX = 80;
const GROUPS: AgendaGroup[] = ["overdue", "today", "week", "later"];

@defineElement("chore-rings-agenda-card")
export class ChoreRingsAgendaCard extends ChoreCardBase {
  @state() private _drag?: { id: string; x0: number; y0: number; dx: number; locked: boolean };

  static getConfigElement() {
    return document.createElement("chore-rings-agenda-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return { show_add: true };
  }

  getCardSize(): number {
    return Math.max(3, (this.snapshot?.chores.length ?? 4) + 1);
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4 };
  }

  private _down(ev: PointerEvent, chore: Chore): void {
    if (ev.pointerType === "mouse" && ev.button !== 0) return;
    if ((ev.target as HTMLElement).closest("chore-rings-ring, chore-rings-menu")) return;
    this._drag = { id: chore.chore_id, x0: ev.clientX, y0: ev.clientY, dx: 0, locked: false };
  }

  private _move(ev: PointerEvent): void {
    const drag = this._drag;
    if (!drag) return;
    const dx = ev.clientX - drag.x0;
    const dy = ev.clientY - drag.y0;
    if (!drag.locked) {
      if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) {
        this._drag = undefined; // vertical scroll wins
        return;
      }
      if (Math.abs(dx) > 12) {
        drag.locked = true;
        (ev.currentTarget as Element).setPointerCapture?.(ev.pointerId);
      }
    }
    this._drag = { ...drag, dx };
  }

  private async _up(chore: Chore): Promise<void> {
    const drag = this._drag;
    this._drag = undefined;
    if (!drag || drag.id !== chore.chore_id) return;
    if (!drag.locked) {
      this.openDialog("details", chore.chore_id);
      return;
    }
    if (drag.dx >= SWIPE_PX && liveStatus(chore, this.now) !== "done") {
      window.dispatchEvent(new CustomEvent("haptic", { detail: "success" }));
      await this.completeChore(chore);
    } else if (drag.dx <= -SWIPE_PX) {
      window.dispatchEvent(new CustomEvent("haptic", { detail: "light" }));
      await this.snoozeDefault(chore);
    }
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    const chores = filterChores(this.snapshot!.chores, this.config, this.now);
    const groups = agendaGroups(chores, this.now);
    const size = this.config.ring_size ?? 40;
    let index = 0;
    return html`<ha-card>
      ${this.config.title || this.config.show_add
        ? html`<div class="card-header">
            <span>${this.config.title ?? ""}</span>
            ${this.config.show_add
              ? html`<button class="add" aria-label=${this.l("action.create")} @click=${() => this.openDialog("create")}>+</button>`
              : nothing}
          </div>`
        : nothing}
      <div class="content">
        ${chores.length
          ? GROUPS.filter((g) => groups[g].length).map(
              (group) => html`<section>
                <h3 class=${group}>${this.l(`agenda.${group}`)}</h3>
                ${groups[group].map((chore) => this._row(chore, size, index++))}
              </section>`,
            )
          : this.renderEmpty()}
      </div>
      ${this.renderDialog()}
    </ha-card>`;
  }

  private _row(chore: Chore, size: number, index: number) {
    const status = liveStatus(chore, this.now);
    const dx = this._drag?.id === chore.chore_id && this._drag.locked ? this._drag.dx : 0;
    const action = dx > 0 ? "done" : dx < 0 ? "snooze" : "";
    const armed = Math.abs(dx) >= SWIPE_PX;
    const menuOpen = this.menuFor === chore.chore_id;
    return html`<div class="row-wrap ${action} ${armed ? "armed" : ""} ${menuOpen ? "menu-open" : ""}">
      <div class="under">
        <span>${this.l("action.complete")}</span><span>${this.l("action.snooze")}</span>
      </div>
      <div
        class="row ${this.config.compact ? "compact" : ""}"
        style="transform:translateX(${dx}px);${dx ? "transition:none" : ""}"
        @pointerdown=${(ev: PointerEvent) => this._down(ev, chore)}
        @pointermove=${this._move}
        @pointerup=${() => this._up(chore)}
        @pointercancel=${() => (this._drag = undefined)}
      >
        ${this.renderRing(chore, size, index)}
        <div class="text">
          <div class="title">${chore.name}</div>
          <div class="sub">
            ${status === "scheduled" || status === "paused" || status === "out_of_season" || status === "snoozed"
              ? this.l(`status.${status}`)
              : relativeTime(chore.next_due, this.now, this.uiLang)}
          </div>
        </div>
      </div>
    </div>`;
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      .content {
        padding: 4px 0 12px;
      }
      h3 {
        margin: 12px 16px 4px;
        font-size: 13px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--secondary-text-color);
      }
      h3.overdue {
        color: var(--chore-rings-overdue);
      }
      .row-wrap {
        position: relative;
        overflow: visible;
      }
      /* Each row is its own stacking context (it moves with transform), so
         lift the one showing the mini menu above the rows below it. */
      .row-wrap.menu-open {
        z-index: 1;
      }
      .under {
        position: absolute;
        inset: 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0 16px;
        font-size: 13px;
        font-weight: 500;
        color: var(--text-primary-color, #fff);
        opacity: 0;
        transition: opacity 150ms ease;
      }
      .row-wrap.done .under,
      .row-wrap.snooze .under {
        opacity: 0.6;
      }
      .row-wrap.armed .under {
        opacity: 1;
      }
      .row-wrap.done .under {
        background: var(--chore-rings-on-track);
      }
      .row-wrap.snooze .under {
        background: var(--chore-rings-due-soon);
        justify-content: flex-end;
      }
      .row-wrap.done .under span:last-child,
      .row-wrap.snooze .under span:first-child {
        display: none;
      }
      .row {
        position: relative;
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 6px 16px;
        background: var(--card-background-color, var(--ha-card-background, #fff));
        cursor: pointer;
        touch-action: pan-y;
        user-select: none;
        transition: transform 200ms ease;
      }
      .row.compact {
        padding: 2px 16px;
      }
      .text {
        min-width: 0;
        flex: 1;
      }
      .title {
        font-size: 15px;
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
        .row {
          transition: none;
        }
      }
    `,
  ];
}
