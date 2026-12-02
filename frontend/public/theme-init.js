// Applies the saved theme before first paint so there is no light flash.
// Loaded as a classic blocking <script> from index.html (an external file, so
// it is allowed by the `script-src 'self'` CSP). Mirrors src/lib/theme.ts:
// localStorage "ic-theme" = "system" | "light" | "dark", default "system".
(function () {
  var pref = "system";
  try {
    pref = localStorage.getItem("ic-theme") || "system";
  } catch (e) {
    // Storage blocked; fall back to the OS preference.
  }
  var dark =
    pref === "dark" ||
    (pref !== "light" &&
      !!window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches);
  if (dark) document.documentElement.classList.add("dark");
})();
