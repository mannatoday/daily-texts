// Visitor-local date. Static HTML stays on the Taiwan publish day.
// If this device's calendar date is an earlier published day, open that page.
// A date later than the latest published day is never requested.
(function () {
  "use strict";

  var DATES = ["2026-09-29", "2026-09-30", "2026-10-01", "2026-10-02", "2026-10-03", "2026-10-04", "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-10", "2026-10-11", "2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16", "2026-10-17", "2026-10-18", "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22", "2026-10-23", "2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-07", "2026-11-08", "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-14", "2026-11-15", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"];

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function localISO() {
    try {
      var now = new Date();
      if (isNaN(now.getTime())) return "";
      var y = now.getFullYear();
      var m = now.getMonth() + 1;
      var d = now.getDate();
      if (y < 1000 || m < 1 || m > 12 || d < 1 || d > 31) return "";
      return y + "-" + pad(m) + "-" + pad(d);
    } catch (err) {
      return "";
    }
  }

  function published() {
    var copy = [];
    if (!DATES || !DATES.length) return copy;
    for (var i = 0; i < DATES.length; i++) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(DATES[i])) copy.push(DATES[i]);
    }
    copy.sort();
    return copy;
  }

  function choiceQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      var next = new URLSearchParams();
      var lang = params.get("lang");
      var version = params.get("version");
      if (lang === "zh" || lang === "en") next.set("lang", lang);
      if (version) next.set("version", version);
      var query = next.toString();
      return query ? "?" + query : "";
    } catch (err) {
      return "";
    }
  }

  function isTodayPage() {
    try {
      return /(?:^|\/)today\.html$/.test(window.location.pathname || "");
    } catch (err) {
      return false;
    }
  }

  function pageDate() {
    var link = document.querySelector('link[rel="canonical"]');
    if (!link) return "";
    var match = (link.getAttribute("href") || "").match(/(\d{4}-\d{2}-\d{2})\.html/);
    return match ? match[1] : "";
  }

  function localTarget(dates) {
    var local = localISO();
    if (!local || !dates.length) return "";
    var latest = dates[dates.length - 1];
    if (local > latest) return "";
    for (var i = 0; i < dates.length; i++) {
      if (dates[i] === local) return local;
    }
    return "";
  }

  if (window.__dailyTextsRedirect) return;

  var dates = published();
  var target = localTarget(dates);
  var latest = dates.length ? dates[dates.length - 1] : "";

  if (isTodayPage() && target) {
    var shown = pageDate();
    if (shown && target !== shown) {
      try {
        window.location.replace(target + ".html" + choiceQuery());
      } catch (err) {}
      return;
    }
  }

  function hideArchive(local) {
    var root = document.querySelector(".archive-page");
    if (!root || !local) return;
    var nodes = root.querySelectorAll("[data-date]");
    Array.prototype.forEach.call(nodes, function (node) {
      var day = node.getAttribute("data-date") || "";
      if (!day || day <= local) return;
      var item = node.closest("li");
      if (item) item.classList.add("is-after-local");
      if (node.classList.contains("cal-day")) {
        node.classList.add("is-after-local");
        node.removeAttribute("href");
        node.removeAttribute("aria-current");
        node.setAttribute("aria-disabled", "true");
        node.setAttribute("tabindex", "-1");
      }
    });
    var months = root.querySelectorAll(".archive-month");
    Array.prototype.forEach.call(months, function (month) {
      var items = month.querySelectorAll(".archive-list li");
      if (!items.length) return;
      var hidden = month.querySelectorAll(".archive-list li.is-after-local");
      if (hidden.length === items.length) month.classList.add("is-after-local");
    });
    var opened = root.querySelector(".archive-month[open].is-after-local");
    if (opened) {
      opened.removeAttribute("open");
      var visibleMonth = root.querySelector(".archive-month:not(.is-after-local)");
      if (visibleMonth) visibleMonth.setAttribute("open", "");
    }
    var checked = root.querySelector(".cal-pick:checked");
    if (!checked) return;
    var sheet = checked.closest(".cal-month");
    if (!sheet) return;
    var links = sheet.querySelectorAll("a.cal-day[data-date]");
    if (!links.length) return;
    var blocked = sheet.querySelectorAll("a.cal-day.is-after-local");
    if (blocked.length !== links.length) return;
    var picks = root.querySelectorAll(".cal-month .cal-pick");
    for (var i = picks.length - 1; i >= 0; i--) {
      var month = picks[i].closest(".cal-month");
      if (month && month.querySelector("a.cal-day[data-date]:not(.is-after-local)")) {
        picks[i].checked = true;
        return;
      }
    }
  }

  function applyDom() {
    if (target && latest && target !== latest) {
      var query = choiceQuery();
      var links = document.querySelectorAll('a[href="today.html"]');
      Array.prototype.forEach.call(links, function (link) {
        link.setAttribute("href", target + ".html" + query);
      });
    }
    hideArchive(localISO());
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyDom);
  } else {
    applyDom();
  }
})();
