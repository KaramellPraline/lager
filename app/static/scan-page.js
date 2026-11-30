/* KP Lager – Seite /scan: Modi Öffnen · Einräumen (Doppeltipp = Sammeln) · Entnehmen · Projekt.
 * Die Kamera/Erkennung steckt in qrscan.js (KPQr); hier nur Ablauf und Rückmeldung.
 * Einstellungen kommen als data-Attribute von #scan-root (data-project, data-beep). */
(function () {
  "use strict";
  var root = document.getElementById("scan-root");
  if (!root || !window.KPQr) return;
  var $ = function (id) { return document.getElementById(id); };
  var project = root.dataset.project ? Number(root.dataset.project) : null;
  var mode = project ? "project" : "open", target = null, last = "", lastAt = 0, inflight = {};
  var video = $("cam"), log = $("log"), hint = $("hint"), camBox = $("cam-box"), ring = $("cam-ring");
  var putBtn = document.querySelector('.seg button[data-mode="put"]');
  var pending = [];  // Sammelmodus: [{code, name, isNew}]

  // --- Rückmeldung: Piepton (WebAudio, braucht einen ersten Tipp), Vibration, Rahmen-Blitz ------
  var BEEP = root.dataset.beep !== "0", actx = null;
  function unlock() {
    if (!BEEP) return;
    try {
      if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)();
      if (actx.state === "suspended") actx.resume();
    } catch (e) { BEEP = false; }
  }
  document.addEventListener("pointerdown", unlock);
  function beep(ok) {
    unlock();
    if (!BEEP || !actx) return;
    var tones = ok ? [[1400, 0, 0.09]] : [[320, 0, 0.12], [320, 0.18, 0.12]];
    tones.forEach(function (t) {
      var o = actx.createOscillator(), g = actx.createGain(), at = actx.currentTime + t[1];
      o.frequency.value = t[0];
      g.gain.setValueAtTime(0.0001, at);
      g.gain.exponentialRampToValueAtTime(0.3, at + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, at + t[2]);
      o.connect(g); g.connect(actx.destination);
      o.start(at); o.stop(at + t[2] + 0.02);
    });
  }
  function flash(ok) {
    camBox.classList.remove("hit", "miss"); void camBox.offsetWidth;
    camBox.classList.add(ok ? "hit" : "miss");
  }

  function codeOf(text) {
    var m = /\/C\/([A-Z0-9-]+)\s*$/i.exec(text.trim());
    return (m ? m[1] : text.trim()).toUpperCase();
  }
  function json(r) {
    if (!r.ok && r.status >= 500) throw new Error("Server " + r.status);
    return r.json();
  }
  function offline(code) { return function () { note(code + ": keine Verbindung – bitte erneut scannen", false); }; }

  function note(text, ok, undo, cancel) {
    var li = document.createElement("li");
    li.className = "item";
    li.innerHTML = '<span class="ic ' + (ok ? 'tone-ok">check_circle' : 'tone-critical">error') +
      '</span><span class="name"></span>';
    li.querySelector(".name").textContent = text;
    if (undo) {
      var b = document.createElement("button");
      b.innerHTML = '<span class="ic">undo</span>';
      b.setAttribute("aria-label", "Rückgängig");
      b.onclick = function () {
        fetch("/undo/" + undo, { method: "POST" }).then(function () { li.classList.add("undone"); b.remove(); });
      };
      li.appendChild(b);
    }
    if (cancel) {
      var c = document.createElement("button");
      c.textContent = "Stornieren";
      c.onclick = function () {
        fetch("/withdrawals/" + cancel + "/cancel", { method: "POST" }).then(function () { li.classList.add("undone"); c.remove(); });
      };
      li.appendChild(c);
    }
    log.prepend(li);
    while (log.children.length > 30) log.lastChild.remove();
    beep(ok); flash(ok);
    if (navigator.vibrate) navigator.vibrate(ok ? 60 : [60, 60, 60]);
  }

  function setTarget(t) {
    target = t;
    $("target").hidden = !t;
    if (t) $("target-name").textContent = t.name + " (" + t.code + ")";
    $("take-qty").hidden = mode !== "take";
    $("batch").hidden = mode !== "batch";
    putBtn.textContent = mode === "batch" ? "Einräumen · Sammeln" : "Einräumen";
    save();
    if (mode === "batch") {
      hint.textContent = t ? "Beliebig viele Teile oder Kisten scannen, dann „Bestätigen“."
                           : "Sammelmodus: zuerst die Überkategorie (Ziel-Behälter) scannen.";
      return;
    }
    hint.textContent = {
      open: "QR-Code ins Bild halten – öffnet Behälter oder Teil.",
      take: "Teil scannen – wird entnommen, nach 7 Tagen bestätigt, bis dahin stornierbar.",
      project: "Teile der Sammelliste scannen – sie werden eingesammelt."
    }[mode] || (t ? "Jetzt Teile oder Kisten scannen – sie landen in „" + t.name + "“."
                   : "Zuerst den Ziel-Behälter scannen.");
  }

  // Ein Code wird je 2,5 s nur einmal verarbeitet und nie doppelt gleichzeitig gesendet
  function handle(code) {
    var now = Date.now();
    if ((code === last && now - lastAt < 2500) || inflight[code]) return;
    last = code; lastAt = now;
    if (mode === "open") {
      beep(true); flash(true);
      if (navigator.vibrate) navigator.vibrate(40);
      scanner.stop();
      location.href = "/C/" + encodeURIComponent(code);
      return;
    }
    if (mode === "batch" && target) { collect(code); return; }
    inflight[code] = true;
    var done = function () { delete inflight[code]; };
    if (mode === "take" || mode === "project") {
      var f = new FormData();
      f.append("code", code);
      if (mode === "take") f.append("qty", $("take-n").value || "1");
      fetch(mode === "take" ? "/api/take" : "/api/projects/" + project + "/gather", { method: "POST", body: f })
        .then(json).then(function (d) { note(d.msg, d.ok, null, d.cancel); }, offline(code)).finally(done);
      return;
    }
    if (!target) {
      fetch("/api/code/" + encodeURIComponent(code)).then(json).then(function (d) {
        if (d.type === "container") { setTarget(d); note("Ziel: " + d.name, true); }
        else note(code + ": erst einen Behälter als Ziel scannen", false);
      }, offline(code)).finally(done);
      return;
    }
    if (code === target.code) { done(); return; }
    var form = new FormData();
    form.append("code", code); form.append("target", target.code);
    fetch("/api/move", { method: "POST", body: form }).then(json)
      .then(function (d) { note(d.msg, d.ok, d.undo); }, offline(code)).finally(done);
  }

  // --- Sammelmodus -----------------------------------------------------------------------------
  function save() {
    try {
      if (mode === "batch") sessionStorage.setItem("scan-batch", JSON.stringify({ target: target, pending: pending }));
      else sessionStorage.removeItem("scan-batch");
    } catch (e) { /* ohne Speicher geht es auch */ }
  }
  function render() {
    var ul = $("batch-list");
    ul.innerHTML = "";
    pending.forEach(function (p, i) {
      var li = document.createElement("li");
      li.className = "item";
      if (p.isNew) {
        var inp = document.createElement("input");
        inp.placeholder = "Name für " + p.code;
        inp.value = p.name;
        inp.setAttribute("aria-label", "Name für " + p.code);
        inp.oninput = function () { p.name = inp.value; save(); };
        li.appendChild(inp);
      } else {
        var n = document.createElement("span");
        n.className = "name";
        n.textContent = p.name + " · " + p.code;
        li.appendChild(n);
      }
      var x = document.createElement("button");
      x.type = "button";
      x.innerHTML = '<span class="ic">close</span>';
      x.setAttribute("aria-label", p.code + " aus der Liste nehmen");
      x.onclick = function () { pending.splice(i, 1); render(); };
      li.appendChild(x);
      ul.appendChild(li);
    });
    $("batch-count").textContent = pending.length + " erfasst";
    save();
  }
  function collect(code) {
    if (code === target.code) return;
    if (pending.some(function (p) { return p.code === code; })) { note(code + " ist schon in der Liste", false); return; }
    fetch("/api/code/" + encodeURIComponent(code)).then(json).then(function (d) {
      if (d.type === "item" || d.type === "container") {
        pending.push({ code: d.code, name: d.name, isNew: false });
      } else if (["ART", "FIL", "RES"].indexOf(d.prefix) >= 0) {
        pending.push({ code: d.code, name: "", isNew: true });
      } else { note(code + " ist noch nicht angelegt", false); return; }
      render(); beep(true); flash(true);
      if (navigator.vibrate) navigator.vibrate(40);
    }, offline(code));
  }
  function startBatch() {
    document.querySelectorAll(".seg button").forEach(function (x) { x.classList.toggle("active", x === putBtn); });
    mode = "batch"; pending = []; render(); setTarget(null);
  }
  putBtn.addEventListener("dblclick", function (e) { e.preventDefault(); startBatch(); });
  $("batch-cancel").onclick = function () {
    if (!pending.length || confirm("Sammelliste verwerfen?")) { pending = []; render(); setTarget(null); }
  };
  $("batch-ok").onclick = function () {
    if (!target) { note("Zuerst die Überkategorie scannen", false); return; }
    var missing = pending.filter(function (p) { return p.isNew && !p.name.trim(); });
    if (missing.length) { note("Name fehlt für " + missing[0].code, false); return; }
    if (!pending.length) { note("Noch nichts gescannt", false); return; }
    var btn = this; btn.disabled = true;
    fetch("/api/move-batch", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: target.code, entries: pending })
    }).then(json).then(function (d) {
      (d.results || []).filter(function (r) { return !r.ok; }).forEach(function (r) { note(r.code + ": " + r.msg, false); });
      note(d.msg, d.ok);
      pending = []; render(); setTarget(null);
    }, offline("Sammelliste")).finally(function () { btn.disabled = false; });
  };

  // --- Kamera ----------------------------------------------------------------------------------
  var state = $("cam-state"), tools = $("cam-tools");
  var scanner = window.KPQr.create({
    video: video,
    onCode: function (text) { handle(codeOf(text)); },
    onState: function (s, info) {
      camBox.dataset.state = s;
      if (s === "starting") { state.hidden = false; state.textContent = "Kamera startet …"; }
      if (s === "ready") {
        state.hidden = true;
        tools.hidden = false;
        $("cam-torch").hidden = !info.torch;
        $("cam-switch").hidden = info.cameras < 2;
        var z = $("cam-zoom");
        z.hidden = !info.zoom;
        if (info.zoom) { z.min = info.zoom.min; z.max = info.zoom.max; z.step = info.zoom.step; }
      }
      if (s === "error") {
        camBox.hidden = true; tools.hidden = true;
        $("cam-error").hidden = false;
        $("cam-error").textContent = info.reason === "denied"
          ? "Kamera-Zugriff wurde abgelehnt – in den Browser-Einstellungen erlauben. Code unten eintippen geht immer."
          : "Kamera nicht verfügbar – sie braucht HTTPS (https://lager.home.lan). Code unten eintippen geht immer.";
      }
    }
  });

  // Tippen aufs Bild = dorthin scharfstellen
  var focusNoted = false;
  camBox.addEventListener("click", function (ev) {
    var r = camBox.getBoundingClientRect();
    var fx = Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width));
    var fy = Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height));
    ring.hidden = true; void ring.offsetWidth;
    ring.style.left = (fx * 100) + "%"; ring.style.top = (fy * 100) + "%"; ring.hidden = false;
    if (!scanner.focusAt(fx, fy) && !focusNoted) {
      focusNoted = true; note("Dieses Gerät erlaubt kein Scharfstellen per Tippen", false);
    }
  });
  var torchOn = false;
  $("cam-torch").onclick = function () {
    torchOn = !torchOn; scanner.setTorch(torchOn); this.classList.toggle("active", torchOn);
    this.setAttribute("aria-pressed", String(torchOn));
  };
  $("cam-switch").onclick = function () { scanner.nextCamera(); };
  $("cam-zoom").oninput = function () { scanner.setZoom(this.value); };

  document.querySelectorAll(".seg button").forEach(function (b) {
    b.onclick = function () {
      if (mode === "batch" && b === putBtn) return;  // zweiter Tipp des Doppeltipps
      if (mode === "batch" && pending.length && !confirm("Sammelliste verwerfen?")) return;
      document.querySelectorAll(".seg button").forEach(function (x) { x.classList.remove("active"); });
      b.classList.add("active"); mode = b.dataset.mode; pending = []; setTarget(null);
    };
  });
  var saved = null;
  try { saved = JSON.parse(sessionStorage.getItem("scan-batch") || "null"); } catch (e) { saved = null; }
  if (saved && !project) {
    startBatch(); pending = saved.pending || []; render(); setTarget(saved.target);
  } else {
    setTarget(null);
  }
  $("target-clear").onclick = function () { setTarget(null); };
  $("manual").onsubmit = function (e) {
    e.preventDefault();
    var v = $("manual-code").value;
    if (v) { last = ""; handle(codeOf(v)); $("manual-code").value = ""; }
  };
  // Zurück aus dem Verlauf (bfcache): Kamera wieder an
  window.addEventListener("pageshow", function (e) { if (e.persisted) scanner.start(); });
  scanner.start();
})();
