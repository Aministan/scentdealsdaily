/* Stamp the visitor's channel onto CJ and Awin hrefs. String edits only.
   This file never requests a click URL. The build copies it to /channel.js. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (typeof document !== "undefined") api.install(document);
})(typeof self !== "undefined" ? self : this, function () {
  var SID_MAX = 64;
  var KEY = "sdd_channel";
  var PLACEMENTS = ["cta", "table", "grid", "also", "link", "src"];
  var CHANNELS = [
    "x", "pinterest", "tiktok", "youtube", "google", "bing",
    "facebook", "instagram", "reddit", "newsletter", "direct", "other"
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
    if (text === "direct" || text === "other") return text;
    if (channelSet[text]) return text;
    return "other";
  }

  function channelFromReferrer(ref) {
    if (!ref) return "direct";
    var host = hostOf(ref);
    if (!host) return "other";
    if (hostIs(host, "scentdealsdaily.com") || hostIs(host, "github.io")) return "direct";
    if (hostIs(host, "t.co") || hostIs(host, "x.com") || hostIs(host, "twitter.com")) return "x";
    if (hostIs(host, "pin.it") || hostIs(host, "pinterest.com") || hostIs(host, "pinterest.co.uk")) return "pinterest";
    if (hostIs(host, "tiktok.com")) return "tiktok";
    if (hostIs(host, "youtu.be") || hostIs(host, "youtube.com")) return "youtube";
    if (hostIs(host, "facebook.com") || hostIs(host, "fb.com")) return "facebook";
    if (hostIs(host, "instagram.com")) return "instagram";
    if (hostIs(host, "reddit.com")) return "reddit";
    if (hostIs(host, "bing.com")) return "bing";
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

  function rewriteHref(href, channel) {
    if (!href || !/^https?:\/\//i.test(href)) return href;
    channel = normalizeChannel(channel) || "direct";
    if (isCj(href)) return setQueryParam(href, "sid", fitSid(channel, getParam(href, "sid")));
    if (isAwin(href)) return setQueryParam(href, "clickref", channel);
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
    var query = (location.search || "").replace(/^\?/, "");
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

  function landingChannel() {
    var fromUtm = normalizeChannel(queryUtm());
    if (fromUtm) { storageSet(fromUtm); return fromUtm; }
    var stored = normalizeChannel(storageGet());
    if (stored) return stored;
    var fromRef = channelFromReferrer((typeof document !== "undefined" && document.referrer) || "");
    storageSet(fromRef);
    return fromRef;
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
      stampAnchor(anchor, landingChannel());
    }
    stampAll();
    doc.addEventListener("mousedown", onPointer, true);
    doc.addEventListener("click", onPointer, true);
    doc.addEventListener("auxclick", onPointer, true);
    doc.addEventListener("contextmenu", onPointer, true);
  }

  return {
    CHANNELS: CHANNELS,
    SID_MAX: SID_MAX,
    normalizeChannel: normalizeChannel,
    channelFromReferrer: channelFromReferrer,
    fitSid: fitSid,
    rewriteHref: rewriteHref,
    install: install
  };
});
