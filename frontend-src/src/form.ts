/**
 * <chore-rings-form>: create or edit a chore. Up front: name, emoji, whether
 * it repeats and how often (or when it's due), and the area. "More options"
 * holds the rest. Emits `form-submit` with fields named as the chore_rings
 * actions expect.
 */

import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { defineElement } from "./define";
import { suggestEmoji } from "./emoji";
import "./emoji-picker";
import { draftFrom, draftToData, setRepeats, type Draft } from "./form-data";
import { t, uiLanguage } from "./localize";
import type { Chore, HomeAssistant, Rotation, Unit } from "./types";

const UNITS: Unit[] = ["hour", "day", "week", "month", "year"];

@defineElement("chore-rings-form")
export class ChoreRingsForm extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ attribute: false }) chore?: Chore;
  @state() private _draft: Draft = draftFrom();
  @state() private _more = false;
  /** The user picked an emoji, so stop guessing one from the name. */
  private _emojiPicked = false;

  /** The chore as it was when editing started; only what differs from it is saved. */
  private _original?: Chore;

  protected willUpdate(changed: Map<string, unknown>): void {
    // `chore` is a new object after every server update, for any chore. Only
    // another chore starts a new draft, or typing would be lost mid-edit.
    if (changed.has("chore") && this.chore?.chore_id !== this._original?.chore_id) {
      this._original = this.chore;
      this._draft = draftFrom(this.chore);
      this._more = false;
      this._emojiPicked = Boolean(this.chore);
    }
  }

  private get _lang(): string {
    return uiLanguage(this.hass);
  }

  private _set<K extends keyof Draft>(key: K, value: Draft[K]): void {
    this._draft = { ...this._draft, [key]: value };
  }

  private _setName(name: string): void {
    const emoji = this._emojiPicked ? this._draft.emoji : (suggestEmoji(name) ?? "");
    this._draft = { ...this._draft, name, emoji };
  }

  private _submit(ev: Event): void {
    ev.preventDefault();
    if (!this._draft.name.trim()) return;
    if (this._draft.type === "end_date" && !this._draft.end) return;
    if (this._usageOn && !(Number(this._draft.usage_limit) > 0)) {
      this._more = true;
      return;
    }
    this.dispatchEvent(
      new CustomEvent("form-submit", {
        detail: draftToData(this._draft, this._original),
        bubbles: true,
        composed: true,
      }),
    );
  }

  protected render() {
    const l = (key: string) => t(this._lang, key);
    const d = this._draft;
    const areas = Object.values(this.hass?.areas ?? {}).sort((a, b) => a.name.localeCompare(b.name));
    return html`<form @submit=${this._submit}>
      <div class="row name">
        <chore-rings-emoji-picker
          .value=${d.emoji}
          .language=${this._lang}
          @value-changed=${(e: CustomEvent<{ value: string }>) => {
            this._emojiPicked = true;
            this._set("emoji", e.detail.value);
          }}
        ></chore-rings-emoji-picker>
        <label class="grow">
          ${l("field.name")}
          <input
            required
            placeholder=${l("field.name_placeholder")}
            .value=${d.name}
            @input=${(e: Event) => this._setName((e.target as HTMLInputElement).value)}
          />
        </label>
      </div>
      <label class="check">
        <input
          type="checkbox"
          .checked=${d.repeats}
          @change=${(e: Event) =>
            (this._draft = setRepeats(this._draft, (e.target as HTMLInputElement).checked, this._original))}
        />
        ${l("field.repeats")}
      </label>
      ${this._renderWhen(l)}
      ${areas.length
        ? html`<label>
            ${l("field.area")}
            <select @change=${(e: Event) => this._set("area_id", (e.target as HTMLSelectElement).value)}>
              <option value="" ?selected=${!d.area_id}>${l("info.no_area")}</option>
              ${areas.map(
                (a) => html`<option value=${a.area_id} ?selected=${d.area_id === a.area_id}>${a.name}</option>`,
              )}
            </select>
          </label>`
        : nothing}
      <button type="button" class="link" aria-expanded=${this._more ? "true" : "false"} @click=${() => (this._more = !this._more)}>
        ${this._more ? l("action.less") : l("action.more")}
      </button>
      ${this._more ? this._renderMore(l) : nothing}
      <div class="buttons">
        <button type="button" @click=${() => this.dispatchEvent(new CustomEvent("form-cancel", { bubbles: true, composed: true }))}>
          ${l("action.cancel")}
        </button>
        <button type="submit" class="primary">${this.chore ? l("action.save") : l("action.create")}</button>
      </div>
    </form>`;
  }

  /** A usage sensor is picked for an interval chore. */
  private get _usageOn(): boolean {
    return this._draft.type === "interval" && this._draft.usage_entity !== "";
  }

  /** The unit of a sensor, from its state attributes. */
  private _unit(entityId: string): string {
    return String(this.hass?.states[entityId]?.attributes.unit_of_measurement ?? "");
  }

  /** "Every 1 week", "Due in 3 days", "Due by <date>" or "Due after 2000 h of use". */
  private _renderWhen(l: (key: string) => string) {
    const d = this._draft;
    if (this._usageOn && d.usage_only) {
      const limit = `${d.usage_limit || "?"} ${this._unit(d.usage_entity)}`.trim();
      return html`<div class="lead">${l("hint.usage_only_when").replace("{limit}", limit)}</div>`;
    }
    if (d.type === "end_date") {
      return html`<label>
        ${l("field.due_by")}
        <input
          type="datetime-local"
          required
          .value=${d.end}
          @input=${(e: Event) => this._set("end", (e.target as HTMLInputElement).value)}
        />
      </label>`;
    }
    return html`<div class="row when">
      <span class="lead">${d.repeats ? l("field.every") : l("field.due_in")}</span>
      <input
        type="number"
        min="1"
        required
        aria-label=${l("field.due_after")}
        .value=${String(d.due_after)}
        @input=${(e: Event) => this._set("due_after", Number((e.target as HTMLInputElement).value))}
      />
      <select
        aria-label=${l("field.unit")}
        @change=${(e: Event) => this._set("due_unit", (e.target as HTMLSelectElement).value as Unit)}
      >
        ${UNITS.map((u) => html`<option value=${u} ?selected=${d.due_unit === u}>${l(`unit.${u}`)}</option>`)}
      </select>
    </div>`;
  }

  private _renderMore(l: (key: string) => string) {
    const d = this._draft;
    return html`
      ${this._renderAssignees(l)}
      <label>
        ${l("field.start")}
        <input
          type="datetime-local"
          .value=${d.start}
          @input=${(e: Event) => this._set("start", (e.target as HTMLInputElement).value)}
        />
        <span class="hint">${l("hint.start")}</span>
      </label>
      ${d.type === "interval" && d.repeats
        ? html`<label class="check">
            <input
              type="checkbox"
              .checked=${d.repeat_from === "fixed_interval"}
              @change=${(e: Event) =>
                this._set("repeat_from", (e.target as HTMLInputElement).checked ? "fixed_interval" : "last_completion")}
            />
            <span>
              ${l("field.fixed_schedule")}
              <span class="hint">${l("hint.fixed_schedule")}</span>
            </span>
          </label>`
        : nothing}
      ${d.type === "interval" ? this._renderUsage(l) : nothing}
      <div class="row">
        <label class="grow">
          ${l("field.grace_period")}
          <input
            type="number"
            min="0"
            step="any"
            .value=${String(d.grace_hours)}
            @input=${(e: Event) => this._set("grace_hours", Number((e.target as HTMLInputElement).value))}
          />
        </label>
        <label class="grow">
          ${l("field.effort")}
          <input
            type="number"
            min="1"
            .value=${d.effort}
            @input=${(e: Event) => this._set("effort", (e.target as HTMLInputElement).value)}
          />
        </label>
      </div>
      <label class="check">
        <input
          type="checkbox"
          .checked=${d.priority === "high"}
          @change=${(e: Event) => this._set(
              "priority",
              (e.target as HTMLInputElement).checked ? "high" : this._original?.priority === "low" ? "low" : "normal",
            )}
        />
        <span>
          ${l("field.important")}
          <span class="hint">${l("hint.important")}</span>
        </span>
      </label>
      <label>
        ${l("field.notes")}
        <textarea
          rows="3"
          .value=${d.notes}
          @input=${(e: Event) => this._set("notes", (e.target as HTMLTextAreaElement).value)}
        ></textarea>
      </label>
    `;
  }

  /** "Also due after use": a sensor, a limit and "Only by use" (D-015). */
  private _renderUsage(l: (key: string) => string) {
    const d = this._draft;
    const states = this.hass?.states ?? {};
    const sensors = Object.entries(states)
      .filter(
        ([id, s]) =>
          id.startsWith("sensor.") &&
          (id === d.usage_entity ||
            ["total", "total_increasing"].includes(String(s.attributes.state_class)) ||
            (s.state !== "" && !Number.isNaN(Number(s.state)) && s.attributes.unit_of_measurement !== "%")),
      )
      .map(([id, s]) => {
        const unit = this._unit(id);
        return { id, name: `${String(s.attributes.friendly_name ?? id)}${unit ? ` (${unit})` : ""}` };
      })
      .sort((a, b) => a.name.localeCompare(b.name));
    if (d.usage_entity && !(d.usage_entity in states)) sensors.unshift({ id: d.usage_entity, name: d.usage_entity });
    return html`<label>
        ${l("field.usage_entity")}
        <select
          name="usage_entity"
          @change=${(e: Event) => this._set("usage_entity", (e.target as HTMLSelectElement).value)}
        >
          <option value="" ?selected=${!d.usage_entity}>${l("field.usage_none")}</option>
          ${sensors.map((s) => html`<option value=${s.id} ?selected=${d.usage_entity === s.id}>${s.name}</option>`)}
        </select>
        <span class="hint">${l("hint.usage_entity")}</span>
      </label>
      ${d.usage_entity
        ? html`<div class="row when">
              <span class="lead">${l("field.usage_after")}</span>
              <input
                type="number"
                name="usage_limit"
                min="0"
                step="any"
                required
                aria-label=${l("field.usage_limit")}
                .value=${d.usage_limit}
                @input=${(e: Event) => this._set("usage_limit", (e.target as HTMLInputElement).value)}
              />
              <span class="lead">${this._unit(d.usage_entity)}</span>
            </div>
            <label class="check">
              <input
                type="checkbox"
                name="usage_only"
                .checked=${d.usage_only}
                @change=${(e: Event) => this._set("usage_only", (e.target as HTMLInputElement).checked)}
              />
              <span>
                ${l("field.usage_only")}
                <span class="hint">${l("hint.usage_only")}</span>
              </span>
            </label>`
        : nothing}`;
  }

  private _renderAssignees(l: (key: string) => string) {
    const d = this._draft;
    const people = Object.entries(this.hass?.states ?? {})
      .filter(([id]) => id.startsWith("person."))
      .map(([id, s]) => ({ id, name: String(s.attributes.friendly_name ?? id) }))
      .sort((a, b) => a.name.localeCompare(b.name));
    if (!people.length) return nothing;
    const toggle = (id: string, on: boolean) => {
      const next = d.assignees.filter((p) => p !== id);
      if (on) next.push(id);
      this._set("assignees", next);
    };
    return html`<fieldset>
        <legend>${l("field.assignees")}</legend>
        ${people.map(
          (p) => html`<label class="check">
            <input
              type="checkbox"
              .checked=${d.assignees.includes(p.id)}
              @change=${(e: Event) => toggle(p.id, (e.target as HTMLInputElement).checked)}
            />
            ${p.name}
          </label>`,
        )}
        <div class="hint">${l("info.anyone")}</div>
      </fieldset>
      ${d.assignees.length > 1
        ? html`<label>
            ${l("field.rotation")}
            <select @change=${(e: Event) => this._set("rotation", (e.target as HTMLSelectElement).value as Rotation)}>
              ${(["none", "round_robin", "least_recent"] as const).map(
                (v) => html`<option value=${v} ?selected=${d.rotation === v}>${l(`rotation.${v}`)}</option>`,
              )}
            </select>
          </label>`
        : nothing}`;
  }

  static styles = css`
    fieldset {
      border: 1px solid var(--divider-color, #e0e0e0);
      border-radius: 8px;
      padding: 8px 12px;
      margin: 0;
      display: flex;
      flex-wrap: wrap;
      gap: 4px 16px;
    }
    legend {
      font-size: 13px;
      color: var(--secondary-text-color);
      padding: 0 4px;
    }
    fieldset .hint {
      flex-basis: 100%;
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    form {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .row {
      display: flex;
      gap: 12px;
    }
    .grow {
      flex: 1;
      min-width: 0;
    }
    .name {
      align-items: flex-end;
      flex-wrap: wrap;
    }
    .when {
      align-items: center;
    }
    .when input {
      width: 5em;
    }
    .when select {
      flex: 1;
    }
    .lead {
      font-size: 15px;
    }
    .hint {
      display: block;
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    label.check .hint {
      margin-top: 2px;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    label.check {
      flex-direction: row;
      align-items: flex-start;
      font-size: 15px;
      gap: 8px;
      color: var(--primary-text-color);
    }
    input,
    select,
    textarea {
      box-sizing: border-box;
      min-width: 0;
      font: inherit;
      font-size: 15px;
      padding: 8px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
    }
    input[type="checkbox"] {
      width: 18px;
      height: 18px;
      margin: 1px 0 0;
      flex: none;
      accent-color: var(--primary-color, #03a9f4);
    }
    .link {
      align-self: flex-start;
      border: none;
      background: none;
      padding: 0;
      color: var(--primary-color, #03a9f4);
      cursor: pointer;
      font: inherit;
    }
    .buttons {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
    .buttons button {
      font: inherit;
      padding: 8px 16px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      background: var(--secondary-background-color, #eee);
      color: var(--primary-text-color);
    }
    .buttons .primary {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "chore-rings-form": ChoreRingsForm;
  }
}
