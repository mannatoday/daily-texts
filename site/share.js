(function () {
  "use strict";

  var SHARE_SRC = document.currentScript && document.currentScript.src;

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
  }

  function dayData() {
    var el = document.getElementById("day-data");
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || "{}");
    } catch (err) {
      return null;
    }
  }

  function isEnglish() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function verseText(role) {
    var el = document.querySelector('[data-verse="' + role + '"]');
    if (!el) return "";
    return (el.textContent || "").replace(/\s+/g, " ").trim();
  }

  function refFor(block, english) {
    if (!block) return "";
    if (english) return block.reference || block.reference_zh || "";
    return block.reference_zh || block.reference || "";
  }

  function pageUrl(day) {
    try {
      var path = window.location.pathname || "";
      var base = path.replace(/[^/]+$/, "");
      var file = (day && day.date ? day.date : "today") + ".html";
      var url = window.location.origin + base + file;
      var params = new URLSearchParams(window.location.search);
      params.delete("lang");
      var query = params.toString();
      return query ? url + "?" + query : url;
    } catch (err) {
      return window.location.href;
    }
  }

  function shareTitle(day, english) {
    if (!day) return english ? "Moravian Daily Texts" : "摩拉維亞每日箴言";
    if (english) {
      return (day.date_title_en || day.date || "") + " · Moravian Daily Texts";
    }
    return (day.date_title_zh || day.date || "") + " · 摩拉維亞每日箴言";
  }

  function shareText(day, english) {
    var lines = [];
    var ot = day && day.ot;
    var nt = day && day.nt;
    var otRef = refFor(ot, english);
    var ntRef = refFor(nt, english);
    var otText = verseText("ot");
    var ntText = verseText("nt");

    if (english) {
      if (otText) {
        lines.push("Old Testament" + (otRef ? " (" + otRef + ")" : ""));
        lines.push(otText);
      }
      if (ntText) {
        if (lines.length) lines.push("");
        lines.push("New Testament" + (ntRef ? " (" + ntRef + ")" : ""));
        lines.push(ntText);
      }
      var prayerEn = ((day && day.prayer_en) || "").trim();
      if (prayerEn) {
        if (lines.length) lines.push("");
        lines.push("Prayer");
        lines.push(prayerEn);
        var sourceEn = document.querySelector(".prayer-source");
        var citeEn = sourceEn && (sourceEn.textContent || "").trim();
        if (citeEn) lines.push(citeEn);
      }
    } else {
      if (otText) {
        lines.push("舊約" + (otRef ? "（" + otRef + "）" : ""));
        lines.push(otText);
      }
      if (ntText) {
        if (lines.length) lines.push("");
        lines.push("新約" + (ntRef ? "（" + ntRef + "）" : ""));
        lines.push(ntText);
      }
      var prayer = ((day && day.prayer) || "").trim();
      if (prayer) {
        if (lines.length) lines.push("");
        lines.push("今日禱文");
        lines.push(prayer);
        var source = document.querySelector(".prayer-source");
        var cite = source && (source.textContent || "").trim();
        if (cite) lines.push(cite);
      }
    }
    return lines.join("\n");
  }

  function shareCredit(english) {
    return english
      ? "— Moravian Daily Texts · mannatoday.github.io/daily-texts"
      : "— 摩拉維亞每日箴言 · mannatoday.github.io/daily-texts";
  }

  function showStatus(message) {
    var status = document.getElementById("share-status");
    if (!status) return;
    status.textContent = message;
    window.setTimeout(function () {
      status.textContent = "";
    }, 2200);
  }

  function trackShare(method, english, extra) {
    var params = {
      method: method,
      content_type: "daily_text",
      language: english ? "en" : "zh"
    };
    if (extra) {
      Object.keys(extra).forEach(function (key) {
        params[key] = extra[key];
      });
    }
    track("share", params);
  }

  function copyFallback(text, english) {
    var done = english ? "Copied" : "已複製";
    var fail = english ? "Could not copy" : "無法複製";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () {
          showStatus(done);
          trackShare("copy", english);
        },
        function () { showStatus(fail); }
      );
      return;
    }
    try {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      document.body.removeChild(area);
      showStatus(done);
      trackShare("copy", english);
    } catch (err) {
      showStatus(fail);
    }
  }

  function sharePayload() {
    var day = dayData();
    var english = isEnglish();
    var url = pageUrl(day);
    var title = shareTitle(day, english);
    var body = shareText(day, english);
    var credit = shareCredit(english);
    var shared = body ? body + "\n\n" + credit : credit;
    var text = (body ? body + "\n\n" : "") + url + "\n" + credit;
    return { day: day, english: english, url: url, title: title, shared: shared, text: text };
  }

  function shareLink() {
    var item = sharePayload();
    var payload = { title: item.title, text: item.shared, url: item.url };
    if (typeof navigator.share === "function") {
      navigator.share(payload).then(function () {
        trackShare("link", item.english);
      }).catch(function (err) {
        if (err && err.name === "AbortError") return;
        copyFallback(item.text, item.english);
      });
      return;
    }
    copyFallback(item.text, item.english);
  }

  function shareFacebook() {
    var item = sharePayload();
    var href = "https://www.facebook.com/sharer/sharer.php?u=" + encodeURIComponent(item.url);
    var opened = window.open(href, "facebook-share", "noopener,noreferrer,width=640,height=720");
    if (!opened) {
      copyFallback(item.url, item.english);
      showStatus(item.english ? "Link copied. Paste it on Facebook." : "已複製連結，可貼到 Facebook");
      return;
    }
    trackShare("facebook", item.english);
  }

  function ensureFacebook(panel) {
    if (!panel || panel.querySelector("[data-share='facebook']")) return;
    var actions = document.getElementById("share-actions");
    if (!actions) return;
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "share-panel__action";
    btn.setAttribute("data-share", "facebook");
    btn.textContent = isEnglish() ? "Share on Facebook" : "分享到 Facebook";
    var imageBtn = actions.querySelector("[data-share='image']");
    if (imageBtn) actions.insertBefore(btn, imageBtn);
    else actions.appendChild(btn);
  }

  var cardLoading = null;

  function cardScriptUrl() {
    var src = SHARE_SRC || "";
    if (!src) {
      var scripts = document.getElementsByTagName("script");
      for (var i = 0; i < scripts.length; i++) {
        var href = scripts[i].src || "";
        if (/share\.js(?:\?|$)/.test(href)) {
          src = href;
          break;
        }
      }
    }
    try {
      if (src) return new URL("share-card.js", src).href;
    } catch (err) {}
    return "share-card.js";
  }

  function loadCard() {
    if (window.dailyTextsShareCard) return Promise.resolve(window.dailyTextsShareCard);
    if (cardLoading) return cardLoading;
    cardLoading = new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = cardScriptUrl();
      script.onload = function () { resolve(window.dailyTextsShareCard); };
      script.onerror = function () {
        cardLoading = null;
        reject(new Error("share-card"));
      };
      document.head.appendChild(script);
    });
    return cardLoading;
  }

  function start() {
    var btn = document.getElementById("share-day");
    var panel = document.getElementById("share-panel");
    if (!btn) return;
    if (!panel || typeof panel.showModal !== "function") {
      btn.addEventListener("click", shareLink);
      return;
    }

    ensureFacebook(panel);
    btn.addEventListener("click", function () {
      ensureFacebook(panel);
      panel.showModal();
      btn.setAttribute("aria-expanded", "true");
      var first = panel.querySelector("[data-share='link']");
      if (first) first.focus();
    });
    panel.addEventListener("close", function () {
      btn.setAttribute("aria-expanded", "false");
      var card = document.getElementById("share-card");
      var actions = document.getElementById("share-actions");
      if (card) card.hidden = true;
      if (actions) actions.hidden = false;
    });
    panel.addEventListener("click", function (event) {
      if (event.target === panel) {
        panel.close();
        return;
      }
      var node = event.target && event.target.closest
        ? event.target.closest("[data-share]")
        : null;
      if (!node || node.id === "share-card-go") return;
      var kind = node.getAttribute("data-share");
      var item = sharePayload();
      if (kind === "link") {
        shareLink();
        return;
      }
      if (kind === "facebook") {
        shareFacebook();
        return;
      }
      if (kind === "copy") {
        copyFallback(item.text, item.english);
        return;
      }
      if (kind === "image") {
        loadCard().then(function (card) {
          if (card && card.open) card.open();
        }).catch(function () {
          showStatus(item.english ? "Could not prepare the image" : "圖卡沒有準備好");
        });
      }
    });
    var closeBtn = document.getElementById("share-panel-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", function () { panel.close(); });
    }
  }

  window.dailyTextsShare = {
    track: trackShare,
    status: showStatus,
    payload: sharePayload
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
