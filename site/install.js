(function () {
  "use strict";

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
  }

  if ("serviceWorker" in navigator) {
    var swUrl = "sw.js";
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try {
        swUrl = new URL("sw.js", manifest.href).href;
      } catch (err) {}
    }
    navigator.serviceWorker.register(swUrl).catch(function () {});
  }

  var THEME_KEY = "dailyTexts.theme";
  var SIZE_KEY = "dailyTexts.textSize";
  var SIZES = ["sm", "md", "lg", "xl"];
  var THEME_LIGHT = "#f7f6f2";
  var THEME_DARK = "#121211";

  function readPref(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function writePref(key, value) {
    try {
      if (value == null) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, value);
    } catch (err) {}
  }

  function systemDark() {
    try {
      return window.matchMedia("(prefers-color-scheme: dark)").matches;
    } catch (err) {
      return false;
    }
  }

  function savedTheme() {
    var theme = readPref(THEME_KEY);
    return theme === "light" || theme === "dark" ? theme : "system";
  }

  function savedSize() {
    var size = readPref(SIZE_KEY);
    return SIZES.indexOf(size) >= 0 ? size : "md";
  }

  function appearanceIsDark(theme) {
    if (theme === "dark") return true;
    if (theme === "light") return false;
    return systemDark();
  }

  function applyReadingPrefs() {
    var root = document.documentElement;
    var theme = savedTheme();
    var size = savedSize();
    if (theme === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", theme);
    if (size === "md") root.removeAttribute("data-text-size");
    else root.setAttribute("data-text-size", size);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", appearanceIsDark(theme) ? THEME_DARK : THEME_LIGHT);
    var apple = document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]');
    if (apple) apple.setAttribute("content", appearanceIsDark(theme) ? "black" : "default");
    return { theme: theme, size: size };
  }

  applyReadingPrefs();

  function englishPage() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function themeLabel(theme, english) {
    if (theme === "dark") return english ? "Dark" : "深色";
    if (theme === "light") return english ? "Light" : "淺色";
    return english ? "Auto" : "自動";
  }

  function mountReadingControls() {
    var picker = document.querySelector(".version-picker");
    if (!picker || picker.querySelector(".reading-controls")) return;
    var english = englishPage();
    var panel = picker.querySelector(".reading-settings");
    if (!panel) {
      panel = document.createElement("div");
      panel.id = "reading-settings";
      panel.className = "reading-settings";
      panel.hidden = true;
      picker.appendChild(panel);
    }
    var opener = picker.querySelector(".aa-btn");
    if (!opener) {
      opener = document.createElement("button");
      opener.type = "button";
      opener.className = "aa-btn";
      opener.textContent = "Aa";
      opener.setAttribute("aria-controls", "reading-settings");
      opener.setAttribute("aria-expanded", "false");
      opener.setAttribute("aria-label", english ? "Reading settings" : "閱讀設定");
      picker.insertBefore(opener, panel);
    }
    opener.addEventListener("click", function () {
      var open = panel.hidden;
      panel.hidden = !open;
      opener.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("click", function (event) {
      if (!picker.contains(event.target)) {
        panel.hidden = true;
        opener.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        panel.hidden = true;
        opener.setAttribute("aria-expanded", "false");
      }
    });
    var group = document.createElement("div");
    group.className = "reading-controls";
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", english ? "Reading settings" : "閱讀設定");

    function makeBtn(label, aria) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "reading-controls__btn";
      btn.textContent = label;
      btn.setAttribute("aria-label", aria);
      return btn;
    }

    var smaller = makeBtn("A−", english ? "Smaller text" : "縮小文字");
    var larger = makeBtn("A+", english ? "Larger text" : "放大文字");

    // Appearance: three choices side by side, so one tap picks 自動, 淺色 or 深色.
    var themes = document.createElement("div");
    themes.className = "reading-controls reading-controls--theme";
    themes.setAttribute("role", "group");
    themes.setAttribute("aria-label", english ? "Appearance" : "外觀");
    var themeBtns = ["system", "light", "dark"].map(function (value) {
      var btn = makeBtn(themeLabel(value, english), themeLabel(value, english));
      btn.classList.add("reading-controls__theme");
      btn.setAttribute("data-theme-choice", value);
      btn.addEventListener("click", function () {
        writePref(THEME_KEY, value === "system" ? null : value);
        paint();
      });
      themes.appendChild(btn);
      return btn;
    });

    function paint() {
      var current = applyReadingPrefs();
      var index = SIZES.indexOf(current.size);
      smaller.disabled = index <= 0;
      larger.disabled = index >= SIZES.length - 1;
      themeBtns.forEach(function (btn) {
        var on = btn.getAttribute("data-theme-choice") === current.theme;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    smaller.addEventListener("click", function () {
      var index = SIZES.indexOf(savedSize());
      if (index <= 0) return;
      writePref(SIZE_KEY, SIZES[index - 1]);
      paint();
    });
    larger.addEventListener("click", function () {
      var index = SIZES.indexOf(savedSize());
      if (index >= SIZES.length - 1) return;
      writePref(SIZE_KEY, SIZES[index + 1]);
      paint();
    });
    group.appendChild(smaller);
    group.appendChild(larger);
    panel.appendChild(group);
    panel.appendChild(themes);
    paint();

    try {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
        if (savedTheme() === "system") paint();
      });
    } catch (err) {}
  }

  function isStandalone() {
    try {
      return (
        window.matchMedia("(display-mode: standalone)").matches ||
        window.navigator.standalone === true
      );
    } catch (err) {
      return false;
    }
  }

  function loadPractice() {
    if (window.__dailyTextsPractice) return;
    window.__dailyTextsPractice = true;
    var src = "practice.js";
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try { src = new URL("practice.js", manifest.href).href; } catch (err) {}
    }
    var script = document.createElement("script");
    script.src = src;
    script.defer = true;
    document.head.appendChild(script);
  }

  function start() {
    loadPractice();
    mountReadingControls();
    var done = document.getElementById("install-done");
    var note = document.querySelector(".home-screen-note");
    if (isStandalone()) {
      if (done) done.hidden = false;
      if (note) note.hidden = true;
      return;
    }

    var deferredPrompt = null;
    var installReported = false;
    var nowWrap = document.getElementById("install-now-wrap");
    var now = document.getElementById("install-now");

    window.addEventListener("beforeinstallprompt", function (e) {
      e.preventDefault();
      deferredPrompt = e;
      if (nowWrap) nowWrap.hidden = false;
      track("install_prompt", { method: "browser" });
    });

    if (now) {
      now.addEventListener("click", function () {
        if (!deferredPrompt) return;
        var prompt = deferredPrompt;
        deferredPrompt = null;
        prompt.prompt();
        prompt.userChoice.then(function (choice) {
          if (nowWrap) nowWrap.hidden = true;
          installReported = true;
          track("install", {
            method: "prompt",
            outcome: choice && choice.outcome ? choice.outcome : "dismissed"
          });
        });
      });
    }

    window.addEventListener("appinstalled", function () {
      deferredPrompt = null;
      if (nowWrap) nowWrap.hidden = true;
      if (done) done.hidden = false;
      if (note) note.hidden = true;
      if (installReported) return;
      installReported = true;
      track("install", { method: "home_screen", outcome: "accepted" });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
