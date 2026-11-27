"use strict";

const DEFAULT_ORIGIN = "http://127.0.0.1:8765";
const ROUTES = {
  verdict: ["GET", "/api/verdict"],
  coupons: ["GET", "/api/extension/coupons"],
  bestCode: ["POST", "/api/extension/best-code"],
  reminders: ["GET", "/api/extension/reminders"],
  headsUp: ["GET", "/api/extension/heads-up"],
  freeGames: ["GET", "/api/extension/free-games"],
  tokenStatus: ["GET", "/api/extension/token-status"]
};

function allowedOrigin(value) {
  const parsed = new URL(value);
  const permissions = chrome.runtime.getManifest().host_permissions;
  if (!["http:", "https:"].includes(parsed.protocol) || parsed.username || parsed.password ||
      parsed.search || parsed.hash || parsed.pathname !== "/" || permissions.length !== 1 ||
      permissions[0] !== parsed.origin + "/*") {
    throw new Error("API origin must match the single host_permissions entry in manifest.json; edit it and reload first.");
  }
  return parsed.origin;
}

function webUrl(value) {
  const parsed = new URL(value);
  if (!["http:", "https:"].includes(parsed.protocol) || parsed.username || parsed.password) {
    throw new Error("Open an HTTP(S) shop tab first.");
  }
  return parsed.href;
}

async function cacheCoupons(host, incoming) {
  const {coupon_cache = {}} = await chrome.storage.local.get("coupon_cache");
  const old = coupon_cache[host] || [];
  const merged = new Map(old.map(row => [row.merchant + ":" + row.code, {...row, cached: true}]));
  incoming.forEach(row => merged.set(row.merchant + ":" + row.code, {...row, cached: false}));
  const rows = Array.from(merged.values()).map(row => {
    const expiry = Date.parse(row.expires_at);
    return row.status === "expired" || Number.isFinite(expiry) && expiry < Date.now()
      ? {...row, status: "expired", expiry_label: "Expired"} : row;
  });
  await chrome.storage.local.set({coupon_cache: {...coupon_cache, [host]: rows}});
  return rows;
}

async function handle(message) {
  if (message.action === "saveSettings") {
    const origin = allowedOrigin(message.origin.trim());
    if (typeof message.token !== "string" || !message.token.trim()) throw new Error("Paste an install token.");
    const previous = await chrome.storage.local.get("origin");
    if (previous.origin && previous.origin !== origin) await chrome.storage.local.remove("coupon_cache");
    await chrome.storage.local.set({origin, token: message.token.trim()});
    return {ok: true};
  }
  const settings = await chrome.storage.local.get(["origin", "token"]);
  const origin = allowedOrigin(settings.origin || DEFAULT_ORIGIN);
  if (!settings.token) return {ok: false, status: 401, detail: "token required"};
  let route = ROUTES[message.action];
  if (message.action === "snooze" && typeof message.voucherId === "string") {
    route = ["POST", "/api/extension/reminders/" + encodeURIComponent(message.voucherId) + "/snooze"];
  }
  if (!route) throw new Error("Unknown local API action.");
  const [method, path] = route;
  const target = new URL(path, origin);
  if (message.action === "verdict" || message.action === "coupons") {
    target.searchParams.set("url", webUrl(message.url));
  }
  if (message.action === "headsUp") target.searchParams.set("site", new URL(webUrl(message.url)).hostname);
  if (["headsUp", "reminders"].includes(message.action)) {
    target.searchParams.set("days_ahead", String(message.daysAhead || 7));
  }
  let body;
  if (message.action === "bestCode") {
    if (!Number.isFinite(message.cartTotal) || message.cartTotal < 0) throw new Error("Enter a non-negative cart total.");
    body = JSON.stringify({url: webUrl(message.url), cart_total: message.cartTotal, category: message.category || null});
  }
  if (target.origin !== origin) throw new Error("Refusing a different API origin.");
  const response = await fetch(target.href, {
    method, headers: {Authorization: "Bearer " + settings.token, ...(body ? {"Content-Type": "application/json"} : {})},
    body, credentials: "omit", redirect: "error", cache: "no-store", referrerPolicy: "no-referrer"
  });
  const data = await response.json();
  if (!response.ok) return {ok: false, status: response.status, detail: data.detail || "Local API request failed"};
  return {ok: true, data: message.action === "coupons" ? await cacheCoupons(new URL(message.url).hostname, data) : data};
}

chrome.runtime.onInstalled.addListener(() => {});
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (sender.id !== chrome.runtime.id || !sender.url || !sender.url.startsWith(chrome.runtime.getURL(""))) return false;
  handle(message).then(respond).catch(() => respond({ok: false, detail: "Could not use the local API. Check the origin, manifest permission, token, and server."}));
  return true;
});
