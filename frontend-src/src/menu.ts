/**
 * <chore-rings-menu>: the mini menu shown beside a ring right after it is
 * completed: Undo, Snooze, Skip, Details. Snooze opens the presets in place.
 */

import { LitElement, css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";

import { defineElement } from "./define";
import { snoozePresets } from "./logic";
import { t } from "./localize";

export type MenuAction = "undo" | "skip" | "details" | { snooze: Date };

@defineElement("chore-rings-menu")
export class ChoreRingsMenu extends LitElement {
  @property() language = "en";
  @property({ type: Boolean, attribute: "can-skip" }) canSkip = true;
  @state() private _snooze = false;

  private _pick(action: MenuAction): void {
    this.dispatchEvent(new CustomEvent("menu-action", { detail: action, bubbles: true, composed: true }));
  }

  protected render() {
    const l = (key: string) => t(this.language, key);
    if (this._snooze) {
      return html`<div class="menu" role="menu">
        ${snoozePresets(Date.now()).map(
          (p) => html`<button role="menuitem" @click=${() => this._pick({ snooze: p.until })}>
            ${l(`snooze.${p.key}`)}
          </button>`,
        )}
      </div>`;
    }
    return html`<div class="menu" role="menu">
      <button role="menuitem" @click=${() => this._pick("undo")}>${l("action.undo")}</button>
      <button role="menuitem" @click=${() => (this._snooze = true)}>${l("action.snooze")}</button>
      ${this.canSkip
        ? html`<button role="menuitem" @click=${() => this._pick("skip")}>${l("action.skip")}</button>`
        : nothing}
      <button role="menuitem" @click=${() => this._pick("details")}>${l("action.details")}</button>
    </div>`;
  }

  static styles = css`
    .menu {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      padding: 4px;
      border-radius: 12px;
      background: var(--card-background-color, #fff);
      box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.25));
      animation: appear 150ms ease-out;
    }
    @media (prefers-reduced-motion: reduce) {
      .menu {
        animation: none;
      }
    }
    @keyframes appear {
      from {
        opacity: 0;
      }
    }
    button {
      font: inherit;
      font-size: 13px;
      padding: 6px 10px;
      border: none;
      border-radius: 8px;
      color: var(--primary-text-color);
      background: var(--secondary-background-color, #eee);
      cursor: pointer;
    }
    button:hover,
    button:focus-visible {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
      outline: none;
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "chore-rings-menu": ChoreRingsMenu;
  }
}
