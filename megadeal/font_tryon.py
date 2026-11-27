"""Deterministic typography exports and an in-page, localStorage-only editor."""

from .i18n import label, script as translated_script, ui as _ui

import json
import math
import re

SNAPSHOT_VERSION = 1
MAX_SNAPSHOTS = 80

FONTSOURCE_CDN = "https://cdn.jsdelivr.net/fontsource/css"


def fontsource_css_url(family, weight=400):
    """Fontsource (jsDelivr) stylesheet for one family + weight.

    Fontsource mirrors the Google Fonts catalogue, so the panel previews the
    same OFL families without ever contacting Google Fonts. A legacy provider
    value of "Google Fonts" (old presets) is mapped to Fontsource by callers,
    so no Google Fonts URL is ever emitted.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", str(family).lower()).strip("-")
    if not slug:
        raise ValueError("font family required")
    return f"{FONTSOURCE_CDN}/{slug}@latest/{int(weight)}.css"


def ordered_rules(rules):
    return [dict(rule) for rule in rules if rule.get("enabled", True)]


def snapshot(state, history=()):
    return (list(history) + [{"version": SNAPSHOT_VERSION, "state": json.loads(json.dumps(state))}])[-MAX_SNAPSHOTS:]


def _safe(value):
    text = str(value)
    if any(character in text for character in ("{", "}", ";", "<", ">", "\n", "\r")):
        raise ValueError("unsafe CSS value")
    return text


def export_decision(state, fmt="css"):
    family = _safe(state.get("family", "system-ui"))
    unit = state.get("unit", "px")
    if unit not in {"px", "rem", "em"}:
        raise ValueError("size unit must be px/rem/em")
    size = float(state.get("size", 24))
    weight = int(state.get("weight", 400))
    if not 0 < size <= 200 or not 1 <= weight <= 1000:
        raise ValueError("size/weight out of range")
    rules = ordered_rules(state.get("rules", [{"selector": ".specimen", "enabled": True}]))
    blocks = []
    axes = {"wght": weight, "wdth": state.get("width", 100), "opsz": state.get("opsz", 14), "ROND": state.get("roundness", 50)}
    if any(not math.isfinite(float(value)) for value in axes.values()):
        raise ValueError("axes must be finite numbers")
    axis_css = ", ".join('"' + axis + '" ' + format(float(value), "g") for axis, value in axes.items())
    features = str(state.get("features", ""))
    if not re.fullmatch(r"(?:[A-Za-z0-9]{4}(?:\s+[01])?\s*,?\s*)*", features):
        raise ValueError("invalid OpenType tags")
    feature_css = ", ".join('"' + value.strip()[:4] + '" ' + (value.strip()[4:].strip() or "1") for value in features.split(",") if value.strip()) or "normal"
    custom_url = state.get("custom_url")
    if custom_url:
        from .utils import safe_url

        if not safe_url(custom_url) and not (str(custom_url).startswith("/") and not str(custom_url).startswith("//")):
            raise ValueError("custom font requires a reviewed HTTPS URL or local path")
        blocks.append('@font-face { font-family: "' + family.replace('"', '\\"') + '"; src: url("' + _safe(custom_url).replace('"', '%22') + '"); font-display: swap; }')
    elif state.get("provider") in {"Fontsource", "Google Fonts"}:
        # Privacy-first preview (Round 4): fonts load from the Fontsource CDN,
        # never Google Fonts. The legacy "Google Fonts" provider value from
        # old presets is mapped here so it can never emit a Google URL.
        blocks.append('@import url("' + fontsource_css_url(family, weight) + '");')
    for priority, rule in enumerate(reversed(rules)):
        selector = _safe(rule.get("selector", ".specimen"))
        selected_family = _safe(rule.get("family", family)).replace('"', '\\"')
        blocks.append(f'@layer megadeal-font-{priority} {{ {selector} {{ font-family: "{selected_family}", sans-serif; font-weight: {weight}; font-size: {size:g}{unit}; '
                      + 'line-height: ' + _safe(state.get("line_height", 1.5)) + '; letter-spacing: ' + _safe(state.get("spacing", 0)) + 'em; '
                      + 'font-optical-sizing: ' + ("auto" if state.get("optical", True) else "none") + '; font-variant-ligatures: '
                      + ("normal" if state.get("ligatures", True) else "none") + '; font-variation-settings: ' + axis_css + '; font-feature-settings: ' + feature_css + '; } }')
    css = "\n".join(blocks) + "\n/* Review selectors, paths, imports and per-file licenses before publishing. */"
    if fmt == "css":
        return css
    if fmt == "tailwind":
        return '@theme { --font-specimen: "' + family.replace('"', '\\"') + '", sans-serif; }\n' + css
    if fmt == "prompt":
        return "Apply this reviewed typography decision only at a clean seam. If there is no clean seam, return code with the reason instead of a partial apply.\n" + css
    if fmt == "preset":
        return json.dumps({"version": SNAPSHOT_VERSION, "state": state}, ensure_ascii=False, indent=2)
    raise ValueError("unsupported export format")


TRYON_JS = r"""
(()=>{
const storage='megadeal-font-tryon-v1',specimen=document.getElementById('font-specimen'),computed=getComputedStyle(specimen);
const families=JSON.parse(document.getElementById('font-families').textContent);
let state={family:'system-ui',provider:'system',weight:400,size:parseFloat(computed.fontSize),unit:'px',line_height:parseFloat(computed.lineHeight)/parseFloat(computed.fontSize)||1.5,spacing:0,width:100,roundness:50,opsz:14,optical:true,ligatures:true,features:'',custom_url:'',rules:[{selector:'.specimen',enabled:true}],preview:false,favorites:[]};
let history=[],position=-1;
const clean=value=>String(value).replace(/[{};<>\r\n]/g,'');
function restore(value){if(!value||value.version!==1||!value.state||!Array.isArray(value.state.rules))throw Error('Preset must use version 1 and a rules array');
 const next=value.state;for(const key of ['family','provider','unit','features','custom_url'])if(next[key]!==undefined)state[key]=clean(next[key]);
 for(const key of ['weight','size','line_height','spacing','width','roundness','opsz'])if(Number.isFinite(Number(next[key])))state[key]=Number(next[key]);
 state.rules=next.rules.slice(0,80).map(rule=>({selector:clean(rule.selector||'.specimen'),family:clean(rule.family||state.family),enabled:rule.enabled!==false}));
 for(const key of ['optical','ligatures','preview'])if(typeof next[key]==='boolean')state[key]=next[key];state.favorites=Array.isArray(next.favorites)?next.favorites.map(clean):[];
 if(!['px','rem','em'].includes(state.unit))state.unit='px';state.weight=Math.max(1,Math.min(1000,state.weight));state.size=Math.max(.1,Math.min(200,state.size));}
try{const saved=localStorage.getItem(storage);if(saved)restore(JSON.parse(saved))}catch(error){}
function persist(){try{localStorage.setItem(storage,JSON.stringify({version:1,state}))}catch(error){}}
function remember(){history=history.slice(0,position+1);history.push(JSON.stringify({version:1,state}));if(history.length>80)history.shift();position=history.length-1;persist()}
function renderRules(){const list=document.getElementById('font-rules');list.replaceChildren();state.rules.forEach((rule,index)=>{const row=document.createElement('li'),toggle=document.createElement('input');toggle.type='checkbox';toggle.checked=rule.enabled;toggle.addEventListener('change',()=>{rule.enabled=toggle.checked;remember();apply()});row.append(toggle,document.createTextNode(rule.selector+' → '+(rule.family||state.family)+' '));const top=document.createElement('button');top.textContent='Move to top';top.addEventListener('click',()=>{state.rules.splice(index,1);state.rules.unshift(rule);remember();apply()});row.append(top);list.append(row)})}
function apply(){let chosen=state.rules.find(rule=>rule.enabled);const family=state.preview?'system-ui':chosen?.family||state.family;
 specimen.style.fontFamily=family;specimen.style.fontWeight=state.weight;specimen.style.fontSize=state.size+state.unit;specimen.style.lineHeight=state.line_height;specimen.style.letterSpacing=state.spacing+'em';specimen.style.fontOpticalSizing=state.optical?'auto':'none';specimen.style.fontVariantLigatures=state.ligatures?'normal':'none';
 specimen.style.fontVariationSettings='"wght" '+state.weight+', "wdth" '+state.width+', "opsz" '+state.opsz+', "ROND" '+state.roundness;
 specimen.style.fontFeatureSettings=/^(?:[A-Za-z0-9]{4}(?:\s+[01])?\s*,?\s*)*$/.test(state.features)?state.features.split(',').filter(Boolean).map(value=>'"'+value.trim().slice(0,4)+'" '+(value.trim().slice(4).trim()||'1')).join(','):'normal';
 document.querySelectorAll('[data-font]').forEach(control=>{const value=state[control.dataset.font];if(control.type==='checkbox')control.checked=!!value;else control.value=value??''});renderRules();persist()}
function populate(){const provider=document.getElementById('font-provider').value,category=document.getElementById('font-category').value,variable=document.getElementById('font-variable').checked;
 const select=document.getElementById('font-family');select.replaceChildren();[{title:'system-ui',provider:'system',category:'sans-serif'},...families].filter(row=>(!provider||row.provider===provider)&&(!category||row.category===category)&&(!variable||row.variable)).forEach(row=>{const option=document.createElement('option');option.value=row.title;option.textContent=(state.favorites.includes(row.title)?'★ ':'')+row.title;select.append(option)});select.value=state.family}
document.querySelectorAll('[data-font]').forEach(control=>control.addEventListener('input',()=>{const key=control.dataset.font;state[key]=control.type==='checkbox'?control.checked:control.type==='number'||control.type==='range'?Number(control.value):clean(control.value);if(key==='family'){state.provider=state.custom_url?'custom':'installed';if(state.rules[0])state.rules[0].family=state.family}if(key==='custom_url'&&state.custom_url)state.provider='custom';remember();apply()}));
document.getElementById('font-family').addEventListener('change',event=>{state.family=event.target.value;state.provider=families.find(row=>row.title===state.family)?.provider||'system';if(state.rules[0])state.rules[0].family=state.family;remember();apply()});
['font-provider','font-category','font-variable'].forEach(id=>document.getElementById(id).addEventListener('change',populate));
document.getElementById('font-favorite').addEventListener('click',()=>{state.favorites=state.favorites.includes(state.family)?state.favorites.filter(value=>value!==state.family):[...state.favorites,state.family];remember();populate()});
document.getElementById('font-load').addEventListener('click',()=>{if(state.custom_url){try{const url=new URL(state.custom_url,location.origin);if(!['http:','https:'].includes(url.protocol))throw Error();const face=new FontFace(state.family,'url('+JSON.stringify(url.href)+')');face.load().then(loaded=>{document.fonts.add(loaded);apply()}).catch(()=>document.getElementById('font-output').value='Custom font could not load; review path and license.')}catch(error){document.getElementById('font-output').value='Invalid font URL'}}else if(state.provider==='Fontsource'||state.provider==='Google Fonts'){const slug=state.family.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');const link=document.createElement('link');link.rel='stylesheet';link.href='https://cdn.jsdelivr.net/fontsource/css/'+slug+'@latest/'+state.weight+'.css';document.head.append(link)}else document.getElementById('font-output').value='Use an installed font or a reviewed custom URL. Provider links are manual.'});
document.getElementById('font-add-rule').addEventListener('click',()=>{const selector=clean(document.getElementById('font-selector').value);if(selector){state.rules.unshift({selector,family:state.family,enabled:true});remember();apply()}});
document.getElementById('font-undo').addEventListener('click',()=>{if(position>0){restore(JSON.parse(history[--position]));apply();populate()}});
document.getElementById('font-redo').addEventListener('click',()=>{if(position<history.length-1){restore(JSON.parse(history[++position]));apply();populate()}});
function exports(format){let css='';const family=clean(state.family).replaceAll('"','\\"');
 if(state.custom_url)css+='@font-face { font-family: "'+family+'"; src: url('+JSON.stringify(state.custom_url)+'); font-display: swap; }\n';
 else if(state.provider==='Fontsource'||state.provider==='Google Fonts'){const slug=clean(state.family).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');css+='@import url("https://cdn.jsdelivr.net/fontsource/css/'+slug+'@latest/'+state.weight+'.css");\n';}
 const featureCSS=/^(?:[A-Za-z0-9]{4}(?:\s+[01])?\s*,?\s*)*$/.test(state.features)?state.features.split(',').filter(Boolean).map(value=>'"'+value.trim().slice(0,4)+'" '+(value.trim().slice(4).trim()||'1')).join(',')||'normal':'normal';
 [...state.rules].reverse().filter(rule=>rule.enabled).forEach((rule,priority)=>{css+='@layer megadeal-font-'+priority+' { '+clean(rule.selector)+' { font-family: "'+clean(rule.family||family)+'", sans-serif; font-weight: '+state.weight+'; font-size: '+state.size+state.unit+'; line-height: '+state.line_height+'; letter-spacing: '+state.spacing+'em; font-optical-sizing: '+(state.optical?'auto':'none')+'; font-variant-ligatures: '+(state.ligatures?'normal':'none')+'; font-variation-settings: "wght" '+state.weight+', "wdth" '+state.width+', "opsz" '+state.opsz+', "ROND" '+state.roundness+'; font-feature-settings: '+featureCSS+'; } }\n'});
 css+='/* Review selectors, paths, imports and licenses before publishing. */';
 if(format==='preset')return JSON.stringify({version:1,state},null,2);if(format==='tailwind')return '@theme { --font-specimen: "'+family+'", sans-serif; }\n'+css;
 if(format==='prompt')return 'Apply only at a clean seam. Otherwise return code and a reason; never half-apply.\n'+css;return css}
document.getElementById('font-export').addEventListener('click',()=>document.getElementById('font-output').value=exports(document.getElementById('font-format').value));
document.getElementById('font-import').addEventListener('click',()=>{try{restore(JSON.parse(document.getElementById('font-output').value));remember();apply();populate()}catch(error){document.getElementById('font-output').value='Preset could not be imported; check JSON and version.'}});
remember();populate();apply();
})();
"""


def tryon_panel(fonts):
    from .web import _escape

    safe_fonts = [row for row in fonts if row.get("license") == "OFL" and row.get("kind") == "font"]
    payload = json.dumps(safe_fonts, ensure_ascii=False).replace("<", "\\u003c")
    controls = _ui('<label>Provider<select id="font-provider"><option value="">All</option>') + ''.join('<option>' + _escape(value) + '</option>' for value in ("Fontsource", "upstream", "Fontshare", "system", "installed", "custom")) + '</select></label>'
    controls += _ui('<label>Category<select id="font-category"><option value="">All</option><option>sans-serif</option><option>monospace</option></select></label><label><input type="checkbox" id="font-variable">Variable only</label><label>Family<select id="font-family"></select></label>')
    controls += _ui('<label>Installed/custom family<input data-font="family"></label><label>Custom font URL<input data-font="custom_url" type="url"></label><label>Unit<select data-font="unit"><option>px</option><option>rem</option><option>em</option></select></label>')
    for field, low, high, step in (("weight", 100, 900, 1), ("size", .1, 120, .1), ("line_height", .8, 3, .05), ("spacing", -.1, 1, .01), ("width", 75, 125, 1), ("roundness", 0, 100, 1), ("opsz", 8, 144, 1)):
        controls += f'<label>{_escape(label(field))}<input type="range" min="{low}" max="{high}" step="{step}" data-font="{field}"><input type="number" min="{low}" max="{high}" step="{step}" data-font="{field}"></label>'
    controls += _ui('<label><input type="checkbox" data-font="optical">Optical sizing</label><label><input type="checkbox" data-font="ligatures">Ligatures</label><label>OpenType tags (e.g. ss01 1, zero 1)<input data-font="features"></label><label><input type="checkbox" data-font="preview">Preview with overrides disabled</label>')
    return _ui('<section><h2>Try on this page, export the decision</h2><p>Controls start from this specimen’s computed styles. Fonts load only when you choose Load specimen; Fontsource serves the files from the jsDelivr CDN, so no request is ever made to Google Fonts. Fontshare and installed/custom families require your reviewed path. No font binaries are bundled.</p><div class="filters">') + controls + _ui('</div><button id="font-load">Load specimen on demand</button> <button id="font-favorite">Toggle favorite</button><p class="specimen" id="font-specimen" contenteditable="true">The quick brown fox jumps over the lazy dog. 0123456789 你好，世界。 Aa ffi →</p><label>Rule selector<input id="font-selector" value=".specimen"></label><button id="font-add-rule">Add top-priority rule</button><p>Enabled rules at the top take priority. Rules preview on this specimen only; review target selectors before exporting.</p><ol id="font-rules"></ol><button id="font-undo">Undo</button> <button id="font-redo">Redo</button><p>Up to 80 snapshots; edits and favorites auto-save on this device only.</p><select id="font-format"><option value="css">CSS + imports</option><option value="tailwind">Tailwind v4 tokens</option><option value="prompt">Coding-assistant prompt</option><option value="preset">Versioned preset JSON</option></select><button id="font-export">Export decision</button><button id="font-import">Import preset from text</button><label>Export / preset<textarea id="font-output" rows="10" style="width:100%"></textarea></label><p>Four possible surfaces: side panel, floating panel, browser extension, agent-driven. This release implements the in-page panel only. Agent rule: if there is no clean seam, hand over generated code with a reason instead of a broken partial apply.</p></section><script type="application/json" id="font-families">') + payload + '</script><script>' + translated_script(TRYON_JS) + '</script>'
