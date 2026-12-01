"""Privacy Policy and Terms (UX-14) — DRAFTS pending the owner's review. Only verified facts:
- published data: inventory of Sungatss/qorga-ai (QA-13, docs/DEPLOY.md "Какие данные публикуются");
- storage, cookies and third-party requests: observed in Chromium on 2026-12-01 (local server and the public URL);
- `gatherUsageStats = false` in .streamlit/config.toml.
Nothing here asserts a retention period, a legal basis, a certification, a jurisdiction or the organizers' permission:
those are listed under OWNER_REVIEW and shown on the pages."""

OBSERVED = "01.12.2026"

PRIVACY = {
    "ru": [
        ("Что это за сайт", [
            "QORGA AI — демонстрационное веб-приложение командного проекта для AI Hackathon 2026 (Семей), кейс «Предиктивное обслуживание». "
            "Регистрации, учётных записей, форм и загрузки файлов посетителями нет."]),
        ("Какие данные показаны на сайте", [
            "Данные кейса хакатона, полученные от организаторов: история показаний датчиков по 288 устройствам (все 60 000 строк обучающего и 12 000 строк тестового набора, все столбцы, кроме будущей метки отказа `fault_7d`) и паспортные данные устройств.",
            "Для ретроспективы — известные организаторам исходы (`actual_fault`, `days_to_failure`) для 12 000 строк дней 200–249; на страницах они скрыты, пока посетитель их не откроет.",
            "Производные данные: оценки модели, признаки отклонения от нормы, коэффициенты нормирования. Сами обученные модели не публикуются.",
            "Эти файлы лежат в открытом репозитории GitHub `Sungatss/qorga-ai`, из которого запускается сайт.",
            "Персональных данных о людях в этих наборах мы не выявили; разрешение организаторов на публикацию сообщено командой, письменного подтверждения в репозитории нет (см. «Требует проверки»)."]),
        ("Где работает сайт", [
            "Сайт размещён на Streamlit Community Cloud (облачная платформа Streamlit). Платформа обслуживает запросы, хранит журналы работы приложения и может обрабатывать технические данные посетителей по своим правилам. Журналы приложения видит только владелец учётной записи на share.streamlit.io."]),
        ("Что сохраняется в браузере", [
            f"Наблюдалось {OBSERVED} (Chromium). Само приложение: cookie безопасности Streamlit `_streamlit_xsrf`; в localStorage — выбранная тема Streamlit; в sessionStorage — служебная отметка проверки темы (только если тема страницы не совпала с выбранной, до закрытия вкладки).",
            "Настройки (язык, тема, крупный режим, источник, дата, устройство, вид навигации) хранятся в адресе страницы и в сеансе на сервере. Ссылка, которой вы поделились, передаёт эти настройки получателю.",
            "Страница платформы на публичном адресе дополнительно устанавливает свои cookie и обращается к сервисам аналитики и мониторинга (наблюдались Google Analytics и Tag Manager, DoubleClick, Segment, Heap, Datadog, страница статуса Streamlit). Этим управляет платформа, а не код приложения."]),
        ("Внешние запросы", [
            "Браузер загружает шрифты с fonts.gstatic.com (Google). Шрифт Onest и код интерактивных элементов загружаются с адреса самого приложения. Приложение не обращается к внешним API и языковым моделям; тексты пояснений собираются из чисел по шаблонам.",
            "Отправка статистики Streamlit из приложения отключена (`gatherUsageStats = false`); на аналитику платформы эта настройка не влияет."]),
        ("Ограничения", [
            "Мы не храним и не обрабатываем данные посетителей сверх того, что описано выше, но не можем дать гарантий за платформу размещения и её партнёров. Сроки хранения их журналов и cookie определяются их правилами."]),
    ],
    "kk": [
        ("Бұл қандай сайт", [
            "QORGA AI — AI Hackathon 2026 (Семей) үшін командалық жобаның демонстрациялық веб-қосымшасы, «Болжамды техникалық қызмет көрсету» кейсі. Тіркелу, есептік жазба, нысандар және келушілердің файл жүктеуі жоқ."]),
        ("Сайтта қандай деректер көрсетіледі", [
            "Ұйымдастырушылардан алынған хакатон кейсінің деректері: 288 құрылғы бойынша датчик көрсеткіштерінің тарихы (оқыту жиынының барлық 60 000 жолы және тест жиынының 12 000 жолы, болашақ ақау белгісі `fault_7d`-дан басқа барлық бағандар) және құрылғылардың төлқұжат деректері.",
            "Ретроспектива үшін — 200–249 күндердің 12 000 жолы бойынша ұйымдастырушыларға белгілі нәтижелер (`actual_fault`, `days_to_failure`); беттерде олар келуші ашқанша жасырын тұрады.",
            "Туынды деректер: модель бағалары, нормадан ауытқу белгілері, нормалау коэффициенттері. Оқытылған модельдердің өзі жарияланбайды.",
            "Бұл файлдар сайт іске қосылатын ашық GitHub репозиторийінде (`Sungatss/qorga-ai`) орналасқан.",
            "Бұл жиындарда адамдар туралы дербес деректерді анықтамадық; ұйымдастырушылардың жариялауға рұқсатын команда хабарлаған, репозиторийде жазбаша растау жоқ («Тексеруді қажет етеді» бөлімін қараңыз)."]),
        ("Сайт қайда жұмыс істейді", [
            "Сайт Streamlit Community Cloud платформасында орналасқан. Платформа сұраныстарға қызмет көрсетеді, қосымша журналдарын сақтайды және келушілердің техникалық деректерін өз ережелері бойынша өңдеуі мүмкін. Қосымша журналдарын share.streamlit.io сайтында тек есептік жазба иесі көреді."]),
        ("Браузерде не сақталады", [
            f"{OBSERVED} байқалды (Chromium). Қосымшаның өзі: Streamlit қауіпсіздік cookie-і `_streamlit_xsrf`; localStorage-та — таңдалған Streamlit тақырыбы; sessionStorage-та — тақырыпты тексерудің қызметтік белгісі (бет тақырыбы таңдалғанмен сәйкес келмесе ғана, қойынды жабылғанша).",
            "Баптаулар (тіл, тақырып, ірі режим, дереккөз, күн, құрылғы, навигация түрі) бет мекенжайында және сервердегі сеанста сақталады. Сіз бөліскен сілтеме бұл баптауларды алушыға береді.",
            "Жалпыға ашық мекенжайдағы платформа беті өз cookie-лерін орнатады және аналитика мен мониторинг қызметтеріне жүгінеді (Google Analytics және Tag Manager, DoubleClick, Segment, Heap, Datadog, Streamlit күй беті байқалды). Мұны қосымша коды емес, платформа басқарады."]),
        ("Сыртқы сұраныстар", [
            "Браузер қаріптерді fonts.gstatic.com (Google) сайтынан жүктейді. Onest қаріпі мен интерактивті элементтердің коды қосымшаның өз мекенжайынан жүктеледі. Қосымша сыртқы API-лерге және тілдік модельдерге жүгінбейді; түсіндірме мәтіндері сандардан үлгілер бойынша құрастырылады.",
            "Қосымшадан Streamlit статистикасын жіберу өшірілген (`gatherUsageStats = false`); бұл баптау платформа аналитикасына әсер етпейді."]),
        ("Шектеулер", [
            "Біз жоғарыда сипатталғаннан тыс келушілер деректерін сақтамаймыз және өңдемейміз, бірақ орналастыру платформасы мен оның серіктестері үшін кепілдік бере алмаймыз. Олардың журналдары мен cookie-лерін сақтау мерзімдері олардың ережелерімен анықталады."]),
    ],
    "en": [
        ("What this site is", [
            "QORGA AI is the demonstration web app of a team project for AI Hackathon 2026 (Semey), Predictive Maintenance case. There is no sign-up, no accounts, no forms and no file upload by visitors."]),
        ("What data the site shows", [
            "The hackathon case data provided by the organizers: sensor history for 288 assets (all 60,000 training and 12,000 test rows, every column except the future failure label `fault_7d`) and the assets' nameplate data.",
            "For the retrospective view, outcomes known to the organizers (`actual_fault`, `days_to_failure`) for 12,000 rows on days 200–249; the pages keep them hidden until the visitor reveals them.",
            "Derived data: model scores, deviation-from-norm evidence, normalisation coefficients. The trained models themselves are not published.",
            "These files sit in the public GitHub repository `Sungatss/qorga-ai` that the site runs from.",
            "We found no personal data about people in these datasets; the organizers' permission to publish was reported by the team, with no written confirmation in the repository (see \"Needs review\")."]),
        ("Where the site runs", [
            "The site is hosted on Streamlit Community Cloud. The platform serves requests, keeps the app's logs and may process visitors' technical data under its own terms. Only the account owner sees the app's logs on share.streamlit.io."]),
        ("What is stored in your browser", [
            f"Observed on {OBSERVED} (Chromium). The app itself: Streamlit's security cookie `_streamlit_xsrf`; in localStorage, Streamlit's selected theme; in sessionStorage, a theme-check marker (only when the page's theme did not match the chosen one, until the tab is closed).",
            "Settings (language, theme, Large Mode, source, date, asset, navigation layout) live in the page address and in the server-side session. A link you share passes those settings to its recipient.",
            "On the public address the platform's own page also sets its cookies and contacts analytics and monitoring services (observed: Google Analytics and Tag Manager, DoubleClick, Segment, Heap, Datadog, the Streamlit status page). The platform controls this, not the app's code."]),
        ("External requests", [
            "The browser downloads fonts from fonts.gstatic.com (Google). The Onest font and the interactive elements' code come from the app's own address. The app calls no external APIs or language models; explanation texts are built from numbers with templates.",
            "Streamlit usage statistics from the app are switched off (`gatherUsageStats = false`); this setting does not affect the platform's analytics."]),
        ("Limitations", [
            "We do not store or process visitors' data beyond what is described above, but we cannot make promises on behalf of the hosting platform and its partners. Retention of their logs and cookies is set by their own terms."]),
    ],
}

TERMS = {
    "ru": [
        ("Назначение", ["QORGA AI — учебная демонстрация, подготовленная для AI Hackathon 2026. Она показывает, как модель машинного обучения может помочь выбрать, какое оборудование осмотреть первым."]),
        ("Оценки — это вероятности", ["Каждая оценка риска — вероятность отказа в ближайшие 7 дней по данным до выбранной даты. Это не гарантированный исход: высокая оценка не означает, что отказ произойдёт, низкая — что оборудование исправно. Вид неисправности указан при условии, что отказ произойдёт."]),
        ("Не система промышленной безопасности", ["Сайт не сертифицирован как система безопасности, диагностики или управления оборудованием и не предназначен для принятия решений без участия специалистов. Решения об эксплуатации, остановке и ремонте принимает ответственный персонал по своим регламентам."]),
        ("Предотвращение отказов не гарантируется", ["Использование оценок не гарантирует, что отказы будут предотвращены или обнаружены заранее. Показатели качества на странице «Методика» получены на проверочных данных и могут не повториться на другом оборудовании."]),
        ("3D-модели условные", ["3D-модели оборудования — упрощённые схемы, не чертежи конкретных машин. Места установки датчиков в данных не указаны; подсвеченная область — предполагаемое место осмотра по отклонению показаний, а не подтверждённое повреждение."]),
        ("Ограничения исторической проверки", ["Ретроспектива и показатели качества получены на данных организаторов: проверочные окна внутри обучающего набора, без скрытых тестовых меток. Модель не видела дни ретроспективы при обучении, но число отказов в этих окнах невелико, и результаты зависят от выбранного периода."]),
    ],
    "kk": [
        ("Мақсаты", ["QORGA AI — AI Hackathon 2026 үшін дайындалған оқу демонстрациясы. Ол машиналық оқыту моделі қай жабдықты алдымен тексеру керегін таңдауға қалай көмектесе алатынын көрсетеді."]),
        ("Бағалар — ықтималдықтар", ["Әрбір тәуекел бағасы — таңдалған күнге дейінгі деректер бойынша алдағы 7 күнде істен шығу ықтималдығы. Бұл кепілдендірілген нәтиже емес: жоғары баға істен шығу болатынын, төмен баға жабдықтың ақаусыз екенін білдірмейді. Ақау түрі істен шығу орын алған жағдайда көрсетіледі."]),
        ("Өнеркәсіптік қауіпсіздік жүйесі емес", ["Сайт қауіпсіздік, диагностика немесе жабдықты басқару жүйесі ретінде сертификатталмаған және мамандардың қатысуынсыз шешім қабылдауға арналмаған. Пайдалану, тоқтату және жөндеу туралы шешімдерді жауапты персонал өз регламенттері бойынша қабылдайды."]),
        ("Істен шығудың алдын алуға кепілдік берілмейді", ["Бағаларды пайдалану істен шығулардың алдын алынатынына немесе алдын ала анықталатынына кепілдік бермейді. «Әдістеме» бетіндегі сапа көрсеткіштері тексеру деректерінде алынған және басқа жабдықта қайталанбауы мүмкін."]),
        ("3D модельдер шартты", ["Жабдықтың 3D модельдері — нақты машиналардың сызбалары емес, жеңілдетілген сұлбалар. Датчиктердің орнату орындары деректерде көрсетілмеген; ерекшеленген аймақ — көрсеткіштердің ауытқуы бойынша болжамды тексеру орны, расталған зақым емес."]),
        ("Тарихи тексерудің шектеулері", ["Ретроспектива мен сапа көрсеткіштері ұйымдастырушылардың деректерінде алынған: оқыту жиынының ішіндегі тексеру терезелері, жасырын тест белгілерінсіз. Модель ретроспектива күндерін оқыту кезінде көрмеген, бірақ бұл терезелердегі істен шығулар саны аз және нәтижелер таңдалған кезеңге байланысты."]),
    ],
    "en": [
        ("Purpose", ["QORGA AI is an educational demonstration built for AI Hackathon 2026. It shows how a machine-learning model can help decide which equipment to inspect first."]),
        ("Scores are probabilities", ["Each risk score is the probability of a failure in the next 7 days from data up to the selected date. It is not a guaranteed outcome: a high score does not mean a failure will happen, and a low score does not mean the equipment is healthy. The fault type assumes a failure occurs."]),
        ("Not an industrial safety system", ["The site is not certified as a safety, diagnostic or equipment-control system and is not meant for decisions without qualified staff. Decisions to operate, stop or repair equipment are made by responsible personnel under their own procedures."]),
        ("No guaranteed prevention of failures", ["Using the scores does not guarantee that failures will be prevented or detected in time. The quality figures on the Methodology page come from validation data and may not repeat on other equipment."]),
        ("3D models are conceptual", ["The 3D equipment models are simplified schematics, not drawings of the actual machines. Sensor mounting positions are not in the data; a highlighted region is a suggested inspection area based on deviating readings, not confirmed damage."]),
        ("Limits of the historical evaluation", ["The retrospective and the quality figures come from the organizers' data: validation windows inside the training set, without hidden test labels. The model did not see the retrospective days during training, but those windows contain few failures and results depend on the period chosen."]),
    ],
}

OWNER_REVIEW = {
    "ru": ["Кто оператор сайта и контакт для вопросов о данных — в репозитории не указаны.",
           "Письменное разрешение организаторов на публикацию данных, включая метки ретроспективы, — в репозитории нет.",
           "Нужно ли уведомление или согласие на cookie и аналитику платформы — требует решения владельца.",
           "Сроки хранения журналов и cookie платформы — определяются Streamlit, не проверены.",
           "Применимое право, юрисдикция, ответственность и лицензия на код и данные — не указаны."],
    "kk": ["Сайт операторы және деректер туралы сұрақтарға арналған байланыс — репозиторийде көрсетілмеген.",
           "Ұйымдастырушылардың деректерді, соның ішінде ретроспектива белгілерін жариялауға жазбаша рұқсаты — репозиторийде жоқ.",
           "Платформа cookie-лері мен аналитикасы туралы хабарлама немесе келісім қажет пе — иесінің шешімін талап етеді.",
           "Платформа журналдары мен cookie-лерін сақтау мерзімдері — Streamlit анықтайды, тексерілмеген.",
           "Қолданылатын құқық, юрисдикция, жауапкершілік және код пен деректерге лицензия — көрсетілмеген."],
    "en": ["Who operates the site and a contact for data questions — not stated in the repository.",
           "Written permission from the organizers to publish the data, including the retrospective labels — not in the repository.",
           "Whether a notice or consent is needed for the platform's cookies and analytics — the owner's decision.",
           "Retention of the platform's logs and cookies — set by Streamlit, not verified.",
           "Governing law, jurisdiction, liability and licences for the code and data — not stated."],
}

TITLES = {"draft": ("Черновик — ожидает проверки владельцем проекта. Не является юридической консультацией.",
                    "Жоба нұсқа — жоба иесінің тексеруін күтуде. Заң кеңесі емес.",
                    "Draft — pending the project owner's review. Not legal advice."),
          "review": ("Требует проверки владельцем", "Иесінің тексеруін қажет етеді", "Needs the owner's review"),
          "updated": ("Обновлено: {d}", "Жаңартылды: {d}", "Updated: {d}"),
          "privacy_lead": ("Какие данные показывает сайт, что сохраняется в браузере и что делает платформа размещения.",
                           "Сайт қандай деректерді көрсетеді, браузерде не сақталады және орналастыру платформасы не істейді.",
                           "What data the site shows, what is stored in your browser and what the hosting platform does."),
          "terms_lead": ("Для чего предназначен сайт и как понимать его оценки.",
                         "Сайт не үшін арналған және оның бағаларын қалай түсіну керек.",
                         "What the site is for and how to read its scores.")}
