const THEME_KEY = "sentinelchain.theme.v1";

export function getTheme() {
  try { return window.localStorage.getItem(THEME_KEY) || "dark"; } catch { return "dark"; }
}

export function applyTheme(theme) {
  const nextTheme = theme === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = nextTheme;
  try { window.localStorage.setItem(THEME_KEY, nextTheme); } catch { /* Preferences are optional. */ }
  window.dispatchEvent(new CustomEvent("sentinelchain:theme", { detail: nextTheme }));
}
