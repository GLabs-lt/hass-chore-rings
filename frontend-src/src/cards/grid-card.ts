/** chore-rings-grid-card: rings for a filtered set of chores, grouped by area. */

import { css, html, nothing } from "lit";
import { customElement } from "lit/decorators.js";

import { ChoreCardBase } from "../base";
import { filterChores, groupByArea, relativeTime, liveStatus } from "../logic";
import type { CardConfig, Chore } from "../types";

@customElement("chore-rings-grid-card")
export class ChoreRingsGridCard extends ChoreCardBase {
  static getConfigElement() {
    return document.createElement("chore-rings-grid-card-editor");
  }

  static getStubConfig(): Partial<CardConfig> {
    return { group_by_area: true, show_add: true };
  }

  getCardSize(): number {
    return Math.max(2, Math.ceil((this.snapshot?.chores.length ?? 4) / 4) * 2);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  private _areaName(area: string | null): string {
    if (!area) return this.l("info.no_area");
    return this.hass?.areas?.[area]?.name ?? area;
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    const chores = filterChores(this.snapshot!.chores, this.config, this.now);
    const size = this.config.ring_size ?? (this.config.compact ? 56 : 80);
    const grouped = this.config.group_by_area !== false;
    let index = 0;
    const tiles = (list: Chore[]) =>
      html`<div class="grid ${this.config.compact ? "compact" : ""}" style="--ring-size:${size}px">
        ${list.map((chore) => this._tile(chore, size, index++))}
      </div>`;
    const header =
      this.config.title || this.config.show_add
        ? html`<div class="card-header">
            <span>${this.config.title ?? ""}</span>
            ${this.config.show_add
              ? html`<button class="add" aria-label=${this.l("action.create")} @click=${() => this.openDialog("create")}>+</button>`
              : nothing}
          </div>`
        : nothing;
    let body;
    if (!chores.length) {
      body = html`<div class="empty">
        ${this.config.hide_on_track ? this.l("info.all_done") : this.l("info.no_chores")}
      </div>`;
    } else if (grouped) {
      body = [...groupByArea(chores)].map(
        ([area, list]) => html`<section>
          <h3>${this._areaName(area)}</h3>
          ${tiles(list)}
        </section>`,
      );
    } else {
      body = tiles(chores);
    }
    return html`<ha-card>
      ${header}
      ${this.snapshot!.household_paused ? html`<div class="banner">${this.l("info.vacation")}</div>` : nothing}
      <div class="content">${body}</div>
      ${this.renderDialog()}
    </ha-card>`;
  }

  private _tile(chore: Chore, size: number, index: number) {
    const status = liveStatus(chore, this.now);
    return html`<div class="tile">
      ${this.renderRing(chore, size, index)}
      ${this.config.show_labels === false
        ? nothing
        : html`<div class="name">${chore.name}</div>
            ${this.config.compact
              ? nothing
              : html`<div class="sub">
                  ${status === "scheduled" || status === "paused" || status === "out_of_season"
                    ? this.l(`status.${status}`)
                    : relativeTime(chore.next_due, this.now, this.uiLang)}
                </div>`}`}
    </div>`;
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      .content {
        padding: 8px 16px 16px;
      }
      h3 {
        margin: 12px 0 8px;
        font-size: 14px;
        font-weight: 500;
        color: var(--secondary-text-color);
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
      .banner {
        margin: 8px 16px 0;
        padding: 6px 10px;
        border-radius: 8px;
        font-size: 13px;
        background: var(--secondary-background-color, #eee);
      }
    `,
  ];
}
