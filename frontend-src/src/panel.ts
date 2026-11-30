/**
 * <chore-rings-panel>: the "Chores" sidebar panel. A searchable, filterable
 * list of every chore (tap for details, edit and history; hold the ring to
 * complete), shown as rows or as a grid of rings, an add button, and a
 * household history tab.
 */

import { css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { ChoreCardBase } from "./base";
import "./cards/history-card";
import { defineElement } from "./define";
import { personName } from "./dialog";
import {
  dueText,
  filterChores,
  groupByArea,
  liveStatus,
  loadPanelView,
  responsible,
  savePanelView,
  type PanelView,
} from "./logic";
import type { CardConfig, Chore, Status } from "./types";

type Tab = "chores" | "history";
const STATUSES: Status[] = ["overdue", "due", "due_soon", "on_track", "snoozed", "scheduled", "paused", "out_of_season", "done"];

@defineElement("chore-rings-panel")
export class ChoreRingsPanel extends ChoreCardBase {
  @property({ type: Boolean }) narrow = false;
  @property({ attribute: false }) panel?: unknown;
  @property({ attribute: false }) route?: unknown;
  @state() private _tab: Tab = "chores";
  @state() private _search = "";
  @state() private _area = "";
  @state() private _person = "";
  @state() private _status = "";
  @state() private _view: PanelView = loadPanelView();

  constructor() {
    super();
    this.config = { type: "panel", show_add: true };
  }

  /** The panel lists everything unless a filter is set, done chores included. */
  private _chores(): Chore[] {
    const config: CardConfig = {
      type: "panel",
      show_scheduled: true,
      sort: "urgency",
      area: this._area ? [this._area] : undefined,
      person: this._person ? [this._person] : undefined,
      status: this._status ? [this._status as Status] : undefined,
    };
    let chores = filterChores(this.snapshot!.chores, config, this.now);
    if (!this._status) {
      const done = this.snapshot!.chores.filter(
        (c) =>
          liveStatus(c, this.now) === "done" &&
          (!this._area || c.area === this._area) &&
          (!this._person || responsible(c).includes(this._person)),
      );
      chores = [...chores, ...done];
    }
    const query = this._search.trim().toLocaleLowerCase();
    if (query) {
      chores = chores.filter(
        (c) =>
          c.name.toLocaleLowerCase().includes(query) ||
          (c.notes ?? "").toLocaleLowerCase().includes(query) ||
          c.labels.some((l) => l.toLocaleLowerCase().includes(query)),
      );
    }
    return chores;
  }

  protected render() {
    return html`<div class="toolbar">
        <ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button>
        <div class="title">${this.l("panel.title")}</div>
        <div class="tabs" role="tablist">
          ${(["chores", "history"] as Tab[]).map(
            (tab) => html`<button
              role="tab"
              aria-selected=${this._tab === tab ? "true" : "false"}
              class=${this._tab === tab ? "on" : ""}
              @click=${() => (this._tab = tab)}
            >
              ${this.l(`panel.${tab}`)}
            </button>`,
          )}
        </div>
      </div>
      <main>${this._tab === "chores" ? this._renderChores() : this._renderHistory()}</main>
      ${this.renderDialog()}`;
  }

  private _renderChores() {
    const placeholder = this.renderState();
    if (placeholder) return placeholder;
    const chores = this._chores();
    const areas = Object.values(this.hass?.areas ?? {}).sort((a, b) => a.name.localeCompare(b.name));
    const people = this.snapshot!.people;
    const input = (set: (v: string) => void) => (e: Event) => set((e.target as HTMLInputElement).value);
    return html`<div class="filters">
        <input
          type="search"
          placeholder=${this.l("panel.search")}
          aria-label=${this.l("panel.search")}
          .value=${this._search}
          @input=${input((v) => (this._search = v))}
        />
        <select aria-label=${this.l("editor.area")} @change=${input((v) => (this._area = v))}>
          <option value="">${this.l("panel.all_areas")}</option>
          ${areas.map((a) => html`<option value=${a.area_id} ?selected=${this._area === a.area_id}>${a.name}</option>`)}
        </select>
        ${people.length
          ? html`<select aria-label=${this.l("editor.person")} @change=${input((v) => (this._person = v))}>
              <option value="">${this.l("panel.everyone")}</option>
              ${people.map((p) => html`<option value=${p.person} ?selected=${this._person === p.person}>${p.name}</option>`)}
            </select>`
          : nothing}
        <select aria-label=${this.l("editor.status")} @change=${input((v) => (this._status = v))}>
          <option value="">${this.l("panel.any_status")}</option>
          ${STATUSES.map((s) => html`<option value=${s} ?selected=${this._status === s}>${this.l(`status.${s}`)}</option>`)}
        </select>
        <div class="view" role="group" aria-label=${this.l("panel.view")}>
          ${(
            [
              ["list", "mdi:format-list-bulleted"],
              ["rings", "mdi:circle-double"],
            ] as [PanelView, string][]
          ).map(
            ([view, icon]) => html`<button
              aria-label=${this.l(`panel.view_${view}`)}
              title=${this.l(`panel.view_${view}`)}
              aria-pressed=${this._view === view ? "true" : "false"}
              class=${this._view === view ? "on" : ""}
              @click=${() => this._setView(view)}
            >
              <ha-icon .icon=${icon}></ha-icon>
            </button>`,
          )}
        </div>
        <button class="add-chore" @click=${() => this.openDialog("create")}>+ ${this.l("action.create")}</button>
      </div>
      ${this.snapshot!.household_paused ? html`<div class="banner">${this.l("info.vacation")}</div>` : nothing}
      ${!chores.length
        ? html`<div class="list">${this.renderEmpty("info.no_chores")}</div>`
        : this._view === "rings"
          ? this._renderRings(chores)
          : html`<div class="list">${chores.map((chore, index) => this._row(chore, index))}</div>`}`;
  }

  private _setView(view: PanelView): void {
    this._view = view;
    savePanelView(view);
  }

  /** The rings view: the grid card's tiles, grouped by area. */
  private _renderRings(chores: Chore[]) {
    const size = this.narrow ? 64 : 80;
    let index = 0;
    return html`<div class="rings">
      ${[...groupByArea(chores)].map(([area, list]) => {
        const tiles = this.renderTiles(list, size, index);
        index += list.length;
        return html`<section>
          <h3>${area ? (this.hass?.areas?.[area]?.name ?? area) : this.l("info.no_area")}</h3>
          ${tiles}
        </section>`;
      })}
    </div>`;
  }

  private _row(chore: Chore, index: number) {
    const status = liveStatus(chore, this.now);
    const area = chore.area ? (this.hass?.areas?.[chore.area]?.name ?? chore.area) : null;
    const who = responsible(chore)
      .map((p) => personName(this.hass, p))
      .join(", ");
    const when =
      status === "done" || status === "paused" || status === "out_of_season" || status === "snoozed"
        ? this.l(`status.${status}`)
        : dueText(chore, this.now, this.uiLang);
    return html`<div class="row" @click=${(ev: Event) => this._details(ev, chore)}>
      ${this.renderRing(chore, 40, index)}
      <div class="text">
        <div class="name-line">${chore.name}</div>
        <div class="sub">${[when, area, who].filter(Boolean).join(" · ")}</div>
      </div>
      <span class="badge ${status}">${this.l(`status.${status}`)}</span>
    </div>`;
  }

  private _details(ev: Event, chore: Chore): void {
    if ((ev.target as HTMLElement).closest("chore-rings-ring, chore-rings-menu")) return;
    this.openDialog("details", chore.chore_id);
  }

  private _renderHistory() {
    return html`<div class="history">
      <chore-rings-history-card
        .hass=${this.hass}
        .config=${{ type: "custom:chore-rings-history-card", limit: 100, person_entity: this._person || undefined }}
      ></chore-rings-history-card>
    </div>`;
  }

  static styles = [
    ChoreCardBase.baseStyles,
    css`
      :host {
        display: block;
        min-height: 100vh;
        background: var(--primary-background-color);
        color: var(--primary-text-color);
      }
      .toolbar {
        display: flex;
        align-items: center;
        gap: 8px;
        height: var(--header-height, 56px);
        padding: 0 12px;
        box-sizing: border-box;
        background: var(--app-header-background-color, var(--primary-color));
        color: var(--app-header-text-color, #fff);
      }
      .title {
        font-size: 20px;
        flex: 1;
      }
      .tabs {
        display: flex;
        gap: 4px;
      }
      .tabs button {
        font: inherit;
        color: inherit;
        background: none;
        border: none;
        border-bottom: 2px solid transparent;
        padding: 8px 12px;
        cursor: pointer;
        opacity: 0.8;
      }
      .tabs button.on {
        border-bottom-color: currentColor;
        opacity: 1;
      }
      main {
        max-width: 960px;
        margin: 0 auto;
        padding: 16px;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 12px;
      }
      .filters input,
      .filters select {
        font: inherit;
        padding: 8px;
        border-radius: 8px;
        border: 1px solid var(--divider-color, #e0e0e0);
        background: var(--card-background-color, #fff);
        color: var(--primary-text-color);
      }
      .filters input {
        flex: 1 1 200px;
      }
      .add-chore {
        font: inherit;
        border: none;
        border-radius: 8px;
        padding: 8px 14px;
        cursor: pointer;
        color: var(--text-primary-color, #fff);
        background: var(--primary-color, #03a9f4);
      }
      .view {
        display: flex;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        overflow: hidden;
        background: var(--card-background-color, #fff);
      }
      .view button {
        display: flex;
        align-items: center;
        border: none;
        padding: 0 10px;
        cursor: pointer;
        color: var(--secondary-text-color);
        background: none;
        --mdc-icon-size: 20px;
      }
      .view button.on {
        color: var(--primary-color, #03a9f4);
        background: var(--secondary-background-color, #f5f5f5);
      }
      .rings {
        background: var(--card-background-color, #fff);
        border-radius: var(--ha-card-border-radius, 12px);
        padding: 4px 16px 16px;
      }
      .rings h3 {
        margin: 12px 0 8px;
        font-size: 14px;
        font-weight: 500;
        color: var(--secondary-text-color);
      }
      .banner {
        margin-bottom: 12px;
        color: var(--secondary-text-color);
      }
      .list {
        background: var(--card-background-color, #fff);
        border-radius: var(--ha-card-border-radius, 12px);
        padding: 4px 0;
      }
      .row {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px 16px;
        cursor: pointer;
      }
      .row + .row {
        border-top: 1px solid var(--divider-color, #e0e0e0);
      }
      .text {
        flex: 1;
        min-width: 0;
      }
      .name-line {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .sub {
        text-align: left;
      }
      .badge {
        font-size: 12px;
        padding: 2px 8px;
        border-radius: 10px;
        color: var(--secondary-text-color);
        background: var(--secondary-background-color, #f5f5f5);
        white-space: nowrap;
      }
      .badge.overdue {
        color: var(--chore-rings-overdue);
      }
      .badge.due {
        color: var(--chore-rings-due);
      }
      .badge.due_soon {
        color: var(--chore-rings-due-soon);
      }
      .menu {
        left: 0;
      }
      @media (max-width: 600px) {
        .badge {
          display: none;
        }
      }
    `,
  ];
}
