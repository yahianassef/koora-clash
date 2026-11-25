// Koora Clash: mobile-app layer. tools/build_app.py injects this into every page of the app build
// (www/) before the game scripts. The website never loads it.
(function () {
  "use strict";
  var WEB = "https://yahianassef.github.io/koora-clash/";

  window.KC_APP = true;
  // Phones scanning the host's QR code join through the public website (same game, same network).
  window.KC_WEB_BASE = WEB;
  document.documentElement.classList.add("kc-app");

  // ---------- content: newest daily quizzes from the website, bundled copy when offline ----------
  // Content is data (JSON), never code. Club crests are not shown in the app (trademarks), so the
  // game falls back to the club initials it already renders when a crest is missing.
  var nativeFetch = window.fetch.bind(window);
  function cacheGet(f) { try { return localStorage.getItem("kc_data_" + f); } catch (e) { return null; } }
  function cachePut(f, text) { try { localStorage.setItem("kc_data_" + f, text); } catch (e) {} }
  function jsonResponse(text) { return new Response(text, { status: 200, headers: { "Content-Type": "application/json" } }); }
  function bundled(f) {
    return nativeFetch("data/" + f).then(function (r) {
      return r.text().then(function (text) {
        // Prefer the last copy downloaded from the website when it is newer than the bundled one.
        var c = cacheGet(f);
        return jsonResponse(c && c.length >= text.length ? c : text);
      });
    });
  }
  window.fetch = function (input, init) {
    var url = typeof input === "string" ? input : (input && input.url) || "";
    var m = url.match(/(?:^|\/)data\/([a-z_]+\.json)(?:\?.*)?$/);
    if (!m) return nativeFetch(input, init);
    var f = m[1];
    if (f === "clubs.json") return Promise.resolve(jsonResponse("{}"));
    var ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 4000);
    return nativeFetch(WEB + "data/" + f + "?t=" + Date.now(), { cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) {
        if (!r.ok) throw new Error("http " + r.status);
        return r.text();
      })
      .then(function (text) {
        clearTimeout(timer);
        JSON.parse(text);  // only keep content that is valid JSON
        cachePut(f, text);
        return jsonResponse(text);
      })
      .catch(function () { clearTimeout(timer); return bundled(f); });
  };

  function plugin(name) {
    var C = window.Capacitor;
    return C && C.Plugins ? C.Plugins[name] : null;
  }
  function lang() { try { return localStorage.getItem("kc_lang") || "en"; } catch (e) { return "en"; } }
  var page = (location.pathname.split("/").pop() || "index.html").toLowerCase();

  // ---------- status bar, splash, Android back button ----------
  function setupShell() {
    var sb = plugin("StatusBar");
    if (sb) {
      try { sb.setStyle({ style: "DARK" }); } catch (e) {}
      try { sb.setBackgroundColor({ color: "#070b14" }); } catch (e) {}
    }
    var sp = plugin("SplashScreen");
    if (sp) try { sp.hide(); } catch (e) {}
    var app = plugin("App");
    if (app && app.addListener) {
      app.addListener("backButton", function () {
        if (page === "index.html" || page === "") { app.exitApp(); }
        else if (history.length > 1) { history.back(); }
        else { location.href = "index.html"; }
      });
    }
  }

  // ---------- haptics on every button tap ----------
  function setupHaptics() {
    document.addEventListener("click", function (e) {
      var t = e.target && e.target.closest ? e.target.closest("button, .btn, [data-act], a.card") : null;
      if (!t) return;
      var h = plugin("Haptics");
      if (h) try { h.impact({ style: "LIGHT" }); } catch (err) {}
    }, true);
  }

  // ---------- links to other sites open in the system browser ----------
  function setupLinks() {
    document.addEventListener("click", function (e) {
      var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
      if (!a) return;
      var href = a.getAttribute("href") || "";
      if (!/^https?:\/\//i.test(href)) return;
      e.preventDefault();
      var b = plugin("Browser");
      if (b) b.open({ url: href }); else window.open(href, "_blank");
    }, true);
  }

  // ---------- keep the screen on while hosting or playing a party game ----------
  function setupWakeLock() {
    if (page !== "host.html" && page !== "play.html" && page !== "quizmaster.html") return;
    var lock = null;
    function grab() {
      if (!navigator.wakeLock || document.visibilityState !== "visible") return;
      navigator.wakeLock.request("screen").then(function (l) { lock = l; }).catch(function () {});
    }
    document.addEventListener("visibilitychange", grab);
    grab();
  }

  // ---------- daily reminder: new quizzes every day ----------
  // Asked only once the player has opened a solo game (so the request has context), never on first launch.
  function setupReminder() {
    if (page !== "solo.html") return;
    var ln = plugin("LocalNotifications");
    if (!ln) return;
    var asked = null;
    try { asked = localStorage.getItem("kc_reminder"); } catch (e) {}
    if (asked) return;
    setTimeout(function () {
      ln.requestPermissions().then(function (p) {
        try { localStorage.setItem("kc_reminder", p.display || "asked"); } catch (e) {}
        if (p.display !== "granted") return;
        var ar = lang() === "ar";
        return ln.schedule({ notifications: [{
          id: 1001,
          title: ar ? "تحدي الكورة" : "Koora Clash",
          body: ar ? "فيه كويزات جديدة النهارده. تقدر تكمّل السلسلة؟" : "Today's new quizzes are in. Can you keep your streak going?",
          schedule: { on: { hour: 19, minute: 0 }, allowWhileIdle: true },
        }] });
      }).catch(function () {});
    }, 4000);
  }

  function ready() {
    setupShell();
    setupHaptics();
    setupLinks();
    setupWakeLock();
    setupReminder();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready);
  else ready();
})();
