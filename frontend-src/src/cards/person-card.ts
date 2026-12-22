/**
 * chore-rings-person-card: one person's chores (what they are responsible for
 * now), their on-time streak and completions this week.
 */

import { css, html, nothing } from "lit";

import { ChoreCardBase } from "../base";
import { defineElement } from "../define";
import { filterChores, whenText } from "../logic";
import { rowStyles } from "../styles";
import type { CardConfig, Chore, Person } from "../types";

@defineElement("chore-rings-person-card")
export class ChoreRingsPersonCard extends ChoreCardBase {
  static getConfigElement() {
    return document.createElement("chore-rings-person-card-editor");
  }

  static getStubConfig(hass?: { states: Record<string, unknown> }): Partial<CardConfig> {
    const person = Object.keys(hass?.states ?? {}).find((id) => id.startsWith("person."));
    return person ? { person_entity: person } : {};
  }

  getCardSize(): number {
    return 4;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4 };
  }

  private get _person(): Person | undefined {
    return this.snapshot?.people.find((p) => p.person === this.config.person_entity);
  }

  protected render() {
    const placeholder = this.renderState();
    if (placeholder) return html`<ha-card>${placeholder}</ha-card>`;
    const id = this.config.person_entity;
    if (!id) return html`<ha-card><div class="empty">${this.l("info.choose_person")}</div></ha-card>`;
    const person = this._person;
    const state = this.hass?.states[id];
    const name = person?.name ?? String(state?.attributes.friendly_name ?? id);
    const picture = person?.picture ?? (state?.attributes.entity_picture as string | undefined) ?? null;
    const chores = filterChores(this.snapshot!.chores, { ...this.config, person: [id] }, this.now);
    const size = this.config.ring_size ?? 44;
    return html`<ha-card>
      <div class="head">
        ${picture
          ? html`<img class="avatar" src=${picture} alt="" />`
          : html`<div class="avatar initial" aria-hidden="true">${name.charAt(0)}</div>`}
        <div class="who">
          <div class="title">${this.config.title ?? name}</div>
          <div class="stats">
            <span><b>${person?.due ?? 0}</b> ${this.l("person.due")}</span>
            <span><b>${person?.completed_this_week ?? 0}</b> ${this.l("person.this_week")}</span>
            <span><b>${person?.streak ?? 0}</b> ${this.l("person.streak")}</span>
          </div>
        </div>
      </div>
      <div class="list">
        ${chores.length
          ? chores.map((chore, index) => this._row(chore, size, index))
          : html`<div class="empty">
              ${this.config.hide_on_track ? this.l("info.all_done") : this.l("info.nothing_assigned")}
            </div>`}
      </div>
      ${this.renderDialog()}
    </ha-card>`;
  }

  private _row(chore: Chore, size: number, index: number) {
    const shared = chore.assignee === null && chore.assignees.length > 1;
    const sub = html`${whenText(chore, this.now, this.uiLang)}${shared ? html` · ${this.l("person.shared")}` : nothing}`;
    return this.renderRow(chore, size, index, sub);
  }

  static styles = [
    ChoreCardBase.baseStyles,
    rowStyles,
    css`
      .head {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 16px 16px 8px;
      }
      .avatar {
        width: 48px;
        height: 48px;
        border-radius: 50%;
        object-fit: cover;
        flex: none;
      }
      .avatar.initial {
        display: grid;
        place-items: center;
        font-size: 22px;
        font-weight: 500;
        color: var(--text-primary-color, #fff);
        background: var(--primary-color, #03a9f4);
      }
      .who {
        min-width: 0;
      }
      .title {
        font-size: 20px;
        font-weight: 500;
      }
      .stats {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 12px;
        font-size: 13px;
        color: var(--secondary-text-color);
      }
      .stats b {
        color: var(--primary-text-color);
        font-weight: 500;
      }
      .list {
        padding: 0 0 12px;
      }
      .name-line {
        font-size: 15px;
      }
    `,
  ];
}
