# The cheapest notification surface

An extension badge can be cheaper than a hosted notification server. This is
a shipped popup helper in `extension/`: Manifest V3, vanilla JS, local API
access, no hosted account/backend. See `extension/README.md`. Any future device OAuth flow is initiated
by the user; transient authorization lives in session storage, never on disk.
The helper uses a revocable local install token with salted hashes at rest;
megadeal implements no browser login automation. The popup does not inject an
overlay. A separate opt-in userscript has user-edited, narrow shop matches and
only queries the local API. No cashback activation or automated account action.

A future native app may pair over HTTPS by scanning the dashboard QR and
approving on the dashboard. Neither pairing nor a native app is implemented.
The PWA manifest is an illustrative artifact; it does not add a service worker.
