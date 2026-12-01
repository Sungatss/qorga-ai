"""Terms & Conditions (UX-14) — DRAFT pending the owner's review; texts in qorga.legal (verified facts only)."""
import streamlit as st

from qorga import ui

ui.legal_page(st.session_state.ctx, "terms")
