/** Styles shared by the cards, the panel and the tile card feature. */

import { css } from "lit";

/** The ring colours, from the theme; cards can override each one. */
export const ringColors = css`
  :host {
    --chore-rings-on-track: var(--success-color, #43a047);
    --chore-rings-due-soon: var(--warning-color, #ffa600);
    --chore-rings-due: var(--accent-color, #ff9800);
    --chore-rings-overdue: var(--error-color, #db4437);
    --chore-rings-idle: var(--disabled-text-color, #9e9e9e);
  }
`;

/** Rows from `ChoreCardBase.renderRow`: a small ring, the name and one line under it. */
export const rowStyles = css`
  .row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 6px 16px;
    cursor: pointer;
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
`;
