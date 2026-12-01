(function () {
  "use strict";

  var READ_KEY = "dailyTexts.daysRead";
  var NOTE_KEY = "dailyTexts.notes";
  var STEP_KEY = "dailyTexts.steps";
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

  function stepsFor(date) {
    var steps = readMap(STEP_KEY)[date] || {};
    return { read: !!steps.read, note: !!steps.note, pray: !!steps.pray };
  }

  function setStep(date, name, on) {
    var all = readMap(STEP_KEY);
    var steps = all[date] || {};
    steps[name] = !!on;
    all[date] = steps;
    writeMap(STEP_KEY, all);
  }

  function button(className, label) {
    var el = document.createElement("button");
    el.type = "button";
    el.className = className;
    el.textContent = label;
    return el;
  }

  function paintSteps(list, steps) {
    var names = ["read", "note", "pray"];
    var current = "read";
    if (steps.read) current = "note";
    if (steps.note) current = "pray";
    Array.prototype.forEach.call(list.children, function (item, index) {
      var el = item.firstChild;
      var on = !!steps[names[index]];
      el.setAttribute("aria-pressed", on ? "true" : "false");
      if (!steps.pray && names[index] === current) el.setAttribute("aria-current", "step");
      else el.removeAttribute("aria-current");
    });
  }

  function mountDay(date) {
    var article = document.querySelector("article");
    var share = document.querySelector(".day-share");
    if (!article || !share || document.querySelector(".day-steps")) return;
    var en = english();

    var list = document.createElement("ol");
    list.className = "day-steps";
    (en ? ["Read", "Reflect", "Pray"] : ["讀經", "默想", "禱告"]).forEach(function (label) {
      var item = document.createElement("li");
      item.appendChild(button("day-steps__btn", label));
      list.appendChild(item);
    });
    var nav = document.querySelector(".day-nav--date");
    if (nav) nav.insertAdjacentElement("afterend", list);
    else article.insertBefore(list, article.firstChild);

    var streakLine = document.createElement("p");
    streakLine.className = "practice-streak";
    streakLine.hidden = true;
    list.insertAdjacentElement("afterend", streakLine);

    var refs = share.querySelectorAll("p.ref");
    var anchor = refs.length ? refs[refs.length - 1] : share;
    var readBtn = button("day-flow-btn", "");
    anchor.insertAdjacentElement("afterend", readBtn);

    var note = document.createElement("section");
    note.className = "day-note";
    var noteLabel = document.createElement("h2");
    noteLabel.textContent = en ? "A note" : "默想";
    var area = document.createElement("textarea");
    area.rows = 3;
    area.maxLength = 800;
    area.value = readMap(NOTE_KEY)[date] || "";
    area.setAttribute(
      "placeholder",
      en ? "A sentence is enough. It stays on this device." : "寫一句就好，只留在這台裝置。"
    );
    var hint = document.createElement("p");
    hint.className = "day-note__hint";
    hint.textContent = en
      ? "Only you can read this, on this device."
      : "寫下的字只留在這台裝置，只有你看得到。";
    var saveBtn = button("day-flow-btn", "");
    note.appendChild(noteLabel);
    note.appendChild(area);
    note.appendChild(hint);
    note.appendChild(saveBtn);

    var prayer = share.querySelector(".prayer-block");
    if (prayer) prayer.parentNode.insertBefore(note, prayer);
    else readBtn.insertAdjacentElement("afterend", note);

    var amenWrap = document.createElement("div");
    amenWrap.className = "day-amen";
    var amenBtn = button("day-flow-btn", "");
    amenWrap.appendChild(amenBtn);
    if (prayer) prayer.insertAdjacentElement("afterend", amenWrap);
    else note.insertAdjacentElement("afterend", amenWrap);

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
      var optional = document.createElement("p");
      optional.className = "day-readings__optional";
      optional.textContent = en ? "Optional" : "選做";
      share.insertAdjacentElement("afterend", block);
      block.appendChild(optional);
      nodes.forEach(function (node) { block.appendChild(node); });
    }

    function refresh() {
      var steps = stepsFor(date);
      paintSteps(list, steps);
      readBtn.textContent = steps.read
        ? (en ? "Read" : "已讀")
        : (en ? "I've read these" : "這兩節讀完了");
      readBtn.setAttribute("aria-pressed", steps.read ? "true" : "false");
      saveBtn.textContent = steps.note ? (en ? "Saved" : "已記下") : (en ? "Save" : "記下");
      saveBtn.setAttribute("aria-pressed", steps.note ? "true" : "false");
      amenBtn.textContent = steps.pray ? (en ? "Finished" : "今日已讀") : (en ? "Amen" : "阿們");
      amenBtn.setAttribute("aria-pressed", steps.pray ? "true" : "false");
      var count = streak(readMap(READ_KEY));
      streakLine.textContent = streakLabel(count);
      streakLine.hidden = !count;
    }

    function go(target) {
      if (target && target.scrollIntoView) {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }

    list.children[0].firstChild.addEventListener("click", function () { go(share); });
    list.children[1].firstChild.addEventListener("click", function () { go(note); });
    list.children[2].firstChild.addEventListener("click", function () { go(prayer || amenWrap); });

    readBtn.addEventListener("click", function () {
      setStep(date, "read", true);
      refresh();
      go(note);
    });
    var refText = Array.prototype.map.call(refs, function (ref) {
      return (ref.textContent || "").replace(/^[\s—-]+|\s+$/g, "");
    }).join(" · ");

    function keepRefs() {
      if (!refText) return;
      var all = readMap(REF_KEY);
      all[date] = refText;
      writeMap(REF_KEY, all);
    }

    saveBtn.addEventListener("click", function () {
      var all = readMap(NOTE_KEY);
      var text = area.value.replace(/^\s+|\s+$/g, "");
      if (text) all[date] = text;
      else delete all[date];
      writeMap(NOTE_KEY, all);
      keepRefs();
      setStep(date, "note", true);
      refresh();
    });
    area.addEventListener("input", function () {
      var all = readMap(NOTE_KEY);
      all[date] = area.value;
      writeMap(NOTE_KEY, all);
      keepRefs();
    });
    amenBtn.addEventListener("click", function () {
      var days = readMap(READ_KEY);
      days[date] = date;
      writeMap(READ_KEY, days);
      setStep(date, "read", true);
      setStep(date, "pray", true);
      if (area.value.replace(/^\s+|\s+$/g, "")) setStep(date, "note", true);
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
