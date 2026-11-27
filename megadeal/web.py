"""Local FastAPI dashboard with self-contained HTML, CSS, and button actions."""

from contextlib import asynccontextmanager
from html import escape
import re
from urllib.parse import parse_qsl, quote, urlencode

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import poller, web_extension, web_round4b
from .classify import CATEGORIES
from .config import configured_sources
from .store import STATUSES, Store
from .requirements import email_only_enabled
from .utils import safe_url
from .i18n import DEMO, LANG, PAGE_URL, label, script as translated_script, t, ui as _ui, resolve_lang

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#23313b;font:15px/1.5 system-ui,sans-serif}
main{max-width:1320px;margin:32px auto;padding:0 20px}h1{margin:0;color:#17635b}h2{margin-top:28px}
nav{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin:16px 0 24px}a{color:#146a83;overflow-wrap:anywhere}
.muted,small{color:#586771}table{width:100%;border-collapse:collapse;background:white;text-align:left}
.table-wrap{overflow-x:auto;border:1px solid #dce3e8;border-radius:8px}th,td{padding:12px;border-bottom:1px solid #e5ebef;vertical-align:top}
th{background:#eaf0f3;white-space:nowrap}td:first-child{min-width:230px}.badge{display:inline-block;padding:2px 7px;border-radius:5px;background:#e6efed}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px}.card{padding:16px;background:white;border:1px solid #dce3e8;border-radius:8px}
.number{display:block;font-size:25px;font-weight:650}.filters{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin:20px 0}
label{display:block;font-size:13px}input,select,button{padding:8px 10px;border:1px solid #b8c8cf;border-radius:5px;font:inherit}
button{background:#17635b;color:white;cursor:pointer}button[aria-pressed=true]{background:#9a5620}button:disabled{opacity:.6}
.actions{display:flex;gap:6px;flex-wrap:wrap}.actions button{font-size:12px;white-space:nowrap}input[type=checkbox]{width:auto}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:white;padding:16px;border:1px solid #dce3e8;border-radius:6px}
dl{display:grid;grid-template-columns:minmax(100px,180px) 1fr;gap:8px}dt{font-weight:650}dd{margin:0;overflow-wrap:anywhere}
.pagination{display:flex;gap:18px;margin:20px 0}.inline{display:inline}#action-message{min-height:1.5em;color:#9a3412}
.dimmed{opacity:.55}.verdict-bar{padding:12px;background:#e6efed;border-left:5px solid #17635b;margin:18px 0}
.suspicious{border-color:#ad392a;background:#fff0ec}.due-soon{background:#fff5df}blockquote{border-left:3px solid #b8c8cf;padding:12px}
.chart{max-width:650px;width:100%;height:auto;background:white}.evidence-table td{overflow-wrap:anywhere;max-width:280px}
@media (max-width:640px){
 main{margin:16px auto;padding:0 12px;min-width:0;overflow-wrap:anywhere}h1{font-size:26px}h2{font-size:21px}
 nav{gap:8px 14px;max-width:100%}nav a{padding:8px 0}nav form{max-width:100%}
 button,input,select,textarea{min-height:44px;max-width:100%;font:inherit}textarea{width:100%}
 input[type=checkbox]{min-width:24px;vertical-align:middle}button{white-space:normal;overflow-wrap:anywhere}
 .actions button{min-height:44px;font-size:14px}.filters{display:flex;flex-direction:column;align-items:stretch}
 .filters label,.filters input:not([type=checkbox]),.filters select,.filters button{width:100%;min-width:0}
 .filters p{margin:4px 0}dl{grid-template-columns:minmax(0,1fr);gap:4px}dd{margin-bottom:12px}
 .cards{grid-template-columns:minmax(0,1fr)}.card,main>*{min-width:0;max-width:100%}
 .verdict-bar{overflow-wrap:anywhere}.table-wrap{max-width:100%;overflow-x:auto}
 .deals-table,.deals-table tbody,.deals-table tr,.deals-table td{display:block;width:100%}
 .deals-table thead{display:none}.deals-table tr{padding:12px;background:white;border-bottom:2px solid #dce3e8}
 .deals-table td,.deals-table td:first-child{min-width:0;border:0;padding:5px 0;overflow-wrap:anywhere}
 .deals-table td[data-label]::before{content:attr(data-label) '：';font-weight:650;color:#586771}
 .deals-table td:first-child::before,.deals-table td:last-child::before{display:block}
 pre,blockquote{max-width:100%;overflow-wrap:anywhere}#action-message{overflow-wrap:anywhere}
}
"""
SCRIPT = """
document.addEventListener('click', async (event) => {
  const button = event.target.closest('button[data-field]');
  if (!button) return;
  const field = button.dataset.field;
  const value = button.getAttribute('aria-pressed') !== 'true';
  button.disabled = true;
  const message = document.getElementById('action-message');
  try {
    const response = await fetch('/api/deals/' + button.dataset.id + '/' + field, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({[field]: value})
    });
    if (!response.ok) throw new Error('Could not save; please try again.');
    const deal = await response.json();
    document.querySelectorAll('button[data-id="' + deal.id + '"][data-field="' + field + '"]').forEach((item) => {
      item.setAttribute('aria-pressed', Boolean(deal[field]).toString());
      item.textContent = field === 'claimed' ? (deal[field] ? 'Claimed' : 'Claim') : (deal[field] ? 'Favorited' : 'Favorite');
    });
    message.textContent = '';
  } catch (error) { message.textContent = 'Could not save; please try again.'; }
  finally { button.disabled = false; }
});
document.addEventListener('submit', async (event) => {
  const form = event.target.closest('form[data-json]');
  if (!form) return;
  event.preventDefault();
  const payload = {};
  new FormData(form).forEach((value, key) => { if (value !== '') payload[key] = value; });
  form.querySelectorAll('input[type=number]').forEach(input => {
    if (input.value !== '') payload[input.name] = Number(input.value);
  });
  form.querySelectorAll('input[type=checkbox]').forEach(input => { payload[input.name] = input.checked; });
  try {
    const response = await fetch(form.action, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
    if (!response.ok) throw new Error('Could not save; check the supplied fields.');
    window.location.reload();
  } catch (error) { document.getElementById('action-message').textContent = 'Could not save; check the supplied fields.'; }
});
"""


def _escape(value):
    return escape(str(value) if value is not None else t("Unknown"), quote=True)


def _page(title, content):
    language = LANG.get()
    path, _, query = PAGE_URL.get().partition("?")
    parameters = [(key, value) for key, value in parse_qsl(query, keep_blank_values=True) if key != "lang"]
    toggles = '<div class="language-toggle">' + ' · '.join(
        f'<a lang="{code}" hreflang="{code}" href="{_escape(path + "?" + urlencode(parameters + [("lang", code)]))}"'
        + (' aria-current="true"' if code == language else '') + f'>{name}</a>'
        for code, name in (("zh", "中文"), ("en", "English"))) + '</div>'
    demo_banner = ('<aside id="demo-banner" class="verdict-bar" role="status">'
                   + _escape(t("demo_banner", "zh")) + ' / ' + _escape(t("demo_banner", "en")) + '</aside>') if DEMO.get() else ''
    poll_action = '' if DEMO.get() else '<form action="/poll" method="post" class="inline"><button>Poll now</button></form>'
    shell = _ui('<h1>megadeal</h1><p class="muted">Public deals and freebies. Local rules, local storage. Times are UTC.</p>'
                '<nav><a href="/">Overview</a><a href="/deals">Deals</a><a href="/sources">Sources</a>'
                '<a href="/catalog">Catalog</a><a href="/trials">Trials</a><a href="/dispositions">Dispositions</a>'
                '<a href="/reports">Reports</a><a href="/digest/preview">Digest preview</a>'
                '<a href="/price-protection">Price protection</a>'
                '<a href="/verticals">Verticals</a><a href="/settings">Settings</a><a href="/status">Status</a>'
                + poll_action + '</nav>')
    return (f'<!doctype html><html lang="{"zh-CN" if language == "zh" else "en"}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link rel="icon" href="data:,">'
            f'<title>{_escape(title)} · megadeal</title><style>{STYLE}</style></head><body><main>'
            + demo_banner + toggles + shell +
            f'<div id="action-message" role="status" aria-live="polite"></div>{content}'
            f'<script>{translated_script(SCRIPT)}</script></main></body></html>')


def _link(url, text):
    url = safe_url(url)
    if not url:
        return _escape(text)
    return f'<a href="{_escape(url)}" target="_blank" rel="noopener noreferrer">{_escape(text)}</a>'


def _buttons(deal):
    buttons = []
    for field, off, on in (("claimed", "Claim", "Claimed"), ("favorite", "Favorite", "Favorited")):
        pressed = bool(deal[field])
        buttons.append(f'<button type="button" data-id="{int(deal["id"])}" data-field="{field}" '
                       f'aria-pressed="{str(pressed).lower()}">{t(on if pressed else off)}</button>')
    return '<div class="actions">' + "".join(buttons) + '</div>'


def _table(deals, email_only=False):
    rows = []
    for deal in deals:
        rows.append(
            f'<tr class="{"dimmed" if deal.get("verdict") == "suspicious" or (email_only and deal.get("requirement") != "email_only") else ""}"><td data-label="{t("Deal")}">{_link(deal.get("clean_url") or deal["url"], deal["title"])} '
            f'<small><a href="/deals/{int(deal["id"])}">{t("Details")}</a></small>'
            f'<div class="muted">{_escape(deal["summary"][:160])}</div></td>'
            f'<td data-label="{t("Source")}">{_escape(deal["source"])}</td><td data-label="{t("Category")}">{_escape(deal["category"])}</td>'
            f'<td data-label="{t("Method")}"><span class="badge">{_escape(label(deal["method"]))}</span> '
            f'<span class="badge">{_escape(label(deal.get("requirement", "unknown")))}</span> '
            f'<span class="badge">{_escape(label(deal.get("verdict", "usually_free")))}</span></td>'
            f'<td data-label="{t("Score")}">{int(deal["score"])}</td><td data-label="{t("Status")}">{_escape(label(deal["status"]))}</td>'
            f'<td data-label="{t("Published")}">{_escape(deal["published_at"])}</td><td data-label="{t("Actions")}">{_buttons(deal)}</td></tr>'
        )
    return (_ui('<div class="table-wrap"><table class="deals-table"><thead><tr><th>Deal</th><th>Source</th><th>Category</th>'
            '<th>Method</th><th>Score</th><th>Status</th><th>Published</th><th>Actions</th></tr></thead><tbody>')
            + ("".join(rows) or _ui('<tr><td colspan="8">No deals yet. Poll now or change your filters.</td></tr>'))
            + '</tbody></table></div>')


def _options(values, selected, heading, translate_values=False):
    options = [f'''<option value="">{_escape(_ui(heading))}</option>''']
    for value in values:
        attribute = " selected" if value == selected else ""
        options.append(f'<option value="{_escape(value)}"{attribute}>{_escape(label(value) if translate_values else value)}</option>')
    return "".join(options)


async def _deal_filters(category: str | None = None, source: str | None = None, status: str | None = None,
                  q: str | None = None, free_only: bool = False,
                  email_only: bool | None = None, verdict: str | None = None,
                  sort: str = Query("date", pattern="^(score|date)$"),
                  min_score: int = Query(0, ge=0, le=100),
                  limit: int = Query(50, ge=1, le=50), offset: int = Query(0, ge=0)):
    return {"category": category, "source": source, "status": status, "query": q,
            "free_only": free_only, "email_only": email_only, "verdict": verdict,
            "sort": sort, "min_score": min_score, "limit": limit, "offset": offset}


def create_app(config, store=None):
    # The server and the background poller must share ONE Store (one SQLite
    # connection). Two connections to the same file made the overview 500 with
    # "database is locked" while a poll was writing; the per-Store lock only
    # serialises access within a single connection.
    owned = store is None
    if owned:
        store = Store(config.get("database", "megadeal.db"), configured_sources(config))

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            if owned:
                store.close()

    app = FastAPI(title="megadeal", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.store = store
    from .read_cache import ReadCache

    read_cache = app.state.read_cache = ReadCache(store)
    store.token_ttl_days = config.get("token_ttl_days", 90)

    @app.middleware("http")
    async def language_context(request: Request, call_next):
        selected = request.query_params.get("lang")
        language = resolve_lang(selected, request.cookies.get("megadeal_lang"), request.headers.get("accept-language"))
        language_token = LANG.set(language)
        demo_token = DEMO.set(bool(config.get("_demo")))
        url_token = PAGE_URL.set(request.url.path + ("?" + request.url.query if request.url.query else ""))
        try:
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                store.invalidate_reads()
            local_flag = request.method == "POST" and re.fullmatch(r"/api/deals/[0-9]+/(claimed|favorite)", request.url.path)
            if DEMO.get() and (request.url.path.startswith("/api/tempmail") or
                               request.method not in {"GET", "HEAD", "OPTIONS"} and not local_flag):
                return JSONResponse({"detail": t("demo_action_refused")}, status_code=403)
            response = await call_next(request)
            if selected in {"zh", "en"}:
                response.set_cookie("megadeal_lang", selected, max_age=365 * 86400, httponly=True,
                                    samesite="lax", secure=request.url.scheme == "https")
            if response.headers.get("content-type", "").startswith("text/html"):
                response.headers["Content-Language"] = "zh-CN" if language == "zh" else "en"
                response.headers["Vary"] = "Cookie, Accept-Language"
            return response
        finally:
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                store.invalidate_reads()
            DEMO.reset(demo_token)
            PAGE_URL.reset(url_token)
            LANG.reset(language_token)

    def find_deal(deal_id):
        deal = store.get_deal(deal_id)
        if deal is None:
            raise HTTPException(status_code=404, detail="Deal not found")
        return deal

    @app.get("/", response_class=HTMLResponse)
    @read_cache.cached
    def overview():
        from .onboarding import checklist_progress

        progress = checklist_progress(store, config)
        checklist = ''
        if not all(progress.values()):
            checklist = '<section id="onboarding-checklist" class="card"><h2>' + t("checklist_title") + '</h2><p>' + t("checklist_help") + '</p><ol>'
            for key, target in (("sources", "/settings#settings-json"), ("claimed", "/deals"), ("notifications", "/settings#settings-json")):
                checklist += (f'<li data-step="{key}" data-complete="{str(progress[key]).lower()}"><a href="{target}">'
                              + t("checklist_" + key) + '</a> — ' + t("checklist_done" if progress[key] else "checklist_pending") + '</li>')
            checklist += '</ol></section>'
        stats = store.stats()
        labels = {"total_deals": _ui("Total deals"), "new_today": _ui("New today"), "active": _ui("Active"),
                  "sources_ok": _ui("Sources OK"), "sources_failing": _ui("Sources failing")}
        cards = '<div class="cards">' + "".join(
            f'<div class="card">{label}<span class="number">{stats[key]}</span></div>'
            for key, label in labels.items()
        ) + '</div>'
        return _page(_ui("Overview"), checklist + cards + f'''{_ui('<p>Last poll: ')}{_escape(stats['last_poll'] or _ui('Never'))}</p>'''
                     + _ui('<h2>Today\'s best</h2>') + _table(store.todays_best(8), email_only_enabled(store, config))
                     + _ui('<h2>Recent deals</h2>') + _table(store.list_deals(limit=20), email_only_enabled(store, config))
                     + _ui('<h2>Browser extension</h2><p>Issue an install token, shown once; paste it into the browser helper options. '
                     'Revoke it here to stop API access immediately. Only salted hashes are stored.</p>'
                     '<button id="extension-issue" type="button">Issue browser extension token</button>'
                     '<p id="extension-token" role="status"></p><form id="extension-revoke">'
                     '<label>Token to revoke<input name="token" type="password" autocomplete="off" required></label>'
                     '<button>Revoke token</button></form><p id="extension-result" role="status"></p>'
                     '<p><a href="/extension/README.zh-CN.md">Chinese extension guide</a> · <a href="/extension/README.md">English extension guide</a></p><script>'
                     'document.getElementById("extension-issue").onclick=async()=>{'
                     'const response=await fetch("/api/extension/tokens",{method:"POST"});'
                     'document.getElementById("extension-token").textContent=response.ok?'
                     '(await response.json()).token:"Token issuance refused";};'
                     'document.getElementById("extension-revoke").onsubmit=async(event)=>{event.preventDefault();'
                     'const form=event.currentTarget;const response=await fetch("/api/extension/tokens/revoke",'
                     '{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:form.elements.token.value})});'
                     'const result=await response.json();form.reset();document.getElementById("extension-token").textContent="";'
                     'document.getElementById("extension-result").textContent=result.revoked?"Token revoked":"Token not revoked";};'
                     '</script>'))

    @app.get("/deals", response_class=HTMLResponse)
    @read_cache.cached
    def deals_page(filters: dict = Depends(_deal_filters)):
        names = [source["name"] for source in store.list_sources()]
        checked = " checked" if filters["free_only"] else ""
        form = (
            f'''<h2>{t('Deals')}</h2><form method="get" action="/deals" class="filters"><label>{t('Search')}<input name="q" type="search" value="{_escape(filters['query'] or '')}"></label><label>{t('Category')}<select name="category">{_options(CATEGORIES, filters['category'], _ui('All categories'))}</select></label><label>{t('Source')}<select name="source">{_options(names, filters['source'], _ui('All sources'))}</select></label><label>{t('Status')}<select name="status">{_options(STATUSES, filters['status'], _ui('All statuses'), True)}</select></label><label>{t('Verdict')}<select name="verdict">{_options(('genuinely_free', 'cheapest_ever', 'usually_free', 'suspicious'), filters['verdict'], _ui('All verdicts'), True)}</select></label><label>{t('Requirement')}<select name="email_only"><option value="">{t('All requirements')}</option><option value="true"{(' selected' if filters['email_only'] is True else '')}>{t('Email only')}</option><option value="false"{(' selected' if filters['email_only'] is False else '')}>{t('Other / unknown')}</option></select></label><label>{t('Min score')}<input name="min_score" type="number" min="0" max="100" value="{filters['min_score']}"></label><label>{t('Sort')}<select name="sort">''' + "".join(
                f'<option value="{value}"' + (' selected' if filters["sort"] == value else '') + f'''>{_ui(value.title())}</option>'''
                for value in ("date", "score")
            ) + f'''</select></label><label><input name="free_only" type="checkbox" value="true"{checked}{_ui('> Free only</label><button>Filter</button><a href="/deals">Clear</a></form>')}'''
        )
        enabled = email_only_enabled(store, config)
        form += (f'<form method="post" action="/preferences/email-only?enabled={str(not enabled).lower()}">'
                 f'<p>{t("Email-only push preference:")} <strong>{t("ON" if enabled else "OFF")}</strong> '
                 f'<button>{t("Turn off" if enabled else "Turn on")}</button></p></form>')
        total = store.count_deals(filters)
        deals = store.list_deals(filters)
        query = {("q" if key == "query" else key): value for key, value in filters.items()
                 if value is not None and value != ""}
        links = []
        if filters["offset"]:
            previous = max(0, filters["offset"] - filters["limit"])
            links.append(f'''<a href="/deals?{_escape(urlencode({**query, 'offset': previous}))}{_ui('">Previous</a>')}''')
        if filters["offset"] + len(deals) < total:
            following = filters["offset"] + filters["limit"]
            links.append(f'''<a href="/deals?{_escape(urlencode({**query, 'offset': following}))}{_ui('">Next</a>')}''')
        shown = f'{filters["offset"] + 1}–{filters["offset"] + len(deals)}' if deals else '0'
        return _page(_ui("Deals"), form + f'''<p>{shown}{_ui(' of ')}{total}{_ui(' matching deals</p>')}''' + _table(deals, enabled)
                     + '<div class="pagination">' + "".join(links) + '</div>')

    @app.get("/deals/{deal_id}", response_class=HTMLResponse)
    def detail_page(deal_id: int):
        from .web2 import detail_sections

        deal = find_deal(deal_id)
        from .i18n import field_value

        fields = ''.join(f'<dt>{_escape(label(key))}</dt><dd>{_escape(field_value(key, value))}</dd>' for key, value in deal.items())
        return _page(deal["title"], f'<h2>{_escape(deal["title"])}</h2>' + _buttons(deal)
                     + f'''<p>{_link(deal['url'], _ui('Open original post'))}</p>'''
                     + f'''{_ui('<h2>Summary</h2><p>')}{_escape(deal['summary'])}</p>'''
                     + detail_sections(store, deal)
                     + f'''{_ui('<h2>Raw snippet</h2><pre>')}{_escape(deal['raw'])}{_ui('</pre><h2>All fields</h2><dl>')}{fields}</dl>''')

    @app.get("/sources", response_class=HTMLResponse)
    def sources_page():
        from .scheduler import freshness_table

        latest = store.latest_runs()
        freshness = {row["source"]: row for row in freshness_table(store, config)}
        rows = []
        for source in store.list_sources():
            run = latest.get(source["name"])
            stale_badge = f' <span class="badge">{t("Stale")}</span>' if source["enabled"] and freshness.get(source["name"], {}).get("stale") else ""
            run_text = (f'{run["fetched"]} {t("fetched")} / {run["matched"]} {t("matched")} / '
                        f'{run["errors"]} {t("errors;")} {run["finished_at"] or t("running")}') if run else t("Never polled")
            action = "/sources/" + quote(source["name"], safe="") + "/toggle"
            rows.append(
                f'''<tr><td>{_escape(source['name'])}</td><td>{_escape(source['kind'])}</td><td>{_link(source['url'], source['url'])}</td><td>{(_ui('Enabled') if source['enabled'] else _ui('Disabled'))}<form method="post" action="{_escape(action)}"><button>{(_ui('Disable') if source['enabled'] else _ui('Enable'))}</button></form></td><td>{_escape(source['last_ok'])}{stale_badge}</td><td>{_escape(source['last_error'] or _ui('None'))}</td><td>{_escape(run_text)}{_ui('<br>Consecutive failures: ')}{store.get_source_memory(source['name'])['consecutive_failures']}</td></tr>'''
            )
        return _page(_ui("Sources"), _ui('<h2>Sources</h2><div class="table-wrap"><table><thead><tr><th>Name</th>'
                     '<th>Kind</th><th>URL</th><th>Enabled</th><th>Last OK</th><th>Last error</th><th>Last run</th>'
                     '</tr></thead><tbody>') + (''.join(rows) or _ui('<tr><td colspan="7">No sources configured.</td></tr>'))
                     + '</tbody></table></div>')

    @app.get("/api/deals")
    @read_cache.cached
    def api_deals(filters: dict = Depends(_deal_filters)):
        from .web2 import serialize_deal
        from .linkclean import load_rules
        from .prices import discount_references

        rules = load_rules()
        reputations = {}
        deals = store.list_deals(filters)
        references = discount_references(store, [deal["id"] for deal in deals])
        return [serialize_deal(deal, store, rules=rules, reputation_cache=reputations,
                               reference_cache=references) for deal in deals]

    @app.get("/api/deals/{deal_id}")
    @read_cache.cached
    def api_detail(deal_id: int):
        from .web2 import serialize_deal

        return serialize_deal(find_deal(deal_id), store)

    def update_flag(deal_id, payload, field):
        if type(payload.get(field)) is not bool:
            raise HTTPException(status_code=422, detail=f"{field} must be a JSON boolean")
        setter = store.set_claimed if field == "claimed" else store.set_favorite
        if not setter(deal_id, payload[field]):
            raise HTTPException(status_code=404, detail="Deal not found")
        from .web2 import serialize_deal

        return serialize_deal(find_deal(deal_id), store)

    @app.post("/api/deals/{deal_id}/claimed")
    def claimed(deal_id: int, payload: dict = Body(...)):
        return update_flag(deal_id, payload, "claimed")

    @app.post("/api/deals/{deal_id}/favorite")
    def favorite(deal_id: int, payload: dict = Body(...)):
        return update_flag(deal_id, payload, "favorite")

    @app.get("/api/sources")
    def api_sources():
        from .scheduler import freshness_table

        freshness = {row["source"]: row for row in freshness_table(store, config)}
        return [{**source, "stale": freshness.get(source["name"], {}).get("stale", False)}
                for source in store.list_sources()]

    @app.post("/api/sources/{name:path}/toggle")
    def toggle_source(name: str):
        source = store.toggle_source(name)
        if source is None:
            raise HTTPException(status_code=404, detail="Source not found")
        return source

    @app.post("/sources/{name:path}/toggle")
    def toggle_source_form(name: str):
        toggle_source(name)
        return RedirectResponse("/sources", status_code=303)

    @app.post("/api/poll")
    def api_poll():
        return poller.run_once(config, store=store)

    @app.post("/poll")
    def poll_form():
        poller.run_once(config, store=store)
        return RedirectResponse("/", status_code=303)

    @app.get("/api/stats")
    @read_cache.cached
    def api_stats():
        return store.stats()

    from .web_c import install_routes as install_batch_c_routes

    install_batch_c_routes(app, config)
    from .web2 import install_routes

    install_routes(app, config)
    web_extension.install_routes(app, config)
    web_round4b.install_routes(app, config)
    return app
