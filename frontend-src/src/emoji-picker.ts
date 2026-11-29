/**
 * <chore-rings-emoji-picker>: a button showing the chosen emoji that opens a
 * grid of household emoji to pick from. Emits `value-changed` with
 * `{ value: string }` ("" for none).
 */

import { LitElement, css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";

import { ALL_EMOJI, EMOJI_GROUPS } from "./emoji";
import { t } from "./localize";

@customElement("chore-rings-emoji-picker")
export class ChoreRingsEmojiPicker extends LitElement {
  @property() value = "";
  @property() language = "en";
  @state() private _open = false;

  private _pick(value: string): void {
    this._open = false;
    this.dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
  }

  protected render() {
    const l = (key: string) => t(this.language, key);
    const custom = this.value && !ALL_EMOJI.includes(this.value) ? this.value : null;
    return html`<button
        type="button"
        class="current"
        aria-label=${l("field.emoji")}
        aria-expanded=${this._open ? "true" : "false"}
        title=${l("field.emoji")}
        @click=${() => (this._open = !this._open)}
      >
        ${this.value || html`<span class="placeholder">＋</span>`}
      </button>
      ${this._open
        ? html`<div
            class="panel"
            role="listbox"
            aria-label=${l("field.emoji")}
            @keydown=${(e: KeyboardEvent) => {
              // Close the picker, not the dialog around it.
              if (e.key !== "Escape") return;
              e.preventDefault();
              e.stopPropagation();
              this._open = false;
            }}
          >
            ${custom ? this._group(l("emoji.current"), [custom]) : nothing}
            ${EMOJI_GROUPS.map((g) => this._group(l(`emoji.${g.key}`), g.emoji.map((x) => x.char)))}
            <button type="button" class="none" @click=${() => this._pick("")}>${l("emoji.none")}</button>
          </div>`
        : nothing}`;
  }

  private _group(title: string, chars: string[]) {
    return html`<div class="title">${title}</div>
      <div class="grid">
        ${chars.map(
          (c) => html`<button
            type="button"
            role="option"
            aria-selected=${c === this.value ? "true" : "false"}
            class=${c === this.value ? "on" : ""}
            @click=${() => this._pick(c)}
          >
            ${c}
          </button>`,
        )}
      </div>`;
  }

  static styles = css`
    /* The button and the grid join the parent's wrapping flex row, so the
       grid opens on its own line below and the form grows to fit it. */
    :host {
      display: contents;
    }
    button {
      font: inherit;
      cursor: pointer;
      border: none;
      background: none;
      color: var(--primary-text-color);
    }
    .current {
      flex: none;
      width: 48px;
      height: 42px;
      font-size: 24px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
    }
    .placeholder {
      color: var(--secondary-text-color);
      font-size: 20px;
    }
    .panel {
      order: 1;
      flex-basis: 100%;
      box-sizing: border-box;
      max-height: 240px;
      overflow-y: auto;
      padding: 4px 8px 8px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
    }
    .title {
      font-size: 12px;
      color: var(--secondary-text-color);
      margin: 6px 4px 2px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, 40px);
    }
    .grid button {
      width: 40px;
      height: 40px;
      font-size: 22px;
      border-radius: 8px;
    }
    .grid button:hover,
    .grid button:focus-visible,
    .grid button.on {
      background: var(--secondary-background-color, #eee);
      outline: none;
    }
    .grid button.on {
      box-shadow: inset 0 0 0 2px var(--primary-color, #03a9f4);
    }
    .none {
      margin-top: 8px;
      padding: 6px 8px;
      font-size: 14px;
      color: var(--primary-color, #03a9f4);
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "chore-rings-emoji-picker": ChoreRingsEmojiPicker;
  }
}
