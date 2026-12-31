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

    function apply() {
      var query = norm(input.value);
      var items = list.querySelectorAll("[data-search]");
      var shown = 0;
      for (var i = 0; i < items.length; i++) {
        var ok = !query || matches({ title: items[i].getAttribute("data-search") }, query);
        items[i].hidden = !ok;
        if (ok) shown += 1;
      }
      var status = document.getElementById("search-status");
      if (status) status.textContent = shown + " bottle" + (shown === 1 ? "" : "s");
    }

    input.addEventListener("input", apply);
    apply();
  }

  function hubFilters() {
    var form = document.getElementById("hub-filters");
    if (!form) return;
    var grids = document.querySelectorAll("[data-filter-grid], .grid");
    function apply() {
      var budget = (form.querySelector("input[name='budget']:checked") || {}).value || "";
      var retailer = (form.querySelector("select[name='retailer']") || {}).value || "";
      var cap = budget ? parseFloat(budget) : 0;
      for (var g = 0; g < grids.length; g++) {
        var cards = grids[g].querySelectorAll("article.card");
        for (var i = 0; i < cards.length; i++) {
          var card = cards[i];
          var key = card.querySelector(".sort-key") || card;
          var price = parseFloat(key.getAttribute("data-price") || card.getAttribute("data-price") || "");
          var store = key.getAttribute("data-retailer") || card.getAttribute("data-retailer") || "";
          var ok = true;
          if (cap && !(price > 0 && price < cap)) ok = false;
          if (retailer && store !== retailer) ok = false;
          card.hidden = !ok;
        }
      }
    }
    form.addEventListener("change", apply);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); apply(); });
  }

  ready(function () {
    headerSearch();
    searchPage();
    hubFilters();
  });
})();
