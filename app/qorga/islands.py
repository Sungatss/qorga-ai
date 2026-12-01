"""Interactive "islands" rendered inline with st.html(..., unsafe_allow_javascript=True).

Plain JavaScript only: no libraries, no network calls, no data except the JSON passed here.
- machine3d: conceptual 3D equipment explorer (canvas 2D renderer, on-demand rendering): drag / keys to rotate,
  zoom, reset, explode, cutaway, full screen, part selection with the asset's REAL readings; a static list is
  the fallback when scripting or canvas is unavailable. Sensor-to-part links are conceptual (not in the data).
- timeline: SVG line chart with crosshair + tooltip, thresholds, norm band, optional playhead playback
- fleet_strip: every asset on a risk axis inside the three level zones (shape + colour + zone label)
- theme_guard: keeps Streamlit's own theme equal to the selected one
Colours, chart labels and 3D annotations follow the active theme and large display mode.
Motion: the 3D model settles once (500 ms), explode morphs (300 ms), playback steps once per day;
all skipped under prefers-reduced-motion; nothing loops."""
import base64
from pathlib import Path
import hashlib
import json
from html import escape

import streamlit as st

from . import i18n
from .i18n import tr
from .theme import big, t

REDUCED = "window.matchMedia('(prefers-reduced-motion: reduce)').matches"


def _base_css(K: dict, fs: float) -> str:
    return f"""
R {{ position:relative; font-family:inherit; color:{K['ink']}; }}
R .tip {{ position:absolute; pointer-events:none; background:{K['surface']}; border:1px solid {K['hairline']}; border-radius:10px;
  padding:.45rem .6rem; font-size:{13 * fs:.0f}px; line-height:1.45; color:{K['ink']}; box-shadow:{K['tip_shadow']};
  opacity:0; transform:translateY(4px); transition-property:opacity,transform; transition-duration:150ms;
  transition-timing-function:cubic-bezier(0.23,1,0.32,1); white-space:nowrap; z-index:5; left:0; top:0; }}
R .tip.on {{ opacity:1; transform:none; }}
R .tip b {{ font-weight:600; }} R .tip .m {{ color:{K['ink3']}; }}
R svg text {{ font-family:inherit; }}
@media (prefers-reduced-motion: reduce) {{ R .tip {{ transform:none; }} }}
"""


def _island(body: str, script: str, data: dict, css: str = "") -> None:
    """Scoped root + IIFE so several islands can live on one page without clashing.

    Streamlit 1.67 silently drops an inline script whose source contains "<" (verified: '<svg>',
    '</svg>' and even `1<2` stop execution), so the code is shipped base64-encoded (UTF-8) and
    started by a decoder that contains neither "<" nor ">"."""
    K, fs = t(), 1.25 if big() else 1.0
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True)
    # content-addressed id: an unchanged island is not re-rendered (and does not replay motion) on reruns
    uid = "qi" + hashlib.sha1((body + script + payload + css + json.dumps(K) + str(fs)).encode()).hexdigest()[:12]
    style = (_base_css(K, fs) + css).replace("R ", f"#{uid} ").replace("R{", f"#{uid}{{").replace("R.", f"#{uid}.").replace("R:", f"#{uid}:")
    name = next((n for n, js in LIBRARY.items() if js is script), None)
    head = ("(()=>{let tries=0; const go=()=>{ const R=document.getElementById(" + json.dumps(uid) + ");"
            "if(!R){ if(tries++<400) requestAnimationFrame(go); return; } if(R.dataset.qInit) return; ")
    values = f"const D={payload};const K={json.dumps(K)};const FS={fs};const REDUCED={REDUCED};"
    if name:  # VE-04: the code comes from the cached static library; only the data travels on every rerun
        v = json.dumps(library_version())
        code = (head + values + "const L=window.QORGA_LIB; if(!L||L.v!==" + v + "){ "
                "if(!document.querySelector('script[data-qorga-lib=\"'+" + v + "+'\"]')){ const s=document.createElement('script');"
                "s.src=" + json.dumps(f"{LIBRARY_URL}?v=") + "+" + v + "; s.dataset.qorgaLib=" + v + "; document.head.appendChild(s); } "
                "if(tries++<1800) requestAnimationFrame(go); return; } "
                "R.dataset.qInit='1'; const $=q=>R.querySelector(q); L." + name + "(R,$,D,K,FS,REDUCED); }; go(); })();")
    else:
        code = head + "R.dataset.qInit='1'; const $=q=>R.querySelector(q);" + values + script + " }; go(); })();"
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    boot = ("(function(){var b=atob(" + json.dumps(b64) + ");var u=new Uint8Array(b.length);"
            "for(var i=0;i!==b.length;i++){u[i]=b.charCodeAt(i);}"
            "(new Function(new TextDecoder('utf-8').decode(u)))();})();")
    st.html(f"<style>{style}</style><div id='{uid}'>{body}</div><script>{boot}</script>",
            unsafe_allow_javascript=True)


# --------------------------------------------------------------------------------------- theme guard
GUARD_JS = r"""
const app=document.querySelector('[data-testid="stApp"]')||document.body;
const m=getComputedStyle(app).backgroundColor.match(/\d+/g)||[255,255,255];
const dark=(0.2126*m[0]+0.7152*m[1]+0.0722*m[2])/255 < 0.5;
const key='qorga-theme-guard';
if((D.want==='dark')!==dark && sessionStorage.getItem(key)!==location.search){
  const u=new URL(location.href); u.searchParams.set('theme',D.want); u.searchParams.set('embed_options',D.want+'_theme');
  sessionStorage.setItem(key,u.search); location.replace(u.toString());
}
"""


def theme_guard(want: str) -> None:
    """Streamlit follows the OS colour scheme unless embed_options pins a theme. If the page came up in the
    other theme (e.g. first visit on a dark OS), reload once with the pinned theme. One attempt per URL."""
    _island('<span hidden></span>', GUARD_JS, {"want": want})


# ------------------------------------------------------------------------------------- sidebar drawer (UX-14)
DRAWER_JS = r"""
if (innerWidth > 1023) return;   // drawer widths only (theme.py overlays the sidebar below 1024 px); desktop keeps its state
const sb = document.querySelector('[data-testid="stSidebar"]');
if (!sb || sb.getBoundingClientRect().width < 200) return;
const btn = document.querySelector('[data-testid="stSidebarCollapseButton"] button');
if (btn) btn.click();
"""


def close_drawer_on_arrival(page_token: str) -> None:
    """Sidebar layout on phones and tablets (<1024 px): the drawer covers the page, and Streamlit keeps it open after a link (and remembers
    it across loads). Close it once on arrival at each page (`page_token` changes per page entry, so a drawer the user
    opens on this page stays open on its reruns)."""
    _island('<span hidden></span>', DRAWER_JS, {"page": page_token})


SIDE_LABELS_JS = r"""
// Streamlit's own sidebar buttons carry English names only: give them the page language, same as their visible label
const set = () => {
  const e = document.querySelector('[data-testid="stExpandSidebarButton"]');
  if (e && e.getAttribute('aria-label') !== D.open) { e.setAttribute('aria-label', D.open); e.title = D.open; }
  const c = document.querySelector('[data-testid="stSidebarCollapseButton"] button');
  if (c && c.getAttribute('aria-label') !== D.close) { c.setAttribute('aria-label', D.close); c.title = D.close; }
};
// keyboard: the pressed button disappears when the column opens / closes -> hand focus to the other button (no lost focus)
if (!window.__qSideFocus) {
  window.__qSideFocus = 1;
  document.addEventListener('click', e => {
    const t = e.target.closest && e.target.closest('[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"]');
    if (!t) return;
    window.__qSideWant = t.matches('[data-testid="stExpandSidebarButton"]') ? 'collapse' : 'expand';
    setTimeout(() => { window.__qSideWant = null; }, 2000);
  }, true);
}
const hand = () => {
  const w = window.__qSideWant; if (!w) return;
  const t = w === 'expand' ? document.querySelector('[data-testid="stExpandSidebarButton"]')
                           : document.querySelector('[data-testid="stSidebar"][data-collapsed="false"] [data-testid="stSidebarCollapseButton"] button');
  if (t) { window.__qSideWant = null; t.focus({preventScroll: true}); }
};
const inert = () => {   // a closed column must not keep tab stops / screen-reader content (it is only slid off screen)
  const sb = document.querySelector('[data-testid="stSidebar"]'); if (!sb) return;
  const closed = sb.getAttribute('data-collapsed') === 'true'; if (sb.inert !== closed) sb.inert = closed;
};
const step = () => { set(); inert(); hand(); };
step();
if (window.__qSideObs) window.__qSideObs.disconnect();
window.__qSideObs = new MutationObserver(step);   // the buttons are re-created when the sidebar opens / closes
window.__qSideObs.observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-collapsed']});
"""


def sidebar_labels(open_label: str, close_label: str) -> None:
    """UX-14.1: translated accessible names for Streamlit's sidebar expand / collapse buttons. The expand button also
    shows `open_label` as visible text (theme.py), so its accessible name equals its visible label. UX-14.2: after either
    button is pressed, focus moves to the other one (Streamlit removes the pressed button, which dropped focus to <body>)."""
    _island('<span hidden></span>', SIDE_LABELS_JS, {"open": open_label, "close": close_label})


# ------------------------------------------------------------------------------------- in-app row links
ROWLINK_JS = r"""
if(window.__qRowLinks) return; window.__qRowLinks=1;
document.addEventListener('click',e=>{
  if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
  const a=e.target.closest&&e.target.closest('a[data-inapp]'); if(!a) return;
  const t=document.querySelector('.st-key-qlink_'+a.dataset.inapp+' a'); if(!t) return;   // no proxy: normal page load
  e.preventDefault(); t.click();
},true);
"""


def row_links(links: dict[str, tuple]) -> None:
    """QA-13: queue rows are real <a href> links (direct links, new tabs, no-JS keep working). A plain click on a
    row marked data-inapp is forwarded to a hidden st.page_link with the same target, which Streamlit handles inside
    the app (no page reload, no blank screen while the front end restarts). links: asset_id -> (page, query_params)."""
    with st.container(key="q_rowlinks"):
        for aid, (page, params) in links.items():
            with st.container(key=f"qlink_{aid}"):
                st.page_link(page, label=aid, query_params=params)
    _island('<span hidden></span>', ROWLINK_JS, {})


# ----------------------------------------------------------------------------------------- timeline
TIMELINE_JS = r"""
const root=$('.c'), tip=$('.tip'), f=n=>Math.round(n*FS);
function fmt(v){ if(v===null||v===undefined) return '—'; return D.pct ? (v<1?'<1%':v.toFixed(v<10?1:0)+'%') : v.toFixed(D.dec)+(D.unit?' '+D.unit:''); }
const n=D.x.length, last=(D.upto===null?n-1:D.upto);
let shown=(D.upto!==null && D.from!==null && !REDUCED) ? Math.min(D.from,last) : last;
function dd(d){ return d.slice(8,10)+'.'+d.slice(5,7); }
function draw(){
  const W=root.clientWidth, H=D.height, m={l:f(44),r:D.rpad*FS,t:f(14)+(D.readout?f(22):0),b:f(26)}, w=W-m.l-m.r, h=H-m.t-m.b;
  if(w<40) return;  // not laid out yet (hidden column / tab): the ResizeObserver draws once it has a width
  const xs=i=>m.l+(n<2?w/2:i*w/(n-1));
  let lo=D.ymin, hi=D.ymax;
  if(lo===null||hi===null){ const all=[]; D.series.forEach(s=>s.values.forEach(v=>v!==null&&all.push(v)));
    if(D.band){D.band.lo.forEach(v=>v!==null&&all.push(v)); D.band.hi.forEach(v=>v!==null&&all.push(v));}
    const a=Math.min(...all), b=Math.max(...all), p=(b-a||1)*0.12; lo=lo??(a>=0?Math.max(0,a-p):a-p); hi=hi??b+p; }
  const ys=v=>m.t+h-(v-lo)/(hi-lo)*h;
  let s=`<svg width="${W}" height="${H}" role="img" aria-label="${D.aria}">`;
  const tk=[]; if(D.dec===0&&!D.pct){ const st=Math.max(1,Math.ceil((hi-lo)/4)); for(let v=Math.ceil(lo);v<=hi;v+=st) tk.push(v); } else { for(let k=0;k<=4;k++) tk.push(lo+(hi-lo)*k/4); }
  for(const v of tk){ const y=ys(v);
    s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y}" y2="${y}" stroke="${K.grid}"/><text x="${m.l-8}" y="${y+4}" text-anchor="end" font-size="${f(12)}" fill="${K.ink3}">${D.pct?Math.round(v)+'%':v.toFixed(D.tickdec)}</text>`; }
  const step=Math.max(1,Math.round(n/(W<520?3:5)));
  for(let i=0;i<n;i+=step){ s+=`<text x="${xs(i)}" y="${H-6}" text-anchor="middle" font-size="${f(12)}" fill="${K.ink3}">${dd(D.x[i])}</text>`; }
  (D.thresholds||[]).forEach(t=>{ const y=ys(t.y); if(y<m.t||y>m.t+h) return;
    s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y}" y2="${y}" stroke="${t.color}" stroke-dasharray="3 4" stroke-width="1"/><text x="${W-m.r+6}" y="${y+4}" font-size="${f(12)}" fill="${t.text||t.color}">${t.label}</text>`; });
  if(D.band){ let top='',bot=''; D.band.hi.forEach((v,i)=>{ if(v!==null) top+=(top?'L':'M')+xs(i)+' '+ys(v); });
    for(let i=D.band.lo.length-1;i>=0;i--){ const v=D.band.lo[i]; if(v!==null) bot+='L'+xs(i)+' '+ys(v); }
    if(top) s+=`<path d="${top}${bot}Z" fill="${K.sunken}" opacity=".9"/>`; }
  (D.marks||[]).forEach(mk=>{ if(mk.i>shown) return; const x=xs(mk.i);
    s+=`<line x1="${x}" x2="${x}" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink3}" stroke-dasharray="2 3"/><text x="${x+5}" y="${m.t+f(11)}" font-size="${f(12)}" fill="${K.ink2}">${mk.label}</text>`; });
  D.series.forEach((se,j)=>{ let d='', pen=false; se.values.forEach((v,i)=>{ if(v===null||i>shown){pen=false;return;} d+=(pen?'L':'M')+xs(i).toFixed(1)+' '+ys(v).toFixed(1); pen=true; });
    s+=`<path d="${d}" fill="none" stroke="${se.color}" stroke-width="${(se.width||2)*(FS>1?1.2:1)}" stroke-linejoin="round" stroke-linecap="round" ${se.dash?'stroke-dasharray="4 4"':''}/>`;
    if(se.label){ let li=Math.min(shown,se.values.length-1); while(li>0&&se.values[li]===null) li--; if(se.values[li]!==null)
      s+=`<circle cx="${xs(li)}" cy="${ys(se.values[li])}" r="${f(4)}" fill="${se.color}" stroke="${K.surface}" stroke-width="2"/><text x="${xs(li)+8}" y="${ys(se.values[li])+4}" font-size="${f(12)}" font-weight="600" fill="${K.ink}">${se.label}</text>`; } });
  if(D.upto!==null){ const x=xs(shown); s+=`<line x1="${x}" x2="${x}" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink}" stroke-width="1.5"/>`;
    if(D.readout){ const v=D.series[0].values[shown]; s+=`<text x="${m.l}" y="${f(16)}" font-size="${f(15)}" font-weight="500" fill="${K.ink}">${D.x[shown].slice(8,10)}.${D.x[shown].slice(5,7)}.${D.x[shown].slice(0,4)}: ${fmt(v)}</text>`; } }
  s+=`<line id="cx" x1="0" x2="0" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink3}" stroke-width="1" opacity="0"/>`;
  D.series.forEach((se,j)=>{ s+=`<circle id="pt${j}" r="${f(4)}" fill="${se.color}" stroke="${K.surface}" stroke-width="2" opacity="0"/>`; });
  s+=`<rect id="hit" x="${m.l}" y="${m.t}" width="${w}" height="${h}" fill="transparent"/></svg>`;
  root.innerHTML=s;
  const hit=root.querySelector('#hit'), cx=root.querySelector('#cx');
  function at(ev){ const r=root.getBoundingClientRect(); const px=ev.clientX-r.left; let i=Math.round((px-m.l)/(n<2?1:w/(n-1))); i=Math.max(0,Math.min(shown,i));
    cx.setAttribute('x1',xs(i)); cx.setAttribute('x2',xs(i)); cx.setAttribute('opacity','.6');
    let html=`<div class="m">${D.x[i].slice(8,10)}.${D.x[i].slice(5,7)}.${D.x[i].slice(0,4)}</div>`;
    D.series.forEach((se,j)=>{ const v=se.values[i], p=root.querySelector('#pt'+j); if(v===null){p.setAttribute('opacity','0');} else {p.setAttribute('cx',xs(i)); p.setAttribute('cy',ys(v)); p.setAttribute('opacity','1');}
      html+=`<div><span style="display:inline-block;width:8px;height:2px;background:${se.color};vertical-align:middle;margin-right:6px"></span>${se.name}: <b>${fmt(v)}</b></div>`; });
    tip.innerHTML=html; tip.classList.add('on'); const tx=Math.min(xs(i)+12, W-tip.offsetWidth-4); tip.style.left=Math.max(0,tx)+'px'; tip.style.top=(m.t)+'px'; }
  hit.addEventListener('pointermove',at); ['pointerup','pointercancel'].forEach(t=>hit.addEventListener(t,e=>{ if(e.pointerType==='touch') setTimeout(()=>hit.dispatchEvent(new Event('pointerleave')),1500); }));
  hit.addEventListener('pointerleave',()=>{ tip.classList.remove('on'); cx.setAttribute('opacity','0'); root.querySelectorAll('[id^=pt]').forEach(p=>p.setAttribute('opacity','0')); });
}
draw();
if(shown!==last){ const t0=performance.now(), a=shown, per=D.per||110;
  (function step(now){ const k=Math.min(last, a+Math.floor(Math.max(0,now-t0)/per)); if(k!==shown){ shown=k; draw(); } if(k!==last) requestAnimationFrame(step); })(t0); }
let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(draw,80); }).observe(R);
"""


def timeline(x: list[str], series: list[dict], *, height: int = 220, pct: bool = False, unit: str = "", dec: int = 2,
             thresholds: list[dict] | None = None, band: dict | None = None, ymin=None, ymax=None, aria: str = "",
             rpad: int = 56, upto: int | None = None, anim_from: int | None = None, marks: list[dict] | None = None,
             readout: bool = False) -> None:
    """series: [{name, values (None = no reading), color, label?, dash?, width?}]; band: {lo, hi, mid}.
    upto: draw only up to this index (playhead); anim_from: play the line from this index to upto once
    (one step per ~110 ms; instant under reduced motion). Values after upto must not be passed in."""
    fs = 1.25 if big() else 1.0
    data = {"x": x, "series": series, "height": int(height * (1.12 if fs > 1 else 1)), "pct": pct, "unit": unit,
            "dec": dec, "tickdec": 0 if pct else max(0, dec - 1), "thresholds": thresholds or [], "band": band,
            "ymin": ymin, "ymax": ymax, "aria": escape(aria), "rpad": rpad, "upto": upto, "from": anim_from,
            "marks": marks or [], "readout": readout}
    _island('<div class="c" style="position:relative"></div><div class="tip" aria-hidden="true"></div>', TIMELINE_JS, data)


# ------------------------------------------------------------------------------------- fleet strip
FLEET_JS = r"""
const root=$('.c'), tip=$('.tip'), f=n=>Math.round(n*FS);
const LO=Math.log10(0.0002), SPLIT=0.2, F=0.58; // log scale up to 20% on 58% of width, linear above
// VE-04: points arrive as compact rows [id, risk, status, type#, shop#, fault#, label] + string tables; expanded once
// here, not inside draw() (draw runs again on every resize)
const PTS=D.cols ? D.points.map(a=>({id:a[0], r:a[1], s:['low','medium','high'][a[2]], type:D.cols.type[a[3]],
  shop:D.cols.shop[a[4]], fault:D.cols.fault[a[5]], label:a[6]===1})) : D.points;
function draw(){
  const W=root.clientWidth, H=D.height, m={l:12,r:12,t:10,b:f(30)}, w=W-m.l-m.r;
  if(w<40) return;  // not laid out yet: the ResizeObserver draws once it has a width
  const xs=v=>{ v=Math.max(v,0.0002); return v<SPLIT ? m.l+(Math.log10(v)-LO)/(Math.log10(SPLIT)-LO)*w*F : m.l+w*F+(v-SPLIT)/(1-SPLIT)*w*(1-F); };
  let s=`<svg width="${W}" height="${H}" role="img" aria-label="${D.aria}">`;
  const z20=xs(0.2), z50=xs(0.5);
  s+=`<rect x="${z20}" y="${m.t-6}" width="${z50-z20}" height="${H-m.t-m.b+12}" rx="10" fill="${K.serious_soft}"/>`;
  s+=`<rect x="${z50}" y="${m.t-6}" width="${W-m.r-z50}" height="${H-m.t-m.b+12}" rx="10" fill="${K.critical_soft}"/>`;
  [0.001,0.01,0.2,0.5,1].forEach(v=>{ const x=xs(v); s+=`<text x="${x}" y="${H-8}" text-anchor="middle" font-size="${f(12)}" fill="${K.ink3}">${v<0.01?(v*100).toFixed(1):Math.round(v*100)}%</text><line x1="${x}" x2="${x}" y1="${H-m.b+4}" y2="${H-m.b+8}" stroke="${K.axis}"/>`; });
  const cy=m.t+(H-m.t-m.b)/2, R0=3*(FS>1?1.15:1), placed=[];
const pts=PTS.slice().sort((a,b)=>a.r-b.r).map(p=>{ const x=xs(p.r); let k=0, y=cy;
    while(k<60){ y=cy+(k%2?1:-1)*Math.ceil(k/2)*(R0*2+0.6); if(!placed.some(q=>Math.abs(q.x-x)<R0*2+.4&&Math.abs(q.y-y)<R0*2+.4)) break; k++; }
    placed.push({x,y}); return {...p,x,y}; });
  const labels=[];
  pts.forEach((p,i)=>{ const st=p.s, col=st==='high'?K.critical:st==='medium'?K.serious:K.low, q=FS>1?1.2:1;
    let mk;
    if(st==='high') mk=`<path d="M${p.x} ${p.y-6.5*q}L${p.x+6*q} ${p.y+4.5*q}H${p.x-6*q}Z" fill="${col}"/>`;
    else if(st==='medium') mk=`<path d="M${p.x} ${p.y-6*q}L${p.x+6*q} ${p.y}L${p.x} ${p.y+6*q}L${p.x-6*q} ${p.y}Z" fill="${col}" stroke="${K.serious_edge}" stroke-width="1"/>`;
    else mk=`<circle cx="${p.x}" cy="${p.y}" r="${R0-0.6}" fill="${K.surface}" stroke="${col}" stroke-width="1.2"/>`;
    s+=`<g class="pt" data-i="${i}">${mk}<circle cx="${p.x}" cy="${p.y}" r="9" fill="transparent"/></g>`;
    if(p.label){ const near=labels.filter(q=>Math.abs(q-p.x)<46*FS).length; labels.push(p.x);
      s+=`<text x="${p.x}" y="${cy-14*FS-near*13*FS}" text-anchor="middle" font-size="${f(12)}" font-weight="600" fill="${K.ink}">${p.id}</text>`; } });
  s+=`</svg>`;
  root.innerHTML=s;
  root.querySelectorAll('.pt').forEach(g=>{ g.addEventListener('pointerenter',()=>{ const p=pts[+g.dataset.i];
      tip.innerHTML=`<b>${p.id}</b> <span class="m">${p.type}, ${p.shop}</span><br>${D.t_risk}: <b>${p.r<0.01?'<1%':Math.round(p.r*100)+'%'}</b><br><span class="m">${D.t_if}: ${p.fault}</span>`;
      tip.classList.add('on'); tip.style.left=Math.max(0,Math.min(p.x+10,W-tip.offsetWidth-4))+'px'; tip.style.top=Math.max(0,p.y-f(56))+'px'; });
    g.addEventListener('pointerleave',()=>tip.classList.remove('on'));
    ['pointerup','pointercancel'].forEach(t=>g.addEventListener(t,e=>{ if(e.pointerType==='touch') setTimeout(()=>tip.classList.remove('on'),1500); })); });
}
draw(); let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(draw,80); }).observe(R);
"""


def fleet_strip(points: list[dict], *, height: int = 170, aria: str = "", lang: str = "ru") -> None:
    """points: [{id, r, s (high/medium/low), type, shop, fault, label: bool}]"""
    K = t()
    fs = 1.25 if big() else 1.0
    legend = (f'<div style="display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;font-size:var(--t-meta);color:{K["ink2"]};margin-bottom:.3rem">'
              f'<span>{escape(tr("fleet.leg_low", lang))}</span><span style="color:{K["serious_text"]}">{escape(tr("fleet.leg_med", lang))}</span>'
              f'<span style="color:{K["critical_text"]}">{escape(tr("fleet.leg_hi", lang))}</span></div>')
    # compact payload: each repeated type / workshop / fault name is sent once (240 points: ~100 KB -> ~15 KB)
    cols = {k: sorted({p[k] for p in points}) for k in ("type", "shop", "fault")}
    idx = {k: {v: i for i, v in enumerate(vals)} for k, vals in cols.items()}
    rows = [[p["id"], round(float(p["r"]), 6), ("low", "medium", "high").index(p["s"]), idx["type"][p["type"]],
             idx["shop"][p["shop"]], idx["fault"][p["fault"]], 1 if p.get("label") else 0] for p in points]
    _island(legend + '<div class="c" style="position:relative"></div><div class="tip" aria-hidden="true"></div>', FLEET_JS,
            {"points": rows, "cols": cols, "height": int(height * fs), "aria": escape(aria), "t_risk": tr("fleet.tip_risk", lang),
             "t_if": tr("if_failure_lc", lang)})


# ---------------------------------------------------------------------------------- 3D equipment
MACHINE_JS = r"""
const wrap=$('.wrap'), stage=$('.stage'), cv=$('.cv'), marks=$('.marks'), list=$('.parts'), info=$('.info'), say=$('.say');
const g=(cv.getContext&&cv.getContext('2d'))||null;
if(!g) return;                      // no canvas: the static list (.fb) stays visible
R.classList.add('live');
const PARTS=D.parts, byId={}; PARTS.forEach(p=>byId[p.id]=p);
// ------------------------------------------------------------ geometry (conceptual, not to scale)
const faces=[]; let EX=[0,0,0], SHELL=false;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
let FM=null;   // VE-05: optional material override for small details (same part id: selection, readings and risk tint unchanged)
function face(pts,part){ const c=[0,1,2].map(i=>pts.reduce((a,p)=>a+p[i],0)/pts.length); faces.push({p:pts,part,ex:EX,shell:SHELL,c,m:FM}); }
function quad(a,b,c,d,part){ face([a,b,c,d],part); }
function tri(a,b,c,part){ face([a,b,c],part); }
function P3(axis,cx,cy,cz,t,u,rr){ const c=Math.cos(t)*rr, s=Math.sin(t)*rr; return axis==='x'?[cx+u,cy+c,cz+s]:axis==='y'?[cx+c,cy+u,cz+s]:[cx+c,cy+s,cz+u]; }
function cyl(cx,cy,cz,r,len,axis,seg,part,o={}){ const r2=o.r2??r, cap=o.cap!==false; const P=(t,u,rr)=>P3(axis,cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=i/seg*2*Math.PI, b=(i+1)/seg*2*Math.PI;
    quad(P(a,-len/2,r),P(b,-len/2,r),P(b,len/2,r2),P(a,len/2,r2),part);
    if(cap){ tri(P(a,len/2,r2),P(b,len/2,r2),P(0,len/2,0),part); tri(P(b,-len/2,r),P(a,-len/2,r),P(0,-len/2,0),part); } } }
function tube(cx,cy,cz,r,ri,len,axis,seg,part){ const P=(t,u,rr)=>P3(axis,cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=i/seg*2*Math.PI, b=(i+1)/seg*2*Math.PI;
    quad(P(a,-len/2,r),P(b,-len/2,r),P(b,len/2,r),P(a,len/2,r),part); quad(P(a,-len/2,ri),P(a,len/2,ri),P(b,len/2,ri),P(b,-len/2,ri),part);
    quad(P(a,len/2,r),P(b,len/2,r),P(b,len/2,ri),P(a,len/2,ri),part); quad(P(a,-len/2,ri),P(b,-len/2,ri),P(b,-len/2,r),P(a,-len/2,r),part); } }
function ob(c,ax,ay,az,hx,hy,hz,part){ const v=(i,j,k)=>add(add(add(c,mul(ax,i*hx)),mul(ay,j*hy)),mul(az,k*hz));
  quad(v(-1,-1,1),v(1,-1,1),v(1,1,1),v(-1,1,1),part); quad(v(1,-1,-1),v(-1,-1,-1),v(-1,1,-1),v(1,1,-1),part);
  quad(v(-1,1,1),v(1,1,1),v(1,1,-1),v(-1,1,-1),part); quad(v(-1,-1,-1),v(1,-1,-1),v(1,-1,1),v(-1,-1,1),part);
  quad(v(1,-1,1),v(1,-1,-1),v(1,1,-1),v(1,1,1),part); quad(v(-1,-1,-1),v(-1,-1,1),v(-1,1,1),v(-1,1,-1),part); }
const X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
function box(cx,cy,cz,w,h,d,part){ ob([cx,cy,cz],X,Y,Z,w/2,h/2,d/2,part); }
function radial(axis,a){ return axis==='x'?[[0,Math.cos(a),Math.sin(a)],[0,-Math.sin(a),Math.cos(a)]]:axis==='y'?[[Math.cos(a),0,Math.sin(a)],[-Math.sin(a),0,Math.cos(a)]]:[[Math.cos(a),Math.sin(a),0],[-Math.sin(a),Math.cos(a),0]]; }
function bolts(cx,cy,cz,r,axis,n,part){ for(let i=0;i!==n;i++){ const a=i/n*2*Math.PI+0.3; const p=P3(axis,cx,cy,cz,a,0,r); cyl(p[0],p[1],p[2],0.035,0.06+0.02,axis,6,part); } }
function gear(cx,cy,cz,r,w,axis,teeth,part){ cyl(cx,cy,cz,r,w,axis,Math.max(20,teeth),part);
  const A=axis==='x'?X:axis==='y'?Y:Z; for(let i=0;i!==teeth;i++){ const a=i/teeth*2*Math.PI; const [rd,td]=radial(axis,a);
    ob(add([cx,cy,cz],mul(rd,r+0.035)),A,rd,td,w/2,0.04,0.028,part); } }
// VE-05: spiral volute (pump casing) and a twisted, tapered, thick blade (fan); conceptual, not to scale
function volute(cx,cy,cz,w,r0,r1,t0,seg,part){ const P=(t,u,rr)=>P3('x',cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=t0+i/seg*2*Math.PI, b=t0+(i+1)/seg*2*Math.PI, ra=r0+(r1-r0)*i/seg, rb=r0+(r1-r0)*(i+1)/seg;
    quad(P(a,-w/2,ra),P(b,-w/2,rb),P(b,w/2,rb),P(a,w/2,ra),part);
    quad(P(a,w/2,ra),P(b,w/2,rb),P(b,w/2,0),P(a,w/2,0),part); quad(P(b,-w/2,rb),P(a,-w/2,ra),P(a,-w/2,0),P(b,-w/2,0),part); }
  quad(P(t0,-w/2,r0),P(t0,w/2,r0),P(t0,w/2,r1),P(t0,-w/2,r1),part); }   // the cutwater step where the scroll closes
function blade(a,z0,part){ const c=Math.cos(a), s=Math.sin(a), ST=[[0.25,0.1,0.95],[0.6,0.15,0.68],[0.97,0.18,0.42]];
  const p=(st,k,side)=>{ const [r,hc,pt]=ST[st]; const tw=k*hc*Math.cos(pt), z=z0+k*hc*Math.sin(pt)+side*0.014; return [c*r-s*tw, s*r+c*tw, z]; };
  for(let i=0;i!==2;i++){ quad(p(i,-1,1),p(i+1,-1,1),p(i+1,1,1),p(i,1,1),part); quad(p(i,1,-1),p(i+1,1,-1),p(i+1,-1,-1),p(i,-1,-1),part);
    quad(p(i,-1,-1),p(i+1,-1,-1),p(i+1,-1,1),p(i,-1,1),part); quad(p(i,1,1),p(i+1,1,1),p(i+1,1,-1),p(i,1,-1),part); }
  quad(p(2,-1,1),p(2,-1,-1),p(2,1,-1),p(2,1,1),part); }
const T=D.type; let GROUND=-1.0, CUT='z';
let LITE=null;
function motorHD(LOD){  // detailed TEFC induction motor (original procedural geometry, same part ids as the standard model)
  EX=[0,0,0]; SHELL=false; const sg=n=>Math.max(6,Math.round(n*LOD));
  SHELL=true; cyl(0,0,0,0.78,1.9,'x',sg(48),'housing');
  const NF=LOD>=1?36:LOD>=0.5?24:12; for(let i=0;i!==NF;i++){ const a=i/NF*2*Math.PI; if(Math.sin(a)<-0.62) continue; const [rd,td]=radial('x',a);
    ob(mul(rd,0.845),X,rd,td,0.9,0.07,0.012,'housing'); }
  tube(0.93,0,0,0.84,0.7,0.06,'x',sg(48),'housing'); tube(-0.93,0,0,0.84,0.7,0.06,'x',sg(48),'housing');
  cyl(0.15,0.88,0,0.05,0.16,'y',sg(10),'housing'); tube(0.15,1.04,0,0.12,0.07,0.05,'z',sg(16),'housing');
  for(let k=0;k!==(LOD<1?3:5);k++) tube(LOD<1?-0.5+k*0.5:-0.6+k*0.3,0,0,0.7,0.47,LOD<1?0.44:0.26,'x',sg(32),'stator');
  tube(0.86,0,0,0.6,0.48,0.14,'x',sg(24),'stator'); tube(-0.86,0,0,0.6,0.48,0.14,'x',sg(24),'stator'); SHELL=false;
  cyl(0,0,0,0.43,1.5,'x',sg(32),'rotor');
  for(let i=0;i!==18;i++){ const a=i/18*2*Math.PI; const [rd,td]=radial('x',a); ob(mul(rd,0.435),X,rd,td,0.76,0.012,0.02,'rotor'); }
  tube(0.77,0,0,0.45,0.3,0.05,'x',sg(28),'rotor'); tube(-0.77,0,0,0.45,0.3,0.05,'x',sg(28),'rotor'); cyl(0,0,0,0.11,2.3,'x',sg(16),'rotor');
  EX=[0.55,0,0]; SHELL=true; cyl(1.02,0,0,0.8,0.12,'x',sg(48),'bearing'); SHELL=false;
  cyl(1.13,0,0,0.5,0.1,'x',sg(32),'bearing',{r2:0.38}); cyl(1.2,0,0,0.26,0.07,'x',sg(24),'bearing'); bolts(1.08,0,0,0.7,'x',sg(8),'bearing');
  EX=[-0.5,0,0]; SHELL=true; cyl(-1.02,0,0,0.8,0.12,'x',sg(48),'bearing2'); SHELL=false; bolts(-1.08,0,0,0.7,'x',sg(8),'bearing2');
  EX=[-0.95,0,0]; SHELL=true; cyl(-1.4,0,0,0.8,0.56,'x',sg(40),'cowl',{r2:0.76,cap:false}); SHELL=false;
  for(let k=1;k<=4;k++) tube(-1.69,0,0,0.16*k+0.06,0.16*k+0.02,0.03,'x',sg(32),'cowl');
  for(let i=0;i!==8;i++){ const a=i/8*2*Math.PI; const [rd,td]=radial('x',a); ob(add([-1.69,0,0],mul(rd,0.4)),X,rd,td,0.016,0.36,0.012,'cowl'); }
  for(let i=0;i!==9;i++){ const a=i/9*2*Math.PI; const [rd,td]=radial('x',a); ob(add([-1.3,0,0],mul(rd,0.4)),X,rd,td,0.1,0.27,0.012,'cowl'); }
  EX=[1.0,0,0]; cyl(1.5,0,0,0.11,0.6,'x',sg(16),'coupling'); box(1.55,0.115,0,0.36,0.03,0.05,'coupling');
  cyl(1.86,0,0,0.3,0.24,'x',sg(32),'coupling'); bolts(1.98,0,0,0.21,'x',sg(6),'coupling');
  EX=[0,0.6,0]; box(0.25,0.95,0,0.62,0.3,0.56,'terminal'); box(0.25,1.13,0,0.68,0.06,0.62,'terminal');
  [[-0.28,-0.25],[0.28,-0.25],[-0.28,0.25],[0.28,0.25]].forEach(([dx,dz])=>cyl(0.25+dx,1.17,dz,0.025,0.04,'y',sg(6),'terminal'));
  cyl(0.25,0.92,0.33,0.07,0.16,'z',sg(12),'terminal'); cyl(0.25,0.92,0.42,0.09,0.05,'z',sg(12),'terminal');
  EX=[0,-0.35,0];
  [0.62,-0.62].forEach(sx=>[0.48,-0.48].forEach(sz=>{ box(sx,-0.82,sz,0.36,0.24,0.26,'base'); box(sx,-0.955,sz,0.46,0.04,0.36,'base'); }));
  box(0,-0.995,0,2.2,0.04,1.4,'base');
  GROUND=-1.02;

}
if(T==='motor' && D.hd){
  // level of detail: half the segments on narrow/touch screens; a ~1/3 mesh is drawn only while the view moves
  const full=(innerWidth<700||matchMedia('(pointer: coarse)').matches)?0.5:1;
  motorHD(full*0.35); LITE=faces.splice(0); motorHD(full);
} else if(T==='motor'){
  SHELL=true; cyl(0,0,0,0.8,1.9,'x',32,'housing');
  for(let i=0;i!==16;i++){ const a=i/16*2*Math.PI; if(Math.sin(a)<-0.55) continue; const [rd,td]=radial('x',a);
    ob(mul(rd,0.86),X,rd,td,0.86,0.07,0.017,'housing'); }
  FM='metal'; box(-0.45,0.05,0.9,0.5,0.3,0.02,'housing'); FM=null;                               // nameplate
  SHELL=false; cyl(-0.55,0.86,0,0.035,0.14,'y',8,'housing'); tube(-0.55,1.0,0,0.09,0.055,0.035,'z',14,'housing');   // lifting eye
  SHELL=true; cyl(0,0,0,0.68,1.55,'x',28,'stator'); SHELL=false;
  cyl(0,0,0,0.42,1.62,'x',22,'rotor');
  EX=[0.55,0,0]; cyl(1.03,0,0,0.73,0.16,'x',28,'bearing'); cyl(1.15,0,0,0.3,0.1,'x',18,'bearing');
  EX=[-0.5,0,0]; cyl(-1.03,0,0,0.73,0.16,'x',28,'bearing2');
  EX=[-0.95,0,0]; cyl(-1.36,0,0,0.75,0.5,'x',28,'cowl',{r2:0.7}); tube(-1.62,0,0,0.6,0.42,0.04,'x',20,'cowl');
  EX=[1.0,0,0]; cyl(1.48,0,0,0.1,0.6,'x',12,'coupling'); cyl(1.78,0,0,0.25,0.22,'x',20,'coupling'); bolts(1.89,0,0,0.17,'x',6,'coupling');
  EX=[0,0.6,0]; box(0.1,0.92,0,0.62,0.3,0.5,'terminal'); box(0.1,1.09,0,0.68,0.05,0.56,'terminal'); cyl(0.1,0.98,0.3,0.06,0.12,'z',8,'terminal');
  EX=[0,-0.35,0]; box(0.62,-0.84,0,0.34,0.2,1.32,'base'); box(-0.62,-0.84,0,0.34,0.2,1.32,'base'); box(0,-0.96,0,2.0,0.06,1.42,'base');
  GROUND=-1.0;
} else if(T==='pump'){
  SHELL=true; volute(0.7,0,0,0.56,0.72,0.98,0.95,36,'casing'); box(0.7,0.62,0.55,0.5,0.62,0.4,'casing');
  FM='metal'; tube(0.7,0,0,0.5,0.4,0.6,'x',24,'casing'); FM=null; SHELL=false;   // spiral volute around the impeller, wear-ring housing
  cyl(0.72,0,0,0.68,0.1,'x',26,'impeller'); for(let i=0;i!==7;i++){ const a=i/7*2*Math.PI; const [rd,td]=radial('x',a); ob(add([0.72,0,0],mul(rd,0.38)),X,rd,td,0.09,0.27,0.02,'impeller'); }
  EX=[0.55,0,0]; cyl(1.2,0,0,0.3,0.5,'x',22,'suction'); cyl(1.47,0,0,0.44,0.08,'x',26,'suction'); bolts(1.52,0,0,0.37,'x',8,'suction');
  EX=[0,0.5,0]; cyl(0.7,1.12,0.55,0.25,0.62,'y',22,'discharge'); cyl(0.7,1.45,0.55,0.38,0.08,'y',24,'discharge'); bolts(0.7,1.5,0.55,0.31,'y',8,'discharge');
  EX=[-0.25,0,0]; cyl(0.0,0,0,0.36,0.86,'x',24,'bearing'); for(let i=0;i!==4;i++){ const a=i/4*2*Math.PI+Math.PI/4; const [rd,td]=radial('x',a); ob(mul(rd,0.4),X,rd,td,0.4,0.06,0.02,'bearing'); }
  EX=[-0.6,0,0]; cyl(-0.62,0,0,0.09,0.42,'x',12,'coupling'); cyl(-0.86,0,0,0.22,0.2,'x',18,'coupling');
  EX=[-1.0,0,0]; cyl(-1.55,0,0,0.56,1.1,'x',28,'drive'); cyl(-2.15,0,0,0.5,0.12,'x',24,'drive');
  for(let i=0;i!==10;i++){ const a=i/10*2*Math.PI; if(Math.sin(a)<-0.5) continue; const [rd,td]=radial('x',a); ob(add([-1.55,0,0],mul(rd,0.6)),X,rd,td,0.5,0.05,0.014,'drive'); }
  EX=[0,-0.35,0]; box(-0.55,-1.2,0,3.4,0.1,1.3,'base'); box(0.7,-1.04,0,0.6,0.24,0.8,'base'); box(-1.55,-0.86,0,0.7,0.6,0.62,'base'); box(0,-0.88,0,0.4,0.56,0.5,'base');
  GROUND=-1.25;
} else if(T==='fan'){
  CUT='x';
  SHELL=true; tube(0,0,0,1.08,1.0,0.62,'z',40,'shroud'); EX=[0,0,0.45]; cyl(0,0,0.44,1.0,0.26,'z',40,'shroud',{cap:false,r2:1.22}); SHELL=false;
  EX=[0,0,0.25]; cyl(0,0,0.06,0.24,0.34,'z',18,'blades');
  for(let i=0;i!==7;i++) blade(i/7*2*Math.PI,0.06,'blades');
  cyl(0,0,0.32,0.24,0.18,'z',18,'blades',{r2:0.05});   // spinner
  EX=[0,0,-0.2]; cyl(0,0,-0.22,0.2,0.2,'z',18,'bearing');
  EX=[0,0,-0.6]; cyl(0,0,-0.6,0.34,0.62,'z',26,'drive'); for(let i=0;i!==4;i++){ const a=i/4*2*Math.PI+Math.PI/4; const [rd,td]=radial('z',a); ob(add([0,0,-0.2],mul(rd,0.66)),rd,td,Z,0.33,0.025,0.03,'drive'); }
  EX=[0,-0.3,0]; box(0,-1.32,0,0.22,0.42,0.22,'base'); box(0,-1.56,0,1.5,0.08,0.95,'base'); box(0.55,-1.3,0,0.08,0.44,0.08,'base'); box(-0.55,-1.3,0,0.08,0.44,0.08,'base');
  GROUND=-1.6;
} else {
  SHELL=true; box(0,0,0,1.9,1.3,1.25,'housing'); for(let i=-2;i<=2;i++){ box(i*0.36,-0.05,0.66,0.06,1.05,0.08,'housing'); box(i*0.36,-0.05,-0.66,0.06,1.05,0.08,'housing'); }
  [0.66,-0.66].forEach(z=>{ FM='dark'; tube(-0.5,-0.28,z,0.11,0.07,0.04,'z',10,'housing'); FM='inner'; cyl(-0.5,-0.28,z+(z>0?0.01:-0.01),0.07,0.012,'z',10,'housing'); });   // oil sight glass
  FM='dark'; cyl(0.78,-0.56,0.66,0.05,0.07,'z',6,'housing'); FM=null;                                                  // drain plug
  [-0.72,0.72].forEach(x=>{ box(x,0.72,0,0.07,0.14,0.22,'housing'); tube(x,0.84,0,0.09,0.05,0.06,'x',8,'housing'); });   // lifting lugs
  cyl(0.55,0.72,0,0.05,0.18,'y',8,'housing'); SHELL=false;
  gear(0,0.32,0,0.22,0.3,'x',14,'gears'); gear(0,-0.3,0,0.42,0.3,'x',26,'gears');
  cyl(0,0.32,0,0.07,1.8,'x',10,'input'); cyl(0,-0.3,0,0.1,1.8,'x',12,'output');
  EX=[0,0.55,0]; box(0,0.7,0,1.3,0.12,0.9,'cover'); for(let i=0;i!==4;i++) cyl((i%2?0.55:-0.55),0.78,(i>1?0.35:-0.35),0.04,0.06,'y',6,'cover');
  EX=[0.4,0,0]; cyl(1.0,0.32,0,0.27,0.12,'x',22,'bearing'); EX=[-0.4,0,0]; cyl(-1.0,-0.3,0,0.33,0.12,'x',24,'bearing');
  EX=[0.75,0,0]; cyl(1.3,0.32,0,0.08,0.5,'x',12,'input'); cyl(1.62,0.32,0,0.22,0.2,'x',20,'coupling'); bolts(1.72,0.32,0,0.15,'x',6,'coupling');
  EX=[-0.75,0,0]; cyl(-1.32,-0.3,0,0.12,0.55,'x',14,'output');
  EX=[0,-0.3,0]; box(0,-0.73,0,2.2,0.16,1.55,'base'); box(0.8,-0.8,0.62,0.3,0.06,0.25,'base'); box(-0.8,-0.8,0.62,0.3,0.06,0.25,'base');
  GROUND=-0.82;
}
// centre the model on its bounding box and fit it to the stage (rotation-safe radii)
{ let lo=[1e9,1e9,1e9], hi=[-1e9,-1e9,-1e9]; faces.forEach(fc=>fc.p.forEach(v=>{ for(let i=0;i!==3;i++){ lo[i]=Math.min(lo[i],v[i]); hi[i]=Math.max(hi[i],v[i]); } }));
  const C=[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2];
  faces.forEach(fc=>{ fc.p=fc.p.map(v=>[v[0]-C[0],v[1]-C[1],v[2]-C[2]]); }); if(LITE) LITE.forEach(fc=>{ fc.p=fc.p.map(v=>[v[0]-C[0],v[1]-C[1],v[2]-C[2]]); });   // fc.c stays in model space: the cut plane does not move
  GROUND-=C[1]; var RXZ=0, RY=0; faces.forEach(fc=>fc.p.forEach(v=>{ RXZ=Math.max(RXZ,Math.hypot(v[0],v[2])); RY=Math.max(RY,Math.abs(v[1])); })); }
// ------------------------------------------------------------ view state
const DEF={yaw:-0.62,pitch:0.3,zoom:1}; let yaw=DEF.yaw, pitch=DEF.pitch, zoom=1, ex=0, exT=0, cut=false, sel=null;
const dpr=Math.min(2,window.devicePixelRatio||1);
const nrm=v=>{ const l=Math.hypot(...v)||1; return v.map(q=>q/l); };
const L=nrm([0.45,0.75,0.55]), FL=nrm([-0.6,0.15,0.45]), HV=nrm([L[0],L[1],L[2]+1]);
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const MAT={housing:'body',stator:'inner',rotor:'metal',bearing:'metal',bearing2:'metal',coupling:'dark',terminal:'body',cowl:'body',base:'base',
  casing:'body',impeller:'metal',suction:'body',discharge:'body',drive:'body',shroud:'body',blades:'metal',gears:'metal',input:'dark',output:'dark',cover:'body'};
const stageBg=hex(K.mist);
function mix(a,b,k){ return [a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k]; }
const baseCol={}; function colOf(p,m){ const key=p+'|'+(m||''); if(baseCol[key]) return baseCol[key]; if(!MAT[p]) return null;
  let c=hex(K.mat[m||MAT[p]]); const h=byId[p]; if(h&&h.level==='high') c=mix(c,hex(K.critical),0.72); else if(h&&h.level==='medium') c=mix(c,hex(K.serious),0.68);
  return baseCol[key]=c; }
faces.forEach(fc=>{ fc.col=colOf(fc.part,fc.m); }); if(LITE) LITE.forEach(fc=>{ fc.col=colOf(fc.part,fc.m); });   // resolved once, not per frame
let drawn=[], stats=[];
function rot(v){ let [x,y,z]=v; const cy=Math.cos(yaw), sy=Math.sin(yaw); [x,z]=[x*cy+z*sy,-x*sy+z*cy];
  const cp=Math.cos(pitch), sp=Math.sin(pitch); [y,z]=[y*cp-z*sp,y*sp+z*cp]; return [x,y,z]; }
function render(){
  const t0=performance.now();
  const W=stage.clientWidth, H=stage.clientHeight; if(!W||!H) return;
  if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){ cv.width=Math.round(W*dpr); cv.height=Math.round(H*dpr); }
  g.setTransform(dpr,0,0,dpr,0,0); g.clearRect(0,0,W,H);
  const S=Math.min(W/(2.08*RXZ), H*0.78/(2*(RY*0.96+RXZ*0.3)))*zoom*(1-0.2*ex), ox=W/2, oy=H*0.53, f=7;
  const proj=v=>{ const k=f/(f-v[2]); return [ox+v[0]*S*k, oy-v[1]*S*k]; };
  const gp=proj(rot([0,GROUND,0])), sr=S*1.9;
  const grd=g.createRadialGradient(gp[0],gp[1],2,gp[0],gp[1],sr); grd.addColorStop(0,K.contact); grd.addColorStop(1,'rgba(0,0,0,0)');
  g.fillStyle=grd; g.beginPath(); g.ellipse(gp[0],gp[1],sr,sr*0.2,0,0,2*Math.PI); g.fill();
  const ef=ex;
  const vis=[];
  for(const fc of (moving&&LITE&&R.dataset.lite!=='off'?LITE:faces)){ if(cut&&fc.shell&&fc.c[CUT==='x'?0:2]>0.02) continue;
    const r=fc.p.map(v=>rot([v[0]+fc.ex[0]*ef,v[1]+fc.ex[1]*ef,v[2]+fc.ex[2]*ef]));
    let z=0; for(const v of r) z+=v[2]; vis.push({r,z:z/r.length,fc}); }
  vis.sort((a,b)=>a.z-b.z);
  drawn=[];
  const [amb,kd]=K.shade, spk=amb<0.7?0.32:0.2;
  for(const it of vis){ const a=it.r[0], b=it.r[1], c=it.r[2];
    let n=nrm([(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]),(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]),(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])]);
    if(n[2]<0) n=n.map(q=>-q);
    const dif=Math.max(0,n[0]*L[0]+n[1]*L[1]+n[2]*L[2]), fil=Math.max(0,n[0]*FL[0]+n[1]*FL[1]+n[2]*FL[2])*0.12;
    const sp=Math.pow(Math.max(0,n[0]*HV[0]+n[1]*HV[1]+n[2]*HV[2]),30)*spk*255;
    let col=it.fc.col||[200,205,210]; if(sel&&it.fc.part!==sel) col=mix(col,stageBg,0.5);
    const sh=amb+kd*dif+fil; const rgb=`rgb(${Math.min(255,col[0]*sh+sp)|0},${Math.min(255,col[1]*sh+sp)|0},${Math.min(255,col[2]*sh+sp)|0})`;
    const pts=it.r.map(proj); g.beginPath(); pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1])); g.closePath();
    g.fillStyle=rgb; g.fill(); g.strokeStyle=(sel===it.fc.part)?K.accent_text:rgb; g.lineWidth=(sel===it.fc.part)?0.9:0.6; g.stroke();
    drawn.push({pts,part:it.fc.part,z:it.z}); }
  placeMarks(vis,proj);
  const ms=performance.now()-t0; stats.push(ms); if(stats.length>40) stats.shift();
  R.dataset.renderMs=(stats.reduce((a,b)=>a+b,0)/stats.length).toFixed(2); R.dataset.faces=String(faces.length); if(LITE) R.dataset.liteFaces=String(LITE.length);
  R.dataset.view=JSON.stringify({yaw:+yaw.toFixed(3),pitch:+pitch.toFixed(3),zoom:+zoom.toFixed(3),ex:+ex.toFixed(3),cut,sel});
}
let moving=false, still=0; function moved(){ if(!LITE) return; moving=true; clearTimeout(still); still=setTimeout(()=>{ moving=false; ask(); },160); }
let req=0; function ask(){ if(R.isConnected===false) return; if(!req) req=requestAnimationFrame(()=>{ req=0; if(R.isConnected===false) return; render(); }); }
// ------------------------------------------------------------ hotspots (focusable), parts list, info panel
// part tooltip: name, what it is, linked evidence (hover / keyboard focus)
const tip3=$('.tip3'); tip3.id='q3t'+Math.random().toString(36).slice(2,9);
function tipHtml(p){ const r=p.readings[0];
  return `<b>${p.name}</b><span>${p.desc||''}</span>`+(r?`<em>${r.name}: ${r.value}${r.short?', '+r.dev:''}</em>`:`<em class="n">${D.t.tip_none}</em>`)+(p.num?`<small>${D.t.region}</small>`:''); }
function showTip(id,x,y){ const p=byId[id]; if(!p){ hideTip(); return; } tip3.innerHTML=tipHtml(p); tip3.hidden=false;
  const sw=stage.clientWidth, sh=stage.clientHeight, tw=tip3.offsetWidth, th=tip3.offsetHeight; let L=x+14, T=y+14;
  if(L+tw>sw-8) L=x-tw-14; if(T+th>sh-8) T=y-th-14; tip3.style.left=Math.max(8,Math.min(L,sw-tw-8))+'px'; tip3.style.top=Math.max(8,T)+'px'; }
function hideTip(){ tip3.hidden=true; }
function tipAt(el,id){ const a=el.getBoundingClientRect(), s=stage.getBoundingClientRect(); showTip(id, a.left+a.width/2-s.left, Math.min(a.top+a.height/2-s.top, s.height-8)); }
function tipOn(el,id){ el.setAttribute('aria-describedby',tip3.id);
  el.addEventListener('mouseenter',()=>tipAt(el,id)); el.addEventListener('mouseleave',hideTip);
  el.addEventListener('focus',()=>tipAt(el,id)); el.addEventListener('blur',hideTip); }
cv.addEventListener('pointermove',e=>{ if(drag||e.pointerType!=='mouse') return; const r=cv.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
  let id=null; for(let i=drawn.length-1;i>=0;i--){ if(inPoly(x,y,drawn[i].pts)){ id=drawn[i].part; break; } }
  if(id&&byId[id]){ showTip(id,x,y); cv.style.cursor='pointer'; } else { hideTip(); cv.style.cursor=''; } });
cv.addEventListener('pointerleave',hideTip); cv.addEventListener('pointerdown',hideTip);
wrap.addEventListener('keydown',e=>{ if(e.key==='Escape') hideTip(); });
const markEls={};
PARTS.filter(p=>p.num).forEach(p=>{ const b=document.createElement('button'); b.type='button'; b.className='hs '+p.level; b.textContent=p.num;
  b.setAttribute('aria-label',p.num+': '+p.name+(p.readings.length?', '+p.readings[0].short:''));
  b.addEventListener('click',e=>{ e.stopPropagation(); select(sel===p.id?null:p.id); }); marks.appendChild(b); markEls[p.id]=b; tipOn(b,p.id); });
function placeMarks(vis,proj){ for(const id in markEls){ const own=vis.filter(v=>v.fc.part===id); const el=markEls[id];
    if(!own.length){ el.style.display='none'; continue; } el.style.display='';
    const front=own.slice(Math.floor(own.length*0.7)); const pts=front.flatMap(v=>v.r); const c=[0,1,2].map(i=>pts.reduce((a,p)=>a+p[i],0)/pts.length);
    const p=proj(c); el.style.transform=`translate(${p[0]}px,${p[1]}px) translate(-50%,-50%)`; el.classList.toggle('on',sel===id);
    let top=null; for(let i=drawn.length-1;i>=0;i--){ if(inPoly(p[0],p[1],drawn[i].pts)){ top=drawn[i].part; break; } } el.classList.toggle('behind',top!==null&&top!==id); } }
const partBtns={};
PARTS.forEach(p=>{ const b=document.createElement('button'); b.type='button'; b.className='pt '+(p.num?p.level:'none')+(p.readings.length?'':' empty'); b.setAttribute('aria-pressed','false');
  b.innerHTML=(p.num?`<i aria-hidden="true">${p.num}</i>`:'<i class="d" aria-hidden="true"></i>')+`<span>${p.name}</span>`+(p.readings.length?`<small>${p.readings[0].short}</small>`:'');
  b.addEventListener('click',()=>select(sel===p.id?null:p.id)); list.appendChild(b); partBtns[p.id]=b; tipOn(b,p.id); });
function select(id){ sel=id; Object.entries(partBtns).forEach(([k,b])=>b.setAttribute('aria-pressed',String(k===id)));
  if(!id){ info.hidden=true; say.textContent=''; ask(); return; }
  const p=byId[id]; const rows=p.readings.length? p.readings.map(r=>`<li><span>${r.name}</span><em class="${r.cls}">${r.short||'—'}</em><small>${r.value}${r.norm?', '+r.norm:''}${r.freshness?'<br>'+r.freshness:''}</small></li>`).join('') : `<li class="none">${D.t.no_read}</li>`;
  info.innerHTML=`<div class="ih"><b>${p.name}</b><button type="button" class="x" aria-label="${D.t.close}"><span aria-hidden="true">close</span></button></div>${p.num?`<p class="rg">${D.t.region}</p>`:''}<ul>${rows}</ul><p>${D.t.concept}</p>`;
  info.hidden=false; info.querySelector('.x').addEventListener('click',()=>{ select(null); cv.focus(); });
  say.textContent=p.name+'. '+(p.readings.map(r=>r.name+' '+r.value+(r.norm?', '+r.norm:'')+', '+r.dev+(r.freshness?', '+r.freshness:'')).join('; ')||D.t.no_read); ask(); }
// ------------------------------------------------------------ controls
const btn=q=>$('.tb .'+q);
btn('zin').addEventListener('click',()=>{ zoom=Math.min(2.4,zoom*1.2); ask(); });
btn('zout').addEventListener('click',()=>{ zoom=Math.max(0.6,zoom/1.2); ask(); });
btn('reset').addEventListener('click',reset);
btn('expl').addEventListener('click',()=>setExplode(exT?0:1));
btn('cut').addEventListener('click',()=>{ cut=!cut; btn('cut').setAttribute('aria-pressed',String(cut)); ask(); });
const fsb=btn('full');
if(!wrap.requestFullscreen){ fsb.hidden=true; } else {
  fsb.addEventListener('click',()=>{ if(document.fullscreenElement) document.exitFullscreen(); else wrap.requestFullscreen().catch(()=>{}); });
  wrap.addEventListener('fullscreenchange',()=>{ const on=document.fullscreenElement===wrap; wrap.classList.toggle('fs',on); fsb.setAttribute('aria-pressed',String(on));
    fsb.querySelector('span').textContent=on?'fullscreen_exit':'fullscreen'; setTimeout(ask,30); }); }
function reset(){ yaw=DEF.yaw; pitch=DEF.pitch; zoom=1; cut=false; btn('cut').setAttribute('aria-pressed','false'); setExplode(0); select(null); ask(); }
// explode: 300 ms on-screen morph, cubic-bezier(0.77,0,0.175,1); retargets from the current value; instant under reduced motion
function bez(x1,y1,x2,y2){ return t=>{ const cx=u=>3*(1-u)*(1-u)*u*x1+3*(1-u)*u*u*x2+u*u*u, cy=u=>3*(1-u)*(1-u)*u*y1+3*(1-u)*u*u*y2+u*u*u;
  let a=0,b=1,u=t; for(let i=0;i!==24;i++){ u=(a+b)/2; if(cx(u)>t) b=u; else a=u; } return cy(u); }; }
const inOut=bez(0.77,0,0.175,1), out=bez(0.23,1,0.32,1); let exAnim=0;
function setExplode(target){ exT=target; btn('expl').setAttribute('aria-pressed',String(!!target)); cancelAnimationFrame(exAnim);
  if(REDUCED){ ex=target; ask(); return; } const e0=ex, t0=performance.now(), dur=300;
  (function step(now){ if(R.isConnected===false) return; const k=Math.min(1,Math.max(0,now-t0)/dur); ex=e0+(target-e0)*inOut(k); render(); if(k!==1) exAnim=requestAnimationFrame(step); })(t0); }
let drag=null;
cv.addEventListener('pointerdown',e=>{ drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false}; cv.setPointerCapture(e.pointerId); cv.classList.add('grab'); });
cv.addEventListener('pointermove',e=>{ if(!drag) return; const dx=e.clientX-drag.x, dy=e.clientY-drag.y; if(Math.abs(dx)+Math.abs(dy)>4) drag.moved=true;
  yaw=drag.yaw+dx*0.01; if(e.pointerType!=='touch'||document.fullscreenElement) pitch=Math.max(-0.25,Math.min(1.15,drag.pitch+dy*0.006)); if(drag.moved) moved(); ask(); });
cv.addEventListener('pointerup',e=>{ const d=drag; drag=null; cv.classList.remove('grab'); if(d&&!d.moved) pick(e); });
cv.addEventListener('pointercancel',()=>{ drag=null; cv.classList.remove('grab'); });
function inPoly(x,y,pts){ let c=false; for(let i=0,j=pts.length-1;i!==pts.length;j=i++){ const a=pts[i], b=pts[j];
  if(((a[1]>y)!==(b[1]>y)) && (x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])) c=!c; } return c; }
function pick(e){ const r=cv.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
  for(let i=drawn.length-1;i>=0;i--){ if(inPoly(x,y,drawn[i].pts)){ const id=drawn[i].part; if(byId[id]) select(sel===id?null:id); return; } } select(null); }
cv.addEventListener('wheel',e=>{ if(!document.fullscreenElement) return; e.preventDefault(); zoom=Math.max(0.6,Math.min(2.4,zoom*(e.deltaY>0?1/1.1:1.1))); moved(); ask(); },{passive:false});
const ids=PARTS.map(p=>p.id);
cv.addEventListener('keydown',e=>{ const k=e.key; let used=true;
  if(k==='ArrowLeft') yaw-=0.15; else if(k==='ArrowRight') yaw+=0.15; else if(k==='ArrowUp') pitch=Math.max(-0.25,pitch-0.1); else if(k==='ArrowDown') pitch=Math.min(1.15,pitch+0.1);
  else if(k==='+'||k==='=') zoom=Math.min(2.4,zoom*1.2); else if(k==='-'||k==='_') zoom=Math.max(0.6,zoom/1.2); else if(k==='0') { reset(); }
  else if(k==='e'||k==='E'||k==='у'||k==='У') setExplode(exT?0:1); else if(k==='c'||k==='C'||k==='с'||k==='С') btn('cut').click();
  else if(k==='Escape') select(null); else if(/^[1-9]$/.test(k)&&ids[+k-1]) select(ids[+k-1]); else used=false;
  if(used){ e.preventDefault(); if(/^Arrow|^[+=_-]$/.test(k)) moved(); ask(); } });
// first view: the model settles into place once (500 ms ease-out), skipped under reduced motion
if(REDUCED){ render(); } else { const y1=yaw, y0=yaw-0.7, t0=performance.now();
  (function step(now){ if(R.isConnected===false) return; const k=Math.min(1,Math.max(0,now-t0)/500); yaw=y0+(y1-y0)*out(k); render(); if(k!==1) requestAnimationFrame(step); })(t0); }
let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(ask,60); }).observe(stage);
"""


def machine_css(K: dict, fs: float) -> str:
    m = 26 * fs
    return f"""
R .wrap {{ position:relative; width:100%; background:{K['mist']}; border-radius:28px; overflow:hidden; display:flex; flex-direction:column; }}
R .stage {{ position:relative; flex:1 1 auto; }}
R .cv {{ position:absolute; inset:0; width:100%; height:100%; display:block; cursor:grab; touch-action:pan-y; outline:none; }}
R .cv.grab {{ cursor:grabbing; }}
R .cv:focus-visible {{ outline:2px solid {K['accent_text']}; outline-offset:-3px; border-radius:26px; }}
R .marks {{ position:absolute; inset:0; pointer-events:none; }}
R .hs {{ position:absolute; left:0; top:0; pointer-events:auto; width:{m:.0f}px; height:{m:.0f}px; border-radius:50%; padding:0; cursor:pointer;
  background:{K['surface']}; border:2px solid {K['ink3']}; font-weight:700; font-size:{12 * fs:.0f}px; line-height:1; font-family:inherit; color:{K['ink']};
  display:inline-flex; align-items:center; justify-content:center; -webkit-tap-highlight-color:transparent; transition-property:box-shadow; transition-duration:150ms; }}
R .hs::after {{ content:""; position:absolute; inset:-9px; border-radius:50%; }}  /* 44 px hit area */
R .hs.high {{ border-color:{K['critical']}; box-shadow:0 0 0 4px {K['critical_soft']}; }}
R .hs.medium {{ border-color:{K['serious_edge']}; box-shadow:0 0 0 4px {K['serious_soft']}; }}
R .hs.on {{ outline:2px solid {K['accent_text']}; outline-offset:3px; }}
R .hs.behind {{ border-style:dashed; opacity:.72; }}  /* the part is behind another one: rotate or use the cutaway */
R .hs:focus-visible {{ outline:2px solid {K['accent_text']}; outline-offset:3px; }}
R .tb {{ position:absolute; top:14px; right:14px; display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end; max-width:60%; z-index:2; }}
R .tb button {{ width:{44 * fs:.0f}px; height:{44 * fs:.0f}px; border-radius:50%; border:1px solid {K['hairline']}; background:{K['surface']}; color:{K['ink']};
  display:inline-flex; align-items:center; justify-content:center; cursor:pointer; padding:0; -webkit-tap-highlight-color:transparent;
  transition-property:background-color, transform; transition-duration:150ms; transition-timing-function:ease-out; }}
R .tb button span, R .x span {{ font-family:"Material Symbols Rounded"; font-size:{22 * fs:.0f}px; line-height:1; }}
R .tb button[aria-pressed="true"] {{ background:{K['ink']}; color:{K['on_ink']}; border-color:{K['ink']}; }}
R .tb button:focus-visible, R .pt:focus-visible, R .x:focus-visible {{ outline:2px solid {K['accent_text']}; outline-offset:2px; }}
R .tb button:active {{ transform:scale(0.96); }}
@media (hover: hover) {{ R .tb button:not([aria-pressed="true"]):hover, R .pt:hover {{ background:{K['sunken']}; }} }}
R .hint {{ position:absolute; left:18px; bottom:12px; right:18px; font-size:{13 * fs:.0f}px; color:{K['ink3']}; pointer-events:none; }}
R .dock {{ display:grid; grid-template-columns:minmax(0,1fr); gap:12px; padding:0 14px 14px; }}
R .dock:has(.info:not([hidden])) {{ grid-template-columns:minmax(0,1.1fr) minmax(0,1fr); }}
R .parts {{ display:flex; flex-wrap:wrap; gap:6px; align-content:flex-start; }}
R .parts .ttl {{ width:100%; font-size:{13 * fs:.0f}px; color:{K['ink3']}; margin:2px 2px 0; }}
R .pt {{ display:inline-flex; align-items:center; gap:7px; min-height:{40 * fs:.0f}px; padding:4px 12px 4px 6px; border-radius:999px;
  border:1px solid {K['hairline']}; background:{K['surface']}; color:{K['ink']}; font-weight:500; font-size:{15 * fs:.0f}px; line-height:1.2; font-family:inherit; cursor:pointer;
  -webkit-tap-highlight-color:transparent; transition-property:background-color; transition-duration:150ms; }}
R .pt small {{ color:{K['ink3']}; font-weight:400; font-size:{13 * fs:.0f}px; }}
R .pt i {{ width:{22 * fs:.0f}px; height:{22 * fs:.0f}px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-weight:700; font-size:{11 * fs:.0f}px; line-height:1; font-family:inherit;
  border:2px solid {K['ink3']}; background:{K['surface']}; font-style:normal; flex:none; }}
R .pt i.d {{ width:{10 * fs:.0f}px; height:{10 * fs:.0f}px; border-width:1.5px; margin:0 6px; }}
R .pt.high i {{ border-color:{K['critical']}; }} R .pt.medium i {{ border-color:{K['serious_edge']}; }}
R .pt[aria-pressed="true"] {{ border-color:{K['ink']}; box-shadow:inset 0 0 0 1px {K['ink']}; }}
R .info {{ background:{K['surface']}; border:1px solid {K['hairline']}; border-radius:16px; padding:12px 14px; font-size:{14 * fs:.0f}px; color:{K['ink2']}; align-self:start; }}
R .info .ih {{ display:flex; justify-content:space-between; align-items:center; gap:8px; color:{K['ink']}; font-size:{15 * fs:.0f}px; }}
R .info ul {{ list-style:none; margin:8px 0 6px; padding:0; display:grid; gap:6px; }}
R .info li {{ display:grid; grid-template-columns:1fr auto; gap:2px 10px; align-items:baseline; padding-bottom:6px; border-bottom:1px solid {K['hairline']}; }}
R .info li:last-child {{ border-bottom:none; }}
R .info li span {{ color:{K['ink']}; }}
R .info li small {{ grid-column:1 / -1; color:{K['ink3']}; font-size:{13 * fs:.0f}px; font-variant-numeric:tabular-nums; }}
R .info li em {{ font-style:normal; font-variant-numeric:tabular-nums; color:{K['ink']}; font-weight:600; font-size:{15 * fs:.0f}px; text-align:right; }}
R .info li em.up {{ color:{K['critical_text']}; }} R .info li.none {{ display:block; }}
R .info p.rg {{ margin:2px 0 6px; color:{K['ink2']}; font-size:{13 * fs:.0f}px; }}
R .info p {{ margin:4px 0 0; font-size:{13 * fs:.0f}px; color:{K['ink3']}; }}
R .x {{ width:36px; height:36px; border-radius:50%; border:1px solid {K['hairline']}; background:transparent; color:{K['ink']}; cursor:pointer; display:inline-flex; align-items:center; justify-content:center; }}
R .tip3 {{ position:absolute; z-index:4; max-width:min(300px, 80%); pointer-events:none; background:{K['surface']}; color:{K['ink2']};
  border:1px solid {K['hairline']}; border-radius:14px; padding:10px 12px; font-size:{14 * fs:.0f}px; line-height:1.4;
  box-shadow:0 1px 2px rgba(0,0,0,.06), 0 8px 24px rgba(0,0,0,.12); display:grid; gap:3px; }}
R .tip3[hidden] {{ display:none; }}
R .tip3 b {{ color:{K['ink']}; font-weight:600; font-size:{15 * fs:.0f}px; }}
R .tip3 em {{ font-style:normal; color:{K['ink']}; font-variant-numeric:tabular-nums; }} R .tip3 em.n {{ color:{K['ink3']}; }}
R .tip3 small {{ color:{K['ink3']}; font-size:{13 * fs:.0f}px; }}
R .say {{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; }}
R .fb {{ padding:18px; font-size:{14 * fs:.0f}px; color:{K['ink2']}; }}
R .fb ul {{ margin:.4rem 0 0 1rem; padding:0; }}
R.live .fb {{ display:none; }}
R:not(.live) .stage, R:not(.live) .dock {{ display:none; }}
R .wrap.fs {{ border-radius:0; height:100vh !important; }}
R .wrap.fs .stage {{ height:auto !important; flex:1 1 auto; min-height:0; }}
R .wrap.fs .cv {{ touch-action:none; }}  /* full screen: vertical drag tilts instead of scrolling */
@media (max-width: 640px) {{ R .stage {{ height:min(var(--h), 96vw) !important; }} R .dock, R .dock:has(.info:not([hidden])) {{ grid-template-columns:1fr; }} R .tb {{ max-width:calc(100% - 28px); flex-wrap:nowrap; }}
  R .pt.empty:not([aria-pressed="true"]) {{ display:none; }} }}
@media (prefers-reduced-motion: reduce) {{ R .tb button:active {{ transform:none; }} }}
"""


def machine3d(asset_type: str, parts: list[dict], *, height: int = 420, lang: str = "ru", hd: bool = False) -> None:
    """parts: [{id, name, level, num|None, readings:[{name, value, dev, cls, short}]}] from parts_for().
    hd=True selects the detailed procedural motor prototype (motor only; same part ids, readings and controls)."""
    K, fs = t(), 1.25 if big() else 1.0
    tb = [("zin", "zoom_in", "m3d.zoom_in", False, "+"), ("zout", "zoom_out", "m3d.zoom_out", False, "-"),
          ("reset", "restart_alt", "m3d.reset", False, "0"), ("expl", "zoom_out_map", "m3d.explode", True, "E"),
          ("cut", "content_cut", "m3d.cut", True, "C"), ("full", "fullscreen", "m3d.full", True, "")]
    pressed = ' aria-pressed="false"'
    buttons = "".join(f'<button type="button" class="{c}" aria-label="{escape(tr(k, lang))}"'
                      f' title="{escape(tr(k, lang))}{f" ({kb})" if kb else ""}"{f" aria-keyshortcuts=\"{kb}\"" if kb else ""}'
                      f'{pressed if toggle else ""}><span aria-hidden="true">{ic}</span></button>'
                      for c, ic, k, toggle, kb in tb)
    fb_rows = "".join(f'<li><b>{escape(p["name"])}</b>: '
                      + (escape("; ".join(f'{r["name"]} {r["value"]}' + (f', {r["norm"]}' if r["norm"] else "") + f', {r["dev"]}'
                                         + (f', {r["freshness"]}' if r.get("freshness") else "") for r in p["readings"])) or escape(tr("m3d.no_read", lang)))
                      + "</li>" for p in parts if p["readings"])
    aria = tr("m3d.aria", lang, t=i18n.atype(asset_type, lang))
    body = (f"<div class='wrap'><div class='stage' style='--h:{int(height * fs)}px;height:var(--h)'>"
            f"<canvas class='cv' tabindex='0' role='img' aria-label='{escape(aria)}'></canvas>"
            f"<div class='marks'></div><div class='tip3' role='tooltip' hidden></div><div class='tb' role='toolbar' aria-label='{escape(tr('m3d.parts', lang))}'>{buttons}</div>"
            f"<div class='hint'>{escape(tr('m3d.hint', lang))} {escape(tr('hint3d', lang))}</div></div>"
            f"<div class='dock'><div class='parts' role='group' aria-label='{escape(tr('m3d.parts', lang))}'>"
            f"<div class='ttl'>{escape(tr('m3d.parts', lang))}</div></div><div class='info' hidden></div></div>"
            f"<div class='say' aria-live='polite'></div>"
            f"<div class='fb'>{escape(tr('m3d.fallback', lang))}<ul>{fb_rows}</ul>"
            f"<div>{escape(tr('m3d.concept', lang))}</div></div></div>")
    labels = {"no_read": tr("m3d.no_read", lang), "concept": tr("m3d.concept", lang), "close": tr("m3d.close", lang),
              "region": tr("m3d.region", lang), "tip_none": tr("m3d.tip_none", lang)}
    _island(body, MACHINE_JS, {"type": asset_type, "parts": parts, "t": labels, "hd": bool(hd and asset_type == "motor")},
            machine_css(K, fs))


# Conceptual mapping signal -> model part (sensor mounting positions are NOT in the data).
TYPE_PARTS = {
    "motor": ["housing", "stator", "rotor", "bearing", "bearing2", "coupling", "terminal", "cowl", "base"],
    "pump": ["casing", "impeller", "suction", "discharge", "bearing", "coupling", "drive", "base"],
    "fan": ["shroud", "blades", "bearing", "drive", "base"],
    "gearbox": ["housing", "gears", "input", "output", "bearing", "coupling", "cover", "base"],
}
SIGNAL_PART = {
    "motor": {"bearing_temp": "bearing", "vib_high": "bearing", "vib_mean": "housing", "vib_1x": "rotor", "vib_2x": "coupling",
              "coupling_temp": "coupling", "winding_temp": "stator", "current": "terminal", "load": "stator"},
    "pump": {"bearing_temp": "bearing", "vib_high": "casing", "vib_mean": "bearing", "vib_1x": "impeller", "vib_2x": "coupling",
             "coupling_temp": "coupling", "pressure": "discharge", "flow": "suction", "winding_temp": "drive", "current": "drive",
             "load": "drive"},
    "fan": {"bearing_temp": "bearing", "vib_high": "bearing", "vib_mean": "shroud", "vib_1x": "blades", "vib_2x": "bearing",
            "coupling_temp": "bearing", "winding_temp": "drive", "current": "drive", "load": "drive"},
    "gearbox": {"bearing_temp": "bearing", "vib_high": "bearing", "vib_mean": "housing", "vib_1x": "input", "vib_2x": "coupling",
                "coupling_temp": "coupling", "winding_temp": "housing", "current": "input", "load": "output"},
}
DEC = {"°C": 1, "%": 0, "мм/с": 2, "А": 1, "бар": 2, "м³/ч": 3}


def _num(x):
    return None if x is None or x != x else float(x)


def parts_for(asset_type: str, status: str, ev: list[dict], lang: str, readings: list[dict] | None = None) -> list[dict]:
    """Parts with the asset's REAL readings. Numbered hotspots follow the evidence order (strongest
    fault-linked deviation first); only the first takes the asset's level colour, the rest are neutral.
    readings: optional records for all signals ({signal, unit, value, reference, change_pct, age_days}); default = ev."""
    mapping = SIGNAL_PART[asset_type]
    order, level = [], {}
    for e in ev:
        p = mapping.get(e["signal"])
        if p is None or _num(e.get("change_pct")) is None or p in order:
            continue
        level[p] = status if not order else "low"
        order.append(p)
    rows: dict[str, list[dict]] = {}
    for r in readings if readings is not None else ev:
        p, v = mapping.get(r["signal"]), _num(r.get("value"))
        if p is None or v is None:
            continue
        unit = r["unit"]
        dec = DEC.get(unit, 2)
        chg, ref = _num(r.get("change_pct")), _num(r.get("reference"))
        u = i18n.unit(unit, lang)
        dev = f"{chg:+.0f}% {tr('to_norm', lang)}" if chg is not None else tr("as.norm_na", lang)
        norm = f"{tr('norm', lang)} {ref:.{dec}f}" if ref is not None else ""
        rows.setdefault(p, []).append({"name": i18n.signal(r["signal"], lang), "value": f"{v:.{dec}f} {u}", "norm": norm,
                                       "age_days": _num(r.get("age_days")),
                                       "freshness": i18n.reading_freshness(r.get("age_days"), lang),
                                       "dev": dev, "cls": "up" if chg is not None and abs(chg) >= 20 else "",
                                       "short": f"{chg:+.0f}%" if chg is not None else "", "_k": abs(chg or 0)})
    for p in rows:
        rows[p].sort(key=lambda r: -r.pop("_k"))
    ids = order + [p for p in TYPE_PARTS[asset_type] if p not in order]
    return [{"id": p, "name": i18n.part(p, lang), "desc": tr(f"pdesc.{p}", lang), "level": level.get(p, "low"),
             "num": order.index(p) + 1 if p in order else None, "readings": rows.get(p, [])} for p in ids]


# ------------------------------------------------------------------------------- static island library (VE-04)
# The three large island programs are served once as a static file (Streamlit static serving, like the bundled
# font) and cached by the browser; every rerun then sends only each island's data instead of ~11-37 KB of
# base64 code per island. The file is generated from the constants above, so they stay the single source:
#   cd app && python -m qorga.islands   (tests/test_ve04.py fails when the committed file is stale)
LIBRARY = {"machine": MACHINE_JS, "timeline": TIMELINE_JS, "fleet": FLEET_JS}
LIBRARY_URL = "app/static/qorga-islands.js"   # relative: resolves under Community Cloud's /~/+ base path too
LIBRARY_PATH = Path(__file__).resolve().parent.parent / "static" / "qorga-islands.js"


def library_version() -> str:
    return hashlib.sha1("".join(f"{n}\n{LIBRARY[n]}" for n in sorted(LIBRARY)).encode()).hexdigest()[:12]


def library_js() -> str:
    fns = "\n".join(f"L.{n}=function(R,$,D,K,FS,REDUCED){{\n{LIBRARY[n]}\n}};" for n in sorted(LIBRARY))
    return ("/* QORGA AI island library. Generated from app/qorga/islands.py (cd app && python -m qorga.islands); do not edit. */\n"
            "(function(){var L={v:" + json.dumps(library_version()) + "};\n" + fns + "\nwindow.QORGA_LIB=L;})();\n")


if __name__ == "__main__":
    LIBRARY_PATH.write_text(library_js(), encoding="utf-8")
    print(f"wrote {LIBRARY_PATH} ({len(library_js()) / 1024:.1f} KB, version {library_version()})")
