import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(cleanup);

// A few suites run in the node environment (no DOM at all); the stand-ins below are for the rest.
if ("document" in globalThis) {
  // jsdom does not lay anything out, so it has no scrolling either.
  Element.prototype.scrollIntoView = () => undefined;

  // jsdom has <dialog> but not showModal()/close(). This stand-in keeps what the tests rely on: the
  // `open` attribute, and a `close` event when it is closed. It does not trap focus or make the
  // rest of the page inert; the browser does that, and the real thing is checked in the browser.
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    if (!this.hasAttribute("open")) return;
    this.removeAttribute("open");
    this.dispatchEvent(new Event("close"));
  };
}
