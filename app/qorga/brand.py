"""QORGA brand mark (UX-14) — PLACEHOLDER pending the owner's final logo.

The owner's concept "3c · two-tone shield with Q" (dark / light green halves, the letter Q inside) is drawn here as
a small original SVG: no font, no third-party asset. st.html strips inline <svg>, so the mark is an <img> with a
data URI. To use the final logo later, drop `app/static/brand/logo.svg` (or `logo.png`) in place: it replaces the
mark everywhere (header, sidebar, phone) without code changes; the QORGA wordmark stays text so it is translatable,
selectable and read by screen readers."""
import base64
from html import escape
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static" / "brand"
OWNER_LOGO = next((p for p in (STATIC / "logo.svg", STATIC / "logo.png") if p.exists()), None)

# halves + letter per theme; the light-theme dark half is the action colour (theme.py `accent`)
COLORS = {"light": {"left": "#2e4840", "right": "#6a9e8c", "q": "#ffffff"},
          "dark": {"left": "#f4f7f5", "right": "#8fbfae", "q": "#2e4840"}}
SHIELD = "M20 2 L36 8 V22 C36 33 29 41 20 46 C11 41 4 33 4 22 V8 Z"


def mark_svg(mode: str = "light") -> str:
    c = COLORS["dark" if mode == "dark" else "light"]
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 48" width="40" height="48">'
            '<defs><clipPath id="l"><rect x="0" y="0" width="20" height="48"/></clipPath>'
            '<clipPath id="r"><rect x="20" y="0" width="20" height="48"/></clipPath></defs>'
            f'<path d="{SHIELD}" fill="{c["right"]}" clip-path="url(#r)"/>'
            f'<path d="{SHIELD}" fill="{c["left"]}" clip-path="url(#l)"/>'
            f'<circle cx="20" cy="22.5" r="7" fill="none" stroke="{c["q"]}" stroke-width="3.2"/>'
            f'<path d="M22.6 26.2 L27.2 31.6" stroke="{c["q"]}" stroke-width="3.2" stroke-linecap="round"/></svg>')


def mark_src(mode: str = "light") -> str:
    if OWNER_LOGO is not None:
        return f"app/static/brand/{OWNER_LOGO.name}"   # Streamlit static serving (works under Community Cloud's /~/+)
    return "data:image/svg+xml;base64," + base64.b64encode(mark_svg(mode).encode()).decode()


def logo_html(mode: str = "light", *, wordmark: bool = True, size: str = "md", home: str | None = None) -> str:
    """Mark + wordmark. With the wordmark the mark is decorative (alt=""), the text names the product; a mark on its
    own carries alt="QORGA AI". `home`: optional link target (the overview, keeping the view state)."""
    alt = "" if wordmark else "QORGA AI"
    inner = (f'<img class="q-logo-mark" src="{mark_src(mode)}" alt="{alt}" width="40" height="48" draggable="false">'
             + ('<span class="q-wordmark">QORGA</span>' if wordmark else ""))
    if home:
        return f'<a class="q-logo {size}" href="{escape(home)}" target="_self" aria-label="QORGA AI">{inner}</a>'
    return f'<span class="q-logo {size}" role="img" aria-label="QORGA AI">{inner}</span>'
