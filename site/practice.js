(function () {
  "use strict";

  // install.js also loads this file. The flag stops a second copy from running.
  if (window.__dailyTextsPracticeStarted) return;
  window.__dailyTextsPracticeStarted = true;
  window.__dailyTextsPractice = true;

  var READ_KEY = "dailyTexts.daysRead";
  var NOTE_KEY = "dailyTexts.notes";
  var REF_KEY = "dailyTexts.noteRefs";
  var UPDATED_KEY = "dailyTexts.noteUpdated";
  var NOTE_LIMIT = 800;

  function english() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function pageLang() {
    return english() ? "en" : "zh";
  }

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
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
      return true;
    } catch (err) {
      return false;
    }
  }

  function installedApp() {
    return (
      window.matchMedia("(display-mode: standalone)").matches ||
      window.navigator.standalone === true
    );
  }

  function iosBrowser() {
    var ua = window.navigator.userAgent || "";
    var apple =
      /iPad|iPhone|iPod/.test(ua) ||
      (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    return apple && !installedApp();
  }

  // Android phones, including the Facebook and Instagram in-app browsers
  // (their user agents still say Android), when not opened from the home screen.
  function androidBrowser() {
    var ua = window.navigator.userAgent || "";
    return /Android/.test(ua) && !installedApp();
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
      ? [
          { key: "read", label: "Read" },
          { key: "note", label: "Reflect" },
          { key: "pray", label: "Pray" },
        ]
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
      var state = document.createElement("span");
      state.className = "day-steps__state";
      item.appendChild(state);
      stepList.appendChild(item);
      stepEls[step.key] = item;
    });
    var nav = document.querySelector(".day-nav--date");
    if (nav) nav.insertAdjacentElement("afterend", stepList);
    else article.insertBefore(stepList, article.firstChild);

    var note = document.createElement("section");
    note.className = "day-note";
    var noteLabel = document.createElement("h2");
    noteLabel.textContent = en ? "Reflect" : "默想";
    var area = document.createElement("textarea");
    area.rows = 4;
    area.maxLength = NOTE_LIMIT;
    area.value = readMap(NOTE_KEY)[date] || "";
    area.setAttribute(
      "placeholder",
      en
        ? "A note on your conversation with God, your day, and how you feel. It stays on your device. Only you can read it."
        : "記錄每日與神對話、生活與心情筆記。只會存在您的裝置，只有您能看到。"
    );
    area.setAttribute("aria-label", en ? "Reflect" : "默想");
    var saveStatus = document.createElement("p");
    saveStatus.className = "day-note__status";
    saveStatus.setAttribute("role", "status");
    note.appendChild(noteLabel);
    note.appendChild(area);
    note.appendChild(saveStatus);
    if (iosBrowser() || androidBrowser()) {
      var keep = document.createElement("p");
      keep.className = "day-note__keep";
      keep.innerHTML = en
        ? '<a href="install.html">How to turn this site into a phone app</a>'
        : '<a href="install.html">如何把這個網站變成手機 App</a>';
      note.appendChild(keep);
    }

    var prayer = share.querySelector(".prayer-block");
    var shareBar = share.querySelector(".share-bar");
    if (prayer) prayer.parentNode.insertBefore(note, prayer);
    else if (shareBar) shareBar.parentNode.insertBefore(note, shareBar);
    else share.appendChild(note);

    var prayHead = prayer ? prayer.querySelector("h2") : null;
    if (!prayer) {
      var pray = document.createElement("section");
      pray.className = "day-pray";
      prayHead = document.createElement("h2");
      prayHead.textContent = en ? "Pray" : "禱告";
      var prayHint = document.createElement("p");
      prayHint.className = "day-pray__hint";
      prayHint.textContent = en
        ? "Pray with today’s verses in your own words, then tap Amen."
        : "用自己的話，帶著今天的經文禱告，再按阿們。";
      pray.appendChild(prayHead);
      pray.appendChild(prayHint);
      note.insertAdjacentElement("afterend", pray);
    }

    var noteLamp = lamp(noteLabel);
    var prayLamp = lamp(prayHead);
    var wordLamp = lamp(share.querySelector("h2"));

    var amenBtn = document.createElement("button");
    amenBtn.type = "button";
    amenBtn.className = "amen-btn";
    amenBtn.innerHTML =
      '<span class="share-btn__icon" aria-hidden="true">' +
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" ' +
      'stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M12 19.2s-6.2-3.9-6.2-8a3.3 3.3 0 0 1 6.2-1.6 3.3 3.3 0 0 1 6.2 1.6c0 4.1-6.2 8-6.2 8z"/>' +
      '<path d="M9.2 11.1 11.1 13l3.5-3.7"/>' +
      "</svg></span>" +
      '<span class="amen-btn__label"></span>';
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
      share.insertAdjacentElement("afterend", block);
      nodes.forEach(function (node) { block.appendChild(node); });
    }

    var refText = Array.prototype.map.call(refs, function (ref) {
      return (ref.textContent || "").replace(/^[\s—-]+|\s+$/g, "");
    }).join(" · ");

    var noteDirty = false;
    var saveTimer = 0;

    function paint(el, on) {
      if (!el) return;
      el.classList.toggle("is-lit", on);
      var dot = el.querySelector(".practice-lamp");
      if (dot) dot.classList.toggle("is-lit", on);
      var state = el.querySelector(".day-steps__state");
      if (state) state.textContent = on ? (en ? "done" : "已完成") : "";
    }

    function markCurrent(noted, done) {
      var order = [
        { key: "read", on: true },
        { key: "note", on: noted },
        { key: "pray", on: done },
      ];
      var current = "";
      order.forEach(function (step) {
        if (stepEls[step.key] && !step.on && !current) current = step.key;
      });
      order.forEach(function (step) {
        var el = stepEls[step.key];
        if (!el) return;
        if (step.key === current) el.setAttribute("aria-current", "step");
        else el.removeAttribute("aria-current");
      });
    }

    function refresh() {
      var done = !!readMap(READ_KEY)[date];
      var noted = hasText(area.value);
      paint(stepEls.read, true);
      paint(stepEls.note, noted);
      paint(stepEls.pray, done);
      markCurrent(noted, done);
      if (wordLamp) wordLamp.classList.add("is-lit");
      if (noteLamp) noteLamp.classList.toggle("is-lit", noted);
      if (prayLamp) prayLamp.classList.toggle("is-lit", done);
      amenBtn.setAttribute("aria-pressed", done ? "true" : "false");
      var amenLabel = amenBtn.querySelector(".amen-btn__label");
      if (amenLabel) amenLabel.textContent = done ? (en ? "Amen ✓" : "阿們 ✓") : (en ? "Amen" : "阿們");
      var count = streak(readMap(READ_KEY));
      var showStreak = date === iso(new Date()) && count;
      streakLine.textContent = streakLabel(count);
      streakLine.hidden = !showStreak;
    }

    function setSaveStatus(ok) {
      saveStatus.textContent = ok ? (en ? "Saved" : "已存") : (en ? "Couldn't save" : "沒存成");
      saveStatus.classList.toggle("is-error", !ok);
    }

    function persistNote() {
      clearTimeout(saveTimer);
      saveTimer = 0;
      if (!noteDirty) return;
      var all = readMap(NOTE_KEY);
      var refs = readMap(REF_KEY);
      var times = readMap(UPDATED_KEY);
      if (hasText(area.value)) {
        all[date] = area.value.slice(0, NOTE_LIMIT);
        times[date] = new Date().toISOString();
        if (refText) refs[date] = refText;
      } else {
        delete all[date];
        delete refs[date];
        delete times[date];
      }
      var savingText = hasText(area.value);
      var ok = writeMap(NOTE_KEY, all) && writeMap(REF_KEY, refs) && writeMap(UPDATED_KEY, times);
      noteDirty = !ok;
      setSaveStatus(ok);
      if (ok && savingText) track("note_saved", { language: pageLang() });
    }

    area.addEventListener("input", function () {
      noteDirty = true;
      saveStatus.textContent = "";
      saveStatus.classList.remove("is-error");
      refresh();
      clearTimeout(saveTimer);
      saveTimer = setTimeout(persistNote, 300);
    });
    window.addEventListener("pagehide", persistNote);
    amenBtn.addEventListener("click", function () {
      var days = readMap(READ_KEY);
      var completing = !days[date];
      if (days[date]) delete days[date];
      else days[date] = date;
      var ok = writeMap(READ_KEY, days);
      refresh();
      markCalendar();
      if (!ok) setSaveStatus(false);
      else if (completing) track("practice_complete", { language: pageLang() });
    });
    refresh();
    mountTodayChip(date);
    bindDayKeys();
  }

  function mountTodayChip(date) {
    if (!date || date === iso(new Date()) || document.querySelector(".day-today")) return;
    var nav = document.querySelector(".day-nav--date");
    if (!nav) return;
    var link = document.createElement("a");
    link.className = "day-today";
    link.href = "today.html" + window.location.search;
    link.textContent = english() ? "Today" : "今日";
    nav.insertAdjacentElement("afterend", link);
  }

  function goDay(side) {
    var link = document.querySelector(".day-nav--date a.day-nav__" + side);
    if (link) window.location.href = link.href;
  }

  function bindDayKeys() {
    if (document.documentElement.getAttribute("data-day-keys")) return;
    if (!document.querySelector(".day-nav--date")) return;
    document.documentElement.setAttribute("data-day-keys", "1");
    document.addEventListener("keydown", function (event) {
      if (event.altKey || event.metaKey || event.ctrlKey) return;
      var tag = event.target && event.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (event.target && event.target.isContentEditable)) return;
      if (event.key === "ArrowLeft") goDay("prev");
      if (event.key === "ArrowRight") goDay("next");
    });
    var startX = 0;
    var startY = 0;
    document.addEventListener("touchstart", function (event) {
      if (!event.touches || event.touches.length !== 1) return;
      startX = event.touches[0].clientX;
      startY = event.touches[0].clientY;
    }, { passive: true });
    document.addEventListener("touchend", function (event) {
      if (!event.changedTouches || !event.changedTouches.length) return;
      var dx = event.changedTouches[0].clientX - startX;
      var dy = event.changedTouches[0].clientY - startY;
      if (Math.abs(dx) < 56 || Math.abs(dx) < Math.abs(dy)) return;
      goDay(dx > 0 ? "prev" : "next");
    }, { passive: true });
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
    var cal = null;
    Array.prototype.forEach.call(document.querySelectorAll(".cal"), function (node) {
      if (!cal && !node.closest(".cal-pop")) cal = node;
    });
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

  function openHashedDay() {
    var hash = "";
    try { hash = decodeURIComponent((window.location.hash || "").replace(/^#/, "")); } catch (err) { return; }
    if (!/^\d{4}-\d{2}(?:-\d{2})?$/.test(hash)) return;
    var month = document.getElementById("cal-" + hash.slice(0, 7));
    if (month) month.checked = true;
    var day = document.getElementById(hash);
    if (!day) return;
    day.classList.add("cal-day--mark");
    window.setTimeout(function () {
      if (day.scrollIntoView) day.scrollIntoView({ block: "center" });
    }, 0);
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

  var BACKUP_KIND = "daily-texts-practice";
  var BACKUP_VERSION = 2;

  function cleanNote(value) {
    return String(value || "").replace(/^\s+|\s+$/g, "").slice(0, NOTE_LIMIT);
  }

  function timeOf(value) {
    if (typeof value !== "string" || !value) return null;
    var parsed = Date.parse(value);
    return parsed === parsed ? parsed : null;
  }

  function dateMap(value) {
    var out = {};
    if (!value || typeof value !== "object") return out;
    Object.keys(value).forEach(function (key) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(key) && typeof value[key] === "string") out[key] = value[key];
    });
    return out;
  }

  function backupObject() {
    return {
      kind: BACKUP_KIND,
      version: BACKUP_VERSION,
      notes: readMap(NOTE_KEY),
      noteUpdated: readMap(UPDATED_KEY),
      noteRefs: readMap(REF_KEY),
      daysRead: readMap(READ_KEY),
    };
  }

  // Version 1 backups have no timestamps. A note is updated only when the
  // backup is newer than the one on this device. An empty note never replaces
  // one that has text, and a note with no time is left as it is.
  function importPlan(data) {
    if (!data || typeof data !== "object" || data.kind !== BACKUP_KIND) return { error: "format" };
    if (data.version !== 1 && data.version !== 2) return { error: "version" };
    var incomingNotes = dateMap(data.notes);
    var incomingTimes = data.version === 2 ? dateMap(data.noteUpdated) : {};
    var incomingRefs = dateMap(data.noteRefs);
    var incomingDays = dateMap(data.daysRead);
    var notes = readMap(NOTE_KEY);
    var times = readMap(UPDATED_KEY);
    var refs = readMap(REF_KEY);
    var days = readMap(READ_KEY);
    var nextNotes = Object.assign({}, notes);
    var nextTimes = Object.assign({}, times);
    var nextRefs = Object.assign({}, refs);
    var nextDays = Object.assign({}, days);
    var added = 0;
    var updated = 0;
    var kept = 0;
    var readDays = 0;
    Object.keys(incomingNotes).forEach(function (key) {
      var text = cleanNote(incomingNotes[key]);
      if (!text) return;
      var local = cleanNote(notes[key]);
      var backupTime = timeOf(incomingTimes[key]);
      var localTime = timeOf(times[key]);
      if (!local) {
        nextNotes[key] = text;
        nextTimes[key] = backupTime !== null ? incomingTimes[key] : new Date().toISOString();
        if (cleanNote(incomingRefs[key])) nextRefs[key] = String(incomingRefs[key]).replace(/^\s+|\s+$/g, "");
        added++;
        return;
      }
      if (local === text) return;
      if (backupTime !== null && localTime !== null && backupTime > localTime) {
        nextNotes[key] = text;
        nextTimes[key] = incomingTimes[key];
        if (cleanNote(incomingRefs[key])) nextRefs[key] = String(incomingRefs[key]).replace(/^\s+|\s+$/g, "");
        updated++;
        return;
      }
      kept++;
    });
    Object.keys(incomingDays).forEach(function (key) {
      if (!String(incomingDays[key] || "").replace(/\s+/g, "") || nextDays[key]) return;
      nextDays[key] = incomingDays[key];
      readDays++;
    });
    return {
      added: added,
      updated: updated,
      kept: kept,
      readDays: readDays,
      notes: nextNotes,
      times: nextTimes,
      refs: nextRefs,
      days: nextDays,
    };
  }

  function confirmImport(en, plan) {
    if (!plan.added && !plan.updated && plan.readDays) {
      return en
        ? "No note changes. Merge the days you've read?"
        : "筆記沒有變動，會合併讀經紀錄。要匯入嗎？";
    }
    if (en) {
      var line = "Add " + plan.added + ", update " + plan.updated + ".";
      if (plan.kept) line += " Keep " + plan.kept + " already on this device.";
      return line + " Import?";
    }
    var line = "新增 " + plan.added + " 則、更新 " + plan.updated + " 則。";
    if (plan.kept) line += "另外 " + plan.kept + " 則留著這台裝置上的。";
    return line + "要匯入嗎？";
  }

  function applyImport(plan) {
    return writeMap(NOTE_KEY, plan.notes)
      && writeMap(REF_KEY, plan.refs)
      && writeMap(UPDATED_KEY, plan.times)
      && writeMap(READ_KEY, plan.days);
  }

  function downloadBackup() {
    var blob = new Blob([JSON.stringify(backupObject(), null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = "daily-texts-notes.json";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    track("backup_export", { language: pageLang() });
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

  function renderNotebook() {
    var book = document.querySelector(".notebook");
    if (!book) return;
    var entries = savedNotes();
    var copyBtn = document.querySelector(".notebook-copy");
    if (copyBtn) copyBtn.hidden = !entries.length;
    if (!entries.length) {
      if (!book.querySelector(".notebook-empty")) {
        book.innerHTML = "";
      }
      return;
    }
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
  }

  function mountNotebook() {
    var book = document.querySelector(".notebook");
    var en = english();
    if (book) renderNotebook();
    var keep = document.querySelector(".notebook-keep");
    if (keep && iosBrowser()) keep.hidden = false;
    var tools = document.querySelector(".notebook-tools");
    if (!tools || tools.getAttribute("data-ready")) return;
    tools.setAttribute("data-ready", "1");
    tools.hidden = false;
    var status = tools.querySelector(".notebook-status");
    var copyBtn = tools.querySelector(".notebook-copy");
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var text = savedNotes().map(function (entry) {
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
    var exportBtn = tools.querySelector(".notebook-export");
    if (exportBtn) exportBtn.addEventListener("click", downloadBackup);
    var file = tools.querySelector(".notebook-file");
    if (!file) return;
    function say(text) {
      if (status) status.textContent = text;
    }
    file.addEventListener("change", function () {
      var chosen = file.files && file.files[0];
      file.value = "";
      if (!chosen) return;
      var reader = new FileReader();
      reader.onerror = function () {
        say(en ? "Couldn't read that file." : "讀不到這個檔案。");
      };
      reader.onload = function () {
        var data = null;
        try { data = JSON.parse(String(reader.result || "")); } catch (err) {
          say(en ? "This isn't a backup file." : "這不是備份檔。");
          return;
        }
        var plan = importPlan(data);
        if (plan.error === "version") {
          say(en ? "This backup version isn't supported." : "這份備份的版本不支援。");
          return;
        }
        if (plan.error) {
          say(en ? "This isn't a backup file." : "這不是備份檔。");
          return;
        }
        if (!plan.added && !plan.updated && !plan.readDays) {
          say(plan.kept
            ? (en
              ? "Nothing new to import. The notes on this device were kept."
              : "沒有要匯入的新內容。這台裝置上的筆記已保留。")
            : (en ? "Nothing new to import." : "沒有要匯入的新內容。"));
          return;
        }
        if (!window.confirm(confirmImport(en, plan))) {
          say(en ? "Not imported." : "沒有匯入。");
          return;
        }
        if (!applyImport(plan)) {
          say(en ? "Couldn't save. Storage may be full." : "沒存成，儲存空間可能滿了。");
          return;
        }
        say(en ? "Imported." : "已匯入。");
        renderNotebook();
        markCalendar();
        markHome();
      };
      reader.readAsText(chosen);
    });
  }

  function markTab() {
    var file = window.location.pathname.split("/").pop() || "index.html";
    var date = pageDate();
    var active = file;
    if (date && file !== "today.html") {
      active = date === iso(new Date()) ? "today.html" : "archive.html";
    } else if (
      file === "index.html" ||
      file === "install.html" ||
      file === "about.html" ||
      file === "advent-star.html" ||
      file === "sources.html"
    ) {
      active = "more.html";
    }
    Array.prototype.forEach.call(document.querySelectorAll(".tabbar .tab"), function (tab) {
      if (tab.getAttribute("href") === active) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    });
  }

  function pad(n) {
    n = String(n);
    return n.length < 2 ? "0" + n : n;
  }

  function assetUrl(name) {
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try { return new URL(name, manifest.href).href; } catch (err) {}
    }
    return name;
  }

  function dayHref(iso) {
    var href = iso + ".html";
    if (typeof window.dailyTextsLink === "function") return window.dailyTextsLink(href);
    return href;
  }

  function mountDatePicker() {
    var triggers = document.querySelectorAll('.day-nav__title a[href*="archive.html"]');
    if (!triggers.length || document.querySelector(".cal-pop")) return;
    var en = english();
    var pageIso = pageDate();
    Array.prototype.forEach.call(triggers, function (link) {
      link.setAttribute("aria-haspopup", "dialog");
      link.setAttribute("aria-expanded", "false");
    });

    var dialog = document.createElement("dialog");
    dialog.className = "cal-pop";
    dialog.setAttribute("aria-labelledby", "cal-pop-title");
    var panel = document.createElement("div");
    panel.className = "cal-pop__panel";
    var grab = document.createElement("span");
    grab.className = "cal-pop__grab";
    grab.setAttribute("aria-hidden", "true");
    var head = document.createElement("div");
    head.className = "cal-pop__head";
    var title = document.createElement("p");
    title.id = "cal-pop-title";
    title.className = "cal-pop__title";
    title.textContent = en ? "Choose a date" : "選擇日期";
    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "cal-pop__close";
    closeBtn.setAttribute("aria-label", en ? "Close" : "關閉");
    closeBtn.textContent = "×";
    head.appendChild(title);
    head.appendChild(closeBtn);
    var cal = document.createElement("div");
    cal.className = "cal";
    var more = document.createElement("p");
    more.className = "cal-pop__more";
    var archive = document.createElement("a");
    var archiveHref = "archive.html" + (pageIso ? "#" + pageIso : "");
    archive.href = typeof window.dailyTextsLink === "function"
      ? window.dailyTextsLink(archiveHref)
      : archiveHref;
    archive.textContent = en ? "Full calendar" : "完整日曆";
    more.appendChild(archive);
    panel.appendChild(grab);
    panel.appendChild(head);
    panel.appendChild(cal);
    panel.appendChild(more);
    dialog.appendChild(panel);
    document.body.appendChild(dialog);

    function setExpanded(open) {
      Array.prototype.forEach.call(triggers, function (link) {
        link.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }
    dialog.addEventListener("close", function () { setExpanded(false); });
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) dialog.close();
    });
    closeBtn.addEventListener("click", function () { dialog.close(); });

    var built = false;
    var loading = null;

    function loadDates() {
      if (!loading) {
        loading = fetch(assetUrl("dates.json")).then(function (response) {
          if (!response.ok) throw new Error("dates");
          return response.json();
        }).then(function (data) {
          return (data && data.dates || []).filter(function (day) {
            return /^\d{4}-\d{2}-\d{2}$/.test(day);
          }).sort();
        });
      }
      return loading;
    }

    function fill(dates) {
      if (built) return;
      built = true;
      var known = {};
      dates.forEach(function (day) { known[day] = true; });
      if (!dates.length) return;
      var start = dates[0].split("-");
      var end = dates[dates.length - 1].split("-");
      var year = Number(start[0]);
      var month = Number(start[1]);
      var last = Number(end[0]) * 12 + Number(end[1]);
      var months = [];
      while (year * 12 + month <= last) {
        months.push([year, month]);
        month += 1;
        if (month === 13) { month = 1; year += 1; }
      }
      var focus = pageIso ? pageIso.slice(0, 7) : "";
      var todayIso = iso(new Date());
      var names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      months.forEach(function (pair, index) {
        var y = pair[0];
        var m = pair[1];
        var id = "cal-pop-" + y + "-" + pad(m);
        var block = document.createElement("div");
        block.className = "cal-month";
        var pick = document.createElement("input");
        pick.className = "cal-pick";
        pick.type = "radio";
        pick.name = "cal-pop-month";
        pick.id = id;
        if ((focus && focus === y + "-" + pad(m)) || (!focus && index === months.length - 1)) {
          pick.checked = true;
        }
        var sheet = document.createElement("div");
        sheet.className = "cal-sheet";
        var nav = document.createElement("div");
        nav.className = "cal-nav";
        nav.appendChild(monthEdge(months[index - 1], y, "prev", en, names));
        var heading = document.createElement("p");
        heading.className = "cal-nav__title";
        heading.textContent = en ? names[m - 1] + " " + y : y + " 年 " + m + " 月";
        nav.appendChild(heading);
        nav.appendChild(monthEdge(months[index + 1], y, "next", en, names));
        var grid = document.createElement("div");
        grid.className = "cal-grid";
        ["日", "一", "二", "三", "四", "五", "六"].forEach(function (zh, i) {
          var dow = document.createElement("span");
          dow.className = "cal-dow";
          dow.textContent = en ? ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][i] : zh;
          grid.appendChild(dow);
        });
        var first = new Date(y, m - 1, 1);
        var lead = first.getDay();
        var count = new Date(y, m, 0).getDate();
        var cell;
        for (var blank = 0; blank < lead; blank++) {
          cell = document.createElement("span");
          cell.className = "cal-day cal-day--pad";
          grid.appendChild(cell);
        }
        for (var dayNum = 1; dayNum <= count; dayNum++) {
          var isoDay = y + "-" + pad(m) + "-" + pad(dayNum);
          if (!known[isoDay]) {
            cell = document.createElement("span");
            cell.className = "cal-day cal-day--empty";
            cell.textContent = String(dayNum);
            cell.title = en ? "Not published yet" : "尚未出版";
            cell.setAttribute("aria-disabled", "true");
            grid.appendChild(cell);
            continue;
          }
          cell = document.createElement("a");
          cell.className = "cal-day";
          cell.href = dayHref(isoDay);
          cell.setAttribute("data-date", isoDay);
          cell.textContent = String(dayNum);
          if (isoDay === todayIso) {
            cell.className += " cal-day--today";
            cell.setAttribute("aria-current", "date");
          }
          if (isoDay === pageIso) cell.className += " cal-day--mark";
          grid.appendChild(cell);
        }
        sheet.appendChild(nav);
        sheet.appendChild(grid);
        block.appendChild(pick);
        block.appendChild(sheet);
        cal.appendChild(block);
      });
      if (!cal.querySelector(".cal-pick:checked")) {
        var picks = cal.querySelectorAll(".cal-pick");
        if (picks.length) picks[picks.length - 1].checked = true;
      }
      markCalendar();
    }

    function monthEdge(pair, currentYear, side, en, names) {
      if (!pair) {
        var gap = document.createElement("span");
        gap.className = side === "prev" ? "cal-nav__prev" : "cal-nav__next";
        return gap;
      }
      var label = document.createElement("label");
      label.className = side === "prev" ? "cal-nav__prev" : "cal-nav__next";
      label.htmlFor = "cal-pop-" + pair[0] + "-" + pad(pair[1]);
      var text = en ? names[pair[1] - 1] : pair[1] + " 月";
      if (pair[0] !== currentYear) text = en ? text + " " + pair[0] : pair[0] + " 年 " + text;
      label.textContent = side === "prev" ? "‹ " + text : text + " ›";
      return label;
    }

    function open(trigger) {
      if (dialog.open) return;
      setExpanded(true);
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "");
      track("calendar_open", { language: pageLang() });
      loadDates().then(function (dates) {
        fill(dates);
        var current = dialog.querySelector(".cal-day--mark, .cal-day--today");
        if (current && current.focus) current.focus();
      }, function () {
        dialog.close();
        window.location.href = trigger.href;
      });
    }

    Array.prototype.forEach.call(triggers, function (link) {
      link.addEventListener("click", function (event) {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
        event.preventDefault();
        open(link);
      });
    });
    loadDates();
  }

  /* heatmap:begin — pure logic, no DOM. tests/unit/test_heatmap.py runs this block in node. */
  var HM_DAY = 86400000;

  function hmTwo(n) {
    return n < 10 ? "0" + n : String(n);
  }

  function hmIso(ms) {
    var d = new Date(ms);
    return d.getUTCFullYear() + "-" + hmTwo(d.getUTCMonth() + 1) + "-" + hmTwo(d.getUTCDate());
  }

  // "YYYY-MM-DD" to UTC milliseconds, or null when it is not a real calendar date.
  // UTC keeps the day arithmetic free of time zones and daylight saving.
  function hmParse(text) {
    var match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text || "");
    if (!match) return null;
    var ms = Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
    return isNaN(ms) || hmIso(ms) !== text ? null : ms;
  }

  // Weeks start on Sunday. A cell is null when it falls outside [start, today].
  // The window is the last `span` days (default 365), but never earlier than
  // `first`, the first day that has a page.
  function buildHeatmap(opts) {
    var todayMs = hmParse(opts && opts.today);
    if (todayMs === null) return null;
    var firstMs = hmParse(opts.first);
    var span = opts.span > 0 ? Math.floor(opts.span) : 365;
    var startMs = todayMs - (span - 1) * HM_DAY;
    if (firstMs !== null && firstMs > startMs) startMs = firstMs;
    if (startMs > todayMs) startMs = todayMs;
    var read = opts.read || {};
    var notes = opts.notes || {};
    var available = opts.available || null;
    var todayIso = hmIso(todayMs);

    var weeks = [];
    var labels = [];
    var gridStart = startMs - new Date(startMs).getUTCDay() * HM_DAY;
    for (var weekMs = gridStart; weekMs <= todayMs; weekMs += 7 * HM_DAY) {
      var week = [];
      var firstOfMonth = 0;
      var firstMonth = 0;
      for (var weekday = 0; weekday < 7; weekday++) {
        var ms = weekMs + weekday * HM_DAY;
        if (ms < startMs || ms > todayMs) {
          week.push(null);
          continue;
        }
        var iso = hmIso(ms);
        var note = typeof notes[iso] === "string" ? notes[iso].trim() : "";
        week.push({
          date: iso,
          weekday: weekday,
          state: note ? "noted" : read[iso] ? "read" : "none",
          linked: available ? !!available[iso] : true,
          today: iso === todayIso
        });
        var dayOfMonth = Number(iso.slice(8));
        if (!firstMonth) firstMonth = Number(iso.slice(5, 7));
        if (dayOfMonth === 1) firstOfMonth = Number(iso.slice(5, 7));
      }
      if (firstOfMonth) labels.push({ col: weeks.length, month: firstOfMonth });
      else if (!weeks.length) labels.push({ col: 0, month: firstMonth });
      weeks.push(week);
    }
    // The opening label is dropped when the next month starts right after it.
    if (labels.length > 1 && labels[1].col - labels[0].col < 3) labels.shift();

    var year = todayIso.slice(0, 4);
    var month = todayIso.slice(0, 7);
    var summary = { year: 0, month: 0, notes: 0 };
    Object.keys(read).forEach(function (key) {
      if (!read[key] || hmParse(key) === null || key > todayIso) return;
      if (key.slice(0, 4) === year) summary.year += 1;
      if (key.slice(0, 7) === month) summary.month += 1;
    });
    Object.keys(notes).forEach(function (key) {
      if (typeof notes[key] !== "string" || !notes[key].trim()) return;
      if (hmParse(key) === null || key > todayIso) return;
      if (key.slice(0, 4) === year) summary.notes += 1;
    });
    return { weeks: weeks, labels: labels, summary: summary, start: hmIso(startMs), end: todayIso };
  }
  /* heatmap:end */

  function heatmapText(key) {
    var en = english();
    var text = {
      title: en ? "Your year" : "年度紀錄",
      none: en ? "Not read" : "未讀",
      read: en ? "Read" : "已讀",
      noted: en ? "With a note" : "有默想",
      scroll: en ? "Reading record by day, scrolls sideways" : "每日讀經紀錄，可左右捲動",
      view: en ? "Calendar view" : "月曆檢視",
      month: en ? "Month" : "月",
      year: en ? "Year" : "年"
    };
    return text[key];
  }

  function heatmapSummary(summary) {
    if (english()) {
      return "Read " + summary.year + (summary.year === 1 ? " day" : " days") + " this year, " +
        summary.month + " this month, " + summary.notes + (summary.notes === 1 ? " note" : " notes");
    }
    return "今年讀了 " + summary.year + " 天，本月 " + summary.month + " 天，默想 " + summary.notes + " 則";
  }

  function heatmapCellLabel(cell) {
    var parts = cell.date.split("-");
    var month = Number(parts[1]);
    var day = Number(parts[2]);
    var state = heatmapText(cell.state);
    if (english()) {
      var names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      var days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
      return days[cell.weekday] + ", " + names[month - 1] + " " + day + ": " + state;
    }
    var zhDays = ["日", "一", "二", "三", "四", "五", "六"];
    return month + " 月 " + day + " 日（星期" + zhDays[cell.weekday] + "）：" + state;
  }

  function heatmapMonthName(month) {
    if (english()) {
      return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][month - 1];
    }
    return month + " 月";
  }

  function mountHeatmap() {
    var cal = document.querySelector("main .cal");
    if (!cal || cal.closest(".cal-pop") || document.querySelector(".heatmap")) return;
    var available = {};
    var first = "";
    Array.prototype.forEach.call(document.querySelectorAll("main a.cal-day[data-date]"), function (link) {
      var date = link.getAttribute("data-date") || "";
      available[date] = true;
      if (!first || date < first) first = date;
    });
    if (!first) return;
    var model = buildHeatmap({
      today: iso(new Date()),
      first: first,
      read: readMap(READ_KEY),
      notes: readMap(NOTE_KEY),
      available: available
    });
    if (!model || !model.weeks.length) return;

    var section = document.createElement("section");
    section.className = "heatmap";
    section.setAttribute("aria-labelledby", "heatmap-title");
    section.hidden = true;

    var title = document.createElement("h2");
    title.className = "heatmap__title";
    title.id = "heatmap-title";
    title.textContent = heatmapText("title");
    section.appendChild(title);

    var summary = document.createElement("p");
    summary.className = "heatmap__summary";
    summary.textContent = heatmapSummary(model.summary);
    section.appendChild(summary);

    var scroll = document.createElement("div");
    scroll.className = "heatmap__scroll";
    scroll.tabIndex = 0;
    scroll.setAttribute("role", "group");
    scroll.setAttribute("aria-label", heatmapText("scroll"));
    var grid = document.createElement("div");
    grid.className = "heatmap__grid";
    grid.style.setProperty("--hm-cols", String(model.weeks.length));

    model.labels.forEach(function (label) {
      var node = document.createElement("span");
      node.className = "heatmap__month";
      node.textContent = heatmapMonthName(label.month);
      node.style.gridRow = "1";
      node.style.gridColumn = label.col + 2 + " / span 3";
      grid.appendChild(node);
    });
    var dowNames = english() ? ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"] : ["日", "一", "二", "三", "四", "五", "六"];
    dowNames.forEach(function (name, index) {
      if (!name) return;
      var node = document.createElement("span");
      node.className = "heatmap__dow";
      node.textContent = name;
      node.style.gridRow = String(index + 2);
      node.style.gridColumn = "1";
      grid.appendChild(node);
    });
    model.weeks.forEach(function (week, col) {
      week.forEach(function (cell, row) {
        if (!cell) return;
        var label = heatmapCellLabel(cell);
        var node = document.createElement(cell.linked ? "a" : "span");
        node.className = "heatmap__cell heatmap__cell--" + cell.state + (cell.today ? " heatmap__cell--today" : "");
        node.setAttribute("aria-label", label);
        node.title = label;
        if (cell.linked) {
          node.setAttribute("href", cell.date + ".html");
          // The month calendar above is the keyboard path; 90+ extra tab stops would bury it.
          node.tabIndex = -1;
        }
        node.style.gridRow = String(row + 2);
        node.style.gridColumn = String(col + 2);
        grid.appendChild(node);
      });
    });
    scroll.appendChild(grid);
    section.appendChild(scroll);

    var legend = document.createElement("p");
    legend.className = "heatmap__legend";
    ["none", "read", "noted"].forEach(function (state) {
      var swatch = document.createElement("span");
      swatch.className = "heatmap__cell heatmap__cell--" + state;
      swatch.setAttribute("aria-hidden", "true");
      var text = document.createElement("span");
      text.textContent = heatmapText(state);
      legend.appendChild(swatch);
      legend.appendChild(text);
    });
    section.appendChild(legend);

    cal.parentNode.insertBefore(section, cal.nextSibling);

    // 月｜年: the month calendar stays the default; the year grid is one tap away.
    var switcher = document.createElement("div");
    switcher.className = "cal-view";
    switcher.setAttribute("role", "group");
    switcher.setAttribute("aria-label", heatmapText("view"));
    var buttons = {};
    ["month", "year"].forEach(function (name) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "cal-view__btn";
      button.textContent = heatmapText(name);
      button.setAttribute("aria-pressed", name === "month" ? "true" : "false");
      button.addEventListener("click", function () {
        var year = name === "year";
        cal.hidden = year;
        section.hidden = !year;
        buttons.month.setAttribute("aria-pressed", year ? "false" : "true");
        buttons.year.setAttribute("aria-pressed", year ? "true" : "false");
        // Newest weeks are on the right; scrolling only works once the grid is visible.
        if (year) {
          try { scroll.scrollLeft = scroll.scrollWidth; } catch (err) {}
        }
      });
      buttons[name] = button;
      switcher.appendChild(button);
    });
    var before = cal.previousElementSibling;
    var streakLine = before && before.classList.contains("practice-streak") ? before : null;
    var streakHidden = streakLine ? streakLine.hidden : true;
    var anchor = streakLine || cal;
    anchor.parentNode.insertBefore(switcher, anchor);
    buttons.year.addEventListener("click", function () {
      // The year view stays purely encouraging, so the streak line only shows in the month view.
      if (streakLine) streakLine.hidden = true;
    });
    buttons.month.addEventListener("click", function () {
      if (streakLine) streakLine.hidden = streakHidden;
    });
  }

  /* advent:begin — pure logic, no DOM. tests/unit/test_advent.py runs this block in node. */
  // The star has 25 points: 24 rays, one per day from 1 to 24 December, and a
  // centre point that lights on 25 December. Season and rays use calendar dates
  // so the design does not depend on the liturgical calendar.
  var ADVENT_RAYS = 24;

  // Returns null outside 1 to 25 December, so the star only appears in its season.
  function buildAdvent(opts) {
    var today = opts && opts.today;
    var match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(today || "");
    if (!match || match[2] !== "12") return null;
    var day = Number(match[3]);
    if (day < 1 || day > 25) return null;
    var year = match[1];
    var read = (opts && opts.read) || {};
    var rays = [];
    var litRays = 0;
    for (var k = 1; k <= ADVENT_RAYS; k++) {
      var key = year + "-12-" + (k < 10 ? "0" + k : String(k));
      var lit = k <= day && !!read[key];
      if (lit) litRays += 1;
      rays.push({ day: k, date: key, lit: lit, today: k === day });
    }
    var centreKey = year + "-12-25";
    var centreLit = day === 25 && !!read[centreKey];
    return {
      year: year,
      today: today,
      rays: rays,
      centre: { date: centreKey, lit: centreLit },
      litRays: litRays,
      // Days 1 to today that have passed, so the text can say "N of 24" honestly.
      elapsed: day > ADVENT_RAYS ? ADVENT_RAYS : day
    };
  }

  // A stylised 24-ray sunburst with a centre point. Not an exact copy of the
  // Herrnhut star, whose facets are three-dimensional; check against an official
  // picture before printing it as a reference.
  function adventPaths(cx, cy, outer, inner, half) {
    var out = [];
    for (var i = 0; i < ADVENT_RAYS; i++) {
      var angle = (i * 2 * Math.PI) / ADVENT_RAYS - Math.PI / 2;
      var tip = [cx + outer * Math.cos(angle), cy + outer * Math.sin(angle)];
      var baseAngleL = angle - half;
      var baseAngleR = angle + half;
      var left = [cx + inner * Math.cos(baseAngleL), cy + inner * Math.sin(baseAngleL)];
      var right = [cx + inner * Math.cos(baseAngleR), cy + inner * Math.sin(baseAngleR)];
      out.push([tip, left, right].map(function (p) {
        return p[0].toFixed(2) + "," + p[1].toFixed(2);
      }).join(" "));
    }
    return out;
  }
  /* advent:end */

  function adventText(key, values) {
    values = values || {};
    var en = english();
    var text = {
      title: en ? "Advent star" : "降臨節星星",
      note: en
        ? "From 1 to 24 December, one ray lights up for each day you read. The centre lights on 25 December."
        : "12 月 1 日到 24 日，每讀一天亮起一道光芒；12 月 25 日讀經後，中心也會亮起。",
      summary: en
        ? (values.lit + " of 24 rays lit" + (values.centre ? " · centre lit" : ""))
        : ("已點亮 " + values.lit + " / 24 道光" + (values.centre ? " · 中心已亮" : "")),
      label: en
        ? "Advent star: " + values.lit + " of 24 days read"
        : "降臨節星星：已讀 " + values.lit + " / 24 天",
      more: en ? "About this star →" : "這顆星星的由來 →"
    };
    return text[key];
  }

  // One star, built once per page. `compact` drops the note and shrinks it, for the
  // home card, notebook and daily page. `headingTag` keeps the page's heading order.
  function adventSection(model, compact, headingTag) {
    var section = document.createElement("section");
    section.className = "advent" + (compact ? " advent--compact" : "");
    section.setAttribute("aria-labelledby", "advent-title");

    var title = document.createElement(headingTag);
    title.className = "advent__title";
    title.id = "advent-title";
    title.textContent = adventText("title");
    section.appendChild(title);

    if (!compact) {
      var note = document.createElement("p");
      note.className = "advent__note";
      note.textContent = adventText("note");
      section.appendChild(note);
    }

    var size = 240;
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 " + size + " " + size);
    svg.setAttribute("class", "advent__star");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", adventText("label", { lit: model.litRays }));
    var c = size / 2;
    var paths = adventPaths(c, c, 112, 36, Math.PI / 24);
    model.rays.forEach(function (ray, index) {
      var poly = document.createElementNS(ns, "polygon");
      poly.setAttribute("points", paths[index]);
      poly.setAttribute("class", "advent__ray" + (ray.lit ? " advent__ray--lit" : "") +
        (ray.today ? " advent__ray--today" : ""));
      var t = document.createElementNS(ns, "title");
      t.textContent = english() ? "Dec " + ray.day : "12 月 " + ray.day + " 日";
      poly.appendChild(t);
      svg.appendChild(poly);
    });
    var centre = document.createElementNS(ns, "polygon");
    var r = 16;
    centre.setAttribute("points", [
      [c, c - r], [c + r * 0.6, c], [c, c + r], [c - r * 0.6, c]
    ].map(function (p) { return p[0] + "," + p[1]; }).join(" "));
    centre.setAttribute("class", "advent__centre" + (model.centre.lit ? " advent__centre--lit" : ""));
    svg.appendChild(centre);
    section.appendChild(svg);

    var summary = document.createElement("p");
    summary.className = "advent__summary";
    summary.textContent = adventText("summary", { lit: model.litRays, centre: model.centre.lit });
    section.appendChild(summary);

    // The star's story lives on its own page; a relative link stays in the page's language.
    var more = document.createElement("a");
    more.className = "advent__more";
    more.href = "advent-star.html";
    more.textContent = adventText("more");
    section.appendChild(more);
    return section;
  }

  // Each page gets at most one star, placed where it reads naturally:
  // calendar (full, under the month grid), home card, notebook, daily page.
  function mountAdvent() {
    if (document.querySelector(".advent")) return;
    var model = buildAdvent({ today: iso(new Date()), read: readMap(READ_KEY) });
    if (!model) return;

    var cal = document.querySelector("main .cal");
    if (cal && !cal.closest(".cal-pop")) {
      // Below the year grid when it is there, so the star follows whichever view is open.
      var after = cal.nextElementSibling;
      if (!after || !after.classList.contains("heatmap")) after = cal;
      after.parentNode.insertBefore(adventSection(model, false, "h2"), after.nextSibling);
      return;
    }
    var home = document.querySelector("section.today-open");
    if (home) {
      home.appendChild(adventSection(model, true, "p"));
      return;
    }
    var notebook = document.querySelector("main section.notebook");
    if (notebook) {
      notebook.parentNode.insertBefore(adventSection(model, true, "h2"), notebook);
      return;
    }
    var share = document.querySelector("article .day-share");
    if (share) {
      share.parentNode.insertBefore(adventSection(model, true, "p"), share.nextSibling);
    }
  }

  function start() {
    var date = pageDate();
    if (date) mountDay(date);
    openThisMonth();
    openHashedDay();
    markCalendar();
    mountHeatmap();
    mountAdvent();
    markHome();
    mountNotebook();
    markTab();
    mountDatePicker();
    markInstalled();
  }

  function markInstalled() {
    if (!installedApp()) return;
    var row = document.querySelector("[data-more-install]");
    if (!row) return;
    var en = english();
    row.removeAttribute("href");
    row.setAttribute("aria-disabled", "true");
    var title = row.querySelector(".more-row__title");
    var desc = row.querySelector(".more-row__desc");
    if (title) title.textContent = en ? "Installed ✓" : "已安裝 ✓";
    if (desc) {
      desc.textContent = en
        ? "You opened this from the home-screen icon."
        : "你已從主畫面的圖示打開。";
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
