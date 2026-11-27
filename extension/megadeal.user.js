// ==UserScript==
// @name megadeal coupons
// @namespace megadeal:coupons
// @version 1.0.0
// @description Toggle manual coupon suggestions from your local megadeal API.
// @match *://shop.example.test/*
// @connect 127.0.0.1
// @grant GM_xmlhttpRequest
// @license MIT
// ==/UserScript==

// Replace the placeholder @match host with individual shops you choose.
// Cashback touches real money: only explicit approval flows are allowed.
// This script performs no purchase, redirect, or cashback activation.
const MEGADEAL_ORIGIN = "http://127.0.0.1:8765";

(() => {
  "use strict";
  const origin = new URL(MEGADEAL_ORIGIN);
  if (origin.protocol !== "http:" || origin.hostname !== "127.0.0.1" || origin.username || origin.password ||
      origin.search || origin.hash || origin.pathname !== "/") return;
  let token = "";
  let revoked = false;
  const container = document.createElement("div");
  container.style.cssText = "position:fixed;bottom:12px;right:12px;z-index:2147483647;background:white;color:black;padding:12px;border:1px solid #444;max-width:340px";
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Show megadeal coupons";
  const panel = document.createElement("section");
  panel.hidden = true;
  container.append(button, panel);
  document.body.append(container);
  button.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    button.textContent = panel.hidden ? "Show megadeal coupons" : "Hide megadeal coupons";
    if (panel.hidden || revoked) return;
    if (!token) token = prompt("Paste your megadeal install token (kept in userscript memory for this page only):") || "";
    if (!token) { panel.textContent = "Token required. Issue one on the local dashboard."; return; }
    panel.textContent = "Loading local coupons…";
    GM_xmlhttpRequest({
      method: "GET", url: origin.origin + "/api/extension/coupons?url=" + encodeURIComponent(location.href),
      headers: {Authorization: "Bearer " + token}, anonymous: true, redirect: "error", timeout: 10000,
      onload: response => {
        if (response.finalUrl && new URL(response.finalUrl).origin !== origin.origin) {
          panel.textContent = "Refused a different response origin.";
          return;
        }
        if (response.status === 401) {
          token = "";
          revoked = true;
          panel.textContent = "Token revoked or invalid — get a new token from the megadeal dashboard.";
          return;
        }
        if (response.status !== 200) { panel.textContent = "Local API unavailable."; return; }
        try {
          const rows = JSON.parse(response.responseText);
          panel.replaceChildren();
          const notice = document.createElement("p");
          notice.textContent = "Paste codes yourself at checkout. Nothing is auto-filled. No affiliate relationship.";
          panel.append(notice);
          rows.forEach(coupon => {
            const entry = document.createElement("p");
            entry.textContent = coupon.code + " — " + coupon.expiry_label + "; confidence: " + (coupon.confidence ?? "unknown");
            panel.append(entry);
          });
          if (!rows.length) panel.append(document.createTextNode("No published coupons for this host."));
        } catch (_) { panel.textContent = "Invalid local API response."; }
      },
      onerror: () => { panel.textContent = "Local API unavailable."; },
      ontimeout: () => { panel.textContent = "Local API timed out."; }
    });
  });
})();
