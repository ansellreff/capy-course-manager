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
})();
