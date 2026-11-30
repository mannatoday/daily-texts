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

  function start() {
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
