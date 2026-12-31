/* Stamp the visitor's channel onto CJ and Awin hrefs. String edits only.
   This file never requests a click URL. The build copies it to /channel.js. */
(function (root, factory) {
  var api = factory(root);
  if (typeof module === "object" && module.exports) module.exports = api;
  if (typeof document !== "undefined") api.install(document);
})(typeof globalThis !== "undefined" ? globalThis : (typeof self !== "undefined" ? self : this), function (root) {
  root = root || (typeof globalThis !== "undefined" ? globalThis : (typeof self !== "undefined" ? self : this));
  var SID_MAX = 64;
  var KEY = "sdd_channel";
  var PLACEMENTS = ["cta", "table", "grid", "also", "link", "src"];
  var CHANNELS = [
    "x", "pinterest", "tiktok", "youtube", "google", "bing",
    "facebook", "instagram", "reddit", "newsletter", "direct", "other",
    "ddg", "yahoo", "brave", "ecosia", "ai"
  ];
  var CJ_HOSTS = [
    "anrdoezrs.net", "jdoqocy.com", "tkqlhce.com",
    "dpbolvw.net", "kqzyfj.com", "emjcd.com"
  ];
  var channelSet = {};
  for (var i = 0; i < CHANNELS.length; i++) channelSet[CHANNELS[i]] = 1;

  function hostOf(href) {
    var match = /^https?:\/\/([^/?#]+)/i.exec(href || "");
    if (!match) return "";
    return match[1].toLowerCase().replace(/\.$/, "").split(":")[0];
  }

  function hostIs(host, domain) {
    host = (host || "").replace(/^www\./, "");
    return host === domain || host.slice(-(domain.length + 1)) === "." + domain;
  }

  function isCj(href) {
    var host = hostOf(href);
    for (var i = 0; i < CJ_HOSTS.length; i++) {
      if (hostIs(host, CJ_HOSTS[i])) return true;
    }
    return /\/click-101905413-\d+/.test(href || "");
  }

  function isAwin(href) {
    return hostIs(hostOf(href), "awin1.com") && /\/cread\.php(?:\?|#|$)/.test(href || "");
  }

  function isRakuten(href) {
    return hostIs(hostOf(href), "linksynergy.com");
  }

  function affiliateNetwork(href) {
    if (isCj(href)) return "cj";
    if (isAwin(href)) return "awin";
    if (isRakuten(href)) return "rakuten";
    return "";
  }

  var MERCHANTS = [
    ["fragranceshop.com", "FragranceShop"],
    ["hottperfume.com", "HottPerfume"],
    ["perfumania.com", "Perfumania"],
    ["fragrancenet.com", "FragranceNet"],
    ["ecosmetics.com", "eCosmetics"]
  ];

  function merchantFromHost(href) {
    var host = hostOf(href);
    if (!host) return "";
    for (var i = 0; i < MERCHANTS.length; i++) {
      if (hostIs(host, MERCHANTS[i][0])) return MERCHANTS[i][1];
    }
    return "";
  }

  function merchantFromText(text) {
    var low = String(text || "").toLowerCase();
    if (!low) return "";
    if (low.indexOf("hottperfume") >= 0 || low.indexOf("hott perfume") >= 0) return "HottPerfume";
    if (low.indexOf("fragranceshop") >= 0 || low.indexOf("fragrance shop") >= 0) return "FragranceShop";
    if (low.indexOf("perfumania") >= 0) return "Perfumania";
    if (low.indexOf("fragrancenet") >= 0 || low.indexOf("fragrance net") >= 0) return "FragranceNet";
    if (low.indexOf("ecosmetics") >= 0) return "eCosmetics";
    return "";
  }

  function destFromAffiliate(href) {
    return getParam(href, "url") || getParam(href, "ued") || getParam(href, "murl") || "";
  }

  function merchantOf(anchor, href) {
    var data = "";
    if (anchor && anchor.getAttribute) data = String(anchor.getAttribute("data-merchant") || "").trim();
    if (data) return data;
    var text = "";
    if (anchor) text = String(anchor.textContent || anchor.innerText || "");
    var fromText = merchantFromText(text);
    if (fromText) return fromText;
    var dest = destFromAffiliate(href);
    return merchantFromHost(dest) || merchantFromHost(href) || merchantFromText(dest) || "unknown";
  }

  function placementFromToken(raw) {
    var sid = String(raw || "");
    if (!sid) return "";
    if (sid.indexOf("nojs-") === 0) sid = sid.slice(5);
    var placed = placementOf(sid);
    if (placed) return placed;
    var rest = stripChannel(sid);
    return rest ? placementOf(rest) : "";
  }

  function placementOfAnchor(anchor, href) {
    var data = "";
    if (anchor && anchor.getAttribute) data = String(anchor.getAttribute("data-placement") || "").trim();
    if (data) return data;
    var token = getParam(href, "sid") || getParam(href, "clickref") || "";
    return placementFromToken(token) || "link";
  }

  function pagePath() {
    try {
      return (root.location && root.location.pathname) || "";
    } catch (e) {
      return "";
    }
  }

  function affiliateClickPayload(anchor, channel) {
    if (!anchor || !anchor.getAttribute) return null;
    var href = anchor.getAttribute("href") || "";
    var network = affiliateNetwork(href);
    if (!network) return null;
    channel = normalizeChannel(channel) || "direct";
    return {
      channel: channel,
      network: network,
      merchant: merchantOf(anchor, href),
      placement: placementOfAnchor(anchor, href),
      page_path: pagePath(),
      link_text: String(anchor.textContent || "").trim().slice(0, 80),
      transport_type: "beacon"
    };
  }

  function formAction(form) {
    if (!form) return "";
    if (form.getAttribute) return String(form.getAttribute("action") || form.action || "");
    return String(form.action || "");
  }

  function formToken(form) {
    if (!form) return "";
    var id = "";
    var cls = "";
    if (form.getAttribute) {
      id = String(form.getAttribute("id") || form.id || "");
      cls = String(form.getAttribute("class") || form.className || "");
    } else {
      id = String(form.id || "");
      cls = String(form.className || "");
    }
    return (id + " " + cls).toLowerCase();
  }

  function closestFormHost(form, selector) {
    if (!form || !form.closest) return null;
    try { return form.closest(selector); }
    catch (e) { return null; }
  }

  function isSignupForm(form) {
    if (!form) return false;
    var tag = String(form.tagName || form.nodeName || "").toLowerCase();
    if (tag && tag !== "form") return false;
    var action = formAction(form).toLowerCase();
    if (action.indexOf("sibforms.com") >= 0 || action.indexOf("brevo") >= 0) return true;
    var token = formToken(form);
    if (/(^|[\s_-])(price-alert|newsletter|sib-form|price-drop)([\s_-]|$)/.test(token)) return true;
    if (closestFormHost(form, ".price-alert, #price-alert, #newsletter, .nl, #sib-form")) return true;
    return false;
  }

  function signupFormKind(form, path) {
    var token = formToken(form);
    if (token.indexOf("price-alert") >= 0 || token.indexOf("price-drop") >= 0) return "price_alert";
    if (closestFormHost(form, ".price-alert, #price-alert")) return "price_alert";
    if (form && form.querySelector) {
      try {
        if (form.querySelector("[name='ALERT_BOTTLE'], #price-alert-bottle, #price-alert-target")) return "price_alert";
      } catch (e) {}
    }
    if (token.indexOf("sib-form") >= 0 || token.indexOf("newsletter") >= 0) return "newsletter";
    if (closestFormHost(form, "#newsletter, .nl")) return "newsletter";
    path = String(path || pagePath() || "");
    if (path.indexOf("/fragrance/") === 0 || path.indexOf("/cheapest/") === 0) return "price_alert";
    return "newsletter";
  }

  function signupPayload(form, channel, path) {
    channel = normalizeChannel(channel) || "direct";
    path = path || pagePath();
    return {
      channel: channel,
      form_kind: signupFormKind(form, path),
      page_path: path || "",
      transport_type: "beacon"
    };
  }

  function fireGtag(name, payload) {
    if (!payload) return false;
    if (typeof root.gtag !== "function") return false;
    root.gtag("event", name, payload);
    return true;
  }

  function normalizeChannel(raw) {
    var text = String(raw || "").toLowerCase().trim();
    if (!text) return "";
    text = text.replace(/^https?:\/\//, "").replace(/^www\./, "").split(/[/?#]/)[0];
    text = text.replace(/[^a-z0-9]+/g, "");
    if (!text) return "";
    if (text === "x" || text === "tco" || text === "twitter") return "x";
    if (text === "fb") return "facebook";
    if (text === "ig" || text === "insta") return "instagram";
    if (text === "yt" || text.indexOf("youtu") === 0) return "youtube";
    if (text === "pin" || text.indexOf("pinterest") === 0) return "pinterest";
    if (text.indexOf("tiktok") === 0) return "tiktok";
    if (text.indexOf("google") === 0) return "google";
    if (text.indexOf("bing") === 0) return "bing";
    if (text.indexOf("facebook") === 0) return "facebook";
    if (text.indexOf("instagram") === 0) return "instagram";
    if (text.indexOf("reddit") === 0) return "reddit";
    if (text.indexOf("newsletter") === 0) return "newsletter";
    if (text === "brevo" || text === "sendinblue") return "newsletter";
    if (text === "ddg" || text.indexOf("duckduckgo") === 0) return "ddg";
    if (text.indexOf("yahoo") === 0) return "yahoo";
    if (text.indexOf("brave") === 0) return "brave";
    if (text.indexOf("ecosia") === 0) return "ecosia";
    if (text === "ai" || text === "openai" || text.indexOf("chatgpt") === 0 ||
        text.indexOf("chatopenai") === 0 || text.indexOf("perplexity") === 0 ||
        text.indexOf("claude") === 0 || text.indexOf("grok") === 0 ||
        text.indexOf("gemini") === 0 || text.indexOf("copilot") === 0) return "ai";
    if (text === "direct" || text === "other") return text;
    if (channelSet[text]) return text;
    return "other";
  }

  function channelFromReferrer(ref) {
    if (!ref) return "direct";
    var low = String(ref).toLowerCase();
    if (low.indexOf("android-app://") === 0) {
      var pkg = low.slice("android-app://".length).split("/")[0];
      if (pkg === "com.google.android.googlequicksearchbox") return "google";
      if (pkg === "com.google.android.gm") return "newsletter";
      if (pkg === "com.pinterest") return "pinterest";
      if (pkg === "com.twitter.android") return "x";
      if (pkg === "com.reddit.frontpage") return "reddit";
      if (pkg === "com.facebook.katana" || pkg === "com.facebook.lite") return "facebook";
      if (pkg === "com.instagram.android") return "instagram";
      if (pkg === "com.zhiliaoapp.musically" || pkg === "com.ss.android.ugc.trill") return "tiktok";
      if (pkg === "com.google.android.youtube") return "youtube";
      return "other";
    }
    var host = hostOf(ref);
    if (!host) return "other";
    if (hostIs(host, "scentdealsdaily.com") || hostIs(host, "github.io")) return "direct";
    if (hostIs(host, "mail.google.com") || hostIs(host, "outlook.live.com") ||
        hostIs(host, "outlook.com") || hostIs(host, "mail.yahoo.com") ||
        hostIs(host, "brevo.com")) return "newsletter";
    if (hostIs(host, "t.co") || hostIs(host, "x.com") || hostIs(host, "twitter.com")) return "x";
    if (hostIs(host, "pin.it") || /(^|\.)pinterest\.[a-z.]+$/.test(host.replace(/^www\./, ""))) return "pinterest";
    if (hostIs(host, "tiktok.com")) return "tiktok";
    if (hostIs(host, "youtu.be") || hostIs(host, "youtube.com")) return "youtube";
    if (hostIs(host, "facebook.com") || hostIs(host, "fb.com")) return "facebook";
    if (hostIs(host, "instagram.com")) return "instagram";
    if (hostIs(host, "reddit.com")) return "reddit";
    if (hostIs(host, "bing.com")) return "bing";
    if (hostIs(host, "duckduckgo.com")) return "ddg";
    if (hostIs(host, "yahoo.com")) return "yahoo";
    if (hostIs(host, "brave.com")) return "brave";
    if (hostIs(host, "ecosia.org")) return "ecosia";
    if (hostIs(host, "chatgpt.com") || hostIs(host, "chat.openai.com") ||
        hostIs(host, "perplexity.ai") || hostIs(host, "claude.ai") ||
        hostIs(host, "grok.com") || hostIs(host, "gemini.google.com") ||
        hostIs(host, "copilot.microsoft.com")) return "ai";
    var bare = host.replace(/^www\./, "");
    if (bare === "google.com" || /^google\.[a-z.]+$/.test(bare) || /(^|\.)google\.[a-z.]+$/.test(bare)) return "google";
    return "other";
  }

  function getParam(href, key) {
    var query = String(href || "").split("#")[0].split("?")[1] || "";
    var bits = query ? query.split("&") : [];
    for (var i = 0; i < bits.length; i++) {
      var eq = bits[i].indexOf("=");
      var name = eq >= 0 ? bits[i].slice(0, eq) : bits[i];
      if (name === key) {
        var value = eq >= 0 ? bits[i].slice(eq + 1) : "";
        try { return decodeURIComponent(value.replace(/\+/g, " ")); }
        catch (e) { return value; }
      }
    }
    return "";
  }

  function setQueryParam(href, key, value) {
    var hash = "";
    var hi = href.indexOf("#");
    if (hi >= 0) { hash = href.slice(hi); href = href.slice(0, hi); }
    var qi = href.indexOf("?");
    var base = qi >= 0 ? href.slice(0, qi) : href;
    var query = qi >= 0 ? href.slice(qi + 1) : "";
    var parts = [];
    if (query) {
      var bits = query.split("&");
      for (var i = 0; i < bits.length; i++) {
        if (!bits[i]) continue;
        var eq = bits[i].indexOf("=");
        var name = eq >= 0 ? bits[i].slice(0, eq) : bits[i];
        if (name === key) continue;
        parts.push(bits[i]);
      }
    }
    parts.unshift(key + "=" + encodeURIComponent(value));
    return base + "?" + parts.join("&") + hash;
  }

  function stripChannel(sid) {
    sid = sid || "";
    var i = sid.indexOf("-");
    if (i < 0) return channelSet[sid] ? "" : sid;
    var head = sid.slice(0, i);
    if (channelSet[head]) return sid.slice(i + 1);
    return sid;
  }

  function placementOf(sid) {
    for (var i = 0; i < PLACEMENTS.length; i++) {
      var place = PLACEMENTS[i];
      if (sid.length > place.length + 1 && sid.slice(-(place.length + 1)) === "-" + place) return place;
    }
    return "";
  }

  function fitSid(channel, existing) {
    channel = normalizeChannel(channel) || "direct";
    var rest = stripChannel(existing || "");
    var combined = rest ? channel + "-" + rest : channel;
    if (combined.length <= SID_MAX) return combined;
    var place = placementOf(rest);
    if (!place) return combined.slice(0, SID_MAX).replace(/-+$/, "");
    var tail = "-" + place;
    var budget = SID_MAX - channel.length - 1 - tail.length;
    var head = rest.slice(0, rest.length - tail.length);
    if (budget < 1) return (channel + tail).slice(0, SID_MAX).replace(/-+$/, "");
    head = head.slice(0, budget).replace(/-+$/, "");
    return head ? channel + "-" + head + tail : (channel + tail).replace(/-+$/, "");
  }

  var CLICKREF_MAX = 50;

  function fitClickref(channel, existing) {
    channel = normalizeChannel(channel) || "direct";
    var rest = String(existing || "");
    if (rest.indexOf("nojs-") === 0) rest = rest.slice(5);
    else rest = stripChannel(rest);
    var combined = rest ? channel + "-" + rest : channel;
    if (combined.length <= CLICKREF_MAX) return combined;
    var place = placementOf(rest);
    if (!place) return combined.slice(0, CLICKREF_MAX).replace(/-+$/, "");
    var tail = "-" + place;
    var budget = CLICKREF_MAX - channel.length - 1 - tail.length;
    var head = rest.slice(0, rest.length - tail.length);
    if (budget < 1) return (channel + tail).slice(0, CLICKREF_MAX).replace(/-+$/, "");
    head = head.slice(0, budget).replace(/-+$/, "");
    return head ? channel + "-" + head + tail : (channel + tail).replace(/-+$/, "");
  }

  function rewriteHref(href, channel) {
    if (!href || !/^https?:\/\//i.test(href)) return href;
    channel = normalizeChannel(channel) || "direct";
    if (isCj(href)) return setQueryParam(href, "sid", fitSid(channel, getParam(href, "sid")));
    if (isAwin(href)) return setQueryParam(href, "clickref", fitClickref(channel, getParam(href, "clickref")));
    return href;
  }

  function storageGet() {
    try {
      return sessionStorage.getItem(KEY) || localStorage.getItem(KEY) || "";
    } catch (e) {
      return "";
    }
  }

  function storageSet(value) {
    try {
      sessionStorage.setItem(KEY, value);
      localStorage.setItem(KEY, value);
    } catch (e) {}
  }

  function queryUtm() {
    var search = "";
    try { search = ((root.location || (typeof location !== "undefined" ? location : null) || {}).search) || ""; }
    catch (e) { search = ""; }
    var query = String(search).replace(/^\?/, "");
    if (!query) return "";
    var bits = query.split("&");
    for (var i = 0; i < bits.length; i++) {
      var eq = bits[i].indexOf("=");
      var name = eq >= 0 ? bits[i].slice(0, eq) : bits[i];
      if (name === "utm_source") {
        var value = eq >= 0 ? bits[i].slice(eq + 1) : "";
        try { return decodeURIComponent(value.replace(/\+/g, " ")); }
        catch (e) { return value; }
      }
    }
    return "";
  }

  function resolveLandingChannel(utmRaw, storedRaw, refRaw) {
    var fromUtm = normalizeChannel(utmRaw);
    if (fromUtm) return { channel: fromUtm, store: true };
    var stored = normalizeChannel(storedRaw);
    var fromRef = channelFromReferrer(refRaw || "");
    var refKnown = !!fromRef && fromRef !== "other" && fromRef !== "direct";
    if (refKnown && (!stored || stored === "other" || stored === "direct")) {
      return { channel: fromRef, store: true };
    }
    if (stored) return { channel: stored, store: false };
    return { channel: fromRef, store: true };
  }

  function landingChannel() {
    var resolved = resolveLandingChannel(
      queryUtm(),
      storageGet(),
      (typeof document !== "undefined" && document.referrer) || (root.document && root.document.referrer) || ""
    );
    if (resolved.store) storageSet(resolved.channel);
    return resolved.channel;
  }

  function stampAnchor(anchor, channel) {
    var href = anchor.getAttribute("href") || "";
    var next = rewriteHref(href, channel);
    if (next && next !== href) anchor.setAttribute("href", next);
  }

  function install(doc) {
    function stampAll() {
      var channel = landingChannel();
      var nodes = doc.querySelectorAll("a[href]");
      for (var i = 0; i < nodes.length; i++) stampAnchor(nodes[i], channel);
    }
    function onPointer(ev) {
      var target = ev.target;
      var anchor = target && target.closest ? target.closest("a") : null;
      if (!anchor || !anchor.getAttribute) return;
      var channel = landingChannel();
      stampAnchor(anchor, channel);
      if (ev.type !== "click" && ev.type !== "auxclick") return;
      fireGtag("affiliate_click", affiliateClickPayload(anchor, channel));
    }
    function onSubmit(ev) {
      var form = ev.target;
      if (!isSignupForm(form)) return;
      fireGtag("price_alert_signup", signupPayload(form, landingChannel(), pagePath()));
    }
    stampAll();
    doc.addEventListener("mousedown", onPointer, true);
    doc.addEventListener("click", onPointer, true);
    doc.addEventListener("auxclick", onPointer, true);
    doc.addEventListener("contextmenu", onPointer, true);
    doc.addEventListener("submit", onSubmit, true);
  }

  return {
    CHANNELS: CHANNELS,
    SID_MAX: SID_MAX,
    normalizeChannel: normalizeChannel,
    channelFromReferrer: channelFromReferrer,
    fitSid: fitSid,
    fitClickref: fitClickref,
    resolveLandingChannel: resolveLandingChannel,
    rewriteHref: rewriteHref,
    install: install,
    isCj: isCj,
    isAwin: isAwin,
    isRakuten: isRakuten,
    affiliateNetwork: affiliateNetwork,
    merchantOf: merchantOf,
    placementOfAnchor: placementOfAnchor,
    affiliateClickPayload: affiliateClickPayload,
    isSignupForm: isSignupForm,
    signupFormKind: signupFormKind,
    signupPayload: signupPayload
  };
});
