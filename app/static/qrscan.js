/* KP Lager – QR-Scanner-Baustein (ohne Seitenlogik).
 *
 *   var s = KPQr.create({ video, onCode: function (text) {}, onState: function (state, info) {} });
 *   s.start();  s.stop();  s.focusAt(fx, fy);  s.setTorch(on);  s.setZoom(z);  s.nextCamera();
 *
 * Schneller und zuverlässiger als ein fester 250-ms-Takt:
 *  - je neuem Kamerabild höchstens eine Erkennung gleichzeitig (requestVideoFrameCallback/rAF),
 *  - BarcodeDetector (nativ) zuerst, sonst jsQR in einem Web Worker (blockiert die Seite nicht),
 *  - wechselnde Durchgänge: ganzes Quadrat, Mitte vergrößert (kleine 40×12-Etiketten),
 *    hohe Auflösung mit Invertierung (spiegelnde/negative Etiketten),
 *  - Fremdtexte müssen zweimal hintereinander gleich erkannt werden; eigene Codes zählen sofort,
 *  - Kamera: Hauptkamera statt Ultraweitwinkel, Dauerfokus, Taschenlampe, Zoom, Pause im Hintergrund.
 * Gescannt wird nur das mittlere Quadrat des Kamerabilds (= der sichtbare Ausschnitt). */
(function (global) {
  "use strict";

  var OWN = /(^|\/C\/)[A-Z]{2,4}-\d{2,6}\s*$/i;  // eigene Etiketten: Code oder …/C/CODE
  var MIN_GAP = 50;                                // ms zwischen zwei Erkennungen (≈ 20/s)
  var CAM_KEY = "kp-scan-cam";

  // Durchgänge: [Anteil des Quadrats, Kantenlänge in px, invertieren]
  var PASSES_NATIVE = [[1, 720, false], [0.55, 560, false]];
  var PASSES_JSQR = [[1, 480, false], [0.55, 400, false], [1, 800, true]];

  function store(key, val) {
    try { if (val === undefined) return localStorage.getItem(key); localStorage.setItem(key, val); }
    catch (e) { /* ohne Speicher geht es auch */ }
    return null;
  }

  function nativeDetector() {
    if (!("BarcodeDetector" in global)) return Promise.resolve(null);
    var check = global.BarcodeDetector.getSupportedFormats
      ? global.BarcodeDetector.getSupportedFormats() : Promise.resolve(["qr_code"]);
    return check.then(function (f) {
      return f.indexOf("qr_code") >= 0 ? new global.BarcodeDetector({ formats: ["qr_code"] }) : null;
    }).catch(function () { return null; });
  }

  // jsQR: bevorzugt im Worker; ohne Worker im Hauptthread (Skript wird bei Bedarf geladen)
  function jsqrDecoder() {
    var worker = null, seq = 0, waiting = {}, spare = null;
    try {
      worker = new Worker("/static/qrworker.js");
      worker.onmessage = function (ev) {
        var cb = waiting[ev.data.id];
        delete waiting[ev.data.id];
        spare = ev.data.buf;
        if (cb) cb(ev.data.text);
      };
      worker.onerror = function () { worker = null; };
    } catch (e) { worker = null; }
    function inline(img, invert) {
      if (!global.jsQR) {
        return new Promise(function (res) {
          var s = document.createElement("script");
          s.src = "/static/jsQR.js"; s.onload = function () { res(inline(img, invert)); };
          s.onerror = function () { res(null); };
          document.head.appendChild(s);
        });
      }
      var hit = global.jsQR(img.data, img.width, img.height,
        { inversionAttempts: invert ? "attemptBoth" : "dontInvert" });
      return Promise.resolve(hit ? hit.data : null);
    }
    return {
      decode: function (ctx, size, invert) {
        var img = ctx.getImageData(0, 0, size, size);
        if (!worker) return inline(img, invert);
        var buf = spare && spare.byteLength === img.data.byteLength ? spare : new ArrayBuffer(img.data.byteLength);
        spare = null;
        new Uint8ClampedArray(buf).set(img.data);
        var id = ++seq;
        return new Promise(function (res) {
          waiting[id] = res;
          worker.postMessage({ id: id, w: size, h: size, buf: buf, invert: invert }, [buf]);
          setTimeout(function () { if (waiting[id]) { delete waiting[id]; res(null); } }, 1500);
        });
      },
      close: function () { if (worker) worker.terminate(); worker = null; }
    };
  }

  function create(opts) {
    var video = opts.video, onCode = opts.onCode, onState = opts.onState || function () {};
    var canvas = document.createElement("canvas");
    var ctx = canvas.getContext("2d", { willReadFrequently: true });
    var stream = null, track = null, running = false, busy = false, lastRun = 0, pass = 0;
    var native = null, jsqr = null, ready = null, cams = [], camId = store(CAM_KEY);
    var candidate = "", candidateAt = 0, frameHandle = null;

    function engine() {
      if (!ready) {
        ready = nativeDetector().then(function (d) { native = d; if (!d) jsqr = jsqrDecoder(); });
      }
      return ready;
    }

    function accept(text) {
      text = (text || "").trim();
      if (!text) return;
      var now = Date.now();
      if (OWN.test(text) || (text === candidate && now - candidateAt < 800)) {
        candidate = ""; onCode(text); return;
      }
      candidate = text; candidateAt = now;  // fremder Text: beim nächsten gleichen Treffer melden
    }

    function grab(frac, max) {
      var vw = video.videoWidth, vh = video.videoHeight, side = Math.min(vw, vh) * frac;
      var out = Math.round(Math.min(side, max));
      if (canvas.width !== out) { canvas.width = out; canvas.height = out; }
      ctx.drawImage(video, (vw - side) / 2, (vh - side) / 2, side, side, 0, 0, out, out);
      return out;
    }

    function scan() {
      var passes = native ? PASSES_NATIVE : PASSES_JSQR;
      var p = passes[pass++ % passes.length];
      var size = grab(p[0], p[1]);
      var job = native ? native.detect(canvas).then(function (c) { return c.length ? c[0].rawValue : null; })
                       : jsqr.decode(ctx, size, p[2]);
      return job.then(accept, function () { /* nächster Versuch */ });
    }

    function loop() {
      frameHandle = null;
      if (!running) return;
      var now = performance.now();
      if (!busy && video.readyState >= 2 && video.videoWidth && now - lastRun >= MIN_GAP) {
        busy = true; lastRun = now;
        scan().then(function () { busy = false; });
      }
      schedule();
    }
    function schedule() {
      if (!running || frameHandle !== null) return;
      frameHandle = video.requestVideoFrameCallback
        ? video.requestVideoFrameCallback(loop) : requestAnimationFrame(loop);
    }

    function tune() {
      var caps = track.getCapabilities ? track.getCapabilities() : {}, adv = {};
      if ((caps.focusMode || []).indexOf("continuous") >= 0) adv.focusMode = "continuous";
      if ((caps.exposureMode || []).indexOf("continuous") >= 0) adv.exposureMode = "continuous";
      if ((caps.whiteBalanceMode || []).indexOf("continuous") >= 0) adv.whiteBalanceMode = "continuous";
      if (Object.keys(adv).length) track.applyConstraints({ advanced: [adv] }).catch(function () {});
      onState("ready", {
        torch: !!caps.torch,
        zoom: caps.zoom ? { min: caps.zoom.min, max: Math.min(caps.zoom.max, 5), step: caps.zoom.step || 0.1 } : null,
        cameras: cams.length,
        label: track.label || ""
      });
    }

    // Rückkameras auflisten; Ultraweitwinkel/Tele nach hinten (stellt nah oft nicht scharf)
    function listCams() {
      if (!navigator.mediaDevices.enumerateDevices) return Promise.resolve();
      return navigator.mediaDevices.enumerateDevices().then(function (ds) {
        var vids = ds.filter(function (d) { return d.kind === "videoinput"; });
        var back = vids.filter(function (d) { return !/front|user|vorne/i.test(d.label); });
        var odd = function (d) { return /ultra|tele|depth|infrared|ir\b/i.test(d.label) ? 1 : 0; };
        cams = (back.length ? back : vids).slice().sort(function (a, b) { return odd(a) - odd(b); });
      }).catch(function () {});
    }

    function open() {
      var video_c = { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } };
      if (camId) video_c.deviceId = { exact: camId }; else video_c.facingMode = "environment";
      return navigator.mediaDevices.getUserMedia({ video: video_c, audio: false }).catch(function (err) {
        if (!camId) throw err;
        camId = null;  // gemerkte Kamera gibt es nicht mehr
        return navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false });
      });
    }

    function attach(s) {
      stream = s; track = s.getVideoTracks()[0];
      track.addEventListener("ended", function () { if (running) restart(); });
      video.srcObject = s;
      video.setAttribute("playsinline", ""); video.muted = true;
      return video.play().catch(function () {}).then(function () {
        if (!camId) {  // erster Start: von Ultraweitwinkel auf die Hauptkamera wechseln
          return listCams().then(function () {
            if (/ultra|tele/i.test(track.label) && cams.length && cams[0].label !== track.label) {
              camId = cams[0].deviceId; store(CAM_KEY, camId);
              release(); return open().then(attach);
            }
          });
        }
        return listCams();
      });
    }

    function release() {
      if (frameHandle !== null && video.cancelVideoFrameCallback) video.cancelVideoFrameCallback(frameHandle);
      frameHandle = null;
      if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
      stream = null; track = null;
    }

    function start() {
      if (running) return Promise.resolve();
      if (!navigator.mediaDevices || !global.isSecureContext) {
        onState("error", { reason: "insecure" }); return Promise.resolve();
      }
      running = true;
      onState("starting", {});
      return Promise.all([engine(), open()]).then(function (r) { return attach(r[1]); }).then(function () {
        if (!running) { release(); return; }
        tune(); schedule();
      }).catch(function (err) {
        running = false; release();
        onState("error", { reason: err && err.name === "NotAllowedError" ? "denied" : "unavailable" });
      });
    }
    function stop() { running = false; release(); onState("stopped", {}); }
    function restart() { release(); running = false; return start(); }

    function nextCamera() {
      if (cams.length < 2) return Promise.resolve();
      var i = cams.findIndex(function (c) { return track && c.label === track.label; });
      camId = cams[(i + 1) % cams.length].deviceId; store(CAM_KEY, camId);
      return restart();
    }

    function focusAt(fx, fy) {
      if (!track || !video.videoWidth) return false;
      var vw = video.videoWidth, vh = video.videoHeight, side = Math.min(vw, vh);
      var poi = [{ x: ((vw - side) / 2 + fx * side) / vw, y: ((vh - side) / 2 + fy * side) / vh }];
      var modes = (track.getCapabilities ? track.getCapabilities() : {}).focusMode || [];
      if (!modes.length) return false;
      var first = modes.indexOf("single-shot") >= 0 ? "single-shot" : "continuous";
      var t = track;
      t.applyConstraints({ advanced: [{ focusMode: first, pointsOfInterest: poi }] }).then(function () {
        if (first === "single-shot" && modes.indexOf("continuous") >= 0) {
          setTimeout(function () {
            if (t === track) t.applyConstraints({ advanced: [{ focusMode: "continuous", pointsOfInterest: poi }] }).catch(function () {});
          }, 1200);
        }
      }).catch(function () {});
      return true;
    }
    function setTorch(on) {
      if (track) track.applyConstraints({ advanced: [{ torch: !!on }] }).catch(function () {});
    }
    function setZoom(z) {
      if (track) track.applyConstraints({ advanced: [{ zoom: Number(z) }] }).catch(function () {});
    }

    // Im Hintergrund Kamera freigeben (Akku), beim Zurückkehren neu starten
    var wanted = false;
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) { wanted = running; if (running) stop(); }
      else if (wanted) { wanted = false; start(); }
    });
    global.addEventListener("pagehide", function () { if (running) stop(); if (jsqr) jsqr.close(); });

    return { start: start, stop: stop, focusAt: focusAt, setTorch: setTorch, setZoom: setZoom,
             nextCamera: nextCamera, engine: function () { return native ? "native" : "jsqr"; } };
  }

  global.KPQr = { create: create, OWN: OWN };
})(window);
