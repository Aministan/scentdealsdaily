(function () {
  var INDEX_URL = (window.SDD_PREFIX || "") + "/search-index.json";
  var cache = null;

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  function loadIndex() {
    if (cache) return Promise.resolve(cache);
    return fetch(INDEX_URL, { credentials: "same-origin" }).then(function (res) {
      if (!res.ok) throw new Error("search index missing");
      return res.json();
    }).then(function (data) {
      cache = Array.isArray(data) ? data : (data && data.bottles) || [];
      return cache;
    });
  }

  function norm(value) {
    return String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  }

  function matches(row, query) {
    if (!query) return true;
    var blob = norm([row.brand, row.name, row.size, row.title].join(" "));
    return query.split(/\s+/).every(function (part) { return blob.indexOf(part) !== -1; });
  }

  function headerSearch() {
    var form = document.getElementById("site-search");
    var input = document.getElementById("site-search-q");
    var box = document.getElementById("site-search-results");
    if (!form || !input || !box) return;

    function hide() {
      box.hidden = true;
      box.innerHTML = "";
      input.setAttribute("aria-expanded", "false");
    }

    function render(rows, query) {
      if (!query) {
        hide();
        return;
      }
      var hits = rows.filter(function (row) { return matches(row, query); }).slice(0, 8);
      if (!hits.length) {
        box.innerHTML = "<p class='site-search-empty'>No bottles match that search.</p>";
      } else {
        box.innerHTML = "<ul>" + hits.map(function (row) {
          return "<li><a href='" + row.url + "'>" + row.title + "</a></li>";
        }).join("") + "</ul>";
      }
      box.hidden = false;
      input.setAttribute("aria-expanded", "true");
    }

    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-controls", "site-search-results");
    input.setAttribute("aria-expanded", "false");

    input.addEventListener("input", function () {
      var query = norm(input.value);
      loadIndex().then(function (rows) { render(rows, query); }).catch(hide);
    });
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") hide();
    });
    document.addEventListener("click", function (ev) {
      if (!form.contains(ev.target)) hide();
    });
  }

  function searchPage() {
    var list = document.getElementById("search-results");
    var input = document.getElementById("search-page-q");
    if (!list || !input) return;
    var params = new URLSearchParams(location.search || "");
    var initial = params.get("q") || "";
    if (initial) input.value = initial;

    var budget = "";
    var chips = document.getElementById("search-budget");

    function apply() {
      var query = norm(input.value);
      var items = list.querySelectorAll("[data-search]");
      var cap = budget ? parseFloat(budget) : 0;
      var shown = 0;
      for (var i = 0; i < items.length; i++) {
        var ok = !query || matches({ title: items[i].getAttribute("data-search") }, query);
        var price = parseFloat(items[i].getAttribute("data-price") || "");
        if (cap && !(price > 0 && price < cap)) ok = false;
        items[i].hidden = !ok;
        if (ok) shown += 1;
      }
      var status = document.getElementById("search-status");
      if (status) status.textContent = shown + " bottle" + (shown === 1 ? "" : "s");
      var preferDupes = !!budget;
      if (!preferDupes && query) {
        var cheapest = null;
        for (var j = 0; j < items.length; j++) {
          if (items[j].hidden || items[j].getAttribute("data-kind") === "dupe") continue;
          var p = parseFloat(items[j].getAttribute("data-price") || "");
          if (p > 0 && (cheapest === null || p < cheapest)) cheapest = p;
        }
        if (cheapest !== null && cheapest > 80) preferDupes = true;
      }
      if (preferDupes) {
        var cards = Array.prototype.slice.call(items);
        cards.sort(function (a, b) {
          var ad = a.getAttribute("data-kind") === "dupe" ? 0 : 1;
          var bd = b.getAttribute("data-kind") === "dupe" ? 0 : 1;
          return ad - bd;
        });
        for (var k = 0; k < cards.length; k++) list.appendChild(cards[k]);
      }
    }

    if (chips) {
      chips.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-budget]");
        if (!btn) return;
        budget = btn.getAttribute("data-budget") || "";
        apply();
      });
    }
    input.addEventListener("input", apply);
    apply();
  }

  function cardPrice(card) {
    var key = card.querySelector(".sort-key") || card;
    return parseFloat(key.getAttribute("data-price") || card.getAttribute("data-price") || "");
  }

  function cardStore(card) {
    var key = card.querySelector(".sort-key") || card;
    return key.getAttribute("data-retailer") || card.getAttribute("data-retailer") || "";
  }

  function giftFilters() {
    var chips = document.getElementById("gift-filters");
    if (!chips) return;
    var who = "";
    var budget = "";
    function apply() {
      var cap = budget ? parseFloat(budget) : 0;
      var cards = document.querySelectorAll("article.card");
      for (var i = 0; i < cards.length; i++) {
        var card = cards[i];
        var price = cardPrice(card);
        var ok = true;
        var key = card.querySelector(".sort-key");
        var cardWho = (key && key.getAttribute("data-who")) || card.getAttribute("data-who") || "";
        if (who && cardWho !== who) ok = false;
        if (cap && !(price > 0 && price < cap)) ok = false;
        card.hidden = !ok;
      }
    }
    chips.addEventListener("click", function (ev) {
      var btn = ev.target.closest("button");
      if (!btn) return;
      if (btn.hasAttribute("data-who")) who = btn.getAttribute("data-who") || "";
      if (btn.hasAttribute("data-budget")) budget = budget === btn.getAttribute("data-budget") ? "" : (btn.getAttribute("data-budget") || "");
      apply();
    });
  }

  function hubFilters() {
    var form = document.getElementById("hub-filters");
    if (!form) return;
    var grids = document.querySelectorAll("[data-filter-grid], .grid");
    var empty = document.getElementById("hub-empty");
    function apply() {
      var budget = (form.querySelector("input[name='budget']:checked") || {}).value || "";
      var retailer = (form.querySelector("select[name='retailer']") || {}).value || "";
      var cap = budget ? parseFloat(budget) : 0;
      var shown = 0;
      if (budget || retailer) {
        for (var u = 0; u < grids.length; u++) {
          var ugrid = grids[u];
          if (ugrid.classList && ugrid.classList.contains("is-clipped")) {
            ugrid.classList.remove("is-clipped");
            var sib = ugrid.nextElementSibling;
            if (sib && sib.classList.contains("more-btn")) sib.remove();
          }
        }
      }
      for (var g = 0; g < grids.length; g++) {
        var cards = grids[g].querySelectorAll("article.card, tbody tr");
        for (var i = 0; i < cards.length; i++) {
          var card = cards[i];
          var price = cardPrice(card);
          var store = cardStore(card);
          var ok = true;
          if (cap && !(price > 0 && price < cap)) ok = false;
          if (retailer && store !== retailer) ok = false;
          card.hidden = !ok;
          if (ok) shown += 1;
        }
      }
      if (empty) empty.hidden = shown !== 0;
    }
    form.addEventListener("change", apply);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); apply(); });
    apply();
  }

  ready(function () {
    headerSearch();
    searchPage();
    hubFilters();
    giftFilters();
  });
})();
