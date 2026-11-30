/**
 * Defining the custom elements.
 *
 * Home Assistant's app replaces `window.customElements` with a scoped custom
 * element registry polyfill. The integration loads this bundle as an extra
 * module, which can run before the app does. An element defined on the
 * browser's own registry before that swap still upgrades, but Home Assistant
 * can't find it (`customElements.get` returns undefined), so dashboards show
 * "Custom element doesn't exist" instead of the cards. Waiting until Home
 * Assistant's root element is defined puts every element in the registry it
 * reads. The timeout covers pages without either root element.
 */

const ROOTS = ["home-assistant", "hc-main"];
const FALLBACK_MS = 10_000;

const ready: Promise<void> = Promise.race([
  ...ROOTS.map((root) => window.customElements.whenDefined(root).then(() => undefined)),
  new Promise<void>((resolve) => window.setTimeout(resolve, FALLBACK_MS)),
]);

/** Class decorator: define the element once Home Assistant's registry is in place. */
export function defineElement(name: string) {
  return (cls: CustomElementConstructor): void => {
    void ready.then(() => {
      if (!window.customElements.get(name)) window.customElements.define(name, cls);
    });
  };
}
