(function () {
  "use strict";

  var READ_KEY = "dailyTexts.daysRead";
  var NOTE_KEY = "dailyTexts.notes";
  var REF_KEY = "dailyTexts.noteRefs";

  function english() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function readMap(key) {
    try {
      var value = JSON.parse(window.localStorage.getItem(key) || "{}");
      return value && typeof value === "object" ? value : {};
    } catch (err) {
      return {};
    }
  }

  function writeMap(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (err) {}
  }

  function pageDate() {
    var el = document.getElementById("day-data");
    if (!el) return "";
    try {
      return JSON.parse(el.textContent || "{}").date || "";
    } catch (err) {
      return "";
    }
  }

  function iso(day) {
    var month = String(day.getMonth() + 1);
    var date = String(day.getDate());
    if (month.length < 2) month = "0" + month;
    if (date.length < 2) date = "0" + date;
    return day.getFullYear() + "-" + month + "-" + date;
  }

  function shift(day, amount) {
    var next = new Date(day.getFullYear(), day.getMonth(), day.getDate());
    next.setDate(next.getDate() + amount);
    return next;
  }

  function streak(daysRead) {
    var cursor = new Date();
    cursor = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate());
    if (!daysRead[iso(cursor)]) cursor = shift(cursor, -1);
    var count = 0;
    while (daysRead[iso(cursor)]) {
      count += 1;
      cursor = shift(cursor, -1);
    }
    return count;
  }

  function streakLabel(count) {
    if (!count) return "";
    if (english()) return count === 1 ? "1 day" : count + " days";
    return "連續 " + count + " 天";
  }

  function button(className, label) {
    var el = document.createElement("button");
    el.type = "button";
    el.className = className;
    el.textContent = label;
    return el;
  }

  function lamp(heading) {
    if (!heading) return null;
    var el = document.createElement("span");
    el.className = "practice-lamp";
    el.setAttribute("aria-hidden", "true");
    heading.insertBefore(el, heading.firstChild);
    return el;
  }

  function hasText(value) {
    return !!String(value || "").replace(/\s+/g, "");
  }

  function mountDay(date) {
    var article = document.querySelector("article");
    var share = document.querySelector(".day-share");
    if (!article || !share || document.querySelector(".day-note")) return;
    var en = english();
    var refs = share.querySelectorAll("p.ref");

    var stepNames = en
      ? [{ key: "read", label: "Read" }, { key: "note", label: "Reflect" }]
      : [
          { key: "read", label: "讀經" },
          { key: "note", label: "默想" },
          { key: "pray", label: "禱告" },
        ];
    var stepList = document.createElement("ol");
    stepList.className = "day-steps";
    var stepEls = {};
    stepNames.forEach(function (step, index) {
      if (index) {
        var arrow = document.createElement("li");
        arrow.className = "day-steps__arrow";
        arrow.setAttribute("aria-hidden", "true");
        arrow.textContent = "→";
        stepList.appendChild(arrow);
      }
      var item = document.createElement("li");
      item.className = "day-steps__item";
      var dot = document.createElement("span");
      dot.className = "practice-lamp";
      dot.setAttribute("aria-hidden", "true");
      item.appendChild(dot);
      item.appendChild(document.createTextNode(step.label));
      stepList.appendChild(item);
      stepEls[step.key] = item;
    });
    var nav = document.querySelector(".day-nav--date");
    if (nav) nav.insertAdjacentElement("afterend", stepList);
    else article.insertBefore(stepList, article.firstChild);

    var note = document.createElement("section");
    note.className = "day-note";
    var noteLabel = document.createElement("h2");
    noteLabel.textContent = en ? "A note" : "默想";
    var area = document.createElement("textarea");
    area.rows = 4;
    area.maxLength = 800;
    area.value = readMap(NOTE_KEY)[date] || "";
    area.setAttribute(
      "placeholder",
      en
        ? "A note on your conversation with God, your day, and how you feel. It stays on your device. Only you can read it."
        : "記錄每日與神對話、生活與心情筆記。只會存在你的裝置，只有你看到。"
    );
    area.setAttribute("aria-label", en ? "A note" : "默想");
    note.appendChild(noteLabel);
    note.appendChild(area);

    var prayer = share.querySelector(".prayer-block");
    var shareBar = share.querySelector(".share-bar");
    if (prayer) prayer.parentNode.insertBefore(note, prayer);
    else if (shareBar) shareBar.parentNode.insertBefore(note, shareBar);
    else share.appendChild(note);

    var noteLamp = lamp(noteLabel);
    var prayLamp = lamp(prayer ? prayer.querySelector("h2") : null);
    var wordLamp = lamp(share.querySelector("h2"));

    var amenBtn = button("amen-btn", en ? "Amen" : "阿們");
    var streakLine = document.createElement("span");
    streakLine.className = "practice-streak";
    streakLine.hidden = true;
    if (shareBar) {
      var shareBtn = shareBar.querySelector(".share-btn");
      shareBar.insertBefore(amenBtn, shareBtn || shareBar.firstChild);
      if (shareBtn) shareBtn.insertAdjacentElement("afterend", streakLine);
      else amenBtn.insertAdjacentElement("afterend", streakLine);
    } else {
      var bar = document.createElement("div");
      bar.className = "share-bar";
      bar.appendChild(amenBtn);
      bar.appendChild(streakLine);
      share.appendChild(bar);
    }

    var readingsHead = null;
    Array.prototype.forEach.call(article.querySelectorAll("h2"), function (heading) {
      var text = (heading.textContent || "").replace(/\s+/g, "");
      if (text === "經文選讀" || text === "Readings") readingsHead = heading;
    });
    if (readingsHead) {
      var nodes = [readingsHead];
      var sibling = readingsHead.nextElementSibling;
      while (sibling && sibling.tagName === "P" && sibling.classList.contains("reading")) {
        nodes.push(sibling);
        sibling = sibling.nextElementSibling;
      }
      var block = document.createElement("section");
      block.className = "day-readings";
      var optional = document.createElement("span");
      optional.className = "day-readings__optional";
      optional.textContent = en ? "Optional" : "選做";
      readingsHead.appendChild(optional);
      share.insertAdjacentElement("afterend", block);
      nodes.forEach(function (node) { block.appendChild(node); });
    }

    var refText = Array.prototype.map.call(refs, function (ref) {
      return (ref.textContent || "").replace(/^[\s—-]+|\s+$/g, "");
    }).join(" · ");

    function paint(el, on) {
      if (!el) return;
      el.classList.toggle("is-lit", on);
      var dot = el.querySelector(".practice-lamp");
      if (dot) dot.classList.toggle("is-lit", on);
    }

    function refresh() {
      var done = !!readMap(READ_KEY)[date];
      var noted = hasText(area.value) || done;
      paint(stepEls.read, true);
      paint(stepEls.note, noted);
      paint(stepEls.pray, done);
      if (wordLamp) wordLamp.classList.add("is-lit");
      if (noteLamp) noteLamp.classList.toggle("is-lit", noted);
      if (prayLamp) prayLamp.classList.toggle("is-lit", done);
      amenBtn.setAttribute("aria-pressed", done ? "true" : "false");
      var count = done ? streak(readMap(READ_KEY)) : 0;
      streakLine.textContent = streakLabel(count);
      streakLine.hidden = !count;
    }

    area.addEventListener("input", function () {
      var all = readMap(NOTE_KEY);
      if (hasText(area.value)) all[date] = area.value;
      else delete all[date];
      writeMap(NOTE_KEY, all);
      if (refText) {
        var saved = readMap(REF_KEY);
        saved[date] = refText;
        writeMap(REF_KEY, saved);
      }
      refresh();
    });
    amenBtn.addEventListener("click", function () {
      var days = readMap(READ_KEY);
      if (days[date]) delete days[date];
      else days[date] = date;
      writeMap(READ_KEY, days);
      refresh();
      markCalendar();
    });
    refresh();
  }

  function markCalendar() {
    var days = readMap(READ_KEY);
    var links = document.querySelectorAll("a.cal-day");
    if (!links.length) return;
    Array.prototype.forEach.call(links, function (link) {
      var date = link.getAttribute("data-date") || "";
      if (!date) {
        var match = (link.getAttribute("href") || "").match(/(\d{4}-\d{2}-\d{2})/);
        date = match ? match[1] : "";
      }
      if (date && days[date]) link.classList.add("cal-day--read");
      else link.classList.remove("cal-day--read");
    });
    var cal = document.querySelector(".cal");
    if (!cal) return;
    var line = cal.previousElementSibling;
    if (!line || !line.classList.contains("practice-streak")) {
      line = document.createElement("p");
      line.className = "practice-streak";
      cal.parentNode.insertBefore(line, cal);
    }
    var count = streak(days);
    line.textContent = streakLabel(count);
    line.hidden = !count;
  }

  function markHome() {
    var home = document.querySelector(".today-open");
    if (!home) return;
    var count = streak(readMap(READ_KEY));
    var line = home.querySelector(".practice-streak");
    if (!count) {
      if (line) line.hidden = true;
      return;
    }
    if (!line) {
      line = document.createElement("p");
      line.className = "practice-streak";
      var dateLine = home.querySelector(".today-open__date");
      if (dateLine) dateLine.insertAdjacentElement("afterend", line);
      else home.insertBefore(line, home.firstChild);
    }
    line.hidden = false;
    line.textContent = streakLabel(count);
  }

  function openThisMonth() {
    var now = new Date();
    var month = String(now.getMonth() + 1);
    if (month.length < 2) month = "0" + month;
    var pick = document.getElementById("cal-" + now.getFullYear() + "-" + month);
    if (pick) pick.checked = true;
  }

  function dayLabel(date) {
    var parts = date.split("-");
    var day = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    var sameYear = day.getFullYear() === new Date().getFullYear();
    if (english()) {
      var options = { weekday: "long", month: "long", day: "numeric" };
      if (!sameYear) options.year = "numeric";
      return day.toLocaleDateString("en-US", options);
    }
    var label = day.getMonth() + 1 + " 月 " + day.getDate() + " 日 星期" + "日一二三四五六".charAt(day.getDay());
    return sameYear ? label : day.getFullYear() + " 年 " + label;
  }

  function savedNotes() {
    var notes = readMap(NOTE_KEY);
    var refs = readMap(REF_KEY);
    return Object.keys(notes)
      .filter(function (date) {
        return /^\d{4}-\d{2}-\d{2}$/.test(date) && String(notes[date] || "").replace(/\s+/g, "");
      })
      .sort()
      .reverse()
      .map(function (date) {
        return { date: date, text: String(notes[date]).replace(/^\s+|\s+$/g, ""), refs: refs[date] || "" };
      });
  }

  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      return;
    }
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (err) {}
    document.body.removeChild(area);
    done(ok);
  }

  function mountNotebook() {
    var book = document.querySelector(".notebook");
    if (!book) return;
    var entries = savedNotes();
    if (!entries.length) return;
    var en = english();

    var list = document.createElement("ol");
    list.className = "notebook-list";
    entries.forEach(function (entry) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.className = "notebook-entry";
      link.href = entry.date + ".html";
      var when = document.createElement("span");
      when.className = "notebook-entry__date";
      when.textContent = dayLabel(entry.date);
      link.appendChild(when);
      if (entry.refs) {
        var refs = document.createElement("span");
        refs.className = "notebook-entry__refs";
        refs.textContent = entry.refs;
        link.appendChild(refs);
      }
      var text = document.createElement("span");
      text.className = "notebook-entry__text";
      text.textContent = entry.text;
      link.appendChild(text);
      item.appendChild(link);
      list.appendChild(item);
    });
    book.innerHTML = "";
    book.appendChild(list);

    var tools = document.querySelector(".notebook-tools");
    if (!tools) return;
    tools.hidden = false;
    var copyBtn = tools.querySelector(".notebook-copy");
    var status = tools.querySelector(".notebook-status");
    copyBtn.addEventListener("click", function () {
      var text = entries.map(function (entry) {
        var head = entry.date + (entry.refs ? "  " + entry.refs : "");
        return head + "\n" + entry.text;
      }).join("\n\n");
      copyText(text, function (ok) {
        status.textContent = ok
          ? (en ? "Copied. Paste it into your notes." : "已複製，可以貼到備忘錄。")
          : (en ? "Could not copy." : "無法複製。");
      });
    });
  }

  function markTab() {
    var file = window.location.pathname.split("/").pop() || "index.html";
    Array.prototype.forEach.call(document.querySelectorAll(".tabbar .tab"), function (tab) {
      if (tab.getAttribute("href") === file) tab.setAttribute("aria-current", "page");
    });
  }

  function start() {
    var date = pageDate();
    if (date) mountDay(date);
    openThisMonth();
    markCalendar();
    markHome();
    mountNotebook();
    markTab();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
