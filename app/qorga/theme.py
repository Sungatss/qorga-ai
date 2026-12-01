"""Design tokens, risk semantics, page CSS and chart theme — Premium White + Deep Black (dark).

Principles: paper surfaces, generous space, large light headlines with a grey continuation, cards for
secondary content, the rounded "plinth" reserved for the 3D object. Three colour jobs, never mixed:
risk (red / amber / neutral, always with a shape + label), data (teal / violet series), and action
(one grey-green family: primary buttons, selection, links, focus). The action colour never encodes risk.
Every risk state = colour + shape + text (+ number); low risk is neutral, never "safe".
Light (measured on white): ink 17.5:1, ink2 6.4:1, ink3 5.25:1 (>=4.59 on soft surfaces); action #2e4840 under
white text 9.9:1, action text #2e5a4b 7.8:1; status pair CVD ΔE 19.6; series #0086a3/#6a4ce2 pass the dataviz validator.
Deep black dark (production palette since UX-09, kept in the VE-01 release; measured on surface #111418, canvas
#08090b is higher in every case): ink 17.7:1, ink2 8.4:1, ink3 6.1:1, critical text 8.4:1, amber text 11.4:1,
input border 3.35:1; status pair CVD ΔE 12.1 (normal 18.0); series #2bb0c8/#9b82f5 pass the dataviz validator
(CVD ΔE 9.0, normal 18.1). Amber sits above the series lightness band: allowed for status (icon + label always).
Action on deep black (VE-01): primary #405a51 under #f4f7f5 text 7.0:1 with a 4.6:1 edge #668679, action text
#9fcbb8 10.3:1, selection inset #16241f.
Large display mode scales the type, control and chart-label tokens (no CSS zoom)."""
import streamlit as st

_WHITE = {
    "canvas": "#ffffff", "surface": "#ffffff", "mist": "#f5f7f8", "sunken": "#eef1f3", "hairline": "#e4e7eb",
    "border": "#d5dae0", "ink": "#121a24", "ink2": "#556070", "ink3": "#5a6472", "on_ink": "#ffffff",
    # action: one refined grey-green family (primary buttons, selection, links, focus); never a risk signal
    "accent": "#2e4840", "accent_text": "#2e5a4b", "accent_soft": "#e7efeb",
    "action_hover": "#253b34", "action_press": "#1d2f29", "action_edge": "#2e4840", "on_accent": "#ffffff",
    "series1": "#0086a3", "series2": "#6a4ce2", "norm": "#8a94a6", "grid": "#eef1f3", "axis": "#c9cfd6",
    "critical": "#d92d20", "critical_text": "#b42318", "critical_soft": "#fdecea", "critical_glyph": "#ffffff",
    "serious": "#f2a20c", "serious_text": "#8a4b00", "serious_soft": "#fdf3e1", "serious_glyph": "#121a24",
    "serious_edge": "#8a4b00",
    "low": "#8a94a6", "low_text": "#556070", "low_soft": "#f5f7f8",
    "seq": ["#f5f7f8", "#dcecf1", "#b6d9e3", "#8cc4d4"],
    "shadow": "0 1px 2px rgba(18,26,36,.04), 0 8px 28px rgba(18,26,36,.05)",
    "tip_shadow": "0 6px 24px rgba(18,26,36,.10)",
    # 3D materials: ceramic white body, cool greys for metal parts
    "mat": {"body": "#eef1f4", "metal": "#d9dee3", "dark": "#b9c1c9", "inner": "#c4ccd4", "base": "#d5dae0"},
    "shade": [0.78, 0.22], "contact": "rgba(18,26,36,.16)",
}
_DARK = {  # deep black (production since UX-09): three lightness steps (canvas < surface < mist) + hairlines, no glow
    "canvas": "#08090b", "surface": "#111418", "mist": "#171b20", "sunken": "#1d2228", "hairline": "#252b31",
    "border": "#5f6a75", "ink": "#f8fafc", "ink2": "#a6b0ba", "ink3": "#9ba5b0", "on_ink": "#08090b",
    # action (VE-01): the grey-green family, tuned for deep black; every other dark token is the production value
    "accent": "#405a51", "accent_text": "#9fcbb8", "accent_soft": "#16241f",
    "action_hover": "#4a675c", "action_press": "#374e46", "action_edge": "#668679", "on_accent": "#f4f7f5",
    "series1": "#2bb0c8", "series2": "#9b82f5", "norm": "#7c8792", "grid": "#1a1f25", "axis": "#343b43",
    "critical": "#f2564b", "critical_text": "#ff8f86", "critical_soft": "#2a1214", "critical_glyph": "#08090b",
    "serious": "#f2a20c", "serious_text": "#f7c35c", "serious_soft": "#29200f", "serious_glyph": "#08090b",
    "serious_edge": "#f2a20c",
    "low": "#7c8792", "low_text": "#a6b0ba", "low_soft": "#171b20",
    "seq": ["#171b20", "#0f3038", "#0f4652", "#0e5d6c"],
    # a 1px top highlight instead of a drop shadow (shadows disappear on black)
    "shadow": "inset 0 1px 0 rgba(255,255,255,.035)", "tip_shadow": "0 10px 32px rgba(0,0,0,.6)",
    # satin graphite and brushed steel, lighter than the plinth so silhouettes read on black
    "mat": {"body": "#5b6674", "metal": "#717d8b", "dark": "#3d4550", "inner": "#8793a0", "base": "#2b323a"},
    "shade": [0.64, 0.5], "contact": "rgba(0,0,0,.55)",
}
TOKENS = {"light": _WHITE, "dark": _DARK}

# Risk semantics (labels are translated in qorga.i18n; these RU labels remain for legacy modules)
BANDS = {
    "high": {"label": "Осмотреть сейчас", "short": "Осмотреть", "icon": "▲", "range": "оценка от 50%",
             "color": "critical", "text": "critical_text", "soft": "critical_soft", "glyph": "critical_glyph"},
    "medium": {"label": "Наблюдать", "short": "Наблюдать", "icon": "◆", "range": "оценка 20–50%",
               "color": "serious", "text": "serious_text", "soft": "serious_soft", "glyph": "serious_glyph"},
    "low": {"label": "Плановый режим", "short": "Плановый", "icon": "○", "range": "оценка ниже 20%",
            "color": "low", "text": "low_text", "soft": "low_soft", "glyph": "ink"},
}
PLOTLY_SYMBOL = {"high": "triangle-up", "medium": "diamond", "low": "circle-open"}
FONT = 'Onest,"Source Sans 3",system-ui,sans-serif'


def _state(key: str, default):
    try:
        return st.session_state.get(key, default)
    except Exception:  # outside a Streamlit run (tests, scripts)
        return default


def mode() -> str:
    return "dark" if _state("theme", "light") == "dark" else "light"


def big() -> bool:
    return bool(_state("big", False))


def t() -> dict:
    return TOKENS[mode()]


def band_color(band: str, role: str = "color") -> str:
    return t()[BANDS[band][role]]


def inject_css() -> None:
    k, dark, large = t(), mode() == "dark", big()
    scale = ("--t-hero: clamp(2.75rem, 4.4vw, 4.4rem); --t-page: clamp(2.7rem, 4vw, 3.7rem); --t-section: 2.05rem;"
             "--t-metric: clamp(5.5rem, 9vw, 8.75rem); --t-body: 1.3rem; --t-small: 1.15rem; --t-meta: 1.02rem;"
             "--t-fact: 1.4rem; --t-qid: 1.4rem; --t-qp: 2rem; --t-nav: 1.12rem; --t-btn: 1.18rem;"
             "--h-btn: 58px; --h-nav: 54px; --h-ctl: 54px; --hdr-pad: 21px; --hdr-gap: 2.75rem; --hdr-brand: 1.65rem; --hdr-nav: 1.2rem; --hdr-ctl: 1.1rem; --hdr-more-max: 11em; --pad-card: 36px; --w-page: min(92vw, 1840px); --s-9: 64px; --t-dev: 2rem; --t-stat: 3.3rem;"
             if large else
             "--t-hero: clamp(2.25rem, 3.5vw, 3.25rem); --t-page: clamp(2.3rem, 3.3vw, 2.9rem); --t-section: 1.625rem;"
             "--t-metric: clamp(4.5rem, 7.4vw, 6.5rem); --t-body: 1.0625rem; --t-small: .9375rem; --t-meta: .875rem;"
             "--t-fact: 1.125rem; --t-qid: 1.15rem; --t-qp: 1.6rem; --t-nav: .95rem; --t-btn: 1rem;"
             "--h-btn: 48px; --h-nav: 44px; --h-ctl: 48px; --hdr-pad: 22px; --hdr-gap: 2.5rem; --hdr-brand: 1.4rem; --hdr-nav: 1.0625rem; --hdr-ctl: 1rem; --hdr-more-max: 14em; --pad-card: 28px; --w-page: min(90vw, 1680px); --s-9: 56px; --t-dev: 1.65rem; --t-stat: 2.6rem;")
    mobile = ("--t-hero: 2.5rem; --t-page: 2.3rem; --t-section: 1.6rem; --t-metric: 4.75rem; --s-9: 64px; --pad-card: 24px;"
              "--t-body: 1.15rem; --t-small: 1.05rem;" if large else
              "--t-hero: 2.125rem; --t-page: 2rem; --t-section: 1.375rem; --t-metric: 4rem; --s-9: 56px; --pad-card: 24px;")
    st.html(f"""<style>
:root {{
  --q-paper:{k['canvas']}; --q-surface:{k['surface']}; --q-plate:{k['mist']}; --q-mist:{k['mist']}; --q-sunken:{k['sunken']};
  --q-hair:{k['hairline']}; --q-border:{k['border']}; --q-ink:{k['ink']}; --q-ink2:{k['ink2']}; --q-ink3:{k['ink3']};
  --q-on-ink:{k['on_ink']}; --q-accent:{k['accent']}; --q-accent-t:{k['accent_text']}; --q-accent-soft:{k['accent_soft']};
  --q-idle:{k['low']}; --q-crit:{k['critical']}; --q-crit-t:{k['critical_text']}; --q-crit-s:{k['critical_soft']};
  --q-ser:{k['serious']}; --q-ser-t:{k['serious_text']}; --q-ser-s:{k['serious_soft']}; --q-ser-e:{k['serious_edge']};
  --q-low-t:{k['low_text']}; --q-low-s:{k['low_soft']};
  --q-ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  {scale}
  --s-1:4px; --s-2:8px; --s-3:12px; --s-4:16px; --s-5:24px; --s-6:32px; --s-7:48px; --s-8:64px;
  --shadow-card: {k['shadow']};
  /* action family (VE-01): primary buttons, selection, links, focus. Never a risk signal. */
  --q-act:{k['accent']}; --q-act-h:{k['action_hover']}; --q-act-p:{k['action_press']}; --q-act-e:{k['action_edge']}; --q-on-act:{k['on_accent']};
  /* selection: filled grey-green pill on white, tinted pill with an edge on deep black */
  --q-sel-bg: {k['accent_soft'] if dark else k['accent']}; --q-sel-ink: {k['accent_text'] if dark else k['on_accent']};
  --q-sel-edge: {k['action_edge']};
  color-scheme: {'dark' if dark else 'light'};
}}
html, body, [data-testid="stAppViewContainer"] {{ font-feature-settings:"ss01" 0; }}
body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {{ background:var(--q-paper); }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding-top: 1rem; padding-bottom: 3rem; max-width: var(--w-page);
  padding-left: clamp(1rem, 2.5vw, 3rem); padding-right: clamp(1rem, 2.5vw, 3rem); }}
/* large mode reaches every control: Streamlit's own segmented/pill labels, date fields, slider labels, the fleet table (canvas grid) */
button[data-variant="segmented_control"] p, button[data-variant="pills"] p {{ font-size:var(--t-nav) !important; }}
[data-testid="stDateInput"] [role="spinbutton"], [data-testid="stDateInput"] [role="spinbutton"] + span {{ font-size:var(--t-small) !important; }}
/* slider value labels (leaf text nodes, no test ids in 1.67): readable colour + large-mode size */
[data-testid="stSlider"] p {{ font-size:var(--t-meta) !important; color:var(--q-ink2) !important; }}
[data-testid="stDataFrame"] {{ zoom:{1.2 if large else 1}; }}
/* active tab text: accent text token (the primary fill colour is 3.6:1 on the dark card) */
[role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] p {{ color:var(--q-accent-t) !important; }}
[data-testid="stHeader"] {{ display:none; }}
h1, h2, h3, h4, h5 {{ font-weight: 500; letter-spacing: -0.015em; color: var(--q-ink); }}
.q-num {{ font-variant-numeric: tabular-nums; }}
.stMarkdown p, .stMarkdown li {{ font-size: var(--t-body); line-height: 1.6; }}
[data-testid="stWidgetLabel"] p {{ font-size: var(--t-small) !important; }}
[data-baseweb="select"] div, [data-testid="stTextInput"] input, [data-testid="stDateInput"] input {{ font-size: var(--t-small) !important; }}
[data-testid="stCheckbox"] label p, [data-testid="stToggle"] label p {{ font-size: var(--t-small) !important; }}

/* ---------- top bar ---------- */
.q-brand {{ font-weight: 600; font-size: {'1.55rem' if large else '1.25rem'}; letter-spacing: .14em; color: var(--q-ink); white-space:nowrap; }}
[data-testid="stPageLink"] a {{ border-radius:999px; padding:.5rem .7rem; min-height:var(--h-nav); border:1px solid transparent; white-space:nowrap;
  transition-property:background-color, border-color; transition-duration:150ms; -webkit-tap-highlight-color:transparent; }}
[data-testid="stPageLink"] a p, [data-testid="stPageLink"] a span {{ font-size:var(--t-nav) !important; font-weight:500; color:var(--q-ink2); }}
[data-testid="stPageLink"] a[aria-current="page"] {{ background:var(--q-sel-bg); border-color:var(--q-sel-edge); }}
[data-testid="stPageLink"] a[aria-current="page"] p, [data-testid="stPageLink"] a[aria-current="page"] span {{ color:var(--q-sel-ink) !important; }}
[data-testid="stPageLink"] a:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:2px; }}
@media (hover: hover) {{ [data-testid="stPageLink"] a:not([aria-current="page"]):hover {{ background: var(--q-mist); }} }}
button[data-variant="segmented_control"] {{ min-height:calc(var(--h-nav) - 4px); padding:0 .85rem !important; font-size:var(--t-nav) !important; }}
button[data-variant="segmented_control"][aria-checked="true"], button[data-variant="pills"][aria-checked="true"],
button[data-variant="pills"][aria-pressed="true"], button[data-variant="pills"][aria-selected="true"] {{
  color:var(--q-sel-ink) !important; border-color: var(--q-sel-edge) !important; background: var(--q-sel-bg) !important; }}
[data-testid="stDateInput"] input {{ min-height:calc(var(--h-nav) - 4px); }}
/* visible keyboard focus on every control in the bar (Streamlit's own segmented buttons draw none) */
button[data-variant="segmented_control"]:focus-visible, button[data-variant="pills"]:focus-visible {{
  outline:2px solid var(--q-accent-t) !important; outline-offset:2px; position:relative; z-index:1; }}
[data-testid="stToggle"] label:has(input:focus-visible) {{ outline:2px solid var(--q-accent-t); outline-offset:4px; border-radius:999px; }}
[data-testid="stDateInput"] [role="spinbutton"]:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:1px; border-radius:4px; }}
div:has(> [data-testid="stElementContainer"] [data-testid="stPageLink"]):focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:4px; border-radius:28px; }}
.q-pref {{ display:inline-flex; align-items:center; gap:.45rem; min-height:calc(var(--h-nav) - 4px); padding:0 1rem; border-radius:999px;
  border:1px solid var(--q-border); color:var(--q-ink) !important; text-decoration:none !important; font-size:var(--t-nav); font-weight:500; white-space:nowrap;
  transition-property:background-color; transition-duration:150ms; -webkit-tap-highlight-color:transparent; }}
/* bar layout: brand + navigation left, data controls pushed right (they wrap to the right of a second row when narrow) */
.st-key-q_topbar > div:has(.st-key-q_ctl), .st-key-q_ctl {{ margin-left:auto; }}
.st-key-q_more button {{ padding:0 .75rem !important; }}
/* the two menus in the bar: "More" reads as a nav pill, "Display" as a preference pill */
.st-key-q_more button {{ border-radius:999px !important; min-height:var(--h-nav); padding:0 .9rem !important; border:1px solid transparent !important;
  color:var(--q-ink2) !important; background:transparent !important; }}
.st-key-q_more button p, .st-key-q_more button span {{ font-size:var(--t-nav) !important; font-weight:500; color:inherit !important; }}
.st-key-q_more button[data-testid="stBaseButton-primary"], .st-key-q_more button[kind="primary"] {{ background:var(--q-sel-bg) !important; color:var(--q-sel-ink) !important; border-color:var(--q-sel-edge) !important; }}
@media (hover: hover) {{ .st-key-q_more button:not([kind="primary"]):hover {{ background:var(--q-mist) !important; }} }}
.st-key-q_display button {{ border-radius:999px !important; min-height:calc(var(--h-nav) - 4px); border:1px solid var(--q-border) !important;
  color:var(--q-ink) !important; background:var(--q-surface) !important; padding:0 1rem !important; }}
.st-key-q_display button p {{ font-size:var(--t-nav) !important; font-weight:500; }}
@media (hover: hover) {{ .st-key-q_display button:hover {{ background:var(--q-mist) !important; }} }}
/* one solid focus ring everywhere (Streamlit's translucent glow is too faint on deep black) */
.st-key-q_more button:focus-visible, .st-key-q_display button:focus-visible, [data-testid="stDateInput"] button:focus-visible,
[data-testid="stSkipLink"]:focus-visible, a[href="#main"]:focus-visible {{ outline:2px solid var(--q-accent-t) !important; outline-offset:2px; box-shadow:none !important; }}
[data-testid="stPopoverBody"] {{ padding:var(--s-4) !important; min-width:18rem; overscroll-behavior:contain; }}
[data-testid="stPopoverBody"] [data-testid="stPageLink"] a {{ width:100%; justify-content:flex-start; }}
.q-menu-desc {{ font-size:var(--t-meta); color:var(--q-ink3); margin:-.35rem 0 .45rem 2.75rem; line-height:1.4; }}
.q-pref .ic {{ font-family:"Material Symbols Rounded"; font-size:20px; line-height:1; color:var(--q-ink2); }}
.q-pref:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:2px; }}
@media (hover: hover) {{ .q-pref:hover {{ background:var(--q-mist); }} }}

/* ---------- header (VE-04): one calm row, 92 px (large 104 px), unified 48 px controls (large 56 px), groups spaced,
   a full-width 1 px neutral divider. The divider is drawn by the bar itself (::after, 100vw), not by Streamlit chrome. */
.block-container, [data-testid="stMainBlockContainer"] {{ padding-top:0 !important; }}
.st-key-q_topbar {{ position:relative; align-items:center !important; column-gap:var(--hdr-gap) !important; row-gap:10px !important;
  padding:var(--hdr-pad) 0; margin-bottom:var(--s-3); }}
.st-key-q_topbar::after {{ content:""; position:absolute; left:50%; bottom:0; width:100vw; height:1px; transform:translateX(-50%);
  background:var(--q-hair); pointer-events:none; }}
[data-testid="stMain"] {{ overflow-x:clip; }}  /* the full-bleed divider never creates a horizontal scrollbar */
/* the page CSS is always the first (zero-height) element: cancel its 1rem flex gap so the bar starts at the top edge */
[data-testid="stLayoutWrapper"]:has(> .st-key-q_topbar) {{ margin-top:-1rem; }}
.st-key-q_topbar .q-brand {{ font-size:var(--hdr-brand); line-height:1; letter-spacing:.14em; }}
.st-key-q_nav {{ gap:6px !important; align-items:center !important; }}
.st-key-q_topbar [data-testid="stPageLink"] a {{ min-height:var(--h-ctl); padding:0 .95rem; display:inline-flex; align-items:center; }}
.st-key-q_topbar [data-testid="stPageLink"] a :is(p, span), .st-key-q_topbar [data-testid="stPageLink"] [data-testid="stIconMaterial"] {{ font-size:var(--hdr-nav) !important; }}
.st-key-q_topbar .st-key-q_more button {{ min-height:var(--h-ctl) !important; padding:0 .95rem !important; }}
.st-key-q_topbar .st-key-q_more button :is(p, span) {{ font-size:var(--hdr-nav) !important; }}
/* an open advanced page names itself in the menu button; very long names are shortened (full name stays in the DOM) */
.st-key-q_topbar .st-key-q_more button [data-testid="stMarkdownContainer"] {{ max-width:var(--hdr-more-max); overflow:hidden; }}
.st-key-q_topbar .st-key-q_more button p {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.st-key-q_ctl {{ gap:10px !important; align-items:center !important; }}
.st-key-q_topbar button[data-variant="segmented_control"] {{ min-height:var(--h-ctl) !important; padding:0 1rem !important; }}
.st-key-q_topbar button[data-variant="segmented_control"] p {{ font-size:var(--hdr-ctl) !important; }}
.st-key-q_topbar [data-testid="stDateInput"] input {{ min-height:var(--h-ctl); height:var(--h-ctl); }}
.st-key-q_topbar [data-testid="stDateInput"] [role="spinbutton"], .st-key-q_topbar [data-testid="stDateInput"] [role="spinbutton"] + span {{ font-size:var(--hdr-ctl) !important; }}
/* the date field matches the other bar controls: pill, card surface, same neutral border */
.st-key-q_topbar [data-testid="stDateInput"] div {{ border-radius:999px; background-color:var(--q-surface) !important; }}
.st-key-q_topbar .st-key-q_display button {{ min-height:var(--h-ctl) !important; padding:0 1.1rem !important; }}
.st-key-q_topbar .st-key-q_display button :is(p, span) {{ font-size:var(--hdr-ctl) !important; }}

/* ---------- UX-14: logo, Control Panel, sidebar layout, footer, risk disclaimer ---------- */
.q-logo {{ display:inline-flex; align-items:center; gap:.6rem; color:var(--q-ink); text-decoration:none !important; }}
.q-logo-mark {{ height:calc(var(--hdr-brand) * 1.55); width:auto; display:block; flex:none; }}
.q-wordmark {{ font-weight:600; font-size:var(--hdr-brand); letter-spacing:.14em; line-height:1; color:var(--q-ink); }}
.q-field {{ font-size:var(--t-small); color:var(--q-ink2); margin:.35rem 0 .3rem; }}
.q-themesw {{ display:flex; gap:6px; flex-wrap:wrap; }}
.q-chip {{ display:inline-flex; align-items:center; gap:.45rem; min-height:calc(var(--h-nav) - 4px); padding:0 1rem; border-radius:999px;
  font-size:var(--t-nav); font-weight:500; white-space:nowrap; border:1px solid var(--q-sel-edge); background:var(--q-sel-bg); color:var(--q-sel-ink); }}
.q-chip .ic {{ font-family:"Material Symbols Rounded"; font-size:20px; line-height:1; }}
.q-disc {{ color:var(--q-ink2) !important; }}
/* UX-14.2 sidebar (owner test: too narrow, cramped, collapse hard to find). Width 312 px (Large 344) from
   set_page_config; one 14 px gutter (Streamlit's own 10 px + ours stacked to ~42 px before, leaving a 215 px column);
   rows 48 px (Large 54), labels 17 px, icons 21 px. Groups: header (logo + framed collapse button, hairline),
   main, advanced, controls (source, date, Control Panel), footer (legal). The column scrolls on short screens; the
   collapse button sits in the column's first row (Streamlit's own button, restyled), the expand button is a framed
   "Menu" pill at top left of the page. --q-ctl-edge = ink3 mixed into the surface: 3.4:1 light, 4.6:1 deep black. */
:root {{ --q-ctl-edge: color-mix(in srgb, var(--q-ink3) 76%, var(--q-surface)); --q-side-pad: 14px; }}
[data-testid="stSidebar"] {{ background:var(--q-surface) !important; border-right:1px solid var(--q-hair); color:var(--q-ink); }}
/* collapsed: Streamlit only slides the column off screen, so its 22 controls stayed in the Tab order (invisible stops before
   the "Menu" button). Hidden once the 0.3 s slide ends; shown at once when it opens. islands.sidebar_labels also marks
   the closed column inert (some Streamlit parts set their own visibility, so CSS alone left tab stops behind). */
[data-testid="stSidebar"][data-collapsed="true"] {{ visibility:hidden; transition:transform .3s, min-width .3s, max-width .3s, visibility 0s linear .3s !important; }}
[data-testid="stSidebar"][data-collapsed="false"] {{ visibility:visible; }}
[data-testid="stSidebarContent"] {{ display:flex; flex-direction:column; color:var(--q-ink); padding:0 !important; overscroll-behavior:contain;
  scrollbar-gutter:auto !important; }}   /* Streamlit reserves "stable both-edges": ~10 px lost on each side */
/* tablets and phones: a drawer over the page (Streamlit squeezed the page to 456 px at 768 px), closed after a page tap */
@media (max-width: 1023.98px) {{ [data-testid="stSidebar"] {{ position:fixed !important; top:0; left:0; bottom:0; height:100dvh !important;
  z-index:999990; box-shadow:{k['tip_shadow']}; }} }}
[data-testid="stSidebarUserContent"] {{ flex:1 0 auto; display:flex; flex-direction:column; padding:16px var(--q-side-pad) 18px !important; }}
[data-testid="stSidebarUserContent"] > div {{ flex:1 0 auto; display:flex; flex-direction:column; }}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]:has(> div > .st-key-q_side_bottom),
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]:has(> .st-key-q_side_bottom) {{ flex:1 0 auto; gap:0 !important; }}
[data-testid="stSidebarUserContent"] div:has(> .st-key-q_side_bottom), .st-key-q_side_bottom {{ margin-top:auto; }}
/* collapse: Streamlit's button (it owns the open/closed state, keyboard and touch), framed and always shown */
/* pinned: height 0, sticky in the sidebar's scroll box, so the button stays on screen when a short window scrolls the column */
[data-testid="stSidebarHeader"] {{ position:sticky !important; top:0; z-index:3; height:0 !important; min-height:0 !important; padding:0 !important;
  margin:0 !important; overflow:visible !important; display:flex !important; justify-content:flex-end; align-items:flex-start !important; }}
[data-testid="stSidebarCollapseButton"] {{ margin:{'19px' if large else '18px'} var(--q-side-pad) 0 0; }}
[data-testid="stSidebarHeader"] [data-testid="stLogoSpacer"] {{ display:none !important; }}
[data-collapsed="false"] :is([data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] *) {{ visibility:visible !important; opacity:1 !important; }}
[data-testid="stSidebarCollapseButton"] button {{ width:{'50px' if large else '46px'}; height:{'50px' if large else '46px'}; min-height:0 !important;
  padding:0 !important; border-radius:12px;
  border:1px solid var(--q-ctl-edge) !important; background:var(--q-surface) !important; color:var(--q-ink) !important;
  display:inline-flex; align-items:center; justify-content:center; transition:background-color .15s ease; }}
@media (hover: hover) {{ :is([data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"]):hover {{ background:var(--q-mist) !important; }} }}
:is([data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"]):active {{ background:var(--q-sunken) !important; }}
:is([data-testid="stSidebarCollapseButton"], [data-testid="stExpandSidebarButton"]) [data-testid="stIconMaterial"] {{ font-size:0 !important; line-height:0; color:var(--q-ink) !important; }}
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before {{ content:"left_panel_close"; font-size:{'24px' if large else '22px'}; line-height:1; }}
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {{ content:"left_panel_open"; font-size:{'24px' if large else '22px'}; line-height:1; }}
[data-testid="stExpandSidebarButton"]::after {{ font-size:max(1rem, var(--t-nav)) !important; font-weight:600 !important; }}
:is([data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"]):focus-visible {{ outline:2px solid var(--q-accent-t) !important; outline-offset:2px; }}
.q-side-brand {{ padding:4px 64px 16px 4px; border-bottom:1px solid var(--q-hair); margin-bottom:4px; min-height:{'70px' if large else '66px'}; display:flex; align-items:center; }}
.q-side-h {{ font-size:var(--t-meta); font-weight:600; color:var(--q-ink3); margin:20px 14px 6px; letter-spacing:0; }}
.st-key-q_side {{ gap:2px !important; }}
.st-key-q_side [data-testid="stPageLink"] a {{ width:100%; min-height:{'54px' if large else '48px'}; padding:0 14px; gap:12px; border-radius:10px; justify-content:flex-start;
  border:1px solid transparent; }}
.st-key-q_side [data-testid="stPageLink"] a :is(p, span) {{ font-size:{'1.2rem' if large else '1.0625rem'} !important; font-weight:500; color:var(--q-ink2); }}
.st-key-q_side [data-testid="stPageLink"] a p {{ white-space:normal !important; overflow:visible !important; text-overflow:clip !important; line-height:1.25; padding:6px 0; }}
.st-key-q_side [data-testid="stPageLink"] a [data-testid="stMarkdownContainer"] {{ overflow:visible !important; }}
.st-key-q_side [data-testid="stPageLink"] a > span:has(> [data-testid="stIconMaterial"]) {{ flex:0 0 auto; min-width:{'26px' if large else '24px'}; justify-content:center; }}
.st-key-q_side [data-testid="stPageLink"] [data-testid="stIconMaterial"] {{ font-size:{'23px' if large else '21px'} !important; width:1.15em; text-align:center; color:var(--q-ink3) !important; }}
@media (hover: hover) {{ .st-key-q_side [data-testid="stPageLink"] a:hover {{ background:var(--q-mist); }} }}
.st-key-q_side_bottom {{ padding-top:14px; margin-top:16px; border-top:1px solid var(--q-hair); gap:10px !important; }}
.st-key-q_side_bottom .q-side-h {{ margin-top:0; }}
.st-key-q_side_bottom [data-testid="stDateInput"] div {{ border-radius:999px; background-color:var(--q-surface) !important; }}
.st-key-q_side_bottom [data-testid="stDateInput"] [role="spinbutton"] {{ font-size:var(--t-nav) !important; color:var(--q-ink) !important; }}
.st-key-q_side_bottom [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]), .st-key-q_side_bottom [data-testid="stButtonGroup"] {{ width:100% !important; }}
.st-key-q_side_bottom [data-testid="stButtonGroup"] [role="radiogroup"] {{ display:flex !important; flex-wrap:nowrap !important; width:100% !important; max-width:none !important; }}
.st-key-q_side_bottom button[data-variant="segmented_control"] {{ min-height:{'50px' if large else '44px'}; flex:1 1 auto; min-width:0; padding:0 .5rem !important; }}
.st-key-q_side_bottom button[data-variant="segmented_control"] p {{ font-size:var(--t-nav) !important; white-space:nowrap; }}
.st-key-q_panel_side details {{ background:var(--q-surface) !important; border:1px solid var(--q-ctl-edge) !important; border-radius:12px !important; }}
.st-key-q_panel_side summary {{ min-height:{'54px' if large else '48px'} !important; padding:0 14px !important; gap:12px; }}
.st-key-q_panel_side summary p {{ font-size:{'1.2rem' if large else '1.0625rem'} !important; font-weight:500; color:var(--q-ink) !important; white-space:nowrap; }}
.st-key-q_panel_side summary [data-testid="stIconMaterial"] {{ font-size:{'23px' if large else '21px'} !important; color:var(--q-ink2) !important; }}
.st-key-q_side_legal {{ flex-wrap:wrap !important; gap:2px 4px !important; margin-top:6px; padding-top:10px; border-top:1px solid var(--q-hair); }}
.st-key-q_side_legal [data-testid="stPageLink"] a {{ min-height:36px; padding:0 .5rem; }}
.st-key-q_side_legal [data-testid="stPageLink"] a :is(p, span) {{ font-size:var(--t-meta) !important; color:var(--q-ink2) !important; }}
@media (prefers-reduced-motion: reduce) {{ [data-testid="stSidebar"], [data-testid="stSidebar"] * {{ transition:none !important; animation:none !important; }} }}
/* Streamlit tooltips (help icons): the theme's card, not a near-black layer */
[data-testid="stTooltipContent"], [data-baseweb="tooltip"] [role="tooltip"], [data-baseweb="tooltip"] > div {{ background:var(--q-surface) !important;
  color:var(--q-ink) !important; border:1px solid var(--q-hair); border-radius:10px !important; box-shadow:var(--shadow-card); }}
[data-testid="stTooltipContent"] * {{ color:var(--q-ink) !important; }}

/* footer: compact, readable, separated by the same hairline as the header */
.st-key-q_footer {{ margin-top:var(--s-8); padding-top:var(--s-5); border-top:1px solid var(--q-hair); gap:.4rem !important; }}
.q-foot-h {{ font-size:var(--t-small); font-weight:600; color:var(--q-ink); margin:0 0 .2rem; }}
.st-key-q_footer p {{ font-size:var(--t-meta); line-height:1.55; color:var(--q-ink2); margin:0 0 .35rem; max-width:62rem; }}
.st-key-q_footer p b {{ color:var(--q-ink); font-weight:600; }}
.q-foot-src .dot {{ width:.55rem; height:.55rem; border-radius:50%; display:inline-block; margin-right:.4rem; background:var(--q-ink2); vertical-align:1px; }}
.q-foot-src .dot.backtest {{ background:var(--q-ser); box-shadow:0 0 0 1px var(--q-ser-e); }}
.st-key-q_footlinks {{ flex-wrap:wrap !important; gap:4px 6px !important; }}
.st-key-q_footlinks [data-testid="stPageLink"] a {{ min-height:40px; padding:0 .7rem; }}
.st-key-q_footlinks [data-testid="stPageLink"] a :is(p, span) {{ font-size:var(--t-meta) !important; color:var(--q-accent-t) !important; }}
p.q-foot-small {{ color:var(--q-ink3) !important; }}
.q-legal code {{ font-size:.92em; background:var(--q-mist); padding:.05rem .3rem; border-radius:6px; }}
.q-legal ul {{ margin-left:1.2rem; }} .q-legal li {{ color:var(--q-ink2); font-size:var(--t-body); line-height:1.6; margin-bottom:.3rem; }}

/* ---------- buttons: primary / secondary / tertiary ---------- */
[data-testid^="stBaseButton-"] {{ min-height:var(--h-btn); padding:0 1.35rem !important; font-weight:500 !important; font-size:var(--t-btn) !important;
  transition-property:transform, background-color, border-color; transition-duration:150ms; transition-timing-function:ease-out;
  -webkit-tap-highlight-color:transparent; }}
[data-testid^="stBaseButton-"] p {{ font-size:var(--t-btn) !important; }}
[data-testid^="stBaseButton-"]:not(:disabled):active {{ transform:scale(0.96); }}
[data-testid="stBaseButton-primary"] {{ background:var(--q-act) !important; color:var(--q-on-act) !important; border:1px solid var(--q-act-e) !important;
  box-shadow:0 1px 2px rgba(0,0,0,.08); }}
[data-testid="stBaseButton-primary"] :is(p, span) {{ color:inherit !important; }}
@media (hover: hover) {{ [data-testid="stBaseButton-primary"]:not(:disabled):hover {{ background:var(--q-act-h) !important; }} }}
[data-testid="stBaseButton-primary"]:not(:disabled):active {{ background:var(--q-act-p) !important; }}
[data-testid="stBaseButton-secondary"] {{ border:1px solid var(--q-border) !important; color:var(--q-ink) !important; background:var(--q-surface) !important; }}
@media (hover: hover) {{ [data-testid="stBaseButton-secondary"]:not(:disabled):hover {{ background:var(--q-mist) !important; border-color:var(--q-ink3) !important; }} }}
[data-testid="stBaseButton-secondary"]:not(:disabled):active {{ background:var(--q-sunken) !important; }}
[data-testid="stBaseButton-tertiary"] {{ min-height:var(--h-nav); padding:0 .5rem !important; color:var(--q-accent-t) !important; }}
@media (hover: hover) {{ [data-testid="stBaseButton-tertiary"]:not(:disabled):hover {{ background:var(--q-mist) !important; }} }}
[data-testid^="stBaseButton-"]:disabled {{ background:var(--q-sunken) !important; color:var(--q-ink3) !important; border-color:var(--q-hair) !important;
  box-shadow:none; cursor:not-allowed; }}
[data-testid^="stBaseButton-"]:disabled :is(p, span) {{ color:inherit !important; }}
[data-testid^="stBaseButton-"]:focus-visible {{ outline:2px solid var(--q-accent-t) !important; outline-offset:2px; }}

/* ---------- tabs and disclosures ---------- */
[data-baseweb="tab"] {{ min-height:var(--h-btn); }}
[data-baseweb="tab"] p, [role="tab"] p {{ font-size:var(--t-btn) !important; font-weight:500; }}
[data-testid="stExpander"] details {{ border:1px solid var(--q-hair) !important; border-radius:16px !important; background:var(--q-surface); }}
[data-testid="stExpander"] summary {{ min-height:calc(var(--h-btn) + 8px); padding:0 1.1rem !important; }}
[data-testid="stExpander"] summary p {{ font-size:var(--t-btn) !important; font-weight:500; }}
[data-testid="stExpander"] summary {{ border-radius:16px; transition-property:background-color; transition-duration:150ms; }}
@media (hover: hover) {{ [data-testid="stExpander"] summary:hover {{ background:var(--q-mist); }} }}
[data-testid="stExpander"] summary:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:2px; }}

/* ---------- source line ---------- */
.q-source {{ display:grid; grid-template-columns:auto 1fr; gap:.15rem .6rem; align-items:baseline; font-size:var(--t-small); color:var(--q-ink3); margin:.4rem 0 .2rem; }}
.q-source b {{ font-weight:500; color:var(--q-ink); }}
.q-source .dot {{ width:.6rem; height:.6rem; border-radius:50%; background:var(--q-ink2); display:inline-block; }}
.q-source.backtest .dot {{ background:var(--q-ser); box-shadow:0 0 0 1px var(--q-ser-e); }}
.q-source .txt {{ display:flex; flex-wrap:wrap; gap:.1rem .6rem; }}

/* ---------- typography roles ---------- */
.q-statement {{ font-size:var(--t-hero); line-height:1.04; font-weight:300; letter-spacing:-0.035em; color:var(--q-ink);
  margin:var(--s-6) 0 var(--s-4); max-width:15.5em; text-wrap:balance; }}
.q-statement span {{ color:var(--q-ink3); }}
.q-page {{ font-size:var(--t-page); line-height:1.04; font-weight:400; letter-spacing:-0.035em; color:var(--q-ink); margin:var(--s-5) 0 var(--s-2); text-wrap:balance; }}
.q-page span {{ color:var(--q-ink3); }}
.q-lede {{ font-size:var(--t-body); line-height:1.55; color:var(--q-ink2); max-width:40rem; }}
.q-title {{ font-size:var(--t-page); font-weight:300; letter-spacing:-0.03em; color:var(--q-ink); margin:var(--s-5) 0 var(--s-2); line-height:1.1; text-wrap:balance; }}
.q-lead {{ color:var(--q-ink2); font-size:var(--t-body); max-width:46rem; line-height:1.55; }}
.q-section {{ font-size:var(--t-section); font-weight:550; letter-spacing:-0.022em; color:var(--q-ink); margin:0 0 var(--s-1); line-height:1.2;
  display:flex; align-items:center; gap:.65rem; }}
/* section role marker: the same icon names the same role on every page (risk, evidence, diagnosis, action, ...) */
.q-section[data-ic]::before, .q-subhead[data-ic]::before {{ content:attr(data-ic); content:attr(data-ic) / ""; font-family:"Material Symbols Rounded"; font-weight:400; font-size:.8em; line-height:1; letter-spacing:0;
  width:1.7em; height:1.7em; flex:none; display:inline-flex; align-items:center; justify-content:center; border-radius:10px;
  background:var(--q-mist); color:var(--q-ink2); font-variation-settings:"FILL" 0, "wght" 400; }}
.q-section-sub {{ font-size:var(--t-small); color:var(--q-ink3); margin:0 0 var(--s-4); max-width:40rem; line-height:1.5; }}
.q-gap {{ height:var(--s-9); }}
/* prediction replay controls: the day slider takes the free width; on phones the row wraps */
.st-key-tm_controls {{ margin-top:var(--s-4); }}
.st-key-tm_controls > div:has([data-testid="stSlider"]) {{ flex:1 1 14rem !important; min-width:12rem; padding:0 var(--s-3); }}
.q-subhead {{ font-size:calc(var(--t-section) * .8); font-weight:550; letter-spacing:-0.015em; color:var(--q-ink); margin:0 0 var(--s-3); line-height:1.25;
  display:flex; align-items:center; gap:.6rem; }}
.q-subhead b {{ font-weight:600; }}
.q-plateline {{ font-size:var(--t-small); color:var(--q-ink2); line-height:1.5; margin-top:var(--s-1); }}
/* methodology: one readable column, headings + text, no cards */
.q-doc {{ max-width:46rem; }}
.q-doc-h {{ font-size:calc(var(--t-section) * .85); font-weight:500; letter-spacing:-0.02em; color:var(--q-ink); margin:var(--s-7) 0 var(--s-3); padding:0; line-height:1.25; }}
.q-doc p, .q-doc li {{ font-size:var(--t-body); color:var(--q-ink2); line-height:1.6; margin:0 0 var(--s-3); }}
.q-doc ul {{ margin:0 0 var(--s-3) 1.2rem; padding:0; }}
.q-doc b {{ color:var(--q-ink); font-weight:600; }}
.st-key-q_rowlinks {{ display:none !important; }}  /* hidden in-app targets of the queue rows (islands.row_links) */
.q-perf {{ width:100%; border-collapse:collapse; margin:var(--s-3) 0 var(--s-2); font-size:var(--t-body); }}
.q-perf th, .q-perf td {{ padding:.55rem .4rem; border-bottom:1px solid var(--q-hair); text-align:left; vertical-align:baseline; }}
.q-perf thead th {{ font-size:var(--t-meta); color:var(--q-ink3); font-weight:500; }}
.q-perf tbody th {{ font-weight:400; color:var(--q-ink2); }}
.q-perf td {{ font-variant-numeric:tabular-nums; white-space:nowrap; text-align:right; color:var(--q-ink); }}
.q-perf td:first-of-type {{ font-weight:600; }}
.q-perf thead th:not(:first-child) {{ text-align:right; }}
@media (max-width: 760px) {{ .q-perf {{ font-size:var(--t-meta); }} .q-perf td {{ white-space:normal; }} .q-perf th, .q-perf td {{ padding:.45rem .25rem; }} }}
.q-sum {{ margin:0 0 var(--s-3) 1.1rem; padding:0; }}
.q-sum li {{ font-size:var(--t-body); color:var(--q-ink2); line-height:1.55; margin:0 0 .35rem; }}
.q-sec {{ margin-top:var(--s-5); }}
/* the inspection actions are their own section: a hairline separates "what we see" from "what to do" */
.q-act-sec {{ margin-top:var(--s-5) !important; padding-top:var(--s-4); border-top:1px solid var(--q-hair); }}
.q-fault .q-na {{ display:block; font-size:var(--t-meta); color:var(--q-ink3); font-weight:400; }}

/* ---------- primary metric ---------- */
.q-metric {{ display:flex; align-items:flex-end; gap:var(--s-5); flex-wrap:wrap; margin-top:var(--s-5); }}
.q-metric .big {{ font-size:var(--t-metric); line-height:.86; font-weight:250; letter-spacing:-0.05em; font-variant-numeric:tabular-nums; color:var(--q-ink); }}
.q-metric .side {{ padding-bottom:.55rem; display:flex; flex-direction:column; gap:.45rem; flex:1 1 13rem; min-width:0; }}  /* UX-14: wraps its text, never drops below the number */
.q-metric .cap {{ font-size:var(--t-small); color:var(--q-ink2); line-height:1.35; }}
.q-metric .cap b {{ color:var(--q-ink); font-weight:600; }}
.q-facts {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(10rem, 1fr)); gap:var(--s-4) var(--s-6); margin-top:var(--s-5); }}
.q-fact .l {{ font-size:var(--t-meta); color:var(--q-ink3); }}
.q-fact .v {{ font-size:var(--t-fact); color:var(--q-ink); margin-top:2px; }}

/* ---------- risk tag (shape + label + colour) ---------- */
.q-tag {{ display:inline-flex; align-items:center; gap:.4rem; font-size:var(--t-small); font-weight:500; padding:.32rem .8rem;
  border-radius:999px; white-space:nowrap; border:1px solid transparent; width:fit-content; }}
.q-tag.high {{ background:var(--q-crit-s); color:var(--q-crit-t); border-color:var(--q-crit); }}
.q-tag.medium {{ background:var(--q-ser-s); color:var(--q-ser-t); border-color:var(--q-ser-e); }}
.q-tag.low {{ background:var(--q-surface); color:var(--q-low-t); border-color:var(--q-border); }}

/* ---------- surfaces: card (secondary), plinth (object), callout ---------- */
/* st.container(border=True) whose first element is a section heading = secondary card */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"]:first-child .q-section) {{
  border:1px solid var(--q-hair) !important; border-radius:20px !important; padding:var(--pad-card) !important;
  box-shadow:var(--shadow-card); background:var(--q-surface); }}
.q-card {{ background:var(--q-surface); border:1px solid var(--q-hair); border-radius:20px; padding:var(--pad-card); box-shadow:var(--shadow-card); }}
.q-plate {{ background:var(--q-surface); border:1px solid var(--q-hair); border-radius:20px; padding:var(--s-5) var(--s-6); box-shadow:var(--shadow-card); }}
.q-plate-title {{ font-size:var(--t-fact); font-weight:500; color:var(--q-ink); margin:0 0 .7rem; }}
.q-caption {{ font-size:var(--t-meta); color:var(--q-ink3); line-height:1.5; margin-top:.6rem; }}
.q-callout {{ display:flex; gap:.8rem; align-items:flex-start; padding:.95rem 1.15rem; font-size:var(--t-small); line-height:1.55; color:var(--q-ink2);
  background:var(--q-mist); border-radius:14px; border:1px solid var(--q-hair); }}
.q-callout .ic {{ font-family:"Material Symbols Rounded"; font-size:22px; line-height:1; color:var(--q-ink3); flex:none;
  font-variation-settings:"FILL" 0, "wght" 400; }}
.q-callout b {{ color:var(--q-ink); font-weight:600; }}
.q-callout.warn {{ background:var(--q-ser-s); border-color:transparent; }} .q-callout.warn .ic {{ color:var(--q-ser-t); }}
.q-callout.reveal {{ background:var(--q-accent-soft); border-color:transparent; }} .q-callout.reveal .ic {{ color:var(--q-accent-t); }}
.q-callout.check {{ background:var(--q-surface); border-color:var(--q-hair); box-shadow:var(--shadow-card); padding:var(--s-5) var(--s-6); border-radius:20px; }}
.q-callout.check .ic {{ color:var(--q-ink2); font-size:26px; }}

/* ---------- inspection queue ---------- */
.q-qrow {{ position:relative; display:grid; grid-template-columns:2.2rem 1fr auto; gap:.2rem 1rem; padding:.8rem .6rem;
  align-items:start; text-decoration:none !important; color:inherit; border-radius:12px; transition-property:background-color; transition-duration:150ms;
  -webkit-tap-highlight-color:transparent; }}
/* straight hairline between rows (a border on a rounded row would curve at its ends) */
.q-qrow::after {{ content:""; position:absolute; left:.6rem; right:.6rem; bottom:0; height:1px; background:var(--q-hair); }}
.q-qrow:last-child::after, .q-qrow:has(+ .q-qsep)::after {{ display:none; }}
@media (hover: hover) {{ a.q-qrow:hover {{ background:var(--q-mist); }} }}
a.q-qrow:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:-2px; }}
.q-qrow.sel {{ background:var(--q-accent-soft); }}
.q-qrow .n {{ color:var(--q-ink3); font-variant-numeric:tabular-nums; font-size:var(--t-small); padding-top:.25rem; text-align:right; }}
.q-qrow .id {{ font-weight:600; color:var(--q-ink); font-size:var(--t-qid); letter-spacing:-0.01em; }}
.q-qrow .where {{ color:var(--q-ink3); font-size:var(--t-small); margin-left:.5rem; }}
.q-qrow .why {{ color:var(--q-ink2); font-size:var(--t-small); line-height:1.45; margin-top:.3rem; }}
.q-qrow .p {{ font-size:var(--t-qp); font-weight:300; letter-spacing:-0.03em; font-variant-numeric:tabular-nums; color:var(--q-ink); text-align:right; line-height:1.05; }}
.q-qrow.low .p {{ font-size:calc(var(--t-qp) * .66); color:var(--q-ink2); }}
.q-qrow .mark, .q-mk {{ display:inline-block; width:.72rem; height:.72rem; margin-right:.55rem; transform:translateY(-1px); }}
.q-qrow.high .mark, .q-mk.high {{ background:var(--q-crit); clip-path:polygon(50% 0,100% 100%,0 100%); }}
.q-qrow.medium .mark, .q-mk.medium {{ background:var(--q-ser); clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%); }}
.q-qrow.low .mark, .q-mk.low {{ border:1.5px solid var(--q-idle); border-radius:50%; }}
.q-qsep {{ font-size:var(--t-meta); color:var(--q-ink3); padding:.9rem .6rem .5rem; border-bottom:1px solid var(--q-hair); }}

/* ---------- reading -> deviation -> risk -> inspection (visual explanation) ---------- */
.q-flow {{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:0; margin:0; padding:0; list-style:none; }}
.q-flow li {{ position:relative; padding:var(--s-2) var(--s-5) var(--s-2) 0; display:flex; flex-direction:column; gap:.35rem; min-width:0; }}
.q-flow li + li {{ padding-left:var(--s-6); }}
.q-flow li + li::before {{ content:"arrow_forward"; font-family:"Material Symbols Rounded"; position:absolute; left:2px; top:calc(var(--s-2) + 1.9rem);
  font-size:22px; color:var(--q-ink3); }}
.q-flow .k {{ font-size:var(--t-meta); color:var(--q-ink3); display:flex; align-items:center; gap:.4rem; }}
.q-flow .k .ic {{ font-family:"Material Symbols Rounded"; font-size:20px; color:var(--q-ink2); }}
.q-flow .v {{ font-size:calc(var(--t-dev) * 1.1); font-weight:300; letter-spacing:-0.03em; line-height:1.05; color:var(--q-ink); font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }}
.q-flow .v.txt {{ font-size:var(--t-fact); font-weight:500; letter-spacing:-0.01em; line-height:1.25; }}
.q-flow .s {{ font-size:var(--t-small); color:var(--q-ink2); line-height:1.4; }}
.q-flow .q-tag {{ white-space:normal; }}

/* ---------- evidence + other shared pieces ---------- */
.q-risk {{ font-size:3.4rem; font-weight:250; line-height:1; letter-spacing:-0.04em; font-variant-numeric:tabular-nums; color:var(--q-ink); }}
.q-note {{ color:var(--q-ink3); font-size:var(--t-meta); line-height:1.5; }}
.q-dev {{ display:grid; grid-template-columns: minmax(10rem,1.2fr) 2fr minmax(6.5rem,auto); gap:.4rem 1.2rem; align-items:center;
  padding:1rem 0; border-bottom:1px solid var(--q-hair); }}
.q-dev:last-child {{ border-bottom:none; padding-bottom:0; }} .q-dev:first-child {{ padding-top:0; }}
.q-dev .nm {{ color:var(--q-ink); font-weight:500; font-size:var(--t-body); }}
.q-dev .nm small {{ display:block; color:var(--q-ink3); font-weight:400; font-size:var(--t-meta); margin-top:.15rem; }}
.q-dev .bar {{ position:relative; height:10px; background:var(--q-sunken); border-radius:999px; }}
.q-dev .bar i {{ position:absolute; top:0; bottom:0; border-radius:999px; background:var(--q-ink); }}
/* beyond the +-200 % scale: a chevron at the bar end (value printed beside the bar) */
.q-dev .bar .cap, .q-pair .bar .cap {{ position:absolute; top:-4px; bottom:-4px; width:10px; background:var(--q-ink); }}
.q-dev .bar .cap.r, .q-pair .bar .cap.r {{ right:-7px; clip-path:polygon(0 0, 100% 50%, 0 100%, 30% 50%); }}
.q-dev .bar .cap.l, .q-pair .bar .cap.l {{ left:-7px; clip-path:polygon(100% 0, 0 50%, 100% 100%, 70% 50%); }}
.q-dev .bar .mid {{ position:absolute; left:50%; top:-5px; bottom:-5px; width:2px; border-radius:1px; background:var(--q-ink3); }}
.q-dev .v {{ text-align:right; font-variant-numeric:tabular-nums; color:var(--q-ink); font-size:var(--t-dev); font-weight:300; letter-spacing:-0.02em; line-height:1.05; }}
.q-dev .v small {{ display:block; color:var(--q-ink3); font-size:var(--t-meta); letter-spacing:0; }}
.q-dev .stale {{ color:var(--q-ser-t); font-size:var(--t-meta); }}
.q-fault {{ display:grid; grid-template-columns: 1fr 6rem 3.8rem; gap:.8rem; align-items:center; padding:.6rem 0;
  border-bottom:1px solid var(--q-hair); font-size:var(--t-body); color:var(--q-ink2); }}
.q-fault:last-of-type {{ border-bottom:none; }}
.q-fault.top {{ color:var(--q-ink); font-weight:500; }}
.q-fault .s {{ text-align:right; font-variant-numeric:tabular-nums; color:var(--q-ink3); font-size:var(--t-meta); }}
.q-bar {{ height:8px; border-radius:999px; background:var(--q-sunken); overflow:hidden; }}
.q-bar i {{ display:block; height:100%; border-radius:999px; }}
.q-check {{ display:flex; gap:.6rem; padding:.45rem 0; font-size:var(--t-body); color:var(--q-ink2); align-items:center; flex-wrap:wrap; }}
.q-check .ok {{ color:var(--q-ink); font-weight:700; }} .q-check .no {{ color:var(--q-ser-t); font-weight:700; }}
.q-check b {{ color:var(--q-ink); font-weight:600; }}
.q-steps {{ margin:.2rem 0 0; padding:0; list-style:none; counter-reset:s; }}
.q-steps li {{ counter-increment:s; display:grid; grid-template-columns:2rem 1fr; gap:.8rem; padding:.55rem 0; font-size:var(--t-body); color:var(--q-ink2); }}
.q-steps li::before {{ content:counter(s); width:1.8rem; height:1.8rem; border-radius:50%; background:var(--q-mist); color:var(--q-ink);
  display:inline-flex; align-items:center; justify-content:center; font-weight:600; font-size:.9rem; }}
.q-steps li b {{ color:var(--q-ink); font-weight:500; }}
.q-stats {{ display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:1rem; margin:.6rem 0; }}
.q-stat .v {{ font-size:var(--t-stat); font-weight:250; letter-spacing:-0.04em; font-variant-numeric:tabular-nums; color:var(--q-ink); line-height:1; }}
.q-stat .l {{ color:var(--q-ink2); font-size:var(--t-small); margin-top:.3rem; }}

/* ---------- comparison: paired deviation bars ---------- */
.q-pair {{ display:grid; grid-template-columns:minmax(9rem,1fr) 2fr; gap:.3rem 1.2rem; padding:.9rem 0; border-bottom:1px solid var(--q-hair); align-items:center; }}
.q-pair:last-child {{ border-bottom:none; }}
.q-pair .nm {{ color:var(--q-ink); font-weight:500; font-size:var(--t-body); }}
.q-pair .nm small {{ display:block; color:var(--q-ink3); font-weight:400; font-size:var(--t-meta); }}
.q-pair .rows {{ display:grid; gap:.45rem; }}
.q-pair .r {{ display:grid; grid-template-columns:4.6rem 1fr 4.6rem; gap:.6rem; align-items:center; font-size:var(--t-meta); color:var(--q-ink2); }}
.q-pair .r b {{ color:var(--q-ink); font-weight:600; }}
.q-pair .r .val {{ text-align:right; font-variant-numeric:tabular-nums; color:var(--q-ink); font-size:var(--t-small); }}
.q-pair .bar {{ position:relative; height:10px; background:var(--q-sunken); border-radius:999px; }}
.q-pair .bar i {{ position:absolute; top:0; bottom:0; border-radius:999px; }}
.q-pair .bar .mid {{ position:absolute; left:50%; top:-4px; bottom:-4px; width:2px; background:var(--q-ink3); }}
.q-swatch {{ display:inline-block; width:.8rem; height:.8rem; border-radius:3px; vertical-align:-1px; margin-right:.35rem; }}

/* ---------- calendar grid ---------- */
.q-cal {{ display:grid; grid-template-columns:repeat(7, minmax(0,1fr)); gap:6px; }}
.q-cal .wd {{ font-size:var(--t-meta); color:var(--q-ink3); text-align:center; padding-bottom:2px; }}
.q-cal .c {{ min-height:3.4rem; border-radius:10px; padding:6px 8px; display:flex; flex-direction:column; justify-content:space-between;
  font-variant-numeric:tabular-nums; color:var(--q-ink); font-size:var(--t-meta); text-decoration:none !important; border:1px solid transparent;
  transition-property:border-color; transition-duration:150ms; -webkit-tap-highlight-color:transparent; }}
.q-cal .c .n {{ color:var(--q-ink); }} .q-cal .c b {{ font-size:var(--t-small); font-weight:600; color:var(--q-ink); }}
.q-cal .c.off {{ background:transparent; color:var(--q-ink3); border:1px dashed var(--q-hair); }}
.q-cal .c.pad {{ visibility:hidden; }}
.q-cal .c.sel {{ border:2px solid var(--q-ink); }}
.q-cal a.c:focus-visible {{ outline:2px solid var(--q-accent-t); outline-offset:2px; }}
@media (hover: hover) {{ .q-cal a.c:hover {{ border-color:var(--q-ink3); }} }}
.q-cal-month {{ font-size:var(--t-fact); font-weight:500; color:var(--q-ink); margin:0 0 .6rem; }}
.q-ramp {{ display:flex; align-items:center; gap:.4rem; font-size:var(--t-meta); color:var(--q-ink3); margin-top:.8rem; flex-wrap:wrap; }}
.q-ramp i {{ width:1.4rem; height:.9rem; border-radius:4px; display:inline-block; border:1px solid var(--q-hair); }}

@media (max-width: 760px) {{
  :root {{ {mobile} }}
  .q-card, .q-plate, .q-callout.check {{ padding:var(--s-5); }}
  .q-dev {{ grid-template-columns: 1fr minmax(6rem,auto); }} .q-dev .bar {{ grid-column:1 / 3; grid-row:2; }} .q-dev .v {{ grid-column:2; grid-row:1; }}
  .q-pair {{ grid-template-columns: 1fr; }}
  .q-qrow {{ grid-template-columns:1.6rem 1fr auto; padding:.9rem .3rem; }} .q-qrow .p {{ font-size:calc(var(--t-qp) * .8); }}
  .q-qrow .where {{ display:block; margin:.1rem 0 0; }}
  .q-flow {{ grid-template-columns:1fr 1fr; }} .q-flow li + li {{ padding-left:0; }} .q-flow li + li::before {{ display:none; }}
  .q-flow li {{ padding:var(--s-4) var(--s-4) var(--s-4) 0; border-top:1px solid var(--q-hair); }}
  .q-cal .c {{ min-height:2.9rem; padding:4px 5px; }}
  /* first screen on phones: tighter rhythm; the primary action sits right under the risk (facts follow it) */
  .q-source {{ font-size:var(--t-meta); margin:0; }}
  .q-statement {{ font-size:{'2rem' if large else '1.6rem'}; line-height:1.1; }}
  .q-metric {{ margin-top:var(--s-3); gap:var(--s-4); }} .q-metric .big {{ font-size:{'4rem' if large else '3.25rem'}; }}
  .q-facts {{ margin-top:var(--s-4); }}
  /* header on phones (VE-04): brand + display, then the four navigation items in one row (wraps only for a long open
     "More" page name or large mode, never clipped), then source + date; full-width content */
  :root {{ --w-page:100%; --hdr-pad:12px; --hdr-gap:8px; --h-ctl:{'50px' if large else '44px'}; --hdr-brand:{'1.3rem' if large else '1.15rem'};
    --hdr-nav:{'1.05rem' if large else '.875rem'}; --hdr-ctl:{'.95rem' if large else '.9375rem'}; --hdr-more-max:20em; }}
  .st-key-q_topbar > div:has(> .st-key-q_ctl), .st-key-q_ctl {{ display:contents !important; }}
  .st-key-q_topbar > [data-testid="stElementContainer"]:first-child {{ order:1; }}
  .st-key-q_display {{ order:2; margin-left:auto; }}
  .st-key-q_topbar > div:has(> .st-key-q_nav) {{ order:3; width:100% !important; flex:1 1 100% !important; }}
  .st-key-q_topbar .st-key-src {{ order:4; }}
  .st-key-q_topbar [class*="st-key-day_"] {{ order:5; margin-left:auto; }}
  .st-key-q_nav {{ flex-wrap:wrap !important; row-gap:4px; width:100% !important; gap:2px !important; justify-content:space-between; }}
  .st-key-q_nav > * {{ flex:none !important; }}
  .st-key-q_nav [data-testid="stPageLink"] a > span:has([data-testid="stIconMaterial"]) {{ display:none; }}
  .st-key-q_topbar [data-testid="stPageLink"] a, .st-key-q_topbar .st-key-q_more button {{ min-height:var(--h-ctl) !important; padding:0 .5rem !important; }}
  .st-key-q_topbar button[data-variant="segmented_control"] {{ padding:0 .5rem !important; }}
  .st-key-q_topbar button[data-variant="segmented_control"] p {{ font-size:{'1rem' if large else '.875rem'} !important; }}
}}
/* 761-1600 px: the bar keeps one row on laptops by dropping the page-link icons (labels stay) and tightening the
   group gaps; an open advanced page's name in the menu button is shortened sooner */
@media (min-width: 761px) and (max-width: 1600px) {{
  :root {{ --hdr-gap:{'.9rem' if large else '1.25rem'}; --hdr-more-max:{'5em' if large else '4.6em'}; }}
  .st-key-q_topbar [data-testid="stPageLink"] a > span:has([data-testid="stIconMaterial"]) {{ display:none; }}
  .st-key-q_topbar [data-testid="stPageLink"] a {{ padding:0 .6rem; }}
  .st-key-q_topbar .st-key-q_more button {{ padding:0 .7rem !important; }}
  .st-key-q_ctl {{ gap:6px !important; }}
  .st-key-q_topbar button[data-variant="segmented_control"] {{ padding:0 .8rem !important; }}  /* UX-14: room for the labelled Control Panel */
  .st-key-q_topbar .st-key-q_display button {{ padding:0 .75rem !important; gap:.3rem; }}
  .st-key-q_topbar .st-key-q_display button div[aria-hidden="true"]:has([data-testid="stIconMaterial"]) {{ display:none; }}  /* chevron only; icon + label stay */
  .st-key-q_topbar .q-logo {{ gap:.4rem; }} .st-key-q_topbar .q-wordmark {{ letter-spacing:.1em; }}
  .st-key-q_topbar .q-logo-mark {{ height:calc(var(--hdr-brand) * 1.4); }}
}}
@media (min-width: 761px) and (max-width: 1100px) {{ :root {{ --hdr-gap:1.25rem; --hdr-more-max:5em; }} }}
@media (prefers-reduced-motion: reduce) {{ [data-testid^="stBaseButton-"]:not(:disabled):active {{ transform:none; }} }}
@media (forced-colors: active) {{ .q-card, .q-plate, .q-callout {{ border:1px solid CanvasText !important; }} }}
</style>""")


def plotly_layout(height: int = 260, **kw) -> dict:
    k = t()
    base = dict(
        height=height, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=k["ink2"]),
        xaxis=dict(gridcolor=k["grid"], linecolor=k["axis"], zeroline=False, tickfont=dict(color=k["ink3"]), automargin=True),
        yaxis=dict(gridcolor=k["grid"], linecolor=k["axis"], zeroline=False, tickfont=dict(color=k["ink3"]), automargin=True),
        hoverlabel=dict(bgcolor=k["surface"], bordercolor=k["border"], font=dict(color=k["ink"], size=12, family=FONT)),
        showlegend=False,
    )
    for key, val in kw.items():
        base[key] = {**base[key], **val} if isinstance(val, dict) and isinstance(base.get(key), dict) else val
    return base


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}
