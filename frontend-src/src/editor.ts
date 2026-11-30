/**
 * Visual editors for the cards, built on Home Assistant's <ha-form> (which is
 * loaded whenever the card editor is open).
 */

import { LitElement, html, type PropertyValues } from "lit";
import { property, state } from "lit/decorators.js";

import { defineElement } from "./define";
import { t } from "./localize";
import { subscribeChores } from "./store";
import type { CardConfig, Chore, HomeAssistant } from "./types";

type Schema = Record<string, unknown>[];

const STATUSES = ["on_track", "due_soon", "due", "overdue", "snoozed", "scheduled", "paused", "out_of_season"];

abstract class ChoreRingsEditorBase extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @state() protected config?: CardConfig;
  @state() protected chores: Chore[] = [];
  private _unsub?: () => void;

  setConfig(config: CardConfig): void {
    this.config = config;
  }

  protected get uiLang(): string {
    return this.hass?.locale?.language ?? this.hass?.language ?? "en";
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    if (changed.has("hass") && this.hass && !this._unsub) {
      this._unsub = subscribeChores(this.hass, (snapshot) => (this.chores = snapshot?.chores ?? []));
    }
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unsub?.();
    this._unsub = undefined;
  }

  protected abstract schema(): Schema;

  protected choreOptions() {
    return this.chores
      .map((c) => ({ value: c.chore_id, label: c.emoji ? `${c.emoji} ${c.name}` : c.name }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }

  /** Rarely changed look-and-feel options, folded away under one heading. */
  protected appearance(extra: Schema = []): Schema {
    const l = (key: string) => t(this.uiLang, key);
    return [
      {
        type: "expandable",
        name: "appearance",
        title: l("editor.appearance"),
        flatten: true,
        schema: [
          ...extra,
          {
            name: "animations",
            selector: {
              select: {
                mode: "dropdown",
                options: (["full", "reduced", "off"] as const).map((v) => ({ value: v, label: l(`editor.animations_${v}`) })),
              },
            },
          },
          {
            type: "grid",
            name: "",
            schema: [
              { name: "hold_time", selector: { number: { min: 200, max: 3000, step: 100, mode: "box", unit_of_measurement: "ms" } } },
              { name: "overdue_pulse", selector: { boolean: {} } },
            ],
          },
        ],
      },
    ];
  }

  /** The common filters up front; the finer ones folded away. */
  protected filters(): Schema {
    const l = (key: string) => t(this.uiLang, key);
    return [
      { name: "chores", selector: { select: { multiple: true, mode: "dropdown", options: this.choreOptions() } } },
      { name: "area", selector: { area: { multiple: true } } },
      { name: "person", selector: { entity: { domain: "person", multiple: true } } },
      { name: "hide_on_track", selector: { boolean: {} } },
      {
        type: "expandable",
        name: "more_filters",
        title: l("editor.more_filters"),
        flatten: true,
        schema: [
          { name: "label", selector: { label: { multiple: true } } },
          {
            name: "status",
            selector: {
              select: { multiple: true, mode: "dropdown", options: STATUSES.map((s) => ({ value: s, label: l(`status.${s}`) })) },
            },
          },
          {
            type: "grid",
            name: "",
            schema: [
              {
                name: "sort",
                selector: {
                  select: {
                    mode: "dropdown",
                    options: ["urgency", "name", "next_due"].map((v) => ({ value: v, label: l(`editor.sort_${v}`) })),
                  },
                },
              },
              { name: "max_items", selector: { number: { min: 1, max: 100, mode: "box" } } },
              { name: "show_scheduled", selector: { boolean: {} } },
            ],
          },
        ],
      },
    ];
  }

  private _label = (field: { name: string }) => t(this.uiLang, `editor.${field.name}`);

  private _changed(ev: CustomEvent<{ value: CardConfig }>): void {
    const config = { ...ev.detail.value };
    for (const [key, value] of Object.entries(config)) {
      if (value === "" || value === undefined || (Array.isArray(value) && !value.length)) {
        delete (config as unknown as Record<string, unknown>)[key];
      }
    }
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  protected render() {
    if (!this.hass || !this.config) return html``;
    return html`<ha-form
      .hass=${this.hass}
      .data=${this.config}
      .schema=${this.schema()}
      .computeLabel=${this._label}
      @value-changed=${this._changed}
    ></ha-form>`;
  }
}

@defineElement("chore-rings-card-editor")
export class ChoreRingsCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "chore_id", required: true, selector: { select: { mode: "dropdown", options: this.choreOptions() } } },
      { name: "title", selector: { text: {} } },
      { name: "compact", selector: { boolean: {} } },
      ...this.appearance([
        {
          type: "grid",
          name: "",
          schema: [
            { name: "ring_size", selector: { number: { min: 24, max: 300, mode: "box", unit_of_measurement: "px" } } },
            { name: "show_labels", selector: { boolean: {} } },
          ],
        },
      ]),
    ];
  }
}

@defineElement("chore-rings-grid-card-editor")
export class ChoreRingsGridCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "title", selector: { text: {} } },
      ...this.filters(),
      ...this.appearance([
        {
          type: "grid",
          name: "",
          schema: [
            { name: "ring_size", selector: { number: { min: 32, max: 200, mode: "box", unit_of_measurement: "px" } } },
            { name: "group_by_area", selector: { boolean: {} } },
            { name: "show_labels", selector: { boolean: {} } },
            { name: "compact", selector: { boolean: {} } },
            { name: "show_add", selector: { boolean: {} } },
          ],
        },
      ]),
    ];
  }
}

@defineElement("chore-rings-agenda-card-editor")
export class ChoreRingsAgendaCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "title", selector: { text: {} } },
      ...this.filters(),
      ...this.appearance([
        {
          type: "grid",
          name: "",
          schema: [
            { name: "ring_size", selector: { number: { min: 24, max: 96, mode: "box", unit_of_measurement: "px" } } },
            { name: "compact", selector: { boolean: {} } },
            { name: "show_add", selector: { boolean: {} } },
          ],
        },
      ]),
    ];
  }
}

@defineElement("chore-rings-person-card-editor")
export class ChoreRingsPersonCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "person_entity", required: true, selector: { entity: { domain: "person" } } },
      { name: "title", selector: { text: {} } },
      { name: "hide_on_track", selector: { boolean: {} } },
      ...this.appearance([
        {
          type: "grid",
          name: "",
          schema: [
            { name: "ring_size", selector: { number: { min: 24, max: 96, mode: "box", unit_of_measurement: "px" } } },
            { name: "max_items", selector: { number: { min: 1, max: 100, mode: "box" } } },
          ],
        },
      ]),
    ];
  }
}

@defineElement("chore-rings-summary-card-editor")
export class ChoreRingsSummaryCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "title", selector: { text: {} } },
      ...this.appearance([
        { name: "ring_size", selector: { number: { min: 40, max: 160, mode: "box", unit_of_measurement: "px" } } },
      ]),
    ];
  }
}

@defineElement("chore-rings-history-card-editor")
export class ChoreRingsHistoryCardEditor extends ChoreRingsEditorBase {
  protected schema(): Schema {
    return [
      { name: "title", selector: { text: {} } },
      { name: "chore_id", selector: { select: { mode: "dropdown", options: this.choreOptions() } } },
      { name: "person_entity", selector: { entity: { domain: "person" } } },
      { name: "limit", selector: { number: { min: 1, max: 200, mode: "box" } } },
    ];
  }
}
