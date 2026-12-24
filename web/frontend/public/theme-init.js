// Runs before the first paint (a plain file, so a strict Content-Security-Policy needs no inline
// script): picks the stored theme, else the system one, so there is no flash of the wrong theme.
(function () {
  try {
    var stored = window.localStorage.getItem("lfm-theme");
    var theme =
      stored === "light" || stored === "dark"
        ? stored
        : window.matchMedia("(prefers-color-scheme: dark)").matches
          ? "dark"
          : "light";
    document.documentElement.dataset.theme = theme;
    var lang = window.localStorage.getItem("lfm-lang");
    if (lang === "uz" || lang === "ru" || lang === "en") document.documentElement.lang = lang;
  } catch (error) {
    // Storage blocked: the CSS follows the system theme on its own.
  }
})();
