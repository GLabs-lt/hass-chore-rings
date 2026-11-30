/**
 * <chore-rings-ring>: one progress ring.
 *
 * Fills clockwise with the chore's progress, cross-fades its colour at
 * thresholds and grows an outer overflow arc when overdue. Holding it fills a
 * thin inner ring and then completes the chore; a short tap opens details.
 * Only stroke-dashoffset, colour and opacity are animated.
 */

import { LitElement, css, html, nothing, svg, type PropertyValues } from "lit";
import { property, query, state } from "lit/decorators.js";

import { defineElement } from "./define";
import { MAX_PROGRESS } from "./logic";
import type { AnimationMode, Status } from "./types";

const R = 42;
const C = 2 * Math.PI * R;
const R_OUTER = 48.5;
const C_OUTER = 2 * Math.PI * R_OUTER;
const R_HOLD = 34.5;
const C_HOLD = 2 * Math.PI * R_HOLD;
const TAP_MAX_MS = 300;
const MOVE_CANCEL_PX = 10;

const COLOR_VAR: Partial<Record<Status, string>> = {
  on_track: "var(--chore-rings-on-track)",
  due_soon: "var(--chore-rings-due-soon)",
  due: "var(--chore-rings-due)",
  overdue: "var(--chore-rings-overdue)",
  snoozed: "var(--chore-rings-on-track)",
};

/** Resolve "full" to "reduced" when the OS asks for reduced motion. */
export function resolveAnimations(mode: AnimationMode | undefined): AnimationMode {
  const wanted = mode ?? "full";
  if (wanted === "full" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
    return "reduced";
  }
  return wanted;
}

@defineElement("chore-rings-ring")
export class ChoreRingsRing extends LitElement {
  @property({ type: Number }) progress = 0;
  @property() status: Status = "on_track";
  @property() emoji: string | null = null;
  @property() icon: string | null = null;
  @property() badge: string | null = null;
  @property() label = "";
  /** Tooltip, e.g. how to complete the chore. */
  @property() hint = "";
  @property({ type: Number }) size = 96;
  @property() animations: AnimationMode = "full";
  /** Stagger index: the first draw starts index * 40 ms late. */
  @property({ type: Number }) index = 0;
  @property({ type: Number, attribute: "hold-time" }) holdTime = 500;
  @property({ type: Boolean }) pulse = false;
  /** Holding completes the chore. */
  @property({ type: Boolean }) interactive = true;
  /** A tap (or Enter) opens details; off for a ring that is only a picture. */
  @property({ type: Boolean }) tappable = true;

  @state() private _drawn = false;
  @state() private _celebrating = false;
  @query(".hold") private _holdCircle?: SVGCircleElement;

  private _hold?: Animation;
  private _pressStart = 0;
  private _pressX = 0;
  private _pressY = 0;
  private _completedByHold = false;
  private _pressed = false;
  private _celebrateTimer?: number;

  /** Play the completion: fill to 100%, show a check, then rewind. */
  celebrate(): void {
    if (this.animations === "off") return;
    window.clearTimeout(this._celebrateTimer);
    this._celebrating = true;
    this._celebrateTimer = window.setTimeout(() => (this._celebrating = false), 750);
  }

  protected firstUpdated(): void {
    if (this.animations === "full") {
      // Draw from empty on the next frame so the transition runs.
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          this._drawn = true;
          window.setTimeout(() => (this._firstDraw = false), 650 + this.index * 40);
        }),
      );
    } else {
      this._drawn = true;
      this._firstDraw = false;
    }
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearTimeout(this._celebrateTimer);
    this._hold?.cancel();
  }

  protected willUpdate(changed: PropertyValues<this>): void {
    if (changed.has("animations")) this.toggleAttribute("still", this.animations === "off");
  }

  private get _shown(): number {
    if (!this._drawn) return 0;
    if (this._celebrating) return 100;
    return this.progress;
  }

  private _transition(): string {
    if (this.animations === "off") return "none";
    const colour = "stroke 300ms ease, opacity 300ms ease";
    if (this.animations === "reduced") return colour;
    if (this._celebrating) return `stroke-dashoffset 250ms ease-out, ${colour}`;
    if (!this._drawn || this._firstDraw) {
      return `stroke-dashoffset 600ms ease-out ${this.index * 40}ms, ${colour}`;
    }
    return `stroke-dashoffset 500ms ease-in-out, ${colour}`;
  }

  private _firstDraw = true;

  // --- press handling --------------------------------------------------

  private _down(ev: PointerEvent): void {
    if (!this.tappable || ev.button !== 0) return;
    this._pressStart = performance.now();
    this._pressX = ev.clientX;
    this._pressY = ev.clientY;
    this._completedByHold = false;
    this._pressed = true;
    (ev.currentTarget as Element).setPointerCapture?.(ev.pointerId);
    const circle = this._holdCircle;
    // A finished chore can still be tapped for details, but not held.
    if (!circle || !this.interactive) return;
    this._hold?.cancel();
    this._hold = circle.animate(
      [
        { strokeDashoffset: `${C_HOLD}`, opacity: 1 },
        { strokeDashoffset: "0", opacity: 1 },
      ],
      { duration: this.holdTime, easing: "linear", fill: "forwards" },
    );
    this._hold.onfinish = () => {
      this._completedByHold = true;
      this._hold?.cancel();
      this._hold = undefined;
      this.dispatchEvent(new CustomEvent("haptic", { detail: "success", bubbles: true, composed: true }));
      window.dispatchEvent(new CustomEvent("haptic", { detail: "success" }));
      this.celebrate();
      this.dispatchEvent(new CustomEvent("ring-complete", { bubbles: true, composed: true }));
    };
  }

  private _move(ev: PointerEvent): void {
    if (!this._pressed) return;
    if (Math.hypot(ev.clientX - this._pressX, ev.clientY - this._pressY) > MOVE_CANCEL_PX) {
      this._cancel();
    }
  }

  private _up(): void {
    const pressed = this._pressed;
    const quick = performance.now() - this._pressStart < TAP_MAX_MS;
    this._cancel();
    if (pressed && quick && !this._completedByHold) {
      this.dispatchEvent(new CustomEvent("ring-tap", { bubbles: true, composed: true }));
    }
  }

  private _cancel(): void {
    this._pressed = false;
    this._hold?.cancel();
    this._hold = undefined;
  }

  private _key(ev: KeyboardEvent): void {
    if (!this.tappable) return;
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault();
      this.dispatchEvent(new CustomEvent("ring-tap", { bubbles: true, composed: true }));
    }
  }

  // --- rendering --------------------------------------------------------

  protected render() {
    const shown = Math.min(Math.max(this._shown, 0), MAX_PROGRESS);
    const main = C * (1 - Math.min(shown, 100) / 100);
    const overflow = C_OUTER * (1 - Math.min(Math.max(shown - 100, 0), 100) / 100);
    const colour = COLOR_VAR[this.status] ?? "var(--chore-rings-idle)";
    const transition = this._transition();
    const dim = this.status === "snoozed" || this.status === "paused" || this.status === "out_of_season";
    const outline = this.status === "scheduled" || this.status === "paused" || this.status === "out_of_season";
    const pulse = this.pulse && this.status === "overdue" && this.animations === "full";
    return html`
      <div
        class="ring ${dim ? "dim" : ""} ${pulse ? "pulse" : ""} ${this.tappable ? "" : "static"}"
        style="width:${this.size}px;height:${this.size}px"
        role=${this.tappable ? "button" : "img"}
        tabindex=${this.tappable ? 0 : -1}
        aria-label=${this.label}
        title=${this.hint || this.label}
        @pointerdown=${this._down}
        @pointermove=${this._move}
        @pointerup=${this._up}
        @pointercancel=${this._cancel}
        @pointerleave=${this._cancel}
        @contextmenu=${(ev: Event) => ev.preventDefault()}
        @keydown=${this._key}
      >
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle class="track ${outline ? "outline" : ""}" cx="50" cy="50" r=${R}></circle>
          ${outline
            ? nothing
            : svg`<circle
                class="arc"
                cx="50" cy="50" r=${R}
                stroke-dasharray=${C}
                stroke-dashoffset=${main}
                style="stroke:${colour};transition:${transition}"
              ></circle>`}
          <circle
            class="overflow"
            cx="50" cy="50" r=${R_OUTER}
            stroke-dasharray=${C_OUTER}
            stroke-dashoffset=${overflow}
            style="transition:${transition};opacity:${shown > 100 ? 1 : 0}"
          ></circle>
          <circle class="hold" cx="50" cy="50" r=${R_HOLD} stroke-dasharray=${C_HOLD} stroke-dashoffset=${C_HOLD}></circle>
          <path
            class="check"
            d="M35 51 L46 62 L66 40"
            stroke-dasharray="48"
            stroke-dashoffset=${this._celebrating ? 0 : 48}
            style="opacity:${this._celebrating ? 1 : 0};transition:${this.animations === "off" ? "none" : "stroke-dashoffset 250ms ease-out 200ms, opacity 200ms ease"}"
          ></path>
        </svg>
        <div class="centre" style="opacity:${this._celebrating ? 0 : 1}">
          ${this.emoji
            ? html`<span class="emoji" style="font-size:${Math.round(this.size * 0.34)}px">${this.emoji}</span>`
            : this.icon
              ? html`<ha-icon .icon=${this.icon} style="--mdc-icon-size:${Math.round(this.size * 0.34)}px"></ha-icon>`
              : nothing}
        </div>
        ${dim && this.status === "snoozed"
          ? html`<ha-icon class="clock" icon="mdi:clock-outline"></ha-icon>`
          : nothing}
        ${this.badge ? html`<span class="badge">${this.badge}</span>` : nothing}
      </div>
    `;
  }

  static styles = css`
    :host {
      display: inline-block;
      --chore-rings-track: var(--divider-color, rgba(127, 127, 127, 0.2));
    }
    .ring {
      position: relative;
      cursor: pointer;
      user-select: none;
      -webkit-user-select: none;
      touch-action: manipulation;
      -webkit-touch-callout: none;
      border-radius: 50%;
      outline: none;
      transition: opacity 300ms ease;
    }
    :host([still]) .ring {
      transition: none;
    }
    .ring:focus-visible {
      box-shadow: 0 0 0 2px var(--primary-color, #03a9f4);
    }
    .ring.static {
      cursor: default;
    }
    .ring.dim {
      opacity: 0.5;
    }
    svg {
      width: 100%;
      height: 100%;
      transform: rotate(-90deg);
      overflow: visible;
    }
    circle {
      fill: none;
    }
    .track {
      stroke: var(--chore-rings-track);
      stroke-width: 8;
    }
    .track.outline {
      stroke: var(--chore-rings-idle);
      stroke-width: 2;
      stroke-dasharray: 4 4;
    }
    .arc {
      stroke-width: 8;
      stroke-linecap: round;
    }
    .overflow {
      stroke: var(--chore-rings-overdue);
      stroke-width: 3;
      stroke-linecap: round;
    }
    .hold {
      stroke: var(--primary-text-color);
      stroke-width: 2.5;
      opacity: 0;
    }
    .check {
      fill: none;
      stroke: var(--chore-rings-on-track);
      stroke-width: 7;
      stroke-linecap: round;
      stroke-linejoin: round;
      transform: rotate(90deg);
      transform-origin: 50px 50px;
    }
    .centre {
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      pointer-events: none;
      transition: opacity 200ms ease;
    }
    .emoji {
      line-height: 1;
      max-width: 70%;
      overflow: hidden;
      white-space: nowrap;
    }
    .clock {
      position: absolute;
      right: 0;
      bottom: 0;
      --mdc-icon-size: 18px;
      color: var(--secondary-text-color);
    }
    .badge {
      position: absolute;
      top: -4px;
      right: -6px;
      padding: 1px 6px;
      border-radius: 10px;
      font-size: 11px;
      font-weight: 600;
      color: var(--text-primary-color, #fff);
      background: var(--chore-rings-overdue);
    }
    .pulse .arc,
    .pulse .overflow {
      animation: pulse 2s ease-in-out infinite;
    }
    @keyframes pulse {
      50% {
        opacity: 0.45;
      }
    }
  `;
}

declare global {
  interface HTMLElementTagNameMap {
    "chore-rings-ring": ChoreRingsRing;
  }
}
