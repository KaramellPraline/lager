/* KP Lager – QR-Erkennung im Hintergrund-Thread (jsQR), damit die Oberfläche flüssig bleibt.
 * Nachricht: {id, w, h, buf (ArrayBuffer RGBA), invert}  →  Antwort: {id, text|null, buf}
 * Der Puffer wird zurückgegeben (transferiert), damit der Scanner ihn wiederverwenden kann. */
/* global jsQR */
importScripts("/static/jsQR.js");

self.onmessage = function (ev) {
  var m = ev.data, text = null;
  try {
    var hit = jsQR(new Uint8ClampedArray(m.buf), m.w, m.h,
      { inversionAttempts: m.invert ? "attemptBoth" : "dontInvert" });
    if (hit && hit.data) text = hit.data;
  } catch (e) { text = null; }
  self.postMessage({ id: m.id, text: text, buf: m.buf }, [m.buf]);
};
