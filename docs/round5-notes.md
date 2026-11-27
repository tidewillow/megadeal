# Round 5 notes

Added a second live temp-mail adapter, `OneSecMailProvider`, using only the
supplied 1secmail specification, not a live-verified contract. It creates
disposable addresses, reads and sanitizes messages, and checks public domains
for health without allocating an inbox. No auth, password or account is needed.
Inboxes and their private login/domain pairs remain in memory only until restart.

Gateway failover order is GuerrillaMail, then 1secmail, then the unchanged mail.tm
unsupported-auth stub. If both live providers fail, inbox creation fails honestly.

GuerrillaMail and 1secmail addresses are public/shared: anyone knowing an address
can read its mail. Never use these inboxes for sensitive mail, account recovery
or anyone else's account.

Tests use fake sessions only. Live mail delivery and code receipt were NOT tested
in this batch; the coordinator verifies live behavior separately. No live HTTP
requests or real inbox creation were performed for this batch.

## Round 5b: mail.tm

Implemented `MailTmProvider` using the supplied contract: GET `/domains` picks
the first active public domain; POST `/accounts` creates the user's own
disposable account; POST `/token` obtains a bearer token; authenticated GET
`/messages` and `/messages/{id}` read and sanitize messages. Each account uses
an `md` local part plus eight random hex bytes and a random per-inbox password.
Passwords and bearer tokens stay only in private in-memory inbox records, never
in the public `INBOXES` registry, SQLite, health responses or logs. Restart loses
all inboxes and credentials. The explicit provider health probe only reads
public domains and never creates an account or token.

The failover order now supersedes Round 5a above: GuerrillaMail, then mail.tm,
then 1secmail. All three failures produce an unavailable error, with no silent
offline-stub fallback. The coordinator reports GuerrillaMail reachable from the
most networks, mail.tm reachable from a non-cloud exit but HTTP 403 from the
cloud VM's direct egress, and 1secmail currently unreachable (empty reply after
successful TLS from two exits). The intended mail.tm environment is the user's
local deployment.

The supplied contract attributes live verification to the coordinator on
2026-11-27; this date is preserved as supplied even though the workspace date
is 2026-11-26. Account creation, token issuance and empty message lists were
reported; message detail was not observed. This batch tested adapter logic
only with fake sessions, including defensive message mapping, credential
privacy, failure handling and gateway order. No live HTTP requests, mail
delivery or code receipt tests were performed here. The coordinator owns
`docs/round5-verification.md`; this batch does not create or modify it.
