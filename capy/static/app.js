// Capy Course Manager: the one script for every page.
// Amount fields: while typing in one currency, the other currency shows small at the bottom right.
(function () {
  "use strict";
  var rate = parseFloat(document.body.getAttribute("data-rate")) || 0;   // rupiah per 1 NTD (today's rate)
  var lang = document.documentElement.lang || "en";

  function format(n, cur) {
    var text = Math.round(n).toLocaleString(lang === "id" ? "id-ID" : "en-US");
    return (cur === "NTD" ? "NT$ " : "Rp ") + text;
  }
  function parse(text) {
    var digits = String(text || "").replace(/[^0-9-]/g, "");
    return digits ? parseInt(digits, 10) : null;
  }

  document.querySelectorAll("input[data-money]").forEach(function (input) {
    var hint = input.parentNode.querySelector(".money-hint");
    var curName = input.getAttribute("data-currency-field");
    var curInput = curName ? document.querySelector("[name='" + curName + "']") : null;
    function update() {
      var cur = curInput ? curInput.value : (input.getAttribute("data-currency") || "IDR");
      var n = parse(input.value);
      if (!hint) return;
      if (n === null || !rate) { hint.textContent = ""; return; }
      hint.textContent = cur === "NTD" ? "≈ " + format(n * rate, "IDR") : "≈ " + format(n / rate, "NTD");
    }
    input.addEventListener("input", update);
    if (curInput) curInput.addEventListener("change", update);
    update();
  });

  // Pay page: the total of the ticked lessons (NT$ lessons counted in rupiah when mixed with rupiah ones).
  var payForm = document.querySelector("form[data-pay-form]");
  if (payForm) {
    var totalEl = payForm.querySelector("[data-pay-total]");
    var boxes = payForm.querySelectorAll("input[name='lesson']");
    var sum = function () {
      var idr = 0, ntd = 0, onlyNtd = true, any = false;
      boxes.forEach(function (b) {
        if (!b.checked) return;
        any = true;
        var a = parseFloat(b.getAttribute("data-amount")) || 0;
        if (b.getAttribute("data-currency") === "NTD") { ntd += a; } else { idr += a; onlyNtd = false; }
      });
      if (!any) { totalEl.textContent = "—"; return; }
      totalEl.textContent = onlyNtd ? format(ntd, "NTD") : format(idr + ntd * rate, "IDR");
    };
    boxes.forEach(function (b) { b.addEventListener("change", sum); });
    sum();
  }

  // A photo is made smaller in the browser before sending, so it uploads fast and takes little space: payment
  // proofs max 1600 px JPEG; the logo max 512 px PNG (see-through parts stay). A PDF, or a photo the browser can't
  // read, is sent as it is. The new picture shows at once (the logo page: next to the current one).
  document.querySelectorAll("input[type=file][data-shrink]").forEach(function (input) {
    var form = input.form || document;
    var preview = form.querySelector("[data-proof-preview]");
    var empty = form.querySelector("[data-logo-empty]");
    var max = parseInt(input.getAttribute("data-shrink"), 10) || 1600;
    var type = input.getAttribute("data-shrink-type") || "image/jpeg";
    input.addEventListener("change", function () {
      var file = input.files && input.files[0];
      if (!file || !/^image\//.test(file.type) || !window.DataTransfer) return;
      var img = new Image();
      var url = URL.createObjectURL(file);
      img.onload = function () {
        var scale = Math.min(1, max / Math.max(img.width, img.height));
        var canvas = document.createElement("canvas");
        canvas.width = Math.round(img.width * scale);
        canvas.height = Math.round(img.height * scale);
        canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(function (blob) {
          URL.revokeObjectURL(url);
          if (!blob) return;
          var dt = new DataTransfer();
          dt.items.add(new File([blob], type === "image/png" ? "picture.png" : "proof.jpg", { type: type }));
          input.files = dt.files;
          if (preview) { preview.src = URL.createObjectURL(blob); preview.hidden = false; }
          if (empty) empty.hidden = true;
        }, type, 0.82);
      };
      img.onerror = function () { URL.revokeObjectURL(url); };
      img.src = url;
    });
  });

  // "Copy number" buttons (account numbers on the Pay page).
  document.querySelectorAll("button[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy");
      var done = function () {
        var label = btn.textContent;
        btn.textContent = btn.getAttribute("data-copied") || "✓";
        setTimeout(function () { btn.textContent = label; }, 1500);
      };
      if (navigator.clipboard) { navigator.clipboard.writeText(text).then(done); }
    });
  });

  // Private values (e-mail for proofs, account numbers): dots until the eye button is pressed, like a password box.
  // A browser that can't draw a text box as dots gets a password-type box instead (never saved: autocomplete off).
  var dots = window.CSS && CSS.supports && CSS.supports("-webkit-text-security", "disc");
  document.querySelectorAll(".secret-input input.masked").forEach(function (input) {
    if (!dots) input.type = "password";
  });
  document.querySelectorAll("button[data-reveal]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var box = btn.closest(".secret, .secret-input");
      var shown = box.classList.toggle("shown");
      var input = box.querySelector("input");
      if (input && !dots) input.type = shown ? "text" : "password";
      var label = btn.getAttribute(shown ? "data-hide" : "data-show");
      btn.setAttribute("aria-pressed", shown ? "true" : "false");
      btn.setAttribute("aria-label", label);
      btn.title = label;
    });
  });

  // A dropdown that filters the page (e.g. the tutor on the schedule) applies itself when changed.
  document.querySelectorAll("select[data-autosubmit]").forEach(function (sel) {
    sel.addEventListener("change", function () { sel.form.submit(); });
  });

  // The salary slip: "Print / save as PDF" opens the browser's print window (A4, one page).
  document.querySelectorAll("[data-print]").forEach(function (btn) {
    btn.addEventListener("click", function () { window.print(); });
  });

  // The phone's home screen: the offline page is kept by a small service worker (nothing private is stored), and
  // where the browser offers it, an "Install" button on the Profile page (Android / PC Chrome and Edge).
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "127.0.0.1" ||
                                       location.hostname === "localhost")) {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
  }
  var installRow = document.querySelector("[data-install-row]");
  var offer = null;
  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    offer = e;
    if (installRow) installRow.hidden = false;
  });
  document.querySelectorAll("[data-install]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!offer) return;
      offer.prompt();
      offer.userChoice.then(function () { offer = null; if (installRow) installRow.hidden = true; });
    });
  });
  window.addEventListener("appinstalled", function () {
    document.querySelectorAll("[data-installed]").forEach(function (p) { p.hidden = false; });
  });

  // A button that removes something asks first ("Remove this account?"); Cancel stops it.
  document.querySelectorAll("[data-confirm]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      if (!window.confirm(btn.getAttribute("data-confirm"))) e.preventDefault();
    });
  });

  // The month chooser closes when you tap elsewhere or press Esc.
  var pickers = document.querySelectorAll("details.month-picker");
  document.addEventListener("click", function (e) {
    pickers.forEach(function (d) { if (d.open && !d.contains(e.target)) d.open = false; });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    pickers.forEach(function (d) { if (d.open) { d.open = false; d.querySelector("summary").focus(); } });
  });

  // The slip designer: blocks move by dragging (mouse, finger or pen) or with ↑ ↓; every change shows at once on
  // the sample slips (both languages). The form keeps the order in one hidden field.
  var designer = document.querySelector("form[data-designer]");
  if (designer) {
    var list = designer.querySelector("[data-sortable]");
    var orderInput = designer.querySelector("[data-order]");
    var samples = designer.querySelectorAll("[data-sample]");
    var each = function (sel, fn) { samples.forEach(function (s) { s.querySelectorAll(sel).forEach(fn); }); };
    var apply = function () {
      var order = Array.prototype.map.call(list.children, function (li) { return li.getAttribute("data-block"); });
      orderInput.value = order.join(",");
      Array.prototype.forEach.call(list.children, function (li, i) {
        li.querySelector("[data-move=up]").disabled = i === 0;
        li.querySelector("[data-move=down]").disabled = i === order.length - 1;
      });
      samples.forEach(function (s) {
        var slip = s.querySelector("[data-slip]");
        order.forEach(function (b) { var el = slip.querySelector(":scope > [data-block=" + b + "]"); if (el) slip.appendChild(el); });
      });
      designer.querySelectorAll("[data-show]").forEach(function (box) {
        each("[data-block=" + box.getAttribute("data-show") + "]", function (el) { el.hidden = !box.checked; });
      });
      designer.querySelectorAll("[data-part-switch]").forEach(function (box) {
        each("[data-part=" + box.getAttribute("data-part-switch") + "]", function (el) { el.hidden = !box.checked; });
      });
      var logo = designer.querySelector("[data-logo]:checked");
      var size = designer.querySelector("[data-size]:checked");
      each(".slip-head", function (head) {
        ["right", "left", "off", "s", "m", "l"].forEach(function (c) { head.classList.remove("logo-" + c); });
        if (logo) head.classList.add("logo-" + logo.value);
        if (size) head.classList.add("logo-" + size.value);
      });
      each("[data-part=logo]", function (el) { el.hidden = logo && logo.value === "off"; });
      var color = designer.querySelector("[data-color]");
      samples.forEach(function (s) { s.querySelector("[data-slip]").classList.toggle("slip-brand", color.checked); });
      designer.querySelectorAll("[data-title]").forEach(function (input) {
        var l = input.getAttribute("data-title");
        var box = designer.querySelector("[data-sample=" + l + "] [data-part=title]");
        if (box) box.textContent = input.value || input.placeholder;
      });
    };
    designer.addEventListener("change", apply);
    designer.addEventListener("input", apply);
    // ↑ ↓: move at once instead of sending the page
    list.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-move]");
      if (!btn) return;
      e.preventDefault();
      var li = btn.closest("li");
      if (btn.getAttribute("data-move") === "up" && li.previousElementSibling) {
        list.insertBefore(li, li.previousElementSibling);
      } else if (btn.getAttribute("data-move") === "down" && li.nextElementSibling) {
        list.insertBefore(li.nextElementSibling, li);
      }
      apply();
      btn.focus();
    });
    // dragging by the handle (pointer events: works with a mouse and on a touch screen)
    var dragged = null;
    list.addEventListener("pointerdown", function (e) {
      var handle = e.target.closest(".drag-handle");
      if (!handle) return;
      dragged = handle.closest("li");
      dragged.classList.add("is-dragging");
      handle.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    list.addEventListener("pointermove", function (e) {
      if (!dragged) return;
      var over = document.elementFromPoint(e.clientX, e.clientY);
      var li = over && over.closest && over.closest("[data-sortable] > li");
      if (!li || li === dragged) return;
      var box = li.getBoundingClientRect();
      list.insertBefore(dragged, e.clientY < box.top + box.height / 2 ? li : li.nextElementSibling);
      apply();
    });
    var drop = function () { if (dragged) { dragged.classList.remove("is-dragging"); dragged = null; } };
    list.addEventListener("pointerup", drop);
    list.addEventListener("pointercancel", drop);
    // the sample's language
    designer.querySelectorAll("[data-preview-lang]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var l = btn.getAttribute("data-preview-lang");
        samples.forEach(function (s) { s.hidden = s.getAttribute("data-sample") !== l; });
        designer.querySelectorAll("[data-preview-lang]").forEach(function (b) {
          b.setAttribute("aria-current", b === btn ? "true" : "false");
        });
      });
    });
    apply();
  }
})();
