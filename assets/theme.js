/* Machine Speed — progressive enhancement only.
   The theme attribute is already set by the tiny inline <head> script before
   first paint; this file just wires up the toggle button and persists the
   choice. Everything else on the site is static HTML. */
(function () {
  function label(t) { return t === "dark" ? ["☀", "Light"] : ["☾", "Dark"]; }

  function apply(t) {
    document.documentElement.setAttribute("data-theme", t);
    document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
      var l = label(t);
      b.querySelector(".ico").textContent = l[0];
      b.querySelector(".lbl").textContent = l[1];
    });
    try { localStorage.setItem("ms-theme", t); } catch (e) {}
  }

  document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
    b.hidden = false; // button only appears when JS is available
    var l = label(document.documentElement.getAttribute("data-theme") || "dark");
    b.querySelector(".ico").textContent = l[0];
    b.querySelector(".lbl").textContent = l[1];
    b.addEventListener("click", function () {
      var cur = document.documentElement.getAttribute("data-theme");
      apply(cur === "dark" ? "light" : "dark");
    });
  });
})();

/* The Start here menu closes on Escape, on a click outside it, and after a choice.
   Nothing about the choice is stored. */
(function () {
  var menus = document.querySelectorAll("details.startdd");
  if (!menus.length) return;
  function closeAll(except) {
    menus.forEach(function (m) { if (m !== except) m.removeAttribute("open"); });
  }
  document.addEventListener("click", function (e) {
    var inside = e.target.closest && e.target.closest("details.startdd");
    closeAll(inside);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    menus.forEach(function (m) {
      if (m.hasAttribute("open")) { m.removeAttribute("open"); m.querySelector("summary").focus(); }
    });
  });
})();

/* A static snapshot may be read long after publishing. Flag elapsed calendar
   dates, but do not infer that a consultation actually closed (extensions
   and time zones are possible). The recorded date and source stay visible. */
(function () {
  var now = new Date();
  var today = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0")].join("-");
  document.querySelectorAll("[data-fx-date]").forEach(function (row) {
    if (row.getAttribute("data-fx-date") < today) {
      var note = row.querySelector(".fx-date-passed");
      if (note) note.hidden = false;
    }
  });
})();
