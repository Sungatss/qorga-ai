"""Deterministic RU/KZ explanation templates. Every number in a sentence comes
from computed evidence (pm.explain) or model output; nothing is generated.
Kazakh wording was drafted by the developer team's AI assistant and should be reviewed
by a native speaker before the final demo."""

FAULT_NAMES = {
    "bearing_wear": {"ru": "износ подшипника", "kk": "мойынтіректің тозуы"},
    "imbalance": {"ru": "дисбаланс ротора", "kk": "ротордың теңгерімсіздігі"},
    "misalignment": {"ru": "расцентровка валов", "kk": "біліктердің центрленбеуі"},
    "winding_overheat": {"ru": "перегрев обмотки", "kk": "орамның қызып кетуі"},
    "lubrication_loss": {"ru": "потеря смазки", "kk": "майлаудың жетіспеуі"},
    "overload": {"ru": "перегрузка", "kk": "асқын жүктеме"},
    "cavitation": {"ru": "кавитация насоса", "kk": "сорғы кавитациясы"},
    "healthy": {"ru": "исправно", "kk": "ақаусыз"},
}

ASSET_TYPES = {
    "motor": {"ru": "двигатель", "kk": "қозғалтқыш"},
    "pump": {"ru": "насос", "kk": "сорғы"},
    "fan": {"ru": "вентилятор", "kk": "желдеткіш"},
    "gearbox": {"ru": "редуктор", "kk": "редуктор"},
}

# signal -> (raw column, unit, ru, kk)
SIGNALS = {
    "bearing_temp": ("bearing_temp_mean_c", "°C", "температура подшипника", "мойынтірек температурасы"),
    "winding_temp": ("winding_temp_mean_c", "°C", "температура обмотки", "орам температурасы"),
    "coupling_temp": ("coupling_temp_c", "°C", "температура муфты", "муфта температурасы"),
    "vib_mean": ("vibration_mean_mm_s", "мм/с", "вибрация (общая)", "діріл (жалпы)"),
    "vib_1x": ("vibration_1x_mm_s", "мм/с", "вибрация на оборотной частоте (1x)", "айналу жиілігіндегі діріл (1x)"),
    "vib_2x": ("vibration_2x_mm_s", "мм/с", "вибрация на двойной частоте (2x)", "қос жиіліктегі діріл (2x)"),
    "vib_high": ("vibration_high_mm_s", "мм/с", "высокочастотная вибрация", "жоғары жиілікті діріл"),
    "current": ("current_a", "А", "ток", "ток"),
    "load": ("load_pct", "%", "нагрузка", "жүктеме"),
    "pressure": ("pressure_bar", "бар", "давление", "қысым"),
    "flow": ("flow_m3_h", "м³/ч", "расход", "шығын"),
}
UNIT_KK = {"м³/ч": "м³/сағ", "мм/с": "мм/с", "°C": "°C", "А": "А", "%": "%", "бар": "бар"}

# Signals that physically characterise each fault (organizer fault descriptions).
FAULT_SIGNALS = {
    "bearing_wear": ["vib_high", "bearing_temp", "vib_mean"],
    "imbalance": ["vib_1x", "vib_mean"],
    "misalignment": ["vib_2x", "coupling_temp", "vib_mean"],
    "winding_overheat": ["winding_temp", "load", "current"],
    "lubrication_loss": ["bearing_temp", "vib_mean"],
    "overload": ["current", "load", "winding_temp", "bearing_temp"],
    "cavitation": ["pressure", "flow", "vib_high"],
}

# model-driver families (feature-name prefix -> family) for SHAP aggregation
DRIVER_FAMILIES = [
    ("bearing_temp", "bearing_temp"), ("bearing_minus_coupling", "bearing_temp"), ("winding_temp", "winding_temp"),
    ("coupling_temp", "coupling_temp"), ("lv_1x", "vib_1x"), ("lv_2x", "vib_2x"), ("lv_high", "vib_high"),
    ("lv_", "vib_mean"), ("current", "current"), ("load_pct", "load"), ("pressure", "pressure"), ("flow", "flow"),
    ("days_since_repair", "maintenance"), ("log_dsr", "maintenance"),
]
FAMILY_NAMES = {**{k: {"ru": v[2], "kk": v[3]} for k, v in SIGNALS.items()},
                "maintenance": {"ru": "время с последнего ремонта", "kk": "соңғы жөндеуден бергі уақыт"},
                "other": {"ru": "режим работы и паспорт", "kk": "жұмыс режимі және паспорттық деректер"}}

# Priority bands are sorting thresholds, not calibrated decisions. Each band's observed
# failure rate in out-of-fold validation is shown next to it (pm.explain.reliability_summary).
STATUS = {
    "high": {"ru": "высокий приоритет", "kk": "жоғары басымдық"},
    "medium": {"ru": "средний приоритет", "kk": "орташа басымдық"},
    "low": {"ru": "низкий приоритет", "kk": "төмен басымдық"},
}
HIGH, MEDIUM = 0.5, 0.2
SHORT_HISTORY_DAYS = 30


def status(risk: float) -> str:
    return "high" if risk >= HIGH else "medium" if risk >= MEDIUM else "low"


def driver_family(feature: str) -> str:
    for prefix, fam in DRIVER_FAMILIES:
        if feature.startswith(prefix):
            return fam
    return "other"


DECIMALS = {"°C": 1, "%": 0, "мм/с": 2, "А": 1, "бар": 2, "м³/ч": 3}
REF_TEXT = {
    "own": {"ru": "нормы этого устройства", "kk": "осы құрылғының нормасынан"},
    "type": {"ru": "типовой нормы для этого вида оборудования", "kk": "осы жабдық түрінің типтік нормасынан"},
    "own_load": {"ru": "нормы этого устройства с учётом режима работы",
                 "kk": "жұмыс режимін ескергендегі осы құрылғы нормасынан"},
    "type_load": {"ru": "типовой нормы с учётом режима работы",
                  "kk": "жұмыс режимін ескергендегі типтік нормадан"},
}


def _fmt(x: float, unit: str, signed: bool = False) -> str:
    d = DECIMALS.get(unit, 2)
    return f"{x:+.{d}f}" if signed else f"{x:.{d}f}"


def fmt_risk(r: float) -> str:
    return "<1%" if r < 0.01 else f"{r:.0%}"


def fmt_rate(x: float) -> str:
    """Observed rates: one decimal below 10% so small non-zero rates never read as 0%."""
    return f"{x:.1%}" if x < 0.1 else f"{x:.0%}"


def _load_ctx(ev: dict, lang: str) -> str:
    """For load-adjusted references: the operating point the norm was computed for."""
    if ev.get("ref_source") not in ("own_load", "type_load"):
        return ""
    load, amb = ev.get("load_pct"), ev.get("ambient_temp_c")
    if load is None or amb is None or load != load or amb != amb:
        return ""
    if lang == "ru":
        return f"; режим в день показания: нагрузка {load:.0f}%, температура среды {amb:.1f} °C"
    return f"; көрсеткіш күнгі режим: жүктеме {load:.0f}%, орта температурасы {amb:.1f} °C"


def signal_sentence(ev: dict, lang: str) -> str:
    """ev: one evidence record (signal, value, reference, ref_source, change_pct, delta_7d, age_days)."""
    col, unit, ru, kk = SIGNALS[ev["signal"]]
    u = unit if lang == "ru" else UNIT_KK[unit]
    v, ref, pct, d7 = ev["value"], ev["reference"], ev["change_pct"], ev["delta_7d"]
    a = ev.get("age_days", 0)
    age = int(a) if a is not None and a == a else 0
    base = REF_TEXT.get(ev["ref_source"], REF_TEXT["type"])[lang]
    if lang == "ru":
        s = f"{ru}: {_fmt(v, unit)} {u}"
        if ref == ref and pct == pct:  # not NaN
            word = "выше" if pct >= 0 else "ниже"
            s += f" — на {abs(pct):.0f}% {word} {base} ({_fmt(ref, unit)} {u}{_load_ctx(ev, lang)})"
        if d7 == d7:
            s += f"; изменение за 7 дней: {_fmt(d7, unit, True)} {u}"
        if age:
            s += f" (последнее показание {age} дн. назад — сегодня данных нет)"
        return s + "."
    s = f"{kk}: {_fmt(v, unit)} {u}"
    if ref == ref and pct == pct:
        word = "жоғары" if pct >= 0 else "төмен"
        s += f" — {base} {abs(pct):.0f}% {word} ({_fmt(ref, unit)} {u}{_load_ctx(ev, lang)})"
    if d7 == d7:
        s += f"; 7 күндегі өзгеріс: {_fmt(d7, unit, True)} {u}"
    if age:
        s += f" (соңғы көрсеткіш {age} күн бұрын — бүгін дерек жоқ)"
    return s + "."


def headline(risk: float, fault: str, lang: str, band: dict | None = None) -> str:
    """Risk with its priority band, observed validation failure rate for that band (if given),
    and the fault type phrased as conditional on a failure occurring."""
    st = status(risk)
    name = FAULT_NAMES[fault][lang]
    obs = band.get("observed_rate") if band else None
    if lang == "ru":
        s = f"Оценка риска отказа в ближайшие 7 дней: {fmt_risk(risk)} ({STATUS[st]['ru']})."
        if obs is not None:
            s += f" В валидации при таких оценках отказ в течение 7 дней случался в {fmt_rate(obs)} случаев."
        if st == "low":
            s += " Низкая оценка не гарантирует исправность."
        elif st == "high":
            s += " Осмотреть в первую очередь."
        else:
            s += " Рекомендуется проверка."
        return s + f" Если отказ произойдёт, наиболее вероятный вид: {name}."
    s = f"Алдағы 7 күнде істен шығу қаупінің бағасы: {fmt_risk(risk)} ({STATUS[st]['kk']})."
    if obs is not None:
        s += f" Валидацияда осындай бағаларда 7 күн ішінде істен шығу {fmt_rate(obs)} жағдайда болды."
    if st == "low":
        s += " Төмен баға ақаусыздыққа кепілдік бермейді."
    elif st == "high":
        s += " Бірінші кезекте тексеру қажет."
    else:
        s += " Тексеру ұсынылады."
    return s + f" Істен шығу болса, ең ықтимал түрі: {name}."


def drivers_sentence(families: list[str], lang: str) -> str:
    names = ", ".join(FAMILY_NAMES[f][lang] for f in families)
    if lang == "ru":
        return ("Вклад признаков (SHAP) только для LightGBM-части ансамбля (30% веса); "
                "остальные компоненты (CatBoost 30%, ExtraTrees 20%, MLP 20%) не разложены, "
                f"показаны только факторы, повышающие оценку: {names}. "
                "Это вклад в оценку модели, а не установленная причина неисправности.")
    return ("Белгілер үлесі (SHAP) тек ансамбльдің LightGBM бөлігі (30% салмақ) үшін; "
            "қалған компоненттер (CatBoost 30%, ExtraTrees 20%, MLP 20%) жіктелмеген, "
            f"тек бағаны арттыратын факторлар көрсетілген: {names}. "
            "Бұл модель бағасына қосқан үлес, ақаудың анықталған себебі емес.")


def short_history_warning(hist_days: int, lang: str, cold: dict | None = None) -> str:
    """Warning for equipment observed for fewer than SHORT_HISTORY_DAYS days."""
    if lang == "ru":
        s = (f"⚠ Мало истории наблюдений ({hist_days} дн.): часть норм взята типовыми для вида оборудования, "
             "оценке риска доверять ограниченно.")
        if cold:
            s += (f" В валидации для устройств в первые 14 дней наблюдения средняя оценка риска была "
                  f"{cold['mean_risk']:.1%} при фактической частоте отказов {cold['pos_rate']:.1%}.")
        return s
    s = (f"⚠ Бақылау тарихы аз ({hist_days} күн): кейбір нормалар жабдық түрінің типтік мәндерінен алынды, "
         "қауіп бағасына сенім шектеулі.")
    if cold:
        s += (f" Валидацияда бақылаудың алғашқы 14 күніндегі құрылғылар үшін қауіптің орташа бағасы "
              f"{cold['mean_risk']:.1%} болды, ал нақты істен шығу жиілігі {cold['pos_rate']:.1%}.")
    return s


def render_explanation(row: dict, evidence: list[dict], driver_families: list[str], lang: str,
                       band: dict | None = None, cold: dict | None = None) -> list[str]:
    """All explanation lines for one asset-day, exactly as the dashboard shows them.
    row needs risk_7d, fault_type, hist_days."""
    lines = []
    if row["hist_days"] < SHORT_HISTORY_DAYS:
        lines.append(short_history_warning(int(row["hist_days"]), lang, cold))
    lines.append(headline(row["risk_7d"], row["fault_type"], lang, band))
    lines += [f"- {signal_sentence(e, lang)}" for e in evidence]
    if driver_families:
        lines.append(drivers_sentence(driver_families, lang))
    return lines
