"""View state that survives page changes.

Streamlit drops the value of a keyed widget when a run does not receive it from the browser: after
st.switch_page, and for widgets inside a closed popover on the second page change (measured in UX-11:
language and large mode fell back to RU / normal, source and date to the defaults). Every persistent
widget therefore keeps a plain copy in session state: `restore()` puts the copy back before the widget
is created, the widget's on_change callback (`track(key)`) updates the copy, and code that changes the
state itself uses `keep()`. Plain (non-widget) session keys are never cleaned up, so the copy is safe."""
import streamlit as st

_STORE = "_kept"


def _store() -> dict:
    return st.session_state.setdefault(_STORE, {})


def keep(key: str, value) -> None:
    """Set a persistent value (session state + copy)."""
    st.session_state[key] = value
    _store()[key] = value


def drop(key: str) -> None:
    st.session_state.pop(key, None)
    _store().pop(key, None)


def has(key: str) -> bool:
    return key in _store()


def restore(*keys: str) -> None:
    """Before the widgets exist: a key that Streamlit dropped gets its kept value back; a key that is present wins
    (it was changed by its widget, whose callback already updated the copy, or set directly by code or a test)."""
    s = _store()
    for k in keys:
        if k not in st.session_state:
            if k in s:
                st.session_state[k] = s[k]
        else:
            s[k] = st.session_state[k]


def _save(key: str) -> None:
    _store()[key] = st.session_state.get(key)


def track(key: str) -> dict:
    """Keyword arguments for a widget whose value must persist: key + on_change copy."""
    return {"key": key, "on_change": _save, "args": (key,)}
