"use strict";

let currentUrl = "";
let stopped = false;
const element = id => document.getElementById(id);

function stopAccess(detail) {
  stopped = true;
  element("status").textContent = detail === "token revoked"
    ? "Token revoked — get a new token from the megadeal dashboard"
    : "Token required — paste a valid token in options.";
  ["best-button", "refresh-reminders"].forEach(id => { element(id).disabled = true; });
  ["verdict", "coupons", "reminders", "free-games", "heads-up", "best-result"].forEach(id => element(id).replaceChildren());
}

async function api(action, extra = {}) {
  if (stopped) throw new Error("Access stopped");
  const result = await chrome.runtime.sendMessage({action, url: currentUrl, ...extra});
  if (!result.ok) {
    if (result.status === 401) stopAccess(result.detail);
    throw new Error(result.detail);
  }
  return result.data;
}

function item(list, text) {
  const row = document.createElement("li");
  row.textContent = text;
  element(list).append(row);
  return row;
}

function report(error) {
  if (!stopped) element("status").textContent = error.message || "Local API unavailable.";
}

async function loadReminders() {
  const daysAhead = Number(element("days-ahead").value);
  const result = await api("reminders", {daysAhead});
  const heads = await api("headsUp", {daysAhead});
  element("heads-up").textContent = heads.reminders.length + " due voucher(s) for this site. Window: " +
    result.days_ahead + " day(s)" + (result.clamped ? " (clamped to 1–30)." : ".");
  element("reminders").replaceChildren();
  for (const voucher of result.reminders) {
    const row = item("reminders", voucher.code + " — " + voucher.campaign_id + "; expires " + voucher.expires_at +
      "; " + voucher.days_left + " day(s) left. ");
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Snooze 1 day";
    button.addEventListener("click", async () => {
      button.disabled = true;
      try { await api("snooze", {voucherId: voucher.voucher_id}); await loadReminders(); }
      catch (error) { report(error); if (!stopped) button.disabled = false; }
    });
    row.append(button);
  }
  if (!result.reminders.length) item("reminders", "No due, unsnoozed vouchers in this window.");
}

element("best-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (stopped) return;
  const raw = element("cart-total").value;
  if (raw === "") return;
  try {
    const result = await api("bestCode", {cartTotal: Number(raw), category: element("category").value.trim() || null});
    element("best-result").textContent = result.code
      ? result.code + ": headline " + result.headline_percent + "%; net saving " + result.net_saving + " " +
        (result.currency || "currency not supplied") + "; effective price " + result.effective_price + ". " + result.disclaimer
      : result.reason + ". " + result.disclaimer;
  } catch (error) { report(error); }
});

element("refresh-reminders").addEventListener("click", () => loadReminders().catch(report));

async function start() {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  if (!tab || !tab.url || !["http:", "https:"].includes(new URL(tab.url).protocol)) {
    element("status").textContent = "Open an HTTP(S) shop tab, then open this popup.";
    return;
  }
  currentUrl = tab.url;
  element("tab-url").textContent = currentUrl;
  const verdict = await api("verdict");
  const labels = verdict.honest_labels;
  element("verdict").textContent = "Verdict: " + verdict.verdict + "; matched: " + verdict.matched +
    "\nScore: " + (verdict.score ?? "unknown") + "; fraud score: " + (verdict.fraud_score ?? "unknown") +
    "\nEvidence: " + (verdict.evidence || "No stored evidence") +
    "\nVerified: " + (verdict.verified_at || "Never verified") + (verdict.stale ? " — STALE (over 30 days)" : "") +
    "\nLast checked: " + (verdict.last_checked || "Not recorded") +
    "\nOfficial page seen: " + labels.official_page_seen + "; tested at checkout: " + labels.tested_at_checkout +
    "; community reported: " + labels.community_reported;
  const coupons = await api("coupons");
  coupons.forEach(coupon => item("coupons", coupon.code + " — " + coupon.expiry_label +
    "; confidence: " + (coupon.confidence ?? "unknown") + (coupon.cached ? "; cached — recheck terms" : "")));
  if (!coupons.length) item("coupons", "No published codes for this known host. Samples are excluded.");
  await loadReminders();
  const games = await api("freeGames");
  games.forEach(game => item("free-games", game.provider + ": " + game.game_id + " — first seen " + game.first_seen_at));
  if (!games.length) item("free-games", "No stored detections.");
  element("best-button").disabled = false;
  element("refresh-reminders").disabled = false;
  element("status").textContent = "Stored local data only. No checkout or account operation is performed.";
}

start().catch(report);
