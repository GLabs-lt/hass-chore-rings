/**
 * <chore-rings-emoji-picker>: a button showing the chosen emoji that opens a
 * grid of household emoji to pick from. Emits `value-changed` with
 * `{ value: string }` ("" for none).
 */

import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { defineElement } from "./define";
import { ALL_EMOJI, EMOJI_GROUPS, singleEmoji } from "./emoji";
import { t } from "./localize";

@defineElement("chore-rings-emoji-picker")
export class ChoreRingsEmojiPicker extends LitElement {
  @property() value = "";
  @property() language = "en";
  @state() private _open = false;
  /** What the user typed in the "your own" box while the picker is open. */
  @state() private _typed = "";

  private _emit(value: string): void {
    this.dispatchEvent(new CustomEvent("value-changed", { detail: { value }, bubbles: true, composed: true }));
  }

  private _pick(value: string): void {
    this._open = false;
    this._emit(value);
  }

  protected render() {
    const l = (key: string) => t(this.language, key);
    return html`<button
        type="button"
        class="current"
        aria-label=${l("field.emoji")}
        aria-expanded=${this._open ? "true" : "false"}
        title=${l("field.emoji")}
        @click=${() => {
          this._typed = this.value && !ALL_EMOJI.includes(this.value) ? this.value : "";
          this._open = !this._open;
        }}
      >
        ${this.value || html`<span class="placeholder">＋</span>`}
      </button>
      ${this._open
        ? html`<div
            class="panel"
            @keydown=${(e: KeyboardEvent) => {
              // Close the picker, not the dialog around it.
              if (e.key !== "Escape") return;
              e.preventDefault();
              e.stopPropagation();
              this._open = false;
            }}
          >
            <div class="footer">
              <input
                class="custom"
                aria-label=${l("emoji.custom")}
                placeholder=${l("emoji.custom")}
                .value=${this._typed}
                @input=${(e: Event) => {
                  // Keep a single emoji: drop other text, and let a newly
                  // typed emoji replace the previous one.
                  const input = e.target as HTMLInputElement;
                  const clean = singleEmoji(input.value);
                  if (input.value !== clean) input.value = clean;
                  this._typed = clean;
                  this._emit(clean);
                }}
                @keydown=${(e: KeyboardEvent) => {
                  // Enter keeps the typed emoji and closes the picker, not the form.
                  if (e.key !== "Enter") return;
                  e.preventDefault();
                  this._open = false;
                }}
              />
              <button type="button" class="none" @click=${() => this._pick("")}>${l("emoji.none")}</button>
            </div>
            <div class="list" role="listbox" aria-label=${l("field.emoji")}>
              ${EMOJI_GROUPS.map((g) => this._group(l(`emoji.${g.key}`), g.emoji.map((x) => x.char)))}
            </div>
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
      overflow: hidden;
      white-space: nowrap;
      padding: 0;
    }
    .placeholder {
      color: var(--secondary-text-color);
      font-size: 20px;
    }
    .panel {
      order: 1;
      flex-basis: 100%;
      box-sizing: border-box;
      padding: 8px;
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
    .footer {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .list {
      max-height: 220px;
      overflow-y: auto;
    }
    .custom {
      flex: 1;
      min-width: 0;
      box-sizing: border-box;
      font: inherit;
      font-size: 15px;
      padding: 6px 8px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
    }
    .none {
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
