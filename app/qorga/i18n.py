"""Central RU / KZ / EN text for the dashboard. Every visible UI string lives here.

- tr(key, lang, **values) formats one string; numbers are always passed in from data, never written here.
- RU and KZ domain names (fault types, equipment types, signals) and the RU/KZ explanations come
  unchanged from pm.texts (audited by pm.explain_audit); EN adds a parallel set in this module.
- explanation(...) returns the audited pm.texts lines for ru/kk and an English rendering that uses the
  same numbers and the same formatting helpers (tests/test_i18n.py checks number parity with RU).
Kazakh strings were drafted with an AI assistant: they need a native speaker's review before the demo
(keys in KK_REVIEW are the least certain)."""
import math

from pm.texts import (ASSET_TYPES, DECIMALS, FAMILY_NAMES, FAULT_NAMES, SHORT_HISTORY_DAYS, SIGNALS, UNIT_KK, _fmt,
                      fmt_rate, fmt_risk, render_explanation, status)

LANGS = ("ru", "kk", "en")
LANG_LABEL = {"ru": "РУС", "kk": "ҚАЗ", "en": "ENG"}
LANG_NAME = {"ru": "Русский", "kk": "Қазақша", "en": "English"}

FAULT_EN = {"bearing_wear": "bearing wear", "imbalance": "rotor imbalance", "misalignment": "shaft misalignment",
            "winding_overheat": "winding overheating", "lubrication_loss": "loss of lubrication",
            "overload": "overload", "cavitation": "pump cavitation", "healthy": "healthy"}
TYPE_EN = {"motor": "motor", "pump": "pump", "fan": "fan", "gearbox": "gearbox"}
SIGNAL_EN = {"bearing_temp": "bearing temperature", "winding_temp": "winding temperature",
             "coupling_temp": "coupling temperature", "vib_mean": "vibration (overall)",
             "vib_1x": "vibration at running speed (1x)", "vib_2x": "vibration at twice running speed (2x)",
             "vib_high": "high-frequency vibration", "current": "current", "load": "load", "pressure": "pressure",
             "flow": "flow"}
UNIT_EN = {"°C": "°C", "мм/с": "mm/s", "А": "A", "%": "%", "бар": "bar", "м³/ч": "m³/h"}
FAMILY_EN = {**SIGNAL_EN, "maintenance": "time since last repair", "other": "operating mode and nameplate data"}


def fault(code: str, lang: str) -> str:
    return FAULT_EN[code] if lang == "en" else FAULT_NAMES[code][lang]


# Fault types that cannot occur on an equipment type (organizer taxonomy, docs/CHALLENGE.md: cavitation is a pump
# fault; gearboxes have no winding and no winding sensor; training labels agree: 0 such rows). The model may still
# rank them first on low-risk rows. The interface marks them; it never changes the stored prediction.
INAPPLICABLE = {"cavitation": frozenset({"motor", "fan", "gearbox"}), "winding_overheat": frozenset({"gearbox"})}


def applicable(code: str, asset_type: str) -> bool:
    return asset_type not in INAPPLICABLE.get(code, ())


def fault_for(code: str, asset_type: str, lang: str) -> str:
    """Fault name for the main interface: an inapplicable model output is labelled as such, never hidden or replaced."""
    name = fault(code, lang)
    return name if applicable(code, asset_type) else S["fault.na"][LANGS.index(lang_of(lang))].format(f=name, t=atype(asset_type, lang))


def atype(code: str, lang: str) -> str:
    return TYPE_EN[code] if lang == "en" else ASSET_TYPES[code][lang]


def signal(code: str, lang: str) -> str:
    return SIGNAL_EN[code] if lang == "en" else SIGNALS[code][2 if lang == "ru" else 3]


def unit(u: str, lang: str) -> str:
    return UNIT_EN.get(u, u) if lang == "en" else UNIT_KK.get(u, u) if lang == "kk" else u


def shop(workshop: str, lang: str) -> str:
    return tr("shop", lang, n=workshop.replace("Workshop_", ""))


def lang_of(lang: str | None) -> str:
    return lang if lang in LANGS else "ru"


# key -> (ru, kk, en)
S: dict[str, tuple[str, str, str]] = {
    # ---- navigation and global controls
    "app.title": ("QORGA AI — предиктивное ТО", "QORGA AI — болжамды техникалық қызмет", "QORGA AI — predictive maintenance"),
    "nav.overview": ("Обзор", "Шолу", "Overview"),
    "nav.asset": ("Оборудование", "Жабдық", "Equipment"),
    "nav.calendar": ("Осмотры", "Тексерулер", "Inspections"),
    "nav.more": ("Ещё", "Тағы", "More"),
    "nav.more_help": ("Сравнение, повтор прогноза, весь парк, методика",
                      "Салыстыру, болжамды қайталау, бүкіл парк, әдістеме",
                      "Comparison, prediction replay, fleet list, methodology"),
    "nav.explorer": ("Весь парк", "Бүкіл парк", "Fleet list"),
    "nav.compare": ("Сравнение оборудования", "Жабдықты салыстыру", "Equipment comparison"),
    "nav.timemachine": ("История прогнозов", "Болжамдар тарихы", "Prediction Replay"),
    "nav.method": ("Методика", "Әдістеме", "Methodology"),
    "more.explorer": ("Поиск и фильтры по всем 240 устройствам", "240 құрылғының бәрі бойынша іздеу және сүзгілер",
                      "Search and filter all 240 assets"),
    "more.compare": ("Устройство рядом с сопоставимыми", "Құрылғы салыстыруға болатындармен қатар",
                     "An asset next to comparable ones"),
    "more.timemachine": ("Как менялась оценка риска день за днём; исход по кнопке",
                         "Қауіп бағасы күн сайын қалай өзгерді; нәтиже батырмамен",
                         "How the risk estimate evolved day by day; outcome on request"),
    "more.method": ("Как считаются оценки, уровни и нормы", "Бағалар, деңгейлер және нормалар қалай есептеледі",
                    "How scores, levels and norms are computed"),
    "ctl.display": ("Вид", "Көрініс", "Display"),
    "ctl.display_help": ("Язык, тема и крупный режим", "Тіл, тақырып және ірі режим", "Language, theme and large mode"),
    "ctl.source": ("Данные", "Деректер", "Data"),
    "src.test": ("Прогноз", "Болжам", "Forecast"),
    "src.backtest": ("Ретроспектива", "Ретроспектива", "Retrospective"),
    "ctl.date": ("Дата", "Күні", "Date"),
    "ctl.lang": ("Язык", "Тіл", "Language"),
    "ctl.big": ("Крупно", "Ірі", "Large"),
    "ctl.big_help": ("Крупный текст, кнопки и подписи графиков для больших экранов и презентаций",
                     "Үлкен экрандар мен таныстырылымдарға арналған ірі мәтін, батырмалар және график жазулары",
                     "Larger text, buttons and chart labels for big screens and presentations"),
    "ctl.to_dark": ("Тёмная тема", "Қараңғы тақырып", "Dark theme"),
    "ctl.to_light": ("Светлая тема", "Ашық тақырып", "Light theme"),
    "ctl.dark_short": ("Тёмная", "Қараңғы", "Dark"),
    "ctl.light_short": ("Светлая", "Ашық", "Light"),
    "nodata": ("Нет данных для демо. Выполните python src/predict.py и python src/build_backtest.py.",
               "Демоға дерек жоқ. python src/predict.py және python src/build_backtest.py іске қосыңыз.",
               "No demo data. Run python src/predict.py and python src/build_backtest.py."),
    # ---- source line (always visible: forecast vs retrospective)
    "src.lead.test": ("Прогноз: исход неизвестен.", "Болжам: нәтижесі белгісіз.", "Forecast: outcomes unknown."),
    "src.body.test": ("Оценки модели по данным до выбранной даты включительно. Оценка — не гарантия.",
                      "Таңдалған күнді қоса алғандағы деректер бойынша модель бағалары. Баға кепілдік емес.",
                      "Model scores from data up to and including the selected date. A score is not a guarantee."),
    "src.lead.backtest": ("Ретроспектива: исход известен.", "Ретроспектива: нәтижесі белгілі.",
                          "Retrospective: outcomes known."),
    "src.body.backtest": ("Модель не видела эти дни при обучении. Исходы скрыты, пока вы их не откроете.",
                          "Модель бұл күндерді оқыту кезінде көрмеген. Нәтижелер сіз ашқанша жасырын тұрады.",
                          "The model never saw these days in training. Outcomes stay hidden until you reveal them."),
    # ---- risk levels (shape + colour + text everywhere)
    "band.high": ("Осмотреть сейчас", "Қазір тексеру", "Inspect now"),
    "band.medium": ("Наблюдать", "Бақылау", "Monitor"),
    "band.low": ("Плановый режим", "Жоспарлы режим", "Routine"),
    "band.high.short": ("Осмотреть", "Тексеру", "Inspect"),
    "band.medium.short": ("Наблюдать", "Бақылау", "Monitor"),
    "band.low.short": ("Плановый", "Жоспарлы", "Routine"),
    "band.high.range": ("оценка от 50%", "баға 50% және одан жоғары", "score 50% or higher"),
    "band.medium.range": ("оценка 20–50%", "баға 20–50%", "score 20–50%"),
    "band.low.range": ("оценка ниже 20%", "баға 20%-дан төмен", "score below 20%"),
    "band.note": ("в валидации отказ в течение 7 дней в {rate} случаев",
                  "валидацияда 7 күн ішінде істен шығу {rate} жағдайда болды",
                  "in validation, a failure within 7 days in {rate} of cases"),
    "low.noguarantee": ("Низкая оценка не гарантирует исправность.", "Төмен баға ақаусыздыққа кепілдік бермейді.",
                        "A low score does not guarantee the equipment is healthy."),
    # ---- shared fragments
    "shop": ("цех {n}", "{n}-цех", "workshop {n}"),
    "risk7": ("риск отказа в ближайшие 7 дней", "алдағы 7 күндегі істен шығу қаупі", "risk of failure in the next 7 days"),
    "if_failure": ("Если отказ произойдёт", "Істен шығу болса", "If a failure occurs"),
    "if_failure_lc": ("если отказ", "істен шықса", "if it fails"),
    "main_dev": ("Главное отклонение", "Басты ауытқу", "Main deviation"),
    "to_norm": ("к норме", "нормаға", "vs norm"),
    "no_ev": ("нет показаний, связанных с этим видом", "бұл түрмен байланысты көрсеткіштер жоқ",
              "no readings linked to this fault type"),
    "hist_short": ("история {n} дн.", "тарихы {n} күн", "{n} d of history"),
    "days": ("{n} дн.", "{n} күн", "{n} d"),
    "rank": ("место {r} из {n} на {d}", "{d}: {n} ішінен {r}-орын", "rank {r} of {n} on {d}"),
    "open_card": ("Открыть карточку {id}", "{id} карточкасын ашу", "Open {id}"),
    "compare_similar": ("Сравнить с похожими", "Ұқсастармен салыстыру", "Compare with similar"),
    "plan": ("Перейти к осмотрам", "Тексерулерге өту", "Go to inspections"),
    "now": ("сейчас", "қазір", "now"),
    "norm": ("норма", "норма", "norm"),
    "reading": ("показание", "көрсеткіш", "reading"),
    "risk": ("риск", "қауіп", "risk"),
    "known_outcome": ("Известный исход (модель его не видела):", "Белгілі нәтиже (модель оны көрмеген):",
                      "Known outcome (the model never saw it):"),
    "reveal_toggle": ("Показать известный исход", "Белгілі нәтижені көрсету", "Show the known outcome"),
    "hint3d": ("Условная модель: места датчиков в данных не указаны.",
               "Шартты модель: датчиктердің орны деректерде көрсетілмеген.",
               "Conceptual model: sensor positions are not in the data."),
    # ---- overview
    "ov.claim_hi": ("Осмотреть {n} {noun} из {total}.", "{total} құрылғыдан {n} құрылғыны тексеру керек.",
                    "Inspect {n} of {total} assets."),
    "ov.claim_none": ("Ни одно из {total} устройств не набрало 50%.", "{total} құрылғының ешқайсысы 50%-ға жетпеді.",
                      "None of the {total} assets reached 50%."),
    "ov.rest_med": (" Ещё {m} под наблюдением.", " Тағы {m} құрылғы бақылауда.", " {m} more to monitor."),
    "ov.rest_none": (" Остальные в плановом режиме.", " Қалғандары жоспарлы режимде.", " The rest are on routine."),
    "ov.first": ("Первым в очереди", "Кезекте бірінші", "First in queue"),
    "ov.selected": ("Выбрано", "Таңдалды", "Selected"),
    "ov.level_note": ("Уровень «{label}»: {note}.", "«{label}» деңгейі: {note}.", "Level “{label}”: {note}."),
    "ov.queue_title": ("Топ-10 к осмотру на {d}", "{d}: тексеруге топ-10", "Top 10 to inspect on {d}"),
    "ov.queue_sub": ("Сначала самые высокие оценки. Строка открывает карточку устройства.",
                     "Алдымен ең жоғары бағалар. Жол құрылғы карточкасын ашады.",
                     "Highest scores first. A row opens that asset."),
    "ov.selected_title": ("Выбранное устройство", "Таңдалған құрылғы", "Selected asset"),
    "ov.first_title": ("Первое в очереди", "Кезекте бірінші", "First in the queue"),
    "ov.queue_sep": ("Дальше плановый режим: высшие из оставшихся оценок, все ниже 20%.",
                     "Әрі қарай жоспарлы режим: қалғандарының ең жоғары бағалары, бәрі 20%-дан төмен.",
                     "Below this line: routine — the highest remaining scores, all under 20%."),
    "ov.short_warn": ("В очереди {n} с короткой историей (меньше {d} дн.): их оценке доверять ограниченно.",
                      "Кезекте тарихы қысқа {n} құрылғы бар ({d} күннен аз): олардың бағасына сенім шектеулі.",
                      "{n} in the queue have a short history (under {d} d): trust their scores with caution."),
    "ov.reveal_toggle": ("Показать известный исход для этой очереди", "Осы кезектің белгілі нәтижесін көрсету",
                         "Show the known outcome for this queue"),
    "ov.reveal_msg": ("отказ в течение 7 дней произошёл у {k} из 10", "7 күн ішінде істен шығу 10 құрылғының {k}-інде болды",
                      "a failure within 7 days happened to {k} of 10"),
    "ov.fleet_title": ("Парк по уровню риска", "Қауіп деңгейі бойынша парк", "Fleet by risk level"),
    "ov.fleet_sub": ("Каждая отметка — одно из {n} устройств.", "Әр белгі — {n} құрылғының бірі.",
                     "Each mark is one of {n} assets."),
    "ov.stat_hi": ("▲ осмотреть", "▲ тексеру", "▲ inspect"),
    "ov.stat_med": ("◆ наблюдать", "◆ бақылау", "◆ monitor"),
    "ov.stat_low": ("○ плановый режим", "○ жоспарлы режим", "○ routine"),
    "ov.trend_title": ("Требовали внимания", "Назар аударуды қажет етті", "Needed attention"),
    "ov.trend_sub": ("Последние 14 дней до выбранной даты.", "Таңдалған күнге дейінгі соңғы 14 күн.",
                     "Last 14 days up to the selected date."),
    "ov.trend_aria": ("Число устройств в уровнях внимания по дням", "Назар деңгейлеріндегі құрылғылар саны күндер бойынша",
                      "Assets in the attention levels per day"),
    "ov.how_title": ("Как читать оценки", "Бағаларды қалай оқу керек", "How to read the scores"),
    "ov.how_body": ("Уровни — условные пороги сортировки, а не откалиброванные решения. Оценка — вероятность отказа "
                    "в ближайшие 7 дней по данным до выбранной даты включительно.",
                    "Деңгейлер — сұрыптаудың шартты шектері, калибрленген шешімдер емес. Баға — таңдалған күнді қоса "
                    "алғандағы деректер бойынша алдағы 7 күнде істен шығу ықтималдығы.",
                    "Levels are sorting thresholds, not calibrated decisions. A score is the probability of a failure "
                    "in the next 7 days, from data up to and including the selected date."),
    "ov.how_below": (" В валидации {rate} строк перед реальным отказом имели оценку ниже 20%.",
                     " Валидацияда нақты істен шығу алдындағы жолдардың {rate} бағасы 20%-дан төмен болды.",
                     " In validation, {rate} of rows before a real failure scored below 20%."),
    "ov.how_model": (" Модель {m}; все числа взяты из файлов прогноза и данных датчиков.",
                     " Модель {m}; барлық сандар болжам файлдары мен датчик деректерінен алынған.",
                     " Model {m}; every number comes from the forecast files and sensor data."),
    "fleet.leg_low": ("○ плановый режим, ниже 20% (лог. шкала)", "○ жоспарлы режим, 20%-дан төмен (лог. шкала)",
                      "○ routine, below 20% (log scale)"),
    "fleet.leg_med": ("◆ наблюдать, 20–50%", "◆ бақылау, 20–50%", "◆ monitor, 20–50%"),
    "fleet.leg_hi": ("▲ осмотреть, от 50%", "▲ тексеру, 50%-дан бастап", "▲ inspect, 50% and up"),
    "fleet.tip_risk": ("риск 7 дн.", "7 күндік қауіп", "7-day risk"),
    "fleet.aria": ("Распределение риска по {n} устройствам", "{n} құрылғы бойынша қауіптің таралуы",
                   "Risk distribution across {n} assets"),
    # ---- asset
    "as.back": ("К очереди осмотра", "Тексеру кезегіне", "Back to the queue"),
    "as.pick": ("Другое устройство", "Басқа құрылғы", "Other asset"),
    "as.pick_help": ("Список отсортирован по оценке риска на выбранную дату",
                     "Тізім таңдалған күнгі қауіп бағасы бойынша сұрыпталған", "Sorted by risk score on the selected date"),
    "as.power": ("Мощность и обороты", "Қуаты мен айналымы", "Power and speed"),
    "as.kw_rpm": ("{kw} кВт, {rpm} об/мин", "{kw} кВт, {rpm} айн/мин", "{kw} kW, {rpm} rpm"),
    "as.since": ("В работе с", "Пайдалануда", "In service since"),
    "as.observed": ("Наблюдается", "Бақыланады", "Observed for"),
    "as.short_hist": ("Мало истории наблюдений ({n} дн.): часть норм взята типовыми для вида оборудования, "
                      "оценке риска доверять ограниченно.",
                      "Бақылау тарихы аз ({n} күн): кейбір нормалар жабдық түрінің типтік мәндерінен алынды, "
                      "қауіп бағасына сенім шектеулі.",
                      "Short observation history ({n} d): some norms are typical values for this equipment type; "
                      "trust the risk score with caution."),
    "as.flow_title": ("От показания к осмотру", "Көрсеткіштен тексеруге", "From reading to inspection"),
    "as.flow.reading": ("Показание", "Көрсеткіш", "Reading"),
    "as.flow.dev": ("Отклонение от нормы", "Нормадан ауытқу", "Deviation from norm"),
    "as.flow.risk": ("Оценка риска", "Қауіп бағасы", "Risk score"),
    "as.flow.check": ("Что осмотреть", "Нені тексеру керек", "What to inspect"),
    "as.flow.norm": ("норма {v}", "норма {v}", "norm {v}"),
    "as.flow.no_norm": ("норма недоступна", "норма қолжетімсіз", "norm unavailable"),
    "as.flow.caveat": ("Связь показаний с оценкой описательная: отклонение не доказывает причину.",
                       "Көрсеткіштер мен бағаның байланысы сипаттамалық: ауытқу себепті дәлелдемейді.",
                       "The link between readings and the score is descriptive: a deviation does not prove the cause."),
    "as.flow.part": ("узел: {p} (условно)", "торап: {p} (шартты)", "part: {p} (conceptual)"),
    "as.why_title": ("Показания датчиков: почему эта оценка", "Датчик көрсеткіштері: неліктен осындай баға", "Sensor evidence: why this score"),
    "as.why_sub": ("Отклонения от нормы этого устройства по датчикам, связанным с видом «{f}». "
                   "Вправо — выше нормы, влево — ниже.",
                   "«{f}» түрімен байланысты датчиктер бойынша осы құрылғы нормасынан ауытқулар. "
                   "Оңға — нормадан жоғары, солға — төмен.",
                   "Deviations from this asset's own norm for sensors linked to “{f}”. Right = above norm, left = below."),
    "as.no_ev": ("Нет показаний, связанных с вероятным видом.", "Ықтимал түрмен байланысты көрсеткіштер жоқ.",
                 "No readings linked to the likely fault type."),
    "as.fault_sub": ("Наиболее вероятные виды неисправности по ранжированию модели.",
                     "Модель рейтингі бойынша ақаудың ең ықтимал түрлері.",
                     "Most likely fault types, as ranked by the model."),
    "as.fault_note": ("Это оценки классификатора, а не откалиброванные вероятности.",
                      "Бұл классификатор бағалары, калибрленген ықтималдықтар емес.",
                      "These are classifier scores, not calibrated probabilities."),
    "as.check_title": ("Предлагаемые действия при осмотре", "Тексеру кезінде ұсынылатын әрекеттер", "Suggested inspection actions"),
    "as.check_item": ("показание {v} {u}, {dev}", "көрсеткіш {v} {u}, {dev}", "reading {v} {u}, {dev}"),
    "as.dev_pct": ("{p}% к норме", "нормаға {p}%", "{p}% vs norm"),
    "as.norm_na": ("норма недоступна", "норма қолжетімсіз", "norm unavailable"),
    "as.check_note": ("Подсказка, с каких измерений начать, а не диагноз; осмотр не гарантирует, что отказа не будет.",
                      "Бұл қай өлшемдерден бастау керектігі туралы кеңес, диагноз емес; тексеру істен шығу "
                      "болмайтынына кепілдік бермейді.",
                      "A hint on which measurements to start with, not a diagnosis; an inspection does not "
                      "guarantee there will be no failure."),
    "as.risk_title": ("Как менялась оценка риска", "Қауіп бағасы қалай өзгерді", "How the risk score changed"),
    "as.risk_sub": ("30 дней до выбранной даты. Наведите курсор, чтобы увидеть значение за день.",
                    "Таңдалған күнге дейінгі 30 күн. Күндік мәнді көру үшін курсорды апарыңыз.",
                    "30 days up to the selected date. Hover to see each day's value."),
    "as.risk_aria": ("Оценка риска {id} за 30 дней", "{id} қауіп бағасы, 30 күн", "Risk score of {id}, 30 days"),
    "as.sens_title": ("Показания и норма", "Көрсеткіштер және норма", "Readings and norm"),
    "as.sens_sub": ("45 дней до выбранной даты. Пунктир — норма этого устройства.",
                    "Таңдалған күнге дейінгі 45 күн. Үзік сызық — осы құрылғының нормасы.",
                    "45 days up to the selected date. Dashed line = this asset's norm."),
    "as.sens_aria": ("{s}: показание и норма", "{s}: көрсеткіш және норма", "{s}: reading and norm"),
    "as.expl_title": ("Пояснение для инженера", "Инженерге түсіндірме", "Explanation for the engineer"),
    "as.flow_more": ("Пошагово: показание, отклонение, оценка, осмотр", "Қадам бойынша: көрсеткіш, ауытқу, баға, тексеру",
                     "Step by step: reading, deviation, score, inspection"),
    "as.trends_title": ("Тренды", "Трендтер", "Trends"),
    "as.fleet_link": ("Найти в списке парка", "Парк тізімінен табу", "Find in the fleet list"),
    "as.norm_title": ("Как считается норма", "Норма қалай есептеледі", "How the norm is computed"),
    "as.norm_body": ("Норма — обычные показания этого же устройства за дни t−66…t−7 (60 дней, без последней недели). "
                     "Для температур и тока она учитывает нагрузку и температуру среды в день показания. У новых "
                     "устройств без истории используется типовая норма для вида оборудования. Если в день показания "
                     "нет данных о режиме работы, норма не рассчитывается, и это указано рядом со значением.",
                     "Норма — осы құрылғының t−66…t−7 күндердегі әдеттегі көрсеткіштері (60 күн, соңғы аптасыз). "
                     "Температуралар мен ток үшін ол көрсеткіш күнгі жүктеме мен орта температурасын ескереді. Тарихы "
                     "жоқ жаңа құрылғыларда жабдық түрінің типтік нормасы қолданылады. Көрсеткіш күні жұмыс режимі "
                     "туралы дерек болмаса, норма есептелмейді және бұл мәннің жанында көрсетіледі.",
                     "The norm is this asset's usual readings over days t−66…t−7 (60 days, excluding the last week). "
                     "For temperatures and current it accounts for the load and ambient temperature on the day of the "
                     "reading. New assets without history use the typical norm for their equipment type. If there is "
                     "no operating-mode data on the day of the reading, no norm is computed and this is stated next "
                     "to the value."),
    "as.tech_title": ("Технические детали", "Техникалық мәліметтер", "Technical details"),
    "me.title": ("Методика и ограничения", "Әдістеме және шектеулер", "Methodology and limitations"),
    "me.lead": ("Как читать оценки на остальных страницах и чего они не обещают. Числа ниже взяты из файлов прогноза и отчёта о валидации.",
                "Басқа беттердегі бағаларды қалай оқу керек және олар нені уәде етпейді. Төмендегі сандар болжам файлдары мен валидация есебінен алынған.",
                "How to read the scores on the other pages and what they do not promise. Numbers below come from the forecast files and the validation report."),
    "me.sources_title": ("Два вида данных", "Деректердің екі түрі", "Two kinds of data"),
    "me.rules_title": ("Правила интерфейса", "Интерфейс ережелері", "Interface rules"),
    "me.rule_past": ("Ничего после выбранной даты: тренды, план и пояснения используют только дни до неё включительно.",
                     "Таңдалған күннен кейінгі ештеңе жоқ: трендтер, жоспар және түсіндірмелер тек сол күнге дейінгі күндерді пайдаланады.",
                     "Nothing after the selected date: trends, plans and explanations use only days up to and including it."),
    "me.rule_reveal": ("В ретроспективе фактический исход появляется только после явного нажатия.",
                       "Ретроспективада нақты нәтиже тек анық басқаннан кейін шығады.",
                       "In the retrospective, the actual outcome appears only after an explicit click."),
    "me.rule_fault": ("Вид неисправности всегда условный: «если отказ произойдёт».",
                      "Ақау түрі әрқашан шартты: «егер істен шықса».",
                      "The fault type is always conditional: “if a failure occurs”."),
    "me.rule_text": ("Пояснения — шаблоны над реальными числами модели и датчиков; языковая модель не используется.",
                     "Түсіндірмелер — модель мен датчиктердің нақты сандарына негізделген үлгілер; тілдік модель қолданылмайды.",
                     "Explanations are templates over real model and sensor numbers; no language model is used."),
    "me.rule_3d": ("3D-модели условные: места установки датчиков в данных не указаны.",
                   "3D-модельдер шартты: датчиктердің орнату орындары деректерде көрсетілмеген.",
                   "3D models are conceptual: sensor mounting positions are not in the data."),
    "as.tech_row": ("Модель `{m}`, строка `{r}`; {how}.", "Модель `{m}`, жол `{r}`; {how}.", "Model `{m}`, row `{r}`; {how}."),
    "as.tech_stored": ("пояснение сохранено при прогнозе", "түсіндірме болжам кезінде сақталған",
                       "explanation stored at prediction time"),
    "as.tech_live": ("пояснение рассчитано сейчас теми же функциями (устройство вне топ-20 дня)",
                     "түсіндірме қазір сол функциялармен есептелді (құрылғы күннің топ-20 тізімінен тыс)",
                     "explanation computed now with the same functions (asset outside the day's top 20)"),
    "as.tech_ens": ("Ансамбль: LightGBM 30%, CatBoost 30%, ExtraTrees 20%, MLP 20%. Вклад признаков (SHAP) — только "
                    "для LightGBM-части и не является установленной причиной.",
                    "Ансамбль: LightGBM 30%, CatBoost 30%, ExtraTrees 20%, MLP 20%. Белгілер үлесі (SHAP) — тек "
                    "LightGBM бөлігі үшін және анықталған себеп емес.",
                    "Ensemble: LightGBM 30%, CatBoost 30%, ExtraTrees 20%, MLP 20%. Feature contributions (SHAP) "
                    "cover only the LightGBM part and are not an established cause."),
    "as.out_fail": ("отказ «{f}» через {k} дн.", "{k} күннен кейін «{f}» істен шығуы", "failure “{f}” in {k} d"),
    "as.out_fail_nok": ("отказ «{f}»", "«{f}» істен шығуы", "failure “{f}”"),
    "as.out_none": ("отказа в следующие 7 дней не было", "келесі 7 күнде істен шығу болған жоқ",
                    "no failure in the next 7 days"),
    # ---- deviation bars
    "dev.no_norm": ("нет нормы", "норма жоқ", "no norm"),
    "dev.now_norm": ("показание {v} {u}, норма {r}", "көрсеткіш {v} {u}, норма {r}", "reading {v} {u}, norm {r}"),
    "dev.na_load": ("показание {v} {u}; норма недоступна: в этот день нет данных о режиме",
                    "көрсеткіш {v} {u}; норма қолжетімсіз: бұл күні режим туралы дерек жоқ",
                    "reading {v} {u}; norm unavailable: no operating-mode data that day"),
    "dev.na_hist": ("показание {v} {u}; норма недоступна: мало истории", "көрсеткіш {v} {u}; норма қолжетімсіз: тарих аз",
                    "reading {v} {u}; norm unavailable: too little history"),
    "dev.d7": (", за 7 дн. {d}", ", 7 күнде {d}", ", 7-day change {d}"),
    "dev.stale": ("последнее показание {n} дн. назад", "соңғы көрсеткіш {n} күн бұрын", "last reading {n} d ago"),
    "reading.observed": ("измерено в выбранный день", "таңдалған күні өлшенген", "observed on selected day"),
    "reading.carried": ("перенесено: последнее показание {n} дн. назад",
                        "алдыңғы мән: соңғы көрсеткіш {n} күн бұрын", "carried forward: last reading {n} d ago"),
    "reading.unknown": ("возраст показания неизвестен", "көрсеткіштің мерзімі белгісіз", "reading age unknown"),
    # ---- explorer
    "ex.title": ("Оборудование на {d}", "{d}: жабдық", "Equipment on {d}"),
    "ex.lead": ("Найдите устройство по номеру, типу, цеху или уровню. Строка открывает карточку.",
                "Құрылғыны нөмірі, түрі, цехы немесе деңгейі бойынша табыңыз. Жол карточканы ашады.",
                "Find an asset by number, type, workshop or level. A row opens the asset."),
    "ex.cols": ("Столбцы", "Бағандар", "Columns"),
    "ex.cols_help": ("Устройство, уровень и оценка риска показаны всегда", "Құрылғы, деңгей және қауіп бағасы әрқашан көрсетіледі",
                     "Asset, level and risk score are always shown"),
    "tm.lead_short": ("Идите по прошлым дням: на каждом шаге — оценка риска отказа в ближайшие 7 дней по данным до этого дня. Исход открывается только в конце.",
                      "Өткен күндер бойынша жүріңіз: әр қадамда — сол күнге дейінгі деректер бойынша алдағы 7 күндегі істен шығу қаупінің бағасы. Нәтиже тек соңында ашылады.",
                      "Step through past days: each step shows the estimated seven-day failure risk from data up to that day. The outcome opens only at the end."),
    "tm.lead_more": ("Как устроена история прогнозов", "Болжамдар тарихы қалай жұмыс істейді", "How the replay works"),
    "me.more": ("Подробнее", "Толығырақ", "Details"),

    # ---- UX-11: reliability notices, navigation, fleet list
    "ctl.bad_day": ("Дата {d} вне данных этого источника ({a}–{b}). Показана дата по умолчанию.",
                    "{d} күні осы дереккөздің деректерінен тыс ({a}–{b}). Әдепкі күн көрсетілді.",
                    "Date {d} is outside this source ({a}–{b}). Showing the default date."),
    "dev.cap_note": ("› — отклонение больше шкалы ±200 %; точное значение указано справа.",
                     "› — ауытқу ±200 % шкаладан асады; нақты мәні оң жақта көрсетілген.",
                     "› — deviation beyond the ±200 % scale; the exact value is shown on the right."),
    # ---- UX-14: control panel, navigation layout, footer, legal pages
    "ctl.panel": ("Панель управления", "Басқару панелі", "Control Panel"),
    "ctl.panel_help": ("Язык, тема, крупный режим и расположение навигации", "Тіл, тақырып, ірі режим және навигация орны",
                       "Language, theme, Large Mode and navigation layout"),
    "ctl.theme": ("Тема", "Тақырып", "Theme"),
    "ctl.light": ("Светлая", "Ашық", "Light"),
    "ctl.dark": ("Тёмная", "Қараңғы", "Dark"),
    "ctl.layout": ("Навигация", "Навигация", "Navigation"),
    "ctl.layout.header": ("Шапка", "Жоғарғы жолақ", "Header"),
    "ctl.layout.sidebar": ("Боковая панель", "Бүйір панелі", "Sidebar"),
    "side.menu": ("Меню", "Мәзір", "Menu"),
    "side.close": ("Свернуть меню", "Мәзірді жию", "Collapse menu"),
    "side.primary": ("Основное", "Негізгі", "Main"),
    "side.more": ("Дополнительно", "Қосымша", "More tools"),
    "side.data": ("Данные и дата", "Деректер және күн", "Data and date"),
    "risk.disc": ("Оценка риска, а не гарантированный исход.", "Бұл тәуекелді бағалау, кепілдендірілген нәтиже емес.",
                  "Estimated risk, not a guaranteed outcome."),
    "foot.label": ("Сведения о данных и проекте", "Деректер мен жоба туралы мәлімет", "About the data and the project"),
    "foot.source": ("Источник: {s}. Выбранная дата: {d}.", "Дереккөз: {s}. Таңдалған күн: {d}.", "Source: {s}. Selected date: {d}."),
    "foot.disc": ("Оценки модели — вероятность отказа в ближайшие 7 дней по данным до выбранной даты. Они помогают решить, что осмотреть первым, и не заменяют осмотр, регламент и решение инженера.",
                  "Модель бағалары — таңдалған күнге дейінгі деректер бойынша алдағы 7 күнде істен шығу ықтималдығы. Олар алдымен нені тексеру керегін шешуге көмектеседі, бірақ тексеруді, регламентті және инженер шешімін алмастырмайды.",
                  "Model scores are the probability of a failure in the next 7 days from data up to the selected date. They help decide what to inspect first; they do not replace inspection, maintenance rules or an engineer's decision."),
    "foot.project": ("QORGA AI — командный проект для AI Hackathon 2026 (Семей), кейс «Предиктивное обслуживание». Демонстрация, а не сертифицированная промышленная система.",
                     "QORGA AI — AI Hackathon 2026 (Семей) үшін командалық жоба, «Болжамды техникалық қызмет көрсету» кейсі. Бұл демонстрация, сертификатталған өнеркәсіптік жүйе емес.",
                     "QORGA AI is a team project for AI Hackathon 2026 (Semey), Predictive Maintenance case. A demonstration, not a certified industrial system."),
    "foot.legal_draft": ("Правовые тексты — черновик, ожидают проверки владельцем проекта.", "Құқықтық мәтіндер — жоба иесінің тексеруін күтетін жоба нұсқа.",
                         "Legal texts are drafts pending the project owner's review."),
    "nav.privacy": ("Конфиденциальность", "Құпиялылық", "Privacy Policy"),
    "nav.terms": ("Условия использования", "Пайдалану шарттары", "Terms & Conditions"),
    "brand.placeholder": ("Временный логотип", "Уақытша логотип", "Placeholder logo"),
    "as.missing": ("Устройства {id} нет в данных «{s}» на {d}. Открыто {top}, первое по оценке риска.",
                   "{id} құрылғысы «{s}» деректерінде {d} күні жоқ. Қауіп бағасы бойынша бірінші {top} ашылды.",
                   "Asset {id} is not in “{s}” on {d}. Showing {top}, the highest risk score instead."),
    "as.back_to": ("Назад: {p}", "Артқа: {p}", "Back to {p}"),
    "ex.search_help": ("Часть номера, например 006 или A01", "Нөмірдің бір бөлігі, мысалы 006 немесе A01",
                       "Part of the ID, e.g. 006 or A01"),
    "ex.open_hint": ("Выберите строку, чтобы открыть карточку.", "Карточканы ашу үшін жолды таңдаңыз.",
                     "Select a row to open its card."),
    "ex.reset": ("Сбросить фильтры", "Сүзгілерді тазарту", "Clear filters"),
    # ---- UX-11: fault taxonomy applicability (organizer: cavitation = pumps; no winding on gearboxes)
    "fault.na": ("{f} (не применимо к типу «{t}»)", "{f} («{t}» түріне қолданылмайды)", "{f} (not applicable to a {t})"),
    "fault.na_note": ("Модель поставила первым вид «{f}», который по описанию организаторов не относится к типу «{t}». "
                      "Рядом показан наиболее вероятный применимый вид; исходный ответ модели не изменён и есть в технических деталях.",
                      "Модель бірінші орынға «{f}» түрін қойды, ол ұйымдастырушылардың сипаттамасы бойынша «{t}» түріне жатпайды. "
                      "Қасында ең ықтимал қолданылатын түр көрсетілген; модельдің бастапқы жауабы өзгертілмеген, техникалық мәліметтерде бар.",
                      "The model ranked “{f}” first, which the organizers' taxonomy does not apply to a {t}. "
                      "The most likely applicable type is shown next to it; the raw model output is unchanged in the technical details."),
    "fault.app": ("Наиболее вероятный применимый вид", "Ең ықтимал қолданылатын түр", "Most likely applicable type"),
    "fault.na_tag": ("не применимо к этому типу", "бұл түрге қолданылмайды", "not applicable to this type"),
    "as.tech_raw": ("Исходный ответ модели (fault_type, без изменений): {f}", "Модельдің бастапқы жауабы (fault_type, өзгеріссіз): {f}",
                    "Raw model output (fault_type, unchanged): {f}"),
    # ---- UX-11: overview first check, card sections
    "ov.check_first": ("Начать осмотр с", "Тексеруді бастау", "Check first"),
    "ov.check_val": ("{p} ({s}, связь условная)", "{p} ({s}, байланыс шартты)", "{p} ({s}; conceptual link)"),
    "as.sec_risk": ("Оценка риска и возможная неисправность", "Қауіп бағасы және ықтимал ақау", "Risk assessment and possible fault"),
    "as.sec_tech": ("Технические детали и метод", "Техникалық мәліметтер және әдіс", "Technical details and method"),
    # ---- UX-11: comparison summary
    "cmp.sum_title": ("Главные наблюдаемые различия", "Байқалған басты айырмашылықтар", "Main observed differences"),
    "cmp.sum_risk": ("Оценка риска на 7 дней: {a} {ra}, {b} {rb} (разница {d} п.п.).",
                     "7 күндік қауіп бағасы: {a} {ra}, {b} {rb} (айырма {d} п.п.).",
                     "7-day risk score: {a} {ra}, {b} {rb} ({d} p.p. apart)."),
    "cmp.sum_risk_same": ("Оценка риска на 7 дней близка: {a} {ra}, {b} {rb}.", "7 күндік қауіп бағасы жақын: {a} {ra}, {b} {rb}.",
                          "Similar 7-day risk scores: {a} {ra}, {b} {rb}."),
    "cmp.sum_sig": ("{s}: {a} {ca} к своей норме, {b} {cb}.", "{s}: {a} өз нормасына {ca}, {b} {cb}.",
                    "{s}: {a} {ca} vs its own norm, {b} {cb}."),
    "cmp.sum_none": ("По датчикам вероятных видов отказа отклонения от своих норм различаются не больше чем на {k} п.п.",
                     "Ықтимал ақау түрлерінің датчиктері бойынша өз нормаларынан ауытқулар {k} п.п.-дан артық ерекшеленбейді.",
                     "For the sensors of the likely fault types, deviations from each asset's own norm differ by at most {k} p.p."),
    "cmp.sum_load": ("Средняя нагрузка за {w} дней: {a} {la}%, {b} {lb}%.", "{w} күндегі орташа жүктеме: {a} {la}%, {b} {lb}%.",
                     "Average load over {w} days: {a} {la}%, {b} {lb}%."),
    "cmp.sum_note": ("Это наблюдаемые различия, а не диагноз: они не доказывают причину неисправности или разницы в оценках.",
                     "Бұл диагноз емес, байқалған айырмашылықтар: олар ақаудың немесе бағалардағы айырманың себебін дәлелдемейді.",
                     "Observed differences, not a diagnosis: they do not prove the cause of a fault or of the difference in scores."),
    # ---- UX-11: inspections export
    "ins.download": ("Скачать план (CSV)", "Жоспарды жүктеу (CSV)", "Download plan (CSV)"),
    # ---- UX-11: 3D part tooltips
    "m3d.tip_none": ("Нет показаний, связанных с этим узлом.", "Бұл тораппен байланысты көрсеткіштер жоқ.", "No readings linked to this part."),
    "pdesc.housing": ("Несущий корпус; по нему передаётся общая вибрация.", "Көтергіш корпус; жалпы діріл ол арқылы беріледі.",
                      "Load-bearing frame; overall vibration travels through it."),
    "pdesc.stator": ("Неподвижная часть с обмоткой; нагрев обмотки и ток.", "Орамы бар қозғалмайтын бөлік; орамның қызуы және ток.",
                     "Stationary core with the winding; winding heat and current."),
    "pdesc.rotor": ("Вращающаяся часть; дисбаланс даёт вибрацию 1×.", "Айналатын бөлік; теңгерімсіздік 1× дірілін береді.",
                    "Rotating part; imbalance shows as 1× vibration."),
    "pdesc.bearing": ("Опора вала; износ и смазка видны по нагреву и высокочастотной вибрации.",
                      "Білік тірегі; тозу мен майлау қызу және жоғары жиілікті діріл арқылы көрінеді.",
                      "Shaft support; wear and lubrication show in heat and high-band vibration."),
    "pdesc.bearing2": ("Опора вала с противоположной стороны.", "Біліктің қарсы жағындағы тірегі.", "Shaft support on the opposite end."),
    "pdesc.coupling": ("Соединение валов; расцентровка даёт вибрацию 2× и нагрев муфты.",
                       "Біліктердің қосылысы; ортаға келтірмеу 2× дірілін және муфтаның қызуын береді.",
                       "Shaft connection; misalignment shows as 2× vibration and coupling heat."),
    "pdesc.terminal": ("Подключение питания; связан с током двигателя.", "Қоректендіру қосылысы; қозғалтқыш тогымен байланысты.",
                       "Power connection; linked to motor current."),
    "pdesc.cowl": ("Кожух вентилятора охлаждения.", "Салқындату желдеткішінің қаптамасы.", "Cooling-fan cover."),
    "pdesc.base": ("Опорная рама и крепление.", "Тірек рамасы және бекіту.", "Support frame and mounting."),
    "pdesc.casing": ("Корпус насоса; давление и поток жидкости.", "Сорғы корпусы; сұйықтық қысымы мен ағыны.",
                     "Pump housing; liquid pressure and flow."),
    "pdesc.impeller": ("Рабочее колесо; кавитация и дисбаланс.", "Жұмыс доңғалағы; кавитация және теңгерімсіздік.",
                       "Impeller; cavitation and imbalance."),
    "pdesc.suction": ("Вход насоса; связан с расходом.", "Сорғының кірісі; шығынмен байланысты.", "Pump inlet; linked to flow."),
    "pdesc.discharge": ("Выход насоса; связан с давлением.", "Сорғының шығысы; қысыммен байланысты.", "Pump outlet; linked to pressure."),
    "pdesc.drive": ("Приводной двигатель; ток, нагрузка, нагрев обмотки.", "Жетек қозғалтқышы; ток, жүктеме, орамның қызуы.",
                    "Drive motor; current, load and winding heat."),
    "pdesc.blades": ("Крыльчатка; дисбаланс даёт вибрацию 1×.", "Қалақшалы доңғалақ; теңгерімсіздік 1× дірілін береді.",
                     "Fan wheel; imbalance shows as 1× vibration."),
    "pdesc.shroud": ("Обечайка и входной коллектор; общая вибрация.", "Қаптама және кіріс коллекторы; жалпы діріл.",
                     "Shroud and inlet; overall vibration."),
    "pdesc.gears": ("Зубчатая пара; износ и перегрузка.", "Тісті жұп; тозу және шамадан тыс жүктеме.", "Gear pair; wear and overload."),
    "pdesc.input": ("Быстроходный вал от двигателя; вибрация 1×, ток.", "Қозғалтқыштан келетін жылдам білік; 1× діріл, ток.",
                    "High-speed shaft from the motor; 1× vibration, current."),
    "pdesc.output": ("Тихоходный вал к механизму; нагрузка.", "Механизмге баратын баяу білік; жүктеме.",
                     "Low-speed shaft to the machine; load."),
    "pdesc.cover": ("Смотровая крышка корпуса.", "Корпустың қарау қақпағы.", "Housing inspection cover."),
    # ---- UX-11: model performance (validation, not hidden test)
    "me.perf_title": ("Качество модели на валидации", "Модельдің валидациядағы сапасы", "Model performance on validation"),
    "me.perf_lead": ("Проверка на прошлых периодах с устройствами, скрытыми от обучения. Это не результат на скрытом тесте организаторов. "
                     "Все числа взяты из отчётов в experiments/, сравнение с базовой моделью организаторов на тех же строках.",
                     "Оқытудан жасырылған құрылғылармен өткен кезеңдерде тексеру. Бұл ұйымдастырушылардың жасырын тестіндегі нәтиже емес. "
                     "Барлық сандар experiments/ есептерінен алынған, ұйымдастырушылардың базалық моделімен сол жолдарда салыстырылған.",
                     "Checked on past periods with assets held out of training. These are not scores on the organizers' hidden test. "
                     "Every number comes from the reports in experiments/, compared with the organizer baseline on the same rows."),
    "me.perf_metric": ("Показатель", "Көрсеткіш", "Measure"),
    "me.perf_model": ("Модель", "Модель", "Model"),
    "me.perf_base": ("Базовая", "Базалық", "Baseline"),
    "me.perf_ap": ("Average Precision, ранжирование риска (окна {w})", "Average Precision, қауіпті саралау ({w} терезелері)",
                   "Average Precision, risk ranking (windows {w})"),
    "me.perf_ap_pool": ("Average Precision, три непересекающихся окна, {n} строк", "Average Precision, үш қиылыспайтын терезе, {n} жол",
                        "Average Precision, three disjoint windows, {n} rows"),
    "me.perf_f1": ("Macro-F1, вид неисправности (окна {w})", "Macro-F1, ақау түрі ({w} терезелері)", "Macro-F1, fault type (windows {w})"),
    "me.perf_hi": ("Строки с оценкой ≥50%, после которых отказ произошёл в течение 7 дней", "Бағасы ≥50% жолдардан кейін 7 күн ішінде істен шығу болғандары",
                   "Rows scored ≥50% followed by a failure within 7 days"),
    "me.perf_false": ("Лишние осмотры в день при 5 осмотрах в день (окно {w})", "Күніне 5 тексеруде күніне артық тексерулер ({w} терезесі)",
                      "Unneeded inspections per day at 5 per day (window {w})"),
    "me.perf_det": ("Отказы, замеченные заранее (оценка ≥50%), из {n}", "Алдын ала байқалған істен шығулар (баға ≥50%), {n} ішінен",
                    "Failures flagged in advance (score ≥50%), of {n}"),
    "me.perf_lead3": ("Замечены за 3+ дня (полные эпизоды)", "3+ күн бұрын байқалды (толық эпизодтар)", "Flagged 3+ days ahead (complete episodes)"),
    "me.perf_leadmed": ("Медиана упреждения, дней", "Алдын ала ескертудің медианасы, күн", "Median lead time, days"),
    "me.perf_new_ap": ("Новые устройства: Average Precision (окна {w})", "Жаңа құрылғылар: Average Precision ({w} терезелері)",
                       "New assets: Average Precision (windows {w})"),
    "me.perf_new_det": ("Новые устройства: отказы, замеченные заранее, из {n}", "Жаңа құрылғылар: алдын ала байқалған істен шығулар, {n} ішінен",
                        "New assets: failures flagged in advance, of {n}"),
    "me.perf_defs": ("Average Precision (0–1) оценивает, насколько строки перед отказом стоят выше остальных; Macro-F1 (0–1) — точность вида "
                     "неисправности на строках перед отказом, в среднем по видам. Окно valA-B — дни A…B−1 обучающего периода; модель обучена на днях до окна. "
                     "Эпизод — непрерывная серия дней перед одним отказом; упреждение — дни от первой оценки ≥50% до отказа. "
                     "Лишний осмотр — осмотр устройства, у которого в следующие 7 дней отказа не было.",
                     "Average Precision (0–1) істен шығу алдындағы жолдардың қаншалықты жоғары тұрғанын бағалайды; Macro-F1 (0–1) — істен шығу "
                     "алдындағы жолдарда ақау түрінің дәлдігі, түрлер бойынша орташа. valA-B терезесі — оқыту кезеңінің A…B−1 күндері; модель терезеге дейінгі күндерде оқытылған. "
                     "Эпизод — бір істен шығу алдындағы үздіксіз күндер; алдын ала ескерту — ≥50% алғашқы бағадан істен шығуға дейінгі күндер. "
                     "Артық тексеру — келесі 7 күнде істен шықпаған құрылғыны тексеру.",
                     "Average Precision (0–1) measures how well rows before a failure rank above the rest; Macro-F1 (0–1) is fault-type accuracy "
                     "on rows before a failure, averaged over types. Window valA-B = days A…B−1 of the training period; the model was trained on days before it. "
                     "An episode is the run of days before one failure; lead time = days from the first score ≥50% to the failure. "
                     "An unneeded inspection is one of an asset that did not fail in the next 7 days."),
    "ex.search": ("Поиск", "Іздеу", "Search"),
    "ex.type": ("Тип", "Түрі", "Type"),
    "ex.shop": ("Цех", "Цех", "Workshop"),
    "ex.all_shops": ("все цеха", "барлық цехтар", "all workshops"),
    "ex.priority": ("Уровень", "Деңгей", "Level"),
    "ex.shown": ("Показано {k} из {n}.", "{n} ішінен {k} көрсетілді.", "Showing {k} of {n}."),
    "ex.empty": ("Под фильтры не попало ни одного устройства. Сбросьте часть фильтров.",
                 "Сүзгілерге бірде-бір құрылғы сәйкес келмеді. Сүзгілердің бір бөлігін алып тастаңыз.",
                 "No assets match these filters. Clear some of them."),
    "col.level": ("Уровень", "Деңгей", "Level"),
    "col.asset": ("Устройство", "Құрылғы", "Asset"),
    "col.type": ("Тип", "Түрі", "Type"),
    "col.shop": ("Цех", "Цех", "Workshop"),
    "col.risk": ("Риск 7 дн.", "7 күндік қауіп", "7-day risk"),
    "col.trend": ("Тренд 14 дн., %", "14 күндік үрдіс, %", "14-day trend, %"),
    "col.fault": ("Вид, если отказ", "Істен шықса, түрі", "Fault type if it fails"),
    "col.hist": ("История, дн.", "Тарих, күн", "History, d"),
    "col.hist_help": ("Дней наблюдения; меньше 30 — оценке доверять ограниченно",
                      "Бақылау күндері; 30-дан аз болса — бағаға сенім шектеулі",
                      "Days observed; under 30 means trust the score with caution"),
    # ---- compare
    "cmp.title": ("Похожие устройства, разный риск", "Ұқсас құрылғылар, қауіп әртүрлі", "Similar assets, different risk"),
    "cmp.lead": ("Только сопоставимые: тот же тип и номинал, похожие нагрузка (±{l} п.п.) и температура среды "
                 "(±{a} °C) за {w} дней. Ближайшие по режиму — первыми.",
                 "Тек салыстыруға болатындар: түрі мен номиналы бірдей, соңғы {w} күндегі жүктемесі (±{l} п.п.) "
                 "және орта температурасы (±{a} °C) ұқсас. Режимі ең жақындары — бірінші.",
                 "Comparable assets only: same type and ratings, similar load (±{l} pp) and ambient temperature "
                 "(±{a} °C) over {w} days. Closest operating conditions first."),
    "cmp.asset": ("Устройство", "Құрылғы", "Asset"),
    "cmp.peer": ("Сравнить с", "Салыстыру", "Compare with"),
    "cmp.peer_fmt": ("{id}, {risk}, нагрузка {dl} п.п.", "{id}, {risk}, жүктеме {dl} п.п.", "{id}, {risk}, load {dl} pp"),
    "cmp.peer_help": ("Сначала устройства с самым похожим режимом работы", "Алдымен жұмыс режимі ең ұқсас құрылғылар",
                      "Assets with the most similar operating conditions first"),
    "cmp.none": ("Для {id} нет сопоставимых устройств: у остальных другой тип, номинал или режим работы. Сравнение "
                 "не строится. Отсутствие пары не означает исправность.",
                 "{id} үшін салыстыруға болатын құрылғы жоқ: қалғандарының түрі, номиналы немесе жұмыс режимі басқа. "
                 "Салыстыру жасалмайды. Жұбының болмауы ақаусыздықты білдірмейді.",
                 "No comparable assets for {id}: the others differ in type, ratings or operating conditions. No "
                 "comparison is drawn; having no peer does not mean the asset is healthy."),
    "cmp.same_title": ("Что одинаково", "Не бірдей", "What matches"),
    "cmp.chk_type": ("тип: {t}", "түрі: {t}", "type: {t}"),
    "cmp.chk_rating": ("номинал: {kw} кВт, {rpm} об/мин", "номиналы: {kw} кВт, {rpm} айн/мин",
                       "ratings: {kw} kW, {rpm} rpm"),
    "cmp.chk_load": ("нагрузка за {w} дн.: {a}% и {b}%", "{w} күндегі жүктеме: {a}% және {b}%",
                     "load over {w} d: {a}% and {b}%"),
    "cmp.chk_amb": ("температура среды: {a} и {b} °C", "орта температурасы: {a} және {b} °C", "ambient: {a} and {b} °C"),
    "cmp.chk_shop": ("цех: {a} и {b}", "цех: {a} және {b}", "workshop: {a} and {b}"),
    "cmp.chk_hist": ("история: {a} и {b} дн.", "тарих: {a} және {b} күн", "history: {a} and {b} d"),
    "cmp.risk_title": ("Оценка риска, 30 дней", "Қауіп бағасы, 30 күн", "Risk score, 30 days"),
    "cmp.sens_title": ("Чем отличаются показания", "Көрсеткіштер немен ерекшеленеді", "How the readings differ"),
    "cmp.sens_sub": ("Отклонение каждого устройства от своей нормы, по датчикам вероятных видов отказа.",
                     "Әр құрылғының өз нормасынан ауытқуы, ықтимал ақау түрлерінің датчиктері бойынша.",
                     "Each asset's deviation from its own norm, for the sensors of the likely fault types."),
    "cmp.note": ("Разница в показаниях не доказывает причину различия в оценке риска.",
                 "Көрсеткіштердегі айырма қауіп бағасындағы айырмашылықтың себебін дәлелдемейді.",
                 "A difference in readings does not prove why the risk scores differ."),
    "cmp.peers_n": ("Сопоставимых устройств: {n}", "Салыстыруға болатын құрылғылар: {n}", "Comparable assets: {n}"),
    # ---- calendar / plan
    "cal.title": ("План осмотров по {d}", "{d} дейінгі тексеру жоспары", "Inspection plan through {d}"),
    "cal.lead": ("Цвет ячейки — сколько устройств требовали внимания (▲ и ◆). Это нагрузка по прогнозам каждого дня, "
                 "а не даты отказов. Будущее не показывается.",
                 "Ұяшық түсі — назар аударуды қажет еткен құрылғылар саны (▲ және ◆). Бұл әр күнгі болжамдар "
                 "бойынша жүктеме, істен шығу күндері емес. Болашақ көрсетілмейді.",
                 "Cell colour = how many assets needed attention (▲ and ◆). This is each day's forecast workload, "
                 "not failure dates. The future is not shown."),
    "cal.capacity": ("Осмотров в день", "Күніне тексеру", "Inspections per day"),
    "ins.title": ("Осмотры на {d}", "{d}: тексерулер", "Inspections on {d}"),
    "ins.lead": ("Сначала самые высокие оценки риска, не больше выбранного числа осмотров в день. Строка открывает карточку.",
                 "Алдымен ең жоғары қауіп бағалары, күніне таңдалған тексеру санынан аспайды. Жол карточканы ашады.",
                 "Highest risk scores first, up to the chosen number of inspections per day. A row opens the asset."),
    "ins.load_title": ("Нагрузка по дням", "Күндер бойынша жүктеме", "Workload by day"),
    "ins.load_sub": ("Нажмите на день, чтобы увидеть его план.", "Жоспарын көру үшін күнді басыңыз.",
                     "Select a day to see its plan."),
    "cal.day": ("День", "Күн", "Day"),
    "cal.day_fmt": ("{d}: требовали внимания {a}", "{d}: назар қажет {a}", "{d}: {a} needed attention"),
    "cal.queue_title": ("План на {d}", "{d}: жоспар", "Plan for {d}"),
    "cal.queue_sub": ("{k} осмотров при лимите {c} в день; ▲ {h} и ◆ {m} в уровнях внимания.",
                      "Күніне {c} шегінде {k} тексеру; назар деңгейлерінде ▲ {h} және ◆ {m}.",
                      "{k} inspections at a limit of {c} per day; ▲ {h} and ◆ {m} in the attention levels."),
    "cal.plan_note": ("План по оценкам риска, а не по датам отказов; устройство может попадать в план несколько дней подряд.",
                      "Жоспар істен шығу күндері бойынша емес, қауіп бағалары бойынша; құрылғы жоспарға бірнеше күн "
                      "қатарынан кіруі мүмкін.",
                      "The plan follows risk scores, not failure dates; an asset can appear several days in a row."),
    "cal.goto": ("Открыть этот день в обзоре", "Бұл күнді шолуда ашу", "Open this day in the overview"),
    "cal.after": ("после выбранной даты", "таңдалған күннен кейін", "after the selected date"),
    "cal.nodata": ("нет данных", "дерек жоқ", "no data"),
    "cal.cell": ("{d}: ▲ осмотреть {h}, ◆ наблюдать {m}", "{d}: ▲ тексеру {h}, ◆ бақылау {m}",
                 "{d}: ▲ inspect {h}, ◆ monitor {m}"),
    "cal.legend": ("меньше", "аз", "fewer"),
    "cal.legend2": ("больше устройств требовали внимания", "назар қажет құрылғылар көбірек", "more assets needed attention"),
    # ---- time machine
    "tm.title": ("Предупредила бы модель заранее?", "Модель алдын ала ескертер ме еді?",
                 "Would the model have warned in advance?"),
    "tm.lead": ("Выберите случай и идите по дням вперёд. На каждом шаге модель видит только прошлое; среди случаев "
                "есть и отказы, и устройства без отказа. Исход откроется только по кнопке.",
                "Жағдайды таңдап, күндер бойынша алға жүріңіз. Әр қадамда модель тек өткенді көреді; жағдайлар "
                "арасында істен шығулар да, ақаусыз құрылғылар да бар. Нәтиже тек батырма арқылы ашылады.",
                "Pick a case and step forward day by day. At every step the model sees only the past; the cases "
                "include failures and assets without one. The outcome opens only on request."),
    "tm.lead2": ("Предупредила бы модель заранее? Выберите случай и идите по дням. На каждом шаге — оценка риска отказа "
                 "в ближайшие 7 дней, рассчитанная только по данным до этого дня. Среди случаев есть и отказы, и устройства "
                 "без отказа. Исход открывается только по кнопке в конце.",
                 "Модель алдын ала ескертер ме еді? Жағдайды таңдап, күндер бойынша жүріңіз. Әр қадамда — тек сол күнге "
                 "дейінгі деректер бойынша есептелген алдағы 7 күндегі істен шығу қаупінің бағасы. Жағдайлар арасында "
                 "істен шығулар да, ақаусыз құрылғылар да бар. Нәтиже тек соңындағы батырма арқылы ашылады.",
                 "Would the model have warned in advance? Pick a case and step through the days. Each step shows the "
                 "estimated seven-day failure risk, computed only from data up to that day. Cases include failures and "
                 "assets without one. The outcome opens only with the button at the end."),
    "tm.risk_label": ("Оценка риска отказа в ближайшие 7 дней", "Алдағы 7 күндегі істен шығу қаупінің бағасы",
                      "Estimated seven-day failure risk"),
    "tm.when": ("{d}, день {i} из {n}", "{d}, {n} күннің {i}-сі", "{d}, day {i} of {n}"),
    "tm.delta": ("{d} п.п. к предыдущему дню", "алдыңғы күнге қарағанда {d} п.п.", "{d} pp vs the previous day"),
    "tm.delta0": ("первый день случая", "жағдайдың бірінші күні", "first day of the case"),
    "tm.fault_cat": ("Возможная категория неисправности, если отказ произойдёт", "Егер істен шықса, ақаудың ықтимал санаты",
                     "Possible fault category if failure occurs"),
    "tm.day_pick": ("День случая", "Жағдай күні", "Case day"),
    "tm.play_end": ("Воспроизвести до конца", "Соңына дейін ойнату", "Play to the end"),
    "tm.region_title": ("Предлагаемая зона осмотра", "Ұсынылатын тексеру аймағы", "Suggested inspection area"),
    "tm.region": ("Предлагаемая зона осмотра по отклонению датчика: {p}. Это условная связь датчика с узлом, а не "
                  "подтверждённая неисправность.",
                  "Датчик ауытқуы бойынша ұсынылатын тексеру аймағы: {p}. Бұл датчик пен тораптың шартты байланысы, "
                  "расталған ақау емес.",
                  "Suggested inspection region based on sensor deviation: {p}. This is a conceptual sensor-to-part "
                  "link, not a confirmed fault."),
    "tm.region_none": ("Нет показаний, связанных с вероятной категорией, на этот день.",
                       "Бұл күні ықтимал санатпен байланысты көрсеткіштер жоқ.",
                       "No readings linked to the likely category on this day."),
    "tm.alert_days": ("Дней с оценкой ≥50% до этого дня: {k}", "Осы күнге дейін ≥50% бағасы бар күндер: {k}",
                      "Days at ≥50% so far: {k}"),
    "tm.out_title": ("Исторический исход", "Тарихи нәтиже", "Historical outcome"),
    "tm.out_hint": ("Исход взят из меток ретроспективы, модель их не видела. Кнопка доступна на последнем дне случая.",
                    "Нәтиже ретроспектива белгілерінен алынған, модель оларды көрмеген. Батырма жағдайдың соңғы күнінде қолжетімді.",
                    "The outcome comes from retrospective labels the model never saw. The button unlocks on the last day of the case."),
    "tm.nodata": ("Нет данных ретроспективы. Выполните python src/build_backtest.py.",
                  "Ретроспектива деректері жоқ. python src/build_backtest.py іске қосыңыз.",
                  "No retrospective data. Run python src/build_backtest.py."),
    "tm.case": ("Случай", "Жағдай", "Case"),
    "tm.case_fmt": ("Случай {n}: {t} {id}, {a}–{b}", "{n}-жағдай: {t} {id}, {a}–{b}", "Case {n}: {t} {id}, {a}–{b}"),
    "tm.first": ("В начало", "Басына", "To start"),
    "tm.prev": ("День назад", "Бір күн артқа", "Previous day"),
    "tm.next": ("День вперёд", "Бір күн алға", "Next day"),
    "tm.last": ("В конец", "Соңына", "To end"),
    "tm.play": ("Воспроизвести", "Ойнату", "Play"),
    "tm.day_of": ("День {i} из {n}", "{n} күннің {i}-сі", "Day {i} of {n}"),
    "tm.rank": ("место {r} из {n} в дневном рейтинге", "күндік рейтингте {n} ішінен {r}-орын", "rank {r} of {n} that day"),
    "tm.first_alert": ("первая оценка ≥50%: {d}", "алғашқы ≥50% баға: {d}", "first score ≥50%: {d}"),
    "tm.seen": ("Что видела модель на {d}", "{d}: модель нені көрді", "What the model saw on {d}"),
    "tm.reveal": ("Показать исход", "Нәтижені көрсету", "Reveal the outcome"),
    "tm.reveal_help": ("Сначала дойдите до последнего дня случая", "Алдымен жағдайдың соңғы күніне жетіңіз",
                       "First step to the last day of the case"),
    "tm.out_fail": ("Исход: отказ «{f}» {d}.", "Нәтиже: {d} күні «{f}» істен шығуы.", "Outcome: failure “{f}” on {d}."),
    "tm.out_lead": (" Модель впервые дала оценку ≥50% {a}, за {k} дн. до отказа.",
                    " Модель алғаш рет {a} күні ≥50% баға берді, істен шығудан {k} күн бұрын.",
                    " The model first scored ≥50% on {a}, {k} d before the failure."),
    "tm.out_miss": (" Оценка не поднималась до 50% (максимум {p}): модель этот отказ пропустила.",
                    " Баға 50%-ға көтерілмеді (ең жоғарысы {p}): модель бұл істен шығуды өткізіп алды.",
                    " The score never reached 50% (max {p}): the model missed this failure."),
    "tm.out_top10": (" В дневной топ-10 устройство впервые попало {d}.", " Құрылғы күндік топ-10-ға алғаш рет {d} күні кірді.",
                     " It first entered the daily top 10 on {d}."),
    "tm.out_none": ("Исход: отказа в этом окне и в 7 днях после него не было.",
                    "Нәтиже: бұл кезеңде және одан кейінгі 7 күнде істен шығу болған жоқ.",
                    "Outcome: no failure in this window or in the 7 days after it."),
    "tm.out_max": (" Максимальная оценка за окно — {p}", " Кезеңдегі ең жоғары баға — {p}", " Highest score in the window: {p}"),
    "tm.false_alarm": (" (ложная тревога: оценка ≥50% без отказа).", " (жалған дабыл: істен шығусыз ≥50% баға).",
                       " (false alarm: a score ≥50% without a failure)."),
    "tm.label_src": ("Исход взят из меток ретроспективы; модель их не видела.",
                     "Нәтиже ретроспектива белгілерінен алынған; модель оларды көрмеген.",
                     "The outcome comes from the retrospective labels; the model never saw them."),
    "tm.chart_aria": ("Оценка риска по дням случая", "Жағдай күндері бойынша қауіп бағасы", "Risk score per day of the case"),
    "tm.playhead": ("день", "күн", "day"),
    # ---- 3D explorer
    "m3d.aria": ("Условная 3D-модель: {t}. Стрелки поворачивают, плюс и минус меняют масштаб, 0 сбрасывает вид.",
                 "Шартты 3D-модель: {t}. Бағыттауыштар бұрады, плюс пен минус масштабты өзгертеді, 0 көріністі қалпына келтіреді.",
                 "Conceptual 3D model: {t}. Arrow keys rotate, plus and minus zoom, 0 resets the view."),
    "m3d.zoom_in": ("Приблизить", "Жақындату", "Zoom in"),
    "m3d.zoom_out": ("Отдалить", "Алыстату", "Zoom out"),
    "m3d.reset": ("Сбросить вид", "Көріністі қалпына келтіру", "Reset view"),
    "m3d.explode": ("Разнести узлы", "Тораптарды ажырату", "Explode parts"),
    "m3d.cut": ("Разрез", "Қима", "Cutaway"),
    "m3d.full": ("Во весь экран", "Толық экран", "Full screen"),
    "m3d.parts": ("Узлы", "Тораптар", "Parts"),
    "m3d.no_read": ("Нет показаний, связанных с этим узлом.", "Бұл тораппен байланысты көрсеткіштер жоқ.",
                    "No readings linked to this part."),
    "m3d.concept": ("Связь датчиков с узлами условная: места установки в данных не указаны.",
                    "Датчиктердің тораптармен байланысы шартты: орнату орындары деректерде көрсетілмеген.",
                    "Sensor-to-part links are conceptual: mounting positions are not in the data."),
    "m3d.hint": ("Перетащите, чтобы повернуть. Выберите узел, чтобы увидеть показания.",
                 "Бұру үшін сүйреңіз. Көрсеткіштерді көру үшін торапты таңдаңыз.",
                 "Drag to rotate. Select a part to see its readings."),
    "m3d.fallback": ("Интерактивная модель недоступна. Показания по узлам:",
                     "Интерактивті модель қолжетімсіз. Тораптар бойынша көрсеткіштер:",
                     "Interactive model unavailable. Readings by part:"),
    "m3d.region": ("Предлагаемая зона осмотра по отклонению датчика (условно, не подтверждённое повреждение).",
                   "Датчик ауытқуы бойынша ұсынылатын тексеру аймағы (шартты, расталған зақым емес).",
                   "Suggested inspection region based on sensor deviation (conceptual, not confirmed damage)."),
    "m3d.model": ("3D-модель", "3D-модель", "3D model"),
    "m3d.std": ("Стандартная", "Стандартты", "Standard"),
    "m3d.hd": ("Детальная (прототип)", "Толық (прототип)", "Detailed (prototype)"),
    "m3d.hd_note": ("Детальная модель двигателя — оригинальная процедурная геометрия, прототип для оценки. "
                    "Узлы, показания и связи датчиков те же, что у стандартной.",
                    "Қозғалтқыштың толық моделі — түпнұсқа процедуралық геометрия, бағалауға арналған прототип. "
                    "Тораптар, көрсеткіштер және датчик байланыстары стандарттағыдай.",
                    "The detailed motor is original procedural geometry, a prototype for review. Parts, readings and "
                    "sensor links are the same as in the standard model."),
    "m3d.close": ("Закрыть", "Жабу", "Close"),
}

# Least certain Kazakh wording (grammar or terminology) — first in line for native review.
KK_REVIEW = ["ov.claim_hi", "ov.reveal_msg", "rank", "tm.day_of", "cal.day_fmt", "m3d.aria", "m3d.explode",
             "cmp.same_title", "as.since", "ov.queue_sep", "ctl.big", "nav.more_help", "more.compare",
             "more.timemachine", "ctl.display", "ins.lead", "ins.load_sub", "as.flow_more", "me.lead", "me.rule_past",
             "me.rule_text", "nav.timemachine", "more.timemachine", "tm.lead2", "tm.delta", "tm.fault_cat",
             "tm.region", "tm.alert_days", "tm.out_hint", "tm.when", "m3d.region", "m3d.hd", "m3d.hd_note",
             "reading.observed", "reading.carried", "reading.unknown", "as.check_item", "dev.now_norm", "dev.na_load", "dev.na_hist", "ex.cols_help", "tm.lead_short", "tm.lead_more",
             "ctl.bad_day", "as.missing", "fault.na", "fault.na_note", "fault.app", "ov.check_val", "as.sec_risk", "cmp.sum_risk",
             "cmp.sum_sig", "cmp.sum_none", "cmp.sum_note", "me.perf_lead", "me.perf_hi", "me.perf_false", "me.perf_defs",
             "pdesc.housing", "pdesc.bearing", "pdesc.coupling", "pdesc.input", "pdesc.output", "dev.cap_note",
             "ctl.panel", "ctl.panel_help", "ctl.theme", "ctl.light", "ctl.dark", "ctl.layout", "ctl.layout.header",
             "ctl.layout.sidebar", "side.primary", "side.more", "side.data", "risk.disc", "foot.label", "foot.source",
             "foot.disc", "foot.project", "foot.legal_draft", "nav.privacy", "nav.terms", "brand.placeholder", "side.menu", "side.close"]

# Conceptual equipment parts (names only; mounting positions of sensors are NOT in the data).
PARTS = {
    "housing": ("корпус", "корпус", "housing"),
    "stator": ("статор и обмотка", "статор және орам", "stator and winding"),
    "rotor": ("ротор", "ротор", "rotor"),
    "bearing": ("подшипниковый узел", "мойынтірек торабы", "bearing assembly"),
    "bearing2": ("задний подшипник", "артқы мойынтірек", "rear bearing"),
    "coupling": ("вал и муфта", "білік және муфта", "shaft and coupling"),
    "terminal": ("клеммная коробка", "клеммалық қорап", "terminal box"),
    "cowl": ("кожух вентилятора", "желдеткіш қаптамасы", "fan cowl"),
    "base": ("основание", "негіз", "base"),
    "casing": ("спиральный корпус", "спиральды корпус", "volute casing"),
    "impeller": ("рабочее колесо", "жұмыс доңғалағы", "impeller"),
    "suction": ("всасывающий патрубок", "сору келтеқұбыры", "suction nozzle"),
    "discharge": ("напорный патрубок", "айдау келтеқұбыры", "discharge nozzle"),
    "drive": ("приводной двигатель", "жетек қозғалтқышы", "drive motor"),
    "blades": ("крыльчатка", "қалақшалы доңғалақ", "fan wheel"),
    "shroud": ("обечайка и коллектор", "қаптама және коллектор", "shroud and inlet"),
    "gears": ("зубчатая пара", "тісті жұп", "gear pair"),
    "input": ("быстроходный вал", "жылдам айналатын білік", "input shaft"),
    "output": ("тихоходный вал", "баяу айналатын білік", "output shaft"),
    "cover": ("смотровая крышка", "қарау қақпағы", "inspection cover"),
}


def part(code: str, lang: str) -> str:
    return PARTS[code][LANGS.index(lang_of(lang))]


def tr(key: str, lang: str, **values) -> str:
    """One UI string in the selected language; values are inserted with str.format."""
    text = S[key][LANGS.index(lang_of(lang))]
    return text.format(**values) if values else text


def plural_ru(n: int, one: str, few: str, many: str) -> str:
    n10, n100 = n % 10, n % 100
    return one if n10 == 1 and n100 != 11 else few if 2 <= n10 <= 4 and not 12 <= n100 <= 14 else many


def band_label(band: str, lang: str, short: bool = False) -> str:
    return tr(f"band.{band}.short" if short else f"band.{band}", lang)


def band_range(band: str, lang: str) -> str:
    return tr(f"band.{band}.range", lang)


WEEKDAYS = {"ru": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"], "kk": ["Дс", "Сс", "Ср", "Бс", "Жм", "Сб", "Жс"],
            "en": ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]}
MONTHS = {"ru": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь",
                 "ноябрь", "декабрь"],
          "kk": ["қаңтар", "ақпан", "наурыз", "сәуір", "мамыр", "маусым", "шілде", "тамыз", "қыркүйек", "қазан",
                 "қараша", "желтоқсан"],
          "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                 "November", "December"]}


# ------------------------------------------------------------------------------------- explanations
_REF_EN = {"own": "this asset's norm", "type": "the typical norm for this equipment type",
           "own_load": "this asset's norm for the operating mode", "type_load": "the typical norm for the operating mode"}
_STATUS_EN = {"high": "high priority", "medium": "medium priority", "low": "low priority"}


def reading_freshness(age_days, lang: str) -> str:
    """Describe existing age metadata; missing age never implies today's observation."""
    if age_days is None:
        return tr("reading.unknown", lang)
    age = float(age_days)
    if not math.isfinite(age):
        return tr("reading.unknown", lang)
    if age < 0 or not age.is_integer():
        raise ValueError("reading age must be a nonnegative number of whole days")
    return tr("reading.carried", lang, n=int(age)) if age else tr("reading.observed", lang)


def _signal_en(ev: dict) -> str:
    _col, u0, _ru, _kk = SIGNALS[ev["signal"]]
    u = UNIT_EN.get(u0, u0)
    v, ref, pct, d7 = ev["value"], ev["reference"], ev["change_pct"], ev["delta_7d"]
    a = ev.get("age_days", 0)
    age = int(a) if a is not None and a == a else 0
    s = f"{SIGNAL_EN[ev['signal']]}: {_fmt(v, u0)} {u}"
    if ref == ref and pct == pct:
        word = "above" if pct >= 0 else "below"
        ctx = ""
        if ev.get("ref_source") in ("own_load", "type_load"):
            load, amb = ev.get("load_pct"), ev.get("ambient_temp_c")
            if load is not None and amb is not None and load == load and amb == amb:
                ctx = f"; operating mode that day: load {load:.0f}%, ambient temperature {amb:.1f} °C"
        s += f" — {abs(pct):.0f}% {word} {_REF_EN.get(ev['ref_source'], _REF_EN['type'])} ({_fmt(ref, u0)} {u}{ctx})"
    if d7 == d7:
        s += f"; change over 7 days: {_fmt(d7, u0, True)} {u}"
    if age:
        s += f" (last reading {age} d ago — no data today)"
    return s + "."


def _headline_en(risk: float, code: str, band: dict | None) -> str:
    st = status(risk)
    obs = band.get("observed_rate") if band else None
    s = f"Estimated risk of failure in the next 7 days: {fmt_risk(risk)} ({_STATUS_EN[st]})."
    if obs is not None:
        s += f" In validation, at such scores a failure within 7 days occurred in {fmt_rate(obs)} of cases."
    s += {"low": " A low score does not guarantee the equipment is healthy.", "high": " Inspect first.",
          "medium": " An inspection is recommended."}[st]
    return s + f" If a failure occurs, the most likely type: {FAULT_EN[code]}."


def _drivers_en(families: list[str]) -> str:
    names = ", ".join(FAMILY_EN[f] for f in families)
    return ("Feature contributions (SHAP) cover only the LightGBM part of the ensemble (30% weight); the other "
            "components (CatBoost 30%, ExtraTrees 20%, MLP 20%) are not decomposed. Only factors that raise the score "
            f"are shown: {names}. This is a contribution to the model's score, not an established cause of the fault.")


def _short_history_en(hist_days: int, cold: dict | None) -> str:
    s = (f"⚠ Short observation history ({hist_days} d): some norms are typical values for the equipment type, "
         "so trust the risk score with caution.")
    if cold:
        s += (f" In validation, for equipment in its first 14 days of observation the mean risk score was "
              f"{cold['mean_risk']:.1%} with an actual failure rate of {cold['pos_rate']:.1%}.")
    return s


def explanation(row: dict, evidence: list[dict], driver_families: list[str], lang: str,
                band: dict | None = None, cold: dict | None = None) -> list[str]:
    """RU/KZ: the audited pm.texts lines unchanged. EN: the same structure and the same numbers."""
    if lang != "en":
        return render_explanation(row, evidence, driver_families, lang, band, cold)
    lines = []
    if row["hist_days"] < SHORT_HISTORY_DAYS:
        lines.append(_short_history_en(int(row["hist_days"]), cold))
    lines.append(_headline_en(row["risk_7d"], row["fault_type"], band))
    lines += [f"- {_signal_en(e)}" for e in evidence]
    if driver_families:
        lines.append(_drivers_en(driver_families))
    return lines


__all__ = ["LANGS", "LANG_LABEL", "LANG_NAME", "S", "PARTS", "KK_REVIEW", "tr", "fault", "atype", "signal", "unit",
           "shop", "part", "band_label", "band_range", "plural_ru", "explanation", "WEEKDAYS", "MONTHS", "DECIMALS",
           "FAMILY_NAMES", "lang_of"]
