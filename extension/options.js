"use strict";

const element = id => document.getElementById(id);

async function checkStatus() {
  const result = await chrome.runtime.sendMessage({action: "tokenStatus"});
  element("status").textContent = result.ok && result.data.valid ? "Token status: valid" : result.detail === "token revoked"
    ? "Token status: revoked — get a new token from the megadeal dashboard" : "Token status: invalid or unavailable. Check the origin and token.";
}

element("settings").addEventListener("submit", async event => {
  event.preventDefault();
  try {
    const result = await chrome.runtime.sendMessage({action: "saveSettings", origin: element("origin").value, token: element("token").value});
    if (!result.ok) { element("status").textContent = result.detail; return; }
    element("token").value = "";
    await checkStatus();
  } catch (_) { element("status").textContent = "Could not save or check local settings."; }
});

element("check-status").addEventListener("click", () => checkStatus().catch(() => {
  element("status").textContent = "Local API unavailable.";
}));

chrome.storage.local.get("origin").then(settings => {
  element("origin").value = settings.origin || "http://127.0.0.1:8765";
  return checkStatus();
}).catch(() => { element("status").textContent = "Save an API origin and token to begin."; });
