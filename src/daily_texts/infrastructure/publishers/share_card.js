// Share image card. Drawn in the browser when the reader asks for a picture.
// Layout (wrapLines, excerptVerse, layoutCard) stays free of the canvas so it
// can be checked on its own. The page loads this file only after "share image".
(function (root) {
  "use strict";

  var PUBLIC_DOMAIN = { CUV: true, KJV: true };
  // 避頭尾: these may not start a line, and the opening marks may not end one.
  var NO_START = "，。、；：？！」』）〕】…—·・％” ";
  var NO_END = "「『（〔【《〈“";
  var LINE = 1.6;
  var META_LINE = 1.45;
  // Losungen Nutzungsbedingungen: every published copy of the text carries this.
  var LOSUNGEN_CREDIT =
    "© Evangelische Brüder-Unität – Herrnhuter Brüdergemeine · losungen.de";
  var SIZES = {
    card: { width: 1080, height: 1350 },
    story: { width: 1080, height: 1920 }
  };
  // Main verse text is at least 7:1 on both grounds. Lamp stays on the rule;
  // reference text uses a darker bronze on the cream card so it stays readable.
  var THEMES = {
    light: {
      bg: "#f7f6f2",
      text: "#161613",
      muted: "#3a3a36",
      accent: "#5c4214",
      rule: "#c9973c"
    },
    dark: {
      bg: "#121211",
      text: "#f4f2ec",
      muted: "#dddacf",
      accent: "#e4c48a",
      rule: "#d8ad5a"
    }
  };

  function isHan(ch) {
    var code = ch.codePointAt(0);
    return (code >= 0x3400 && code <= 0x9fff) || (code >= 0xf900 && code <= 0xfaff);
  }

  function isCjkPunct(ch) {
    return "，。、；：？！「」『』（）〔〕【】—…·・％《》〈〉“”".indexOf(ch) >= 0;
  }

  function prepareVerse(text) {
    var flat = String(text || "")
      .replace(/[ \t\u3000]*\n[ \t\u3000]*/g, " ")
      .replace(/[ \t\u3000]+/g, " ")
      .trim();
    var out = "";
    for (var i = 0; i < flat.length; i++) {
      var ch = flat.charAt(i);
      if (ch !== " ") {
        out += ch;
        continue;
      }
      var prev = out ? out.charAt(out.length - 1) : "";
      var next = flat.charAt(i + 1);
      if (!prev || !next) continue;
      // CUV keeps a space before 神. Other spaces between Han are poetry breaks.
      if (next === "神") {
        out += " ";
        continue;
      }
      if ((isHan(prev) || isCjkPunct(prev)) && (isHan(next) || isCjkPunct(next))) continue;
      out += " ";
    }
    return out;
  }

  function lastChar(text) {
    var chars = Array.from(text);
    return chars.length ? chars[chars.length - 1] : "";
  }

  function dropLast(text) {
    var chars = Array.from(text);
    chars.pop();
    return chars.join("");
  }

  function tokensOf(text) {
    var chars = Array.from(text);
    var tokens = [];
    for (var i = 0; i < chars.length; i++) {
      var ch = chars[i];
      if (ch === " " && chars[i + 1] === "神") {
        tokens.push(" 神");
        i++;
        continue;
      }
      if (/[A-Za-z0-9\u2019]/i.test(ch)) {
        var word = ch;
        while (i + 1 < chars.length && /[A-Za-z0-9\u2019]/i.test(chars[i + 1])) {
          i++;
          word += chars[i];
        }
        tokens.push(word);
        continue;
      }
      tokens.push(ch);
    }
    return tokens;
  }

  function wrapEnglish(text, maxWidth, measure) {
    var words = text.split(/ +/).filter(Boolean);
    var lines = [];
    var line = "";
    words.forEach(function (word) {
      var trial = line ? line + " " + word : word;
      if (line && measure(trial) > maxWidth) {
        lines.push(line);
        line = word;
      } else {
        line = trial;
      }
    });
    if (line) lines.push(line);
    return lines;
  }

  function wrapChinese(text, maxWidth, measure) {
    var tokens = tokensOf(text);
    var lines = [];
    var i = 0;
    while (i < tokens.length) {
      var start = i;
      var line = "";
      while (i < tokens.length) {
        var trial = line + tokens[i];
        if (line && measure(trial) > maxWidth) break;
        line = trial;
        i++;
      }
      while (
        line &&
        i < tokens.length &&
        tokens[i - 1] &&
        tokens[i - 1].length === 1 &&
        NO_END.indexOf(lastChar(line)) >= 0 &&
        Array.from(line).length > 1
      ) {
        line = dropLast(line);
        i--;
      }
      var pulled = 0;
      while (
        i < tokens.length &&
        tokens[i].length === 1 &&
        NO_START.indexOf(tokens[i]) >= 0 &&
        pulled < 3
      ) {
        line += tokens[i];
        i++;
        pulled++;
      }
      if (!line && i < tokens.length) {
        line = tokens[i];
        i++;
      }
      if (line) lines.push(line);
      if (i === start) i++;
    }
    return lines;
  }

  function wrapLines(text, maxWidth, measure) {
    var value = String(text || "");
    if (!value) return [];
    if (isHan(value) || /[\u3400-\u9fff]/.test(value)) return wrapChinese(value, maxWidth, measure);
    return wrapEnglish(value, maxWidth, measure);
  }

  function excerptVerse(text, english) {
    var source = prepareVerse(text);
    var enders = english ? ".!?;" : "。！？；";
    var chars = Array.from(source);
    var cut = -1;
    for (var i = 0; i < chars.length; i++) {
      if (enders.indexOf(chars[i]) < 0) continue;
      if (english && chars[i] === "." && /[0-9]/.test(chars[i + 1] || "")) continue;
      cut = i;
      break;
    }
    var sentence = cut >= 0 ? chars.slice(0, cut + 1).join("") : source;
    var shortened = sentence !== source;
    if (english) {
      var words = sentence.split(/ +/).filter(Boolean);
      if (words.length > 25) {
        sentence = words.slice(0, 25).join(" ");
        shortened = true;
      }
    } else if (Array.from(sentence).length > 40) {
      sentence = Array.from(sentence).slice(0, 40).join("");
      shortened = true;
    }
    if (shortened) {
      sentence = sentence.replace(/[，。、；：？！,.!?;:：\s]+$/, "");
      if (sentence.charAt(sentence.length - 1) !== "…") sentence += "…";
    }
    return { text: sentence, shortened: shortened };
  }

  function markExcerpt(ref, english) {
    var tag = english ? "(excerpt)" : "（節錄）";
    if (!ref) return tag;
    if (ref.indexOf(tag) >= 0) return ref;
    return english ? ref + " " + tag : ref + tag;
  }

  function blockOf(text, size, weight, maxWidth, measure, lineHeight) {
    if (!text) return { lines: [], height: 0, size: size, weight: weight };
    var lines = wrapLines(text, maxWidth, function (sample) {
      return measure(sample, size, weight);
    });
    return {
      lines: lines,
      height: lines.length * size * lineHeight,
      size: size,
      weight: weight
    };
  }

  function assemble(texts, sizes, maxWidth, measure) {
    var ot = blockOf(texts.ot, sizes.ot, 500, maxWidth, measure, LINE);
    var otRefSize = Math.max(28, Math.round(sizes.ot * 0.42));
    var otRef = blockOf(texts.otRef, otRefSize, 400, maxWidth, measure, META_LINE);
    var nt = blockOf(texts.nt, sizes.nt, 500, maxWidth, measure, LINE);
    var ntRefSize = Math.max(26, Math.round(sizes.nt * 0.46));
    var ntRef = blockOf(texts.ntRef, ntRefSize, 400, maxWidth, measure, META_LINE);
    var prayer = blockOf(texts.prayer, sizes.prayer, 400, maxWidth, measure, LINE);
    var source = blockOf(texts.prayerSource, 26, 400, maxWidth, measure, META_LINE);
    var height = ot.height + (otRef.lines.length ? 16 + otRef.height : 0);
    if (texts.nt) height += 48 + nt.height;
    if (ntRef.lines.length) height += 12 + ntRef.height;
    if (texts.prayer) height += 40 + prayer.height;
    if (source.lines.length) height += 12 + source.height;
    return {
      height: height,
      ot: ot,
      otRef: otRef,
      nt: nt,
      ntRef: ntRef,
      prayer: prayer,
      source: source
    };
  }

  function searchSizes(texts, maxWidth, budget, measure) {
    var otSize = 72;
    var ntSize = 52;
    var prayerSize = 48;
    var packed = null;
    for (var guard = 0; guard < 40; guard++) {
      packed = assemble(
        texts,
        { ot: otSize, nt: ntSize, prayer: prayerSize },
        maxWidth,
        measure
      );
      if (packed.height <= budget) return packed;
      if (texts.prayer && prayerSize > 40) {
        prayerSize -= 4;
        continue;
      }
      if (otSize > 44) {
        otSize -= 4;
        if (texts.nt && ntSize > 40 && ntSize > otSize - 20) ntSize -= 4;
        continue;
      }
      if (texts.nt && ntSize > 40) {
        ntSize -= 4;
        continue;
      }
      return null;
    }
    return packed && packed.height <= budget ? packed : null;
  }

  function layoutCard(input, measure) {
    var width = input.width;
    var height = input.height;
    var english = !!input.english;
    var marginX = Math.round(width * 0.08);
    var marginY = Math.round(height * 0.08);
    // Serif side bearings sit outside the measured advance. Keep that ink
    // inside the 8% margin instead of letting a full line touch the crop.
    var innerW = width - marginX * 2 - 40;
    var theme = THEMES[input.dark ? "dark" : "light"];
    var texts = {
      ot: input.ot || "",
      otRef: input.otRef || "",
      nt: input.content === "ot" ? "" : input.nt || "",
      ntRef: input.content === "ot" ? "" : input.ntRef || "",
      prayer: input.content === "prayer" ? input.prayer || "" : "",
      prayerSource: input.content === "prayer" ? input.prayerSource || "" : ""
    };
    var prayerFits = true;
    var excerpted = !!input.excerpted;

    function footerParts() {
      var noticeSize = 22;
      var parts = {
        date: blockOf(input.date, 30, 400, innerW, measure, META_LINE),
        brand: blockOf(input.brand, 28, 500, innerW, measure, META_LINE),
        url: blockOf(input.url, 24, 400, innerW, measure, META_LINE),
        version: blockOf(input.versionLabel, 22, 400, innerW, measure, META_LINE),
        notice: blockOf(input.notice, noticeSize, 400, innerW, measure, META_LINE),
        credit: blockOf(LOSUNGEN_CREDIT, 20, 400, innerW, measure, META_LINE)
      };
      var footer = 2 + 22;
      footer += parts.brand.height + 8 + parts.url.height + 8 + parts.version.height;
      if (parts.notice.lines.length) footer += 8 + parts.notice.height;
      if (parts.credit.lines.length) footer += 8 + parts.credit.height;
      return { parts: parts, footer: footer };
    }

    var chrome = footerParts();
    var bodyTop = marginY + chrome.parts.date.height + 40;
    var footerTop = height - marginY - chrome.footer;
    var budget = footerTop - 36 - bodyTop;
    // A floor here used to push the verse into the footer on a short frame.
    if (budget < 0) budget = 0;

    var packed = searchSizes(texts, innerW, budget, measure);
    if (!packed && texts.prayer) {
      prayerFits = false;
      texts.prayer = "";
      texts.prayerSource = "";
      packed = searchSizes(texts, innerW, budget, measure);
    }
    if (!packed && texts.nt) {
      var ntCut = excerptVerse(texts.nt, english);
      texts.nt = ntCut.text;
      texts.ntRef = markExcerpt(input.ntRef || "", english);
      excerpted = true;
      packed = searchSizes(texts, innerW, budget, measure);
    }
    if (!packed && texts.ot) {
      var otCut = excerptVerse(texts.ot, english);
      texts.ot = otCut.text;
      texts.otRef = markExcerpt(input.otRef || "", english);
      excerpted = true;
      packed = searchSizes(texts, innerW, budget, measure);
    }
    if (!packed || packed.height > budget) {
      // A short frame (the 1200×630 preview) can still be too small after one
      // excerpt. Keep clipping and stepping the type down until the body sits
      // above the footer. Days that already fit never enter this loop.
      var fitSize = 40;
      var guard = 0;
      function clipFurther(text) {
        var chars = Array.from(String(text || "").replace(/…+$/, ""));
        if (chars.length <= 8) return "";
        var keep = Math.max(8, chars.length - Math.max(6, Math.round(chars.length * 0.2)));
        if (keep >= chars.length) keep = chars.length - 1;
        var cut = chars.slice(0, keep).join("").replace(/[，。、；：？！,.!?;:：\s]+$/, "");
        if (!cut || Array.from(cut).length >= chars.length) return "";
        return cut + "…";
      }
      while (guard < 80) {
        guard++;
        packed = assemble(
          texts,
          { ot: fitSize, nt: fitSize, prayer: fitSize },
          innerW,
          measure
        );
        if (packed.height <= budget) break;
        if (texts.nt && Array.from(texts.nt).length > 8) {
          texts.nt = clipFurther(texts.nt);
          texts.ntRef = markExcerpt(input.ntRef || "", english);
          excerpted = true;
          continue;
        }
        if (texts.ot && Array.from(texts.ot).length > 8) {
          texts.ot = clipFurther(texts.ot);
          texts.otRef = markExcerpt(input.otRef || "", english);
          excerpted = true;
          continue;
        }
        if (fitSize > 20) {
          fitSize -= 2;
          continue;
        }
        break;
      }
    }

    var y = bodyTop + Math.max(0, (budget - packed.height) / 2);
    var center = width / 2;
    var items = [];

    function addText(block, color, lineHeight) {
      if (!block.lines.length) return;
      items.push({
        kind: "text",
        lines: block.lines,
        x: center,
        y: y,
        size: block.size,
        weight: block.weight,
        color: color,
        lineHeight: lineHeight
      });
      y += block.height;
    }

    items.push({
      kind: "text",
      lines: chrome.parts.date.lines,
      x: center,
      y: marginY,
      size: 30,
      weight: 400,
      color: theme.muted,
      lineHeight: META_LINE
    });
    addText(packed.ot, theme.text, LINE);
    if (packed.otRef.lines.length) y += 16;
    addText(packed.otRef, theme.accent, META_LINE);
    if (texts.nt) y += 48;
    addText(packed.nt, theme.text, LINE);
    if (packed.ntRef.lines.length) y += 12;
    addText(packed.ntRef, theme.accent, META_LINE);
    if (texts.prayer) y += 40;
    addText(packed.prayer, theme.text, LINE);
    if (packed.source.lines.length) y += 12;
    addText(packed.source, theme.muted, META_LINE);

    var ruleW = 140;
    var footY = footerTop;
    items.push({
      kind: "rule",
      x: (width - ruleW) / 2,
      y: footY,
      w: ruleW,
      h: 2,
      color: theme.rule
    });
    footY += 24;
    function addFoot(block, color, gapAfter) {
      if (!block.lines.length) return;
      items.push({
        kind: "text",
        lines: block.lines,
        x: center,
        y: footY,
        size: block.size,
        weight: block.weight,
        color: color,
        lineHeight: META_LINE
      });
      footY += block.height + (gapAfter || 0);
    }
    addFoot(chrome.parts.brand, theme.text, 8);
    addFoot(chrome.parts.url, theme.muted, 8);
    addFoot(
      chrome.parts.version,
      theme.muted,
      chrome.parts.notice.lines.length || chrome.parts.credit.lines.length ? 8 : 0
    );
    addFoot(chrome.parts.notice, theme.muted, chrome.parts.credit.lines.length ? 8 : 0);
    addFoot(chrome.parts.credit, theme.muted, 0);

    return {
      width: width,
      height: height,
      bg: theme.bg,
      items: items,
      prayerFits: prayerFits,
      excerpted: excerpted,
      marginX: marginX,
      marginY: marginY
    };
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

  function refFor(block, english) {
    if (!block) return "";
    return english
      ? block.reference || block.reference_zh || ""
      : block.reference_zh || block.reference || "";
  }

  function labelFor(day, english, code) {
    var list = (day && (english ? day.english_versions : day.versions)) || [];
    for (var i = 0; i < list.length; i++) {
      if (list[i].code === code) return list[i].label || code;
    }
    return code;
  }

  function verseFor(block, code) {
    if (!block || !block.translations) return "";
    var text = block.translations[code];
    return text ? String(text).trim() : "";
  }

  function prayerCitation() {
    var el = document.querySelector(".prayer-source");
    if (!el) return "";
    var copy = el.cloneNode(true);
    var listen = copy.querySelector(".prayer-listen");
    if (listen) listen.remove();
    return (copy.textContent || "").replace(/^[\s—–-]+/, "").replace(/\s+/g, " ").trim();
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

  function trackShare(method, english, extra) {
    if (root.dailyTextsShare && root.dailyTextsShare.track) {
      root.dailyTextsShare.track(method, english, extra);
      return;
    }
    try {
      if (typeof gtag === "function") {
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
        gtag("event", "share", params);
      }
    } catch (err) {}
  }

  function showStatus(message) {
    if (root.dailyTextsShare && root.dailyTextsShare.status) {
      root.dailyTextsShare.status(message);
      return;
    }
  }

  function selected(name, fallback) {
    var node = document.querySelector('input[name="' + name + '"]:checked');
    return node ? node.value : fallback;
  }

  function cardSpec() {
    var day = dayData() || {};
    var english = isEnglish();
    var useCurrent = !!(document.getElementById("share-card-current") || {}).checked;
    var current = root.__dailyTextsVersion || "";
    var pd = english ? "KJV" : "CUV";
    var code = pd;
    if (useCurrent && current && verseFor(day.ot, current)) code = current;
    var copyrighted = !PUBLIC_DOMAIN[code];
    var otFull = verseFor(day.ot, code);
    var ntFull = verseFor(day.nt, code);
    var otCut = copyrighted ? excerptVerse(otFull, english) : { text: prepareVerse(otFull), shortened: false };
    var ntCut = copyrighted ? excerptVerse(ntFull, english) : { text: prepareVerse(ntFull), shortened: false };
    var otRef = refFor(day.ot, english);
    var ntRef = refFor(day.nt, english);
    var prayer = english ? (day.prayer_en || "").trim() : (day.prayer || "").trim();
    var size = SIZES[selected("share-card-size", "card")] || SIZES.card;
    var notices = day.notices || {};
    return {
      width: size.width,
      height: size.height,
      dark: selected("share-card-theme", "light") === "dark",
      english: english,
      content: selected("share-card-content", "both"),
      date: english ? day.date_title_en || day.date || "" : day.date_title_zh || day.date || "",
      brand: english ? "Moravian Daily Texts" : "摩拉維亞每日箴言",
      url: "mannatoday.github.io/daily-texts",
      ot: otCut.text,
      nt: ntCut.text,
      otRef: otCut.shortened ? markExcerpt(otRef, english) : otRef,
      ntRef: ntCut.shortened ? markExcerpt(ntRef, english) : ntRef,
      prayer: prepareVerse(prayer),
      prayerSource: prayer ? prayerCitation() : "",
      versionLabel: labelFor(day, english, code),
      notice: copyrighted ? notices[code] || "" : "",
      excerpted: !!(otCut.shortened || ntCut.shortened),
      otFull: prepareVerse(otFull),
      ntFull: prepareVerse(ntFull),
      otRefRaw: otRef,
      ntRefRaw: ntRef,
      code: code,
      hasCurrent: !!(current && current !== pd && verseFor(day.ot, current)),
      currentLabel: current ? labelFor(day, english, current) : "",
      hasPrayer: !!prayer,
      dateStamp: day.date || "today",
      shareUrl: pageUrl(day)
    };
  }

  function altText(spec, layout) {
    var parts = [spec.date, spec.otFull, spec.otRefRaw];
    if (spec.content !== "ot") parts.push(spec.ntFull, spec.ntRefRaw);
    if (spec.content === "prayer" && layout.prayerFits) {
      parts.push(spec.prayer, spec.prayerSource);
    }
    var text = parts.filter(Boolean).join(" ");
    if (layout.excerpted || spec.excerpted) {
      var refs = [spec.otRefRaw, spec.content === "ot" ? "" : spec.ntRefRaw].filter(Boolean).join(spec.english ? "; " : "、");
      text += spec.english
        ? " The image is an excerpt. Full text: " + refs + "."
        : " 圖卡為節錄，完整經文見本頁（" + refs + "）。";
    }
    return text;
  }

  function noteText(spec, layout) {
    if (!(layout.excerpted || spec.excerpted)) return "";
    var refs = [spec.otRefRaw, spec.content === "ot" ? "" : spec.ntRefRaw].filter(Boolean);
    if (spec.english) {
      return "Excerpt only. Full text: " + refs.join("; ") + ".";
    }
    return "圖卡為節錄。完整經文見本頁（" + refs.join("、") + "）。";
  }

  function canvasMeasure(ctx) {
    return function (text, size, weight) {
      ctx.font = (weight || 400) + " " + size + 'px "Noto Serif TC", "Songti TC", serif';
      return ctx.measureText(text || "").width;
    };
  }

  function draw(ctx, layout) {
    ctx.clearRect(0, 0, layout.width, layout.height);
    ctx.fillStyle = layout.bg;
    ctx.fillRect(0, 0, layout.width, layout.height);
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    layout.items.forEach(function (item) {
      if (item.kind === "rule") {
        ctx.fillStyle = item.color;
        ctx.fillRect(item.x, item.y, item.w, item.h);
        return;
      }
      ctx.fillStyle = item.color;
      ctx.font = item.weight + " " + item.size + 'px "Noto Serif TC", "Songti TC", serif';
      var y = item.y;
      item.lines.forEach(function (line) {
        ctx.fillText(line, item.x, y);
        y += item.size * item.lineHeight;
      });
    });
  }

  function fontsReady() {
    var fonts = document.fonts;
    if (!fonts) return Promise.resolve();
    var load = fonts.load('500 64px "Noto Serif TC"').catch(function () {});
    var body = fonts.load('400 32px "Noto Serif TC"').catch(function () {});
    var timeout = new Promise(function (resolve) {
      setTimeout(resolve, 2500);
    });
    return Promise.race([Promise.all([fonts.ready, load, body]), timeout]);
  }

  function canShareFile() {
    try {
      return !!(
        navigator.canShare &&
        navigator.canShare({
          files: [new File(["png"], "daily-texts.png", { type: "image/png" })]
        })
      );
    } catch (err) {
      return false;
    }
  }

  function downloadBlob(blob, name) {
    var link = document.createElement("a");
    var url = URL.createObjectURL(blob);
    link.href = url;
    link.download = name;
    link.rel = "noopener";
    link.style.display = "none";
    // Outside the modal. A download started from inside <dialog> is dropped
    // by desktop Chrome and Safari.
    document.body.appendChild(link);
    link.click();
    setTimeout(function () {
      if (link.parentNode) link.parentNode.removeChild(link);
      URL.revokeObjectURL(url);
    }, 60000);
  }

  // Reader downloads stay PNG. The repo's generated cards are JPEG; this
  // file is one picture on the reader's device, and the share sheet already
  // accepts image/png.
  function canvasFileSync(canvas, name) {
    if (!canvas || !canvas.toDataURL) return null;
    var dataUrl = canvas.toDataURL("image/png");
    var comma = dataUrl.indexOf(",");
    if (comma < 0) return null;
    var binary = atob(dataUrl.slice(comma + 1));
    var bytes = new Uint8Array(binary.length);
    for (var i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return {
      blob: new Blob([bytes], { type: "image/png" }),
      name: name,
      file: new File([bytes], name, { type: "image/png" })
    };
  }

  var drawing = 0;

  function refresh() {
    if (typeof document === "undefined") return;
    var canvas = document.getElementById("share-card-canvas");
    var note = document.getElementById("share-card-note");
    var prayerInput = document.querySelector('input[name="share-card-content"][value="prayer"]');
    var bothInput = document.querySelector('input[name="share-card-content"][value="both"]');
    var currentWrap = document.getElementById("share-card-current-wrap");
    var currentLabel = document.getElementById("share-card-current-label");
    var go = document.getElementById("share-card-go");
    if (!canvas || !canvas.getContext) return;
    var spec = cardSpec();
    if (currentWrap) currentWrap.hidden = !spec.hasCurrent;
    if (currentLabel) {
      currentLabel.textContent = spec.english
        ? "Use the version I'm reading (" + spec.currentLabel + ")"
        : "用我正在讀的譯本（" + spec.currentLabel + "）";
    }
    if (prayerInput) {
      var prayerLabel = prayerInput.closest("label");
      if (!spec.hasPrayer) {
        if (prayerLabel) prayerLabel.hidden = true;
        prayerInput.disabled = true;
      } else if (prayerLabel) {
        prayerLabel.hidden = false;
      }
    }
    var ctx = canvas.getContext("2d");
    var measure = canvasMeasure(ctx);
    var layout = layoutCard(spec, measure);
    if (spec.content === "prayer" && !layout.prayerFits && bothInput) {
      bothInput.checked = true;
    }
    if (prayerInput && spec.hasPrayer) {
      var probe = layoutCard(
        {
          width: spec.width,
          height: spec.height,
          dark: spec.dark,
          english: spec.english,
          content: "prayer",
          date: spec.date,
          brand: spec.brand,
          url: spec.url,
          ot: spec.ot,
          nt: spec.nt,
          otRef: spec.otRef,
          ntRef: spec.ntRef,
          prayer: spec.prayer,
          prayerSource: spec.prayerSource,
          versionLabel: spec.versionLabel,
          notice: spec.notice,
          excerpted: spec.excerpted
        },
        measure
      );
      prayerInput.disabled = !probe.prayerFits;
      if (prayerInput.disabled && prayerInput.checked && bothInput) bothInput.checked = true;
      if (spec.content === "prayer" && !probe.prayerFits) layout = layoutCard(cardSpec(), measure);
    }
    canvas.width = layout.width;
    canvas.height = layout.height;
    draw(ctx, layout);
    var description = altText(spec, layout);
    canvas.setAttribute("aria-label", description);
    if (note) note.textContent = noteText(spec, layout);
    if (go) {
      go.textContent = spec.english ? "Download card" : "下載圖卡";
      go.setAttribute("data-share-mode", "image_download");
    }
    var system = document.getElementById("share-card-system");
    var shareable = canShareFile();
    if (system) {
      system.hidden = !shareable;
      system.classList.toggle("share-panel__action--primary", shareable);
    }
    if (go) go.classList.toggle("share-panel__action--primary", !shareable);
    canvas._shareSpec = spec;
  }

  function cardContext() {
    var canvas = document.getElementById("share-card-canvas");
    var spec = (canvas && canvas._shareSpec) || cardSpec();
    return {
      canvas: canvas,
      spec: spec,
      english: !!spec.english,
      theme: spec.dark ? "dark" : "light",
      size: spec.height > 1500 ? "story" : "card"
    };
  }

  function fileForCard(ctx) {
    var name = "daily-texts-" + (ctx.spec.dateStamp || "today") + ".png";
    return canvasFileSync(ctx.canvas, name);
  }

  function downloadCard() {
    var ctx = cardContext();
    var item = fileForCard(ctx);
    if (!item) {
      showStatus(ctx.english ? "Could not prepare the image" : "圖卡沒有準備好");
      return;
    }
    downloadBlob(item.blob, item.name);
    trackShare("image_download", ctx.english, { theme: ctx.theme, size: ctx.size });
    showStatus(ctx.english ? "Downloaded" : "已下載");
  }

  function shareImageFile() {
    var ctx = cardContext();
    var item = fileForCard(ctx);
    if (!item) {
      showStatus(ctx.english ? "Could not prepare the image" : "圖卡沒有準備好");
      return;
    }
    // Files only. A page URL in the same share makes Facebook post the link
    // and drop the picture. The sheet itself lists Facebook on the phone.
    var payload = { files: [item.file] };
    var shared = false;
    try {
      shared = !!(navigator.canShare && navigator.canShare(payload) && navigator.share);
    } catch (err) {
      shared = false;
    }
    if (!shared) {
      downloadBlob(item.blob, item.name);
      trackShare("image_download", ctx.english, { theme: ctx.theme, size: ctx.size });
      showStatus(ctx.english ? "Downloaded" : "已下載");
      return;
    }
    navigator.share(payload).then(function () {
      trackShare("image_share", ctx.english, { theme: ctx.theme, size: ctx.size });
    }).catch(function (err) {
      if (err && err.name === "AbortError") return;
      downloadBlob(item.blob, item.name);
      trackShare("image_download", ctx.english, { theme: ctx.theme, size: ctx.size });
      showStatus(ctx.english ? "Downloaded" : "已下載");
    });
  }

  function bind() {
    if (bind.done || typeof document === "undefined") return;
    var panel = document.getElementById("share-panel");
    var card = document.getElementById("share-card");
    if (!panel || !card) return;
    bind.done = true;
    var back = document.getElementById("share-card-back");
    var go = document.getElementById("share-card-go");
    if (go && !document.getElementById("share-card-system")) {
      var system = document.createElement("button");
      system.type = "button";
      system.id = "share-card-system";
      system.className = "share-panel__action";
      system.hidden = true;
      system.textContent = isEnglish() ? "Share image" : "分享圖片";
      go.insertAdjacentElement("beforebegin", system);
      system.addEventListener("click", shareImageFile);
    }
    card.addEventListener("change", function () {
      refresh();
    });
    if (back) {
      back.addEventListener("click", function () {
        card.hidden = true;
        var actions = document.getElementById("share-actions");
        if (actions) actions.hidden = false;
      });
    }
    if (go) go.addEventListener("click", downloadCard);
  }

  function open() {
    bind();
    var actions = document.getElementById("share-actions");
    var card = document.getElementById("share-card");
    var note = document.getElementById("share-card-note");
    if (actions) actions.hidden = true;
    if (card) card.hidden = false;
    if (note) {
      note.textContent = isEnglish() ? "Preparing the image…" : "正在準備圖卡…";
    }
    var ticket = ++drawing;
    fontsReady().then(function () {
      if (ticket !== drawing) return;
      refresh();
      var back = document.getElementById("share-card-back");
      if (back) back.focus();
    });
  }

  var api = {
    open: open,
    refresh: refresh,
    wrapLines: wrapLines,
    excerptVerse: excerptVerse,
    prepareVerse: prepareVerse,
    layoutCard: layoutCard,
    cardSpec: cardSpec,
    draw: draw,
    LOSUNGEN_CREDIT: LOSUNGEN_CREDIT,
    NO_START: NO_START,
    THEMES: THEMES
  };
  root.dailyTextsShareCard = api;
  if (typeof module === "object" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : typeof global !== "undefined" ? global : this);
