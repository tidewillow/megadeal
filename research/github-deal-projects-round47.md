# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 47

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 47 follows round 46's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the self-hosted AI stock-monitoring / finance-alert corner — the finance vertical's alert engine. Combined base is now **~692 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + 4 surveyed from search detail. Extra-light round: 6 new repos, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [TNT-Likely/PanWatch](https://github.com/TNT-Likely/PanWatch) | 2,572 | AI stock monitoring | Self-hosted AI stock watch for A/HK/US stocks: TradingAgents 9-agent debate, AND/OR price alerts, PWA + native app, MIT |
| 2 | [OpenByteInc/QuantDinger](https://github.com/OpenByteInc/QuantDinger) | 14,007 | Agentic trading OS | AI quant research platform: Factor Lab, strategy evolution, backtest, paper/live execution, MCP, Apache-2.0 |
| 3 | [simonlin1212/Vibe-Research](https://github.com/simonlin1212/Vibe-Research) | — | A-share research workbench | Investment research workbench for A/HK/US stocks: watchlists, daily reviews, backtesting, 168 data endpoints |
| 4 | [atilaahmettaner/tradingview-mcp](https://github.com/atilaahmettaner/tradingview-mcp) | — | Market-analysis MCP | MCP server for market analysis in AI assistants: screeners, multi-timeframe TA, backtests, sentiment |
| 5 | [hello245m/free-stockdb](https://github.com/hello245m/free-stockdb) | — | Local quant engine | Local quantitative engine for A-share daily/minute K-lines and ETF minute data |
| 6 | [shidenggui/easytrader](https://github.com/shidenggui/easytrader) | — | Broker-client trading | Stock quant trading via Tonghuashun client / miniQMT / Xueqiu, simulated + real portfolio tracking |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–46); "—" = surveyed from search detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): Fincept-Corporation/FinceptTerminal, Open-Dev-Society/OpenStock, atas/markets-o11y, deltaguita/market_tracker, Usagi-org/ai-goofish-monitor, achannarasappa/ticker, simonlin1212/a-stock-data, joshpuckett/allo, subframe7536/maple-font, lxgw/LxgwWenKai, NK2552003/Student-Offer-Repository, ZiChuanLan/freebie-radar, howardli/FeedScope, spacecowboy/Feeder, prof18/feed-flow, feeddeck/feeddeck.

---

## 2. Deep dives

### 2.1 TNT-Likely/PanWatch — the AI watchlist with a debate, not a signal
2,572★, MIT, created 2026-01-23, 336 commits, 76 releases. Self-hosted AI stock monitoring for A-shares, Hong Kong, and US stocks.
- **Nine-agent research, reasoning trail included:** start from a portfolio holding → four analyst roles feed a bull/bear debate → risk review → portfolio-manager decision memo, with the complete reasoning trail delivered in the messaging app within 3–5 minutes. The verdict is explainable, not a black-box signal.
- **Price alerts as composable conditions:** combine conditions with AND/OR logic, configure cooldowns, daily limits, expiration, and notification channels. Alerts are a rule engine, not a single threshold.
- **Scheduled agents, calendar-aware:** pre-market outlook, intraday monitor, and daily report run on configurable schedules; automatic runs filter exchange holidays before collection, and intraday workflows require an open trading session. Bundled 2026 closure/half-day calendars, warmed 30 days back / 90 days forward.
- **Notification fan-out:** Telegram, WeCom, DingTalk, Feishu, Bark, or webhooks — the same six-channel shape megadeal's notifier needs.
- **PWA + native app with QR pairing:** installable PWA; native app connects over HTTPS, paired by scanning a QR code on the web and approving it there — the phone-onboarding pattern.
- **Onboarding as a guided tour:** first sign-in opens a tour (follow stocks → quotes → AI setup → first analysis); required steps cannot be skipped, progress survives browser changes and restarts, and a changed model/channel config needs a new successful test before use.
- **Timezone policy, stated up front:** container TZ for schedules and quiet hours; interface timestamps use the browser timezone; changing TZ moves wall-clock schedules — documented, not discovered by accident.
- **Honest limits in the README:** ETF deep analysis lacks structured fund holdings/NAV/fees/tracking error; paper trading does not model ETF T+0 exceptions or fee schedules.
- **What to steal:** the alert rule engine (AND/OR + cooldown + daily limit + expiry); calendar-aware scheduling; the reasoning-trail delivery; QR phone pairing; the guided tour with saved progress; the stated timezone policy. **Flags (§5):** README carries sponsored relay ads (Modelflare, 88API — affiliate links with pricing claims, pattern only); mobile app is TestFlight / closed-test beta.

### 2.2 OpenByteInc/QuantDinger — the full-stack finance vertical, audited
14,007★, Apache-2.0, created 2025-12-28, 795 commits, 107 releases. Self-hosted Agentic Trading OS.
- **Factor Lab with statistical honesty:** one point-in-time universe panel, up to 40 factors, time-ordered holdout, out-of-sample IC retention, Benjamini-Hochberg false-discovery control, cost-aware scoring, factor-life-cycle labels, cross-factor IC correlation. The anti-overfit discipline megadeal's AI scoring needs.
- **Strategy evolution, not cherry-picking:** random/grid/TPE search over declared tunables, bar-count walk-forward validation, final blind holdout, per-strategy history, automatic pruning, composite scoring, PBO, Deflated Sharpe, block-bootstrap Monte Carlo, transaction-cost stress tests. Results compare robustness; "they do not forecast future returns" is stated in the README.
- **Signal-only virtual accounts:** notification-mode signals become internal virtual orders/fills/positions/PnL/equity curve with fixed 0.05% commission + 0.05% adverse slippage — and never connect to a broker or submit live orders. The safe way to let users "try" a signal.
- **Credential-free sandboxes:** untrusted strategy discovery, backtests, and live callbacks run in credential-free sandbox child processes; trusted workers own strategy ownership, account checks, and order submission. The trust boundary is architectural, not a policy note.
- **Community library as files, not seed data:** ready-to-copy indicators and strategies live as Python files in the repo; browse, open, paste into the editor — the contribution loop grows it via PRs with validation-evidence requirements.
- **Surfaces:** web, mobile H5, human API, Agent Gateway, and MCP; PostgreSQL-backed state, durable workers, audit logs, optional Prometheus/Grafana/Alertmanager observability; Kafka event backbone; one backend image reused by several containers with different commands.
- **Compliance posture:** REUSE/OpenChain conformant, OpenSSF Scorecard + Best Practices, SonarQube gate, gitleaks, non-root production overlay with read-only root filesystem and dropped capabilities.
- **What to steal:** the factor-lab anti-overfit checklist; signal-only virtual accounts as the safe trial layer; credential-free sandboxes for untrusted code; the file-based community library; the explicit "results do not forecast returns" honesty. **Flags (§5):** live trading submits real orders when explicitly enabled (approval flows only, never auto-pay); commercial SaaS / live app / AWS Marketplace deployment; sponsored by Atlas Cloud / OpenAI / NVIDIA.

### 2.3 Surveyed from search detail (not fetched)
- **simonlin1212/Vibe-Research:** A-share/US/HK research workbench — watchlists and holdings, daily reviews, industry news and research, in-depth stock analysis, backtesting, research-report library, 168 data endpoints. The finance vertical's research-desk shape. Flag: endpoint count unverified (surveyed only).
- **atilaahmettaner/tradingview-mcp:** MCP server for market analysis in AI assistants — screeners, multi-timeframe technical analysis, backtests, sentiment for crypto/stocks/forex/futures. The MCP surface for the finance vertical. Flag: repo path from search detail, verify before reuse.
- **hello245m/free-stockdb:** local quantitative engine for A-share daily K-line, minute K-line, and ETF minute data. Flag: surveyed only.
- **shidenggui/easytrader:** stock quant trading through Tonghuashun client / miniQMT / Xueqiu; tracks JoinQuant/RiceQuant simulated trading and real Xueqiu portfolios. Flag: touches real brokerage accounts and real money — approval flows only, never auto-trade.

---

## 3. Features to steal for megadeal

### 3.1 Alert engine (finance vertical)
- **Composable alert rules** (PanWatch): AND/OR conditions + cooldowns + daily limits + expiry + channel choice — the rule shape for every megadeal alert, not just stocks.
- **Calendar-aware scheduling** (PanWatch): filter holidays before running; intraday work requires an open session; bundle the calendar, warm a window, never download full history.
- **Reasoning trail with the verdict** (PanWatch): every AI verdict ships its debate + risk review + decision, delivered where the user already is.
- **Signal-only virtual accounts** (QuantDinger): let users "try" a signal with fixed commission + slippage and an equity curve, without ever touching a broker.

### 3.2 AI scoring honesty
- **Anti-overfit checklist** (QuantDinger Factor Lab): point-in-time data, holdout, out-of-sample retention, false-discovery control, cost-aware scoring — the discipline behind megadeal's 0–100 deal score.
- **"Results do not forecast returns"** (QuantDinger): state the limit of the score in the README, not in fine print.

### 3.3 Trust & onboarding
- **Credential-free sandboxes** (QuantDinger): untrusted code runs without credentials; trusted workers own accounts and orders.
- **QR phone pairing** (PanWatch): scan on the web, approve on the web, phone inherits the session — no password typed on the phone.
- **Guided tour with saved progress** (PanWatch): required steps cannot be skipped; progress survives restarts; a changed config needs a new successful test.
- **Stated timezone policy** (PanWatch): container TZ for schedules/quiet hours, browser TZ for display, and a warning that changing TZ moves wall-clock schedules.
- **File-based community library** (QuantDinger): contributions are files in the repo with validation-evidence requirements, not seed-data dumps.

---

## 4. Gaps rounds 1–46 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 40th confirmation.** This round's search surfaced only the same list (rezajavan/discount-for-student-dev, NK2552003/Student-Offer-Repository — both already seen) plus commercial coupon directories — no app combines a student list with push.
- **Free fonts TRACKER app: still none — 40th confirmation.** Typography Gems re-surfaced again (190 discoveries, still a daily digest, not a watcher); new fonts seen (allo, confinium-mono, allomono, petricor, cjk-font-trim) are all already in `prior_repos.txt`. No app watches font sources and alerts on new releases.
- **HotUKDeals standalone feed app: still none — 39th confirmation.** This round's search returned only already-seen generic feed readers (FeedScope, Feeder, feed-flow, feeddeck, freebie-radar) — no HUKD-specific feed app. Build blocks remain complete (GraphQL doc + chollometro-cli + hukd-notifier RSS + feeddeck deck UI).
- **慢慢买 tracker app: still no mature app — 36th confirmation.** This round's Chinese search surfaced only already-seen generic trackers (market_tracker, markets-o11y, ai-goofish-monitor) — no 慢慢买-specific mature tracker.
- **Public Domain Book Finder: not re-checked this round — carries forward at 26th confirmation (round 44).** Still RapidAPI-only; adjacent OSS answers complete.

**Narrowed / closed this round:**
- **Finance / stock-monitoring vertical: NARROWED hard.** PanWatch (AI watch + alerts + PWA) + QuantDinger (full trading OS) + OpenStock (terminal) + markets-o11y (Grafana stack) + FinceptTerminal now cover the whole shape: watchlist → AI research → alert rule engine → virtual trial → notification fan-out. Only a free-tier-change-style "broker fee / free-data-source" tracker is still thin.
- **Status update — freebie-radar (round 1 flagship):** now ~2.8k stars, v1.1.5, +917 stars in the last 7 days (OSS Radar) — still the fastest-growing deal radar in the base.

**Website leads (not GitHub):** none new this round (LavX News / OSS Radar pages about freebie-radar are coverage of an already-seen repo).

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** PanWatch — MIT clean; README carries sponsored relay ads (Modelflare, 88API) with pricing claims — affiliate/sponsor links, pattern only; mobile app is TestFlight/closed-test beta; ETF data gaps honestly stated. QuantDinger — Apache-2.0 clean; live trading submits real orders when explicitly enabled (approval flows only, never auto-pay); commercial SaaS / live app / AWS Marketplace; sponsored by Atlas Cloud / OpenAI / NVIDIA. Vibe-Research / tradingview-mcp / free-stockdb — surveyed only, verify repo path and license before reuse. easytrader — touches real brokerage accounts and real money; approval flows only, never auto-trade.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (PanWatch 2,572★, QuantDinger 14,007★).
- **Dedup:** 618 repos in `research/prior_repos.txt` (rounds 1–46) + this round's 6 new repos (TNT-Likely/PanWatch, OpenByteInc/QuantDinger, simonlin1212/Vibe-Research, atilaahmettaner/tradingview-mcp, hello245m/free-stockdb, shidenggui/easytrader) — appended to prior_repos.txt.

---

*End of round 47 report. Research by subagent, 2026-11-26. ~6 NEW repos tabled (2 read in depth + 4 surveyed). Combined with rounds 1–46, the megadeal research base is now ~692 projects.*
