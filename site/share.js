(function () {
  "use strict";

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

  function trackShare(method, english) {
    track("share", {
      method: method,
      content_type: "daily_text",
      language: english ? "en" : "zh"
    });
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

  function start() {
    var btn = document.getElementById("share-day");
    if (!btn) return;

    btn.addEventListener("click", function () {
      var day = dayData();
      var english = isEnglish();
      var url = pageUrl(day);
      var title = shareTitle(day, english);
      var body = shareText(day, english);
      var credit = shareCredit(english);
      var shared = body ? body + "\n\n" + credit : credit;
      var text = (body ? body + "\n\n" : "") + url + "\n" + credit;
      var payload = { title: title, text: shared, url: url };

      if (typeof navigator.share === "function") {
        navigator.share(payload).then(function () {
          trackShare("system", english);
        }).catch(function (err) {
          if (err && err.name === "AbortError") return;
          copyFallback(text, english);
        });
        return;
      }
      copyFallback(text, english);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
