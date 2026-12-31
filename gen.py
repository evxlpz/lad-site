#!/usr/bin/env python3
"""Генератор статичного сайту «Лад». Запуск: python3 gen.py [BASE_URL]"""
import json, os, sys, html, datetime, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import EXTRA, ARTICLES
from home_extra import HOME, AKA, PRICES, FAQP
import hashlib
from urllib.parse import quote
from articles_claude import module_guide
from market_page import MARKET, SLUG as MARKET_SLUG, ARTS as MARKET_ARTS
import prices
from prices import fill
from service_page import SERVICE, SLUG as SERV_SLUG, ART as SERV_ART, SHOP, SHOP_SLUG

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'https://example.com').rstrip('/')
LANG = sys.argv[2] if len(sys.argv) > 2 else 'uk'
RU = LANG == 'ru'
PFX = '/ru' if RU else ''
SITE = BASE + PFX
RP = '../' if RU else ''   # глибше на рівень — шлях до спільних файлів (css, шрифти)
CUR = '/'
CUR_TG = ''   # посилання на Telegram поточної сторінки, з готовим першим повідомленням (ставить head)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'ru' if RU else '')
TG = 'https://t.me/yadhtl'
FH = 'https://freelancehunt.com/freelancer/evxlpz.html'
YT = 'https://www.youtube.com/channel/UCutJdtdGbsTM69pcIEDau4Q'
# 29.11: Google Analytics 4 (G-…); порожньо — лічильник не вантажиться, натискання не рахуються
GA = 'G-QM05R8RQCR'
# 29.11: натискання на Telegram / Freelancehunt / YouTube / модуль → подія lead_click у GA4 (link_type, place)
TRACK_JS = ('<script>document.addEventListener("click",function(ev){var a=ev.target.closest("a");if(!a||!window.gtag)return;'
            'var h=a.href||"",t=h.indexOf("t.me/")>-1?"telegram":h.indexOf("freelancehunt")>-1?"freelancehunt":h.indexOf("youtube")>-1?"youtube":'
            '(a.classList.contains("modcard")||a.closest(".artcta"))?"module":"";if(!t)return;'
            'var s=a.closest(".tgbar,.ctaband,.hero,.artcta,.modcard,.foot,.prose,section,header");'
            'var p=s?((String(s.className).match(/tgbar|ctaband|hero|artcta|modcard|foot|prose/)||[s.tagName.toLowerCase()])[0]):"";'
            'gtag("event","lead_click",{link_type:t,place:p,transport_type:"beacon"})});</script>')
BRAND = 'Лад'
TODAY = prices.TODAY

M = [
 dict(key='monopay', slug='ekvairynh-monobank-1c', group='Оплати', card='Еквайринг monobank', 
  h1='Еквайринг monobank і Покупка частинами в 1С',
  desc='Еквайринг monobank (plata by mono) для 1С і BAS: рахунок із замовлення в один клік, авто-статус оплати, повернення, Покупка частинами. Установка під ключ.',
  short='Рахунки на оплату з замовлення, статуси, повернення та Покупка частинами — прямо в обліку.',
  lead='Менеджер створює рахунок на оплату прямо із замовлення, клієнт платить карткою, а оплата сама падає в облік і прив’язується до замовлення.',
  pains=['Посилання на оплату робиться вручну в кабінеті банку','Оплати звіряються з замовленнями руками, по сумі й прізвищу','Повернення коштів клієнту — окрема морока і в банку, і в обліку'],
  features=['Рахунок monobank із замовлення в один клік','Посилання на оплату клієнту в месенджер','Статус оплати оновлюється сам, без звірок','Оплата автоматично проводиться і прив’язується до замовлення','Повернення коштів з обліку, повне або часткове','Підтримка «Покупки частинами» monobank']),
 dict(key='novapay', slug='novapay-1c', group='Оплати', card='NovaPay: накладений платіж', 
  h1='Накладений платіж NovaPay і Нова Пошта в 1С',
  desc='Накладений платіж Нової Пошти (післяплата) в 1С і BAS: виписки й реєстри NovaPay автоматично розносяться по замовленнях за ТТН, комісія окремо.',
  short='Виписки й реєстри накладеного платежу Нової Пошти автоматично рознесені по замовленнях.',
  lead='Виписки й реєстри NovaPay завантажуються в облік і розносяться по замовленнях за номером ТТН. Без Excel і ручного рознесення.',
  pains=['Реєстри накладеного платежу розносяться вручну','Важко зрозуміти, яке замовлення оплачене, а яке ні','Комісії NovaPay губляться у звітах'],
  features=['Завантаження виписок і реєстрів NovaPay','Рознесення оплат по замовленнях за ТТН','Комісія NovaPay враховується окремо','Видно неоплачені й незнайдені посилки','Робота з кількома ФОП']),
 dict(key='privat', slug='pryvat24-zalyshky-fop-1c', group='Оплати', card='Приват24: залишки', 
  h1='Залишки Приват24 по кожному ФОП в 1С',
  desc='Баланси рахунків Приват24 по всіх ФОП прямо в 1С і BAS зі зведенням із залишком в обліку. Без входу в банк під кожен ФОП. Разова оплата [[privat]].',
  short='Залишки на рахунках кожного ФОП поруч із даними обліку, без входу в банк.',
  lead='Баланси рахунків у Приват24 по всіх ваших ФОП видно прямо в обліку — поруч із тим, що показує 1С.',
  pains=['Щоб глянути залишки, треба заходити в банк під кожен ФОП','Розбіжності між банком і обліком знаходяться запізно','Немає однієї картини грошей по всіх ФОП'],
  features=['Залишки рахунків Приват24 по кожному ФОП','Порівняння з залишком у 1С','Одна таблиця на всі ФОП','Оновлення без входу в банк']),
 dict(key='novaposhta', slug='nova-poshta-1c', group='Доставка', card='Нова Пошта', 
  h1='Нова Пошта в 1С: відділення, претензії, нагадування',
  desc='Актуальні відділення й поштомати Нової Пошти в 1С і BAS, претензії в один клік, нагадування клієнтам про посилку на зберіганні.',
  short='Відділення й поштомати в обліку, претензії в один клік, нагадування клієнтам про зберігання.',
  lead='Довідник відділень і поштоматів завжди актуальний, претензія по втраченій посилці — в один клік, а клієнт отримує нагадування, що посилка чекає на відділенні.',
  pains=['Застарілі відділення в замовленнях','Претензії по втрачених посилках пишуться вручну','Посилки повертаються, бо клієнт забув забрати'],
  features=['Актуальні відділення й поштомати НП в обліку','Автоматично додає нові відділення й поштомати НП у довідник 1С і прибирає закриті','Претензія по посилці в один клік','Нагадування клієнту про посилку на зберіганні','Робота з кількома ФОП-відправниками']),
 dict(key='hub', slug='obmin-saytu-z-1c', group='Сайт ↔ облік', card='Хаб обміну', 
  h1='Обмін сайту з 1С: замовлення, статуси, клієнти',
  desc='Двосторонній обмін інтернет-магазину з 1С і BAS: замовлення, статуси, клієнти й власне API для ботів та CRM. Bitrix, Laravel. Від [[hub]] разово.',
  short='Замовлення, статуси, клієнти й API між сайтом та обліком в обидва боки.',
  lead='Замовлення з сайту одразу в обліку, статуси з обліку — на сайті й у клієнта. Плюс API, щоб підключати бота, CRM чи інші сервіси.',
  pains=['Замовлення з сайту переносяться в облік руками','Клієнт не бачить актуального статусу','Кожна нова інтеграція — окремий костиль'],
  features=['Замовлення з сайту в облік автоматично','Статуси з обліку назад на сайт','Клієнти й історія замовлень синхронізовані','Власне API для ботів, CRM та сервісів','Журнал обміну: видно, що і коли пройшло']),
 dict(key='stock', slug='zalyshky-z-1c-na-sayt', group='Сайт ↔ облік', card='Залишки на сайт', 
  h1='Залишки з 1С на сайт автоматично',
  desc='Автоматичне вивантаження залишків з 1С і BAS на сайт інтернет-магазину за розкладом, без ручних файлів. Bitrix, інші платформи — адаптація. Разова оплата.',
  short='Наявність товару з обліку на сайті, автоматично й без вивантажень руками.',
  lead='Наявність товару на сайті береться з обліку. Немає товару — сайт це знає, з’явився — одразу доступний до замовлення.',
  pains=['Залишки на сайт вивантажуються руками','Клієнти замовляють те, чого вже немає','Сайт показує «немає», хоча товар на складі'],
  features=['Залишки з обліку на сайт за розкладом','Тільки потрібні склади й товари','Без ручних вивантажень і файлів','Працює з Bitrix, адаптується під інші платформи']),
 dict(key='supplier', slug='obmin-z-postachalnykom-api-1c', group='Постачальники', card='Обмін з постачальником', 
  h1='Обмін з постачальником по API з 1С',
  desc='Автоматична відправка замовлень постачальнику з 1С і BAS, його залишки, статуси та імпорт прайсу з PDF чи Excel. Від [[supplier]], разова оплата.',
  short='Замовлення постачальнику та його залишки через API, без дзвінків і таблиць.',
  lead='Замовлення постачальнику йде з обліку автоматично, а його залишки й відповіді повертаються назад. Без дзвінків, листів і таблиць.',
  pains=['Замовлення постачальнику складаються й відправляються вручну','Невідомо, чи є товар у постачальника','Прихідні накладні не сходяться з замовленням'],
  features=['Відправка замовлень постачальнику з обліку','Залишки постачальника в обліку','Статуси й відповіді постачальника назад','Журнал обміну з помилками','Імпорт прайсу постачальника з PDF або Excel: ШІ розбирає таблицю і зіставляє з номенклатурою','Адаптую під API вашого постачальника']),
 dict(key='generator', slug='heneratsiya-kharakterystyk-1c', group='Товари', card='Генератор характеристик', 
  h1='Генератор характеристик номенклатури в 1С',
  desc='Пакетне створення характеристик номенклатури в 1С УНФ і BAS з параметрів, пошук і злиття дублів. Для магазинів з розмірами й кольорами. Разова оплата.',
  short='Створює характеристики товару пакетом і прибирає дублікати.',
  lead='Створює характеристики товару пакетом із вибраних параметрів і знаходить дублікати, щоб у довіднику був порядок.',
  pains=['Характеристики заводяться по одній, годинами','Дублікати характеристик ламають залишки й звіти','Значення параметрів пишуться по-різному'],
  features=['Пакетне створення характеристик з параметрів','Без дублікатів: перевірка перед створенням','Пошук і злиття вже наявних дублів','Нормалізація значень параметрів']),
 dict(key='notify', slug='spovishchennya-viber-telegram-1c', group='Клієнти', card='Сповіщення Viber / Telegram', 
  h1='Сповіщення клієнтам у Viber і Telegram з 1С',
  desc='Автоматичні повідомлення клієнтам з 1С і BAS у Viber і Telegram: підтвердження замовлення, оплата, ТТН, нагадування. Разова оплата, встановлення під ключ.',
  short='Клієнт отримує статус, посилання на оплату й ТТН у месенджер автоматично.',
  lead='Клієнт отримує підтвердження замовлення, посилання на оплату, ТТН і нагадування в месенджер — автоматично, як тільки менеджер провів замовлення.',
  pains=['Менеджери пишуть клієнтам вручну','Клієнт не знає, де його замовлення, і дзвонить','Повідомлення забувають відправити'],
  features=['Повідомлення з обліку у Viber і Telegram','Підтвердження, оплата, ТТН — за статусами','Нагадування про повторне замовлення','Шаблони текстів під ваш бренд']),
 dict(key='fop', slug='rozpodil-zamovlen-fop-1c', group='Контроль', card='Контроль ФОП', 
  h1='Розподіл замовлень по ФОП і контроль лімітів у 1С',
  desc='Автоматичний вибір ФОП у замовленнях 1С і BAS, контроль лімітів і грошей по ФОП, звірки з постачальниками, доступи. Разова оплата, встановлення під ключ.',
  short='Розподіл замовлень по ФОП, ліміти, звірки з постачальниками, доступи для працівників.',
  lead='Облік сам підставляє правильний ФОП у замовлення, стежить за лімітами й допомагає звіряти розрахунки з постачальниками.',
  pains=['ФОП у замовленнях обирається вручну і з помилками','Ліміти ФОП легко перевищити непомітно','Звірки з постачальниками — цілий день роботи'],
  features=['Закріплення ФОП за постачальником','Заборона ФОП з автоматичною заміною','Контроль грошей і лімітів по кожному ФОП','Звірки з постачальниками','Доступи до функцій для кожного працівника']),
 dict(key='desk', slug='robochyy-stil-menedzhera-1c', group='Менеджери', card='Робочий стіл', 
  h1='Робочий стіл менеджера в 1С',
  desc='Робоче місце менеджера в 1С і BAS: пропущені дзвінки, дозамовлення, замовлення, посилки та статистика на одному екрані. Разова оплата, під ключ.',
  short='Один екран менеджера: дзвінки, дозамовлення, замовлення й посилки.',
  lead='Один зручний екран замість десятка форм: кому передзвонити, кому пора дозамовити, які замовлення горять і де посилки.',
  pains=['Менеджер стрибає між формами і губить клієнтів','Пропущені дзвінки й обіцянки передзвонити забуваються','Ніхто не нагадує клієнтам, що пора дозамовити'],
  features=['Картки клієнтів: пропущені, обіцяні, пора дозамовити','Список замовлень з фільтрами й швидким пошуком','Статуси посилок НП прямо в рядку','Невдалі оплати й кинуті кошики з сайту — одразу в список на дзвінок','Статистика роботи менеджерів для власника','Працює на будь-якому екрані']),
 dict(key='ai', slug='ai-pomichnytsya-1c', group='AI', card='AI-помічниця', 
  h1='AI-помічниця для 1С',
  desc='AI-помічник у 1С і BAS: питання до бази простою мовою, прихідні накладні з фото, підсумки дзвінків і розумний пошук. Разова оплата, під ключ.',
  short='Питання до бази простою мовою, накладні з фото, підсумки дзвінків, розумний пошук.',
  lead='Помічниця всередині обліку: відповідає на питання по базі простою мовою, заводить накладні з фото, підсумовує дзвінки клієнтів.',
  pains=['Щоб отримати цифру, треба просити програміста про звіт','Накладні постачальників набиваються вручну','Про що говорили з клієнтом по телефону — ніхто не пам’ятає'],
  features=['Питання до бази звичайною мовою','Прихідні накладні з фото документа','Підсумки дзвінків у замовленні','Розумний пошук по замовленнях і клієнтах','Працює через Telegram-групу команди']),
 dict(key='chats', slug='chaty-viber-telegram-1c', group='Клієнти', card='Чати Viber / Telegram', 
  h1='Чати Viber і Telegram у 1С / BAS',
  desc='Усі чати Viber і Telegram в одному вікні 1С і BAS: розмова прив’язана до картки клієнта, відправка ТТН, рахунку й файлів прямо з чату, історія в обліку.',
  short='Усі розмови з клієнтами в одному вікні 1С, прив’язані до картки клієнта й замовлення.',
  lead='Усі чати Telegram і Viber — в одному вікні всередині 1С. Кожна розмова сама прив’язується до клієнта, а менеджер відповідає, не виходячи із замовлення.',
  pains=['Клієнти пишуть у Viber і Telegram на особисті телефони менеджерів','Історія спілкування зникає разом зі співробітником або телефоном','Сторонні сервіси чатів з абонплатою не знають замовлень і клієнтів з обліку'],
  features=['Один екран для всіх чатів Telegram і Viber','Чат автоматично прив’язується до картки клієнта за телефоном чи ідентифікатором месенджера','Панель чату відкривається прямо в замовленні покупця й на робочому столі менеджера','З чату одним кліком: текст замовлення, ТТН Нової Пошти, рахунок PDF, файли','Швидкі відповіді за шаблонами й теги розмов','Історія лишається в 1С, а не в особистих телефонах']),
 dict(key='finance', slug='groshi-marzha-1c', group='Контроль', card='Гроші і маржа', 
  h1='Гроші і маржа в 1С: каси, витрати, чиста маржа',
  desc='Екрани «Гроші» і «Маржа» в 1С і BAS: каси, витрати з фото чека, чиста маржа по каналах після комісій, доставки й реклами. Разова оплата.',
  short='Каси, витрати з фото чека й чиста маржа по каналах продажу після комісій, доставки й реклами.',
  lead='Екран «Гроші» показує рахунки й каси, як банківський застосунок, а екран «Маржа» — скільки лишається з продажів після комісій, доставки, повернень і реклами.',
  pains=['Авансові звіти й розрахунки з готівкою ведуться вручну','Не видно, на що пішли гроші за період','Маржа рахується без урахування реклами, комісій еквайрингу й доставки'],
  features=['Екран «Гроші»: картки рахунків і кас із залишками, стрічка операцій по днях','Розбивка «на що пішли гроші»','Проста форма витрати, яку заповнює ШІ-помічниця з фото чека чи текстового повідомлення','Каси по людях (картки власників), виплати зарплат','Екран «Маржа» по каналах продажу з урахуванням еквайрингу й NovaPay, доставки та повернень','Витрати на рекламу підтягуються самі: Google Ads, розсилки Viber і SMS — до «чистого результату»']),
 dict(key='parts', slug='oplata-chastynamy-pryvatbank-1c', group='Оплати', card='Оплата частинами ПриватБанку', 
  h1='Оплата частинами ПриватБанку: сайт + 1С',
  desc='Кнопка «Оплата частинами» ПриватБанку на сайті з Bitrix і статус оплати в замовленні 1С і BAS автоматично: заявка в банку, перевірка підпису.',
  short='Кнопка розстрочки ПриватБанку на сайті, а статус оплати сам потрапляє в замовлення 1С.',
  lead='Клієнт обирає «Оплату частинами» на сайті, оформлює заявку в банку, а результат сам з’являється в замовленні 1С. Суму завжди бере сервер із замовлення.',
  pains=['Статус розстрочки з банку перевіряється вручну по кабінету','Невідомо, чи схвалив банк заявку і чи можна відправляти товар','Суму в запиті можна підмінити на боці браузера'],
  features=['Кнопка «Оплата частинами ПриватБанку» на сторінці оформлення замовлення','Заявка створюється в банку з даних замовлення','Зворотний виклик банку з перевіркою підпису (SHA1)','Статус оплати сам потрапляє в замовлення 1С','Фонова перевірка статусів кожні 10 хвилин','Сума завжди береться із замовлення на сервері, клієнт її не змінить']),
]

# SEO-заголовки модулів (до 54 знаків, разом із « | Лад» — до 60), зібрані з реальних підказок пошуку
TITLES = {
 'monopay': 'Еквайринг monobank для 1С і BAS: модуль',
 'novapay': 'NovaPay 1С: накладений платіж Нової Пошти',
 'privat': 'Приват24 і 1С: модуль залишків по ФОП',
 'novaposhta': 'Модуль Нова Пошта для 1С і BAS: відділення',
 'hub': 'Обмін 1С з сайтом: Bitrix, Laravel, API',
 'stock': 'Вивантаження залишків з 1С на сайт',
 'supplier': 'Обмін з постачальником і прайси в 1С',
 'generator': 'Характеристики номенклатури 1С УНФ і BAS',
 'notify': 'Сповіщення у Viber і Telegram з 1С / BAS',
 'fop': 'Розподіл замовлень по ФОП у 1С і ліміти',
 'desk': 'Робоче місце менеджера в 1С / BAS',
 'ai': 'AI-помічник для 1С і BAS',
 'chats': 'Чат у 1С: Viber і Telegram в одному вікні',
 'finance': 'Маржа в 1С і управлінський облік грошей',
 'parts': 'Оплата частинами ПриватБанку: сайт і 1С',
}
for _m in M:
    _m['title'] = TITLES[_m['key']]

# Теми для блоку «Читайте також»: спершу статті того ж модуля, потім тієї ж теми
TOPIC = {'monopay': 'money', 'novapay': 'money', 'parts': 'money', 'privat': 'money', 'finance': 'money', 'fop': 'money',
         'hub': 'site', 'stock': 'site', 'supplier': 'site', 'generator': 'site',
         'novaposhta': 'work', 'notify': 'work', 'desk': 'work', 'chats': 'work', 'ai': 'work'}

if RU:
    from content_ru import M_RU, EXTRA_RU, ARTICLES_RU, PHRASES
    M, EXTRA, ARTICLES = M_RU, EXTRA_RU, ARTICLES_RU
    PH = sorted(PHRASES.items(), key=lambda kv: -len(kv[0]))

# 20.11: сповіщення → чати, нові описи модулів, більше FAQ (overrides.py)
from overrides import apply as _apply_ov
M = _apply_ov(M, EXTRA, ARTICLES, 'ru' if RU else 'uk')
# ціни: мітки [[key]] у текстах → чинна ціна (prices.py)
M, EXTRA, ARTICLES, HOME, PRICES, SERVICE, SHOP = map(fill, (M, EXTRA, ARTICLES, HOME, PRICES, SERVICE, SHOP))

e = html.escape
SV, SH, MK = SERVICE[LANG], SHOP[LANG], MARKET[LANG]
COST = 'skilky-koshtuie-intehratsiia-1c'   # стаття про вартість: таблиця цін у ній — з M, абзац-мітка [[PRICES]]
LOGO_SVG = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#C6F26B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h5l3-7 3 14 3-7h2"/></svg>'
CHECK = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1E5E4E" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
WARN = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#B4532A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.5"/></svg>'

# акція: одна фраза на весь сайт; поза строком — порожньо
PROMO = ((f'−{prices.PROMO["pct"]} % на все модули до {prices.UNTIL}' if RU else f'−{prices.PROMO["pct"]} % на всі модулі до {prices.UNTIL}') if prices.ACTIVE else '')
PROMO_TERMS = ((f'Акция действует с {prices.SINCE} по {prices.UNTIL} включительно на все модули с этой страницы. Зачеркнута обычная цена, которая была до акции. Установка, настройка, обучение и 30 дней исправлений остаются в цене. На доработки по часам и подключение маркетплейсов скидка не распространяется.'
                if RU else
                f'Акція діє з {prices.SINCE} по {prices.UNTIL} включно на всі модулі з цієї сторінки. Закреслено звичайну ціну, яка була до акції. Встановлення, налаштування, навчання і 30 днів виправлень лишаються в ціні. На доробки за годинами й підключення маркетплейсів знижка не поширюється.') if PROMO else '')

def price_html(m):
    """Чинна ціна; під час акції перед нею перекреслена звичайна."""
    return (f'<s class="old">{e(m["old"])}</s> ' if m['old'] else '') + e(m['price'])

def offer(m):
    """schema.org Offer: «від …» — minPrice, точна ціна — price; під час акції — строк її дії."""
    o = {"@type": "Offer", "priceCurrency": "UAH", "availability": "https://schema.org/InStock", "url": f'{SITE}/{m["slug"]}/'}
    if m['frm']:
        o["priceSpecification"] = {"@type": "PriceSpecification", "minPrice": m["amount"], "priceCurrency": "UAH"}
    else:
        o["price"] = m["amount"]
    if prices.ACTIVE:
        o["validFrom"] = prices.PROMO['since']
        o["priceValidUntil"] = prices.PROMO['until']
    return o

def tg_link(module=None, text=None):
    """23.12: Telegram із чернеткою повідомлення — людині легше почати, а нам видно, який модуль зацікавив."""
    if RU:
        t = (f'Здравствуйте! Интересует модуль «{module}».' if module else 'Здравствуйте! Пишу с сайта «Лад».') + '\nМоя система (1С / BAS): \nЧто хочу автоматизировать: '
    else:
        t = (f'Вітаю! Цікавить модуль «{module}».' if module else 'Вітаю! Пишу з сайту «Лад».') + '\nМоя система (1С / BAS): \nЩо хочу автоматизувати: '
    return TG + '?text=' + quote(text or t)

def head(title, desc, path, ld, root, robots='index,follow,max-image-preview:large,max-snippet:-1', indexable=True, module=None, tg=None):
    global CUR, CUR_TG
    CUR = path
    CUR_TG = tg_link(module, tg)
    url = SITE + path
    root = RP + root if not root.startswith('http') else root
    seo_links = f'''<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="uk" href="{BASE}{path}">
<link rel="alternate" hreflang="ru" href="{BASE}/ru{path}">
<link rel="alternate" hreflang="x-default" href="{BASE}{path}">
''' if indexable else ''
    ld_tag = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n' if ld else ''
    ga_tag = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script>\n'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{GA}");</script>\n') if GA else ''
    return f'''<!doctype html>
<html lang="{'ru' if RU else 'uk'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{seo_links}<meta name="robots" content="{robots}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Лад">
<meta property="og:image" content="{BASE}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{BASE}/og.png">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{'ru_UA' if RU else 'uk_UA'}">
<meta name="theme-color" content="#16181D">
<meta name="google-site-verification" content="qIzzCrMqHk6QFRNcGPq2N3UUjU6E1_YZE65H0vHtTgA">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}fonts/manrope-cyrillic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}fonts/unbounded-cyrillic-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}style.css?v=26122026">
{ld_tag}{ga_tag}</head>
<body>
'''

def header(root, back=False):
    nav = (f'<a class="navlink" href="{root}">← Усі модулі</a>' if back else
           f'<nav class="nav"><a href="{root}#modules">Модулі</a><a href="{root}{MARKET_SLUG}/">{MK["nav"]}</a><a href="{root}#services">Послуги</a><a href="{root}#how">Як працюємо</a><a href="{root}tsiny/">' + ('Ціни' if not RU else 'Цены') + '</a>' + ('' if RU else f'<a href="{root}povtor/">Повторні продажі</a>') + f'<a href="{root}statti/">Статті</a><a href="{root}#contact">Контакти</a></nav>')
    strip = f'<a class="promo" href="{root}tsiny/">{PROMO}</a>\n' if PROMO else ''
    return strip + f'<header class="wrap top"><a class="logo" href="{root}"><span class="mark">{LOGO_SVG}</span>{BRAND}</a>{nav}</header>\n'

def footer():
    return f'<footer class="foot"><div class="wrap"><span>© {datetime.date.today().year} {BRAND} · Автоматизація e-commerce · <a href="{SITE}/tsiny/">{'Цены' if RU else 'Ціни'}</a> · <a href="{SITE}/pytannia/">{'Вопросы и ответы' if RU else 'Питання й відповіді'}</a> · <a href="{SITE}/statti/">{'Статьи' if RU else 'Статті'}</a> · <a href="{CUR_TG}">Telegram @yadhtl</a> · <a href="{FH}" rel="noopener">{'Профиль на Freelancehunt' if RU else 'Профіль на Freelancehunt'}</a> · <a href="{YT}" rel="noopener">{'Видео на YouTube' if RU else 'Відео на YouTube'}</a></span><a class="langlink" href="{(BASE + CUR) if RU else (BASE + '/ru' + (CUR if CUR != '/404.html' else '/'))}" hreflang="{'uk' if RU else 'ru'}">{'Українською' if RU else 'Російською'}</a></div></footer>\n<a class="tgbar" href="{CUR_TG}">{'Написать в Telegram' if RU else 'Написати в Telegram'}</a>\n{TRACK_JS if GA else ''}</body>\n</html>\n'

def cta(title, text):
    return f'''<section class="dark" id="contact"><div class="wrap ctaband">
<div><h2 class="h2">{title}</h2><p class="muted">{text}</p></div>
<div><a class="btn lime" href="{CUR_TG}">Написати в Telegram @yadhtl</a><p class="muted ctanote">{'Отвечает сам разработчик. Первый разговор и оценка бесплатны. Можно оформить через' if RU else 'Відповідає сам розробник. Перша розмова й оцінка безкоштовні. Можна оформити через'} <a href="{FH}" rel="noopener">Сейф Freelancehunt</a>{': деньги хранит площадка, пока вы не примете работу.' if RU else ': гроші тримає майданчик, доки ви не приймете роботу.'}</p></div>
</div></section>\n'''

HASHES = {}

# lastmod.json: дата останньої зміни вмісту сторінки (для sitemap і Article.dateModified)
LM_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lastmod.json')
try:
    LM = json.load(open(LM_FILE, encoding='utf-8'))
except Exception:
    LM = {}

def content_hash(s):
    """Хеш лише вмісту: без dateModified, версії css, лічильника GA, тексту Telegram-посилань, смужки акції, контактного блоку й підвалу."""
    h = s.split('<section class="dark" id="contact">')[0]
    h = re.sub(r'"dateModified": "[^"]*"', '', h)
    h = re.sub(r'<a class="promo".*?</a>\n', '', h)
    h = re.sub(r'style\.css\?v=[^"]*', 'style.css', h)
    h = re.sub(r'<script async src="https://www\.googletagmanager\.com/[^"]*"></script>\n<script>window\.dataLayer[^<]*</script>\n', '', h)
    h = re.sub(r'(https://t\.me/\w+)\?text=[^"]*', r'\1', h)
    return hashlib.sha1(h.encode('utf-8')).hexdigest()

def write(path, s):
    full = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/' else os.path.join(OUT, 'index.html')
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if RU:
        for a, b in PH:
            s = s.replace(a, b)
    open(full, 'w', encoding='utf-8').write(s)
    if not RU:
        HASHES[path] = content_hash(s)

ORG = {"@type": "Organization", "@id": BASE + "/#org", "name": BRAND, "url": SITE + '/', "logo": BASE + "/logo.png", "sameAs": [TG, FH, YT],
       "description": "Готові модулі автоматизації e-commerce для 1С і BAS: оплати, доставка, обмін із сайтом і постачальниками, AI-помічниця." if not RU else "Готовые модули автоматизации e-commerce для 1С и BAS: оплаты, доставка, обмен с сайтом и поставщиками, AI-помощница.",
       "areaServed": "UA", "knowsAbout": ["1С", "BAS", "monobank", "NovaPay", "Нова Пошта", "Bitrix", "інтеграція інтернет-магазину з обліком" if not RU else "интеграция интернет-магазина с учетом"],
       "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "url": TG, "availableLanguage": ["uk", "ru"]}}

# ---------- index ----------
cards = ''.join(f'''<a class="card" data-g="{e(m["group"])}" href="{m["slug"]}/"><span class="tag">{e(m["group"])}</span><h3>{e(m["card"])}</h3><p>{e(m["short"])}</p><span class="price"><b>{price_html(m)}</b><small>разово</small></span></a>''' for m in M)
HX = HOME[LANG]
# 20.11: фільтр модулів за категоріями (без JS видно все)
_gs = []
for _m in M:
    if _m['group'] not in _gs:
        _gs.append(_m['group'])
chips = ('<div class="chips" role="tablist"><button class="chip on" data-f="">' + ('Усі' if not RU else 'Все') + '</button>' +
         ''.join(f'<button class="chip" data-f="{e(g)}">{e(g)}</button>' for g in _gs) + '</div>' +
         '<script>document.addEventListener("click",function(ev){var b=ev.target.closest(".chip");if(!b)return;var f=b.getAttribute("data-f");'
         'document.querySelectorAll(".chip").forEach(function(x){x.classList.toggle("on",x===b)});'
         'document.querySelectorAll("#mcards .card").forEach(function(c){c.style.display=(!f||c.getAttribute("data-g")===f)?"":"none"})});</script>')
home_faq_html = '<section class="wrap sec"><h2 class="h2">' + HX['faq_h'] + '</h2>' + ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in HX['faq']) + '</section>'
# 20.11: посилання на кейс з головної (перед FAQ)
_case = next((a for a in ARTICLES if a['slug'].startswith('keis-')), None)
if _case:
    home_faq_html = (f'<section class="wrap sec"><a class="artlink" href="statti/{_case["slug"]}/"><span class="tag">{"Кейс"}</span><b>{e(_case["title"])}</b></a></section>') + home_faq_html
ld_index = {"@context": "https://schema.org", "@graph": [ORG,
    {"@type": "WebSite", "name": BRAND, "url": SITE + '/', "inLanguage": LANG, "publisher": {"@id": BASE + "/#org"}},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in HX['faq']]},
    {"@type": "ItemList", "name": "Модулі автоматизації e-commerce для 1С і BAS",
     "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/{m["slug"]}/', "name": m["h1"]} for i, m in enumerate(M)]}]}
idx = head(HX['title'],
           'Готові модулі для 1С, BAS і CRM: еквайринг monobank, NovaPay, Нова Пошта, обмін із сайтом і постачальниками, AI-помічниця. Разова оплата, встановлення під ключ.',
           '/', ld_index, '')
idx += header('')
idx += f'''<main>
<section class="wrap hero">
<div class="grow"><p class="kicker">Автоматизація e-commerce</p>
<h1>Модулі для 1С і BAS: оплати, доставка, сайт і облік без ручної роботи</h1>
<p class="lead">Готові модулі для облікових систем (1С, BAS та інших) і CRM: еквайринг monobank, NovaPay, Нова Пошта, обмін із сайтом і постачальниками, AI-помічниця. Перевірено щодня на реальному інтернет-магазині.</p>
<div class="row"><a class="btn dark" href="{CUR_TG}">Безкоштовна консультація</a><a class="btn ghost" href="#modules">Дивитись модулі</a></div></div>
<div class="stats"><div class="stat"><b>{len(M)}</b><span>готових модулів</span></div><div class="stat"><b>1 раз</b><span>купуєте — і назавжди ваше</span></div><div class="stat lime wide"><b>600 грн/год</b><span>доробки під вас</span></div></div>
</section>
<section class="dark"><div class="wrap three">
<div><h2>Без ручного внесення</h2><p class="muted">Оплати, виписки, ТТН і статуси самі падають в облік.</p></div>
<div><h2>Працює без мене</h2><p class="muted">Встановив, налаштував, навчив — далі система живе сама.</p></div>
<div><h2>З реального бізнесу</h2><p class="muted">Кожен модуль народився з проблеми живого магазину, а не з ТЗ.</p></div>
</div></section>
<section class="wrap sec" id="modules"><h2 class="h2">Модулі</h2>
<p class="lead sm">Ціна разова: модуль ваш назавжди. Входить встановлення, налаштування, навчання та 30 днів виправлень. Ліцензія на одну базу.</p>
{chips}<div class="cards" id="mcards">{cards}</div>
<p class="note">Потрібен модуль під іншу облікову систему чи версію — адаптую, оцінка безкоштовна.</p></section>
<section class="wrap sec" id="services"><h2 class="h2">Послуги</h2><div class="grid4">
<div class="box lime"><h3>Перша розмова й оцінка</h3><p>Розбираємо задачу, кажу, що реально зробити, скільки годин і коштів.</p><b>безкоштовно</b></div>
<a class="box" href="{MARKET_SLUG}/"><h3>{MK["box_h"]}</h3><p>{MK["box_t"]}</p><b>{MK["box_p"]}</b></a>
<div class="box"><h3>Доробки під вас</h3><p>Нові функції, звіти, обробки, зміни в модулях. Спершу оцінка — потім робота.</p><b>600 грн/год</b></div>
<div class="box"><h3>Супровід модулів</h3><p>Банк чи пошта змінили API, оновили платформу — оновлю модуль і все перевірю.</p><b>за годинами</b></div>
<div class="box"><h3>Сайт і CRM</h3><p>Bitrix, Laravel, інтеграції сайту з обліком, CRM, ботами та розсилками.</p><b>від 600 грн/год</b></div>
</div><p class="note"><a href="{MARKET_SLUG}/">{MK['home']}</a> · <a href="{SHOP_SLUG}/">{SH['home']}</a> · <a href="{SERV_SLUG}/">{SV['home']}</a> · <a href="statti/{COST}/">{SV['cost']}</a></p></section>
<section class="white" id="how"><div class="wrap sec"><h2 class="h2">Як працюємо</h2><div class="grid4 steps">
<div><i>01</i><h3>Дзвінок 30 хв</h3><p>Яка у вас система, що болить, що хочете автоматизувати. Безкоштовно.</p></div>
<div><i>02</i><h3>Демо наживо</h3><p>Показую модуль у роботі через демонстрацію екрана, до покупки.</p></div>
<div><i>03</i><h3>Встановлення</h3><p>Сам ставлю віддалено на копію, потім на робочу базу, налаштовую і навчаю.</p></div>
<div><i>04</i><h3>Працює</h3><p>30 днів виправлень включено. Далі — доробки й супровід за годинами, коли треба.</p></div>
</div></div></section>
<section class="wrap sec"><div class="box who"><div><p class="kicker">Хто це робить</p><h2 class="h2">Не агенція. Один розробник — від дзвінка до підтримки</h2></div>
<div><p>Кожен модуль я зробив сам для живого магазину і щодня бачу, як він працює.</p><p>Ви говорите з тим, хто пише код, а не з менеджером агенції. Сам ставлю, сам навчаю, сам підтримую.</p></div></div></section>
<section class="wrap sec case"><div><p class="kicker">Перевірено в роботі</p><h2 class="h2">Не демо-стенд, а щоденна робота</h2><p class="lead sm">Кожен модуль спершу місяцями працює в живому інтернет-магазині: оплати, накладений платіж, обмін із сайтом і постачальниками, AI-помічниця для менеджерів. Лише потім — на продаж.</p></div>
<div class="stats"><div class="stat"><b>{len(M)}</b><span>модулів у щоденній роботі</span></div><div class="stat"><b>30 днів</b><span>виправлень після встановлення — у ціні</span></div></div></section>
{home_faq_html}</main>
'''
idx += cta('Розкажіть, що болить', 'Напишіть, яка у вас система і що хочете автоматизувати. Відповім протягом дня з рішенням і оцінкою.')
idx += footer()
write('/', idx)

GEN_FAQ = [('Чи запрацює на моїй конфігурації?', 'Модуль ставиться як розширення, без зміни основної конфігурації. Якщо у вас інша версія чи доопрацьована база — адаптую, оцінка безкоштовна.'),
           ('А якщо сервіс змінить API?', 'Оновлю модуль за годинами, 600 грн/год. Зазвичай це година-дві роботи.'),
           ('Можна доробити під мої процеси?', 'Так. Спершу оцінюю, скільки годин займе, потім роблю. 600 грн/год.')]

# 20.11: відео саме стартує, коли доскролили (без звуку), і ставиться на паузу, коли пішло з екрана
AUTOPLAY_JS = ('<button class="vsound" type="button" aria-label="Увімкнути звук"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H3v6h3l5 4z"/><path d="M16 9l5 6M21 9l-5 6"/></svg><span>Звук</span></button>'
  '<script>(function(){var v=document.querySelector("video.demo");if(!v)return;var w=v.parentNode,b=document.querySelector(".vsound");w.appendChild(b);'
  'function on(){v.muted=false;v.controls=true;b.remove();var p=v.play();if(p&&p.catch)p.catch(function(){});}'
  'b.addEventListener("click",on);v.addEventListener("click",function(){if(!v.controls)on();});'
  'if(!("IntersectionObserver" in window)){v.controls=true;return;}'
  'new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var p=v.play();if(p&&p.catch)p.catch(function(){v.controls=true;});}else{v.pause();}})},{threshold:0.5}).observe(v);'
  '})();</script>')

# ---------- module pages ----------
# дата і тривалість демо-відео, якщо відрізняються від стандартних (2026-11-07, 20 с)
VIDEO_META = {}
# друге, повне відео на сторінці модуля: файл video/<file>.mp4 + .jpg, тривалість, YouTube
VIDEO_FULL = {'chaty-viber-telegram-1c': dict(
    file='chaty-viber-telegram-1c-full', dur='PT1M25S', mins='1,5 хв', date='2026-11-20T00:00:00+02:00',
    yt='https://youtu.be/Iihw71i74CM',
    h=('Повне демо: день менеджера в чатах', 'Полное демо: день менеджера в чатах'),
    sub=('Даша AI відповідає й читає фото замовлень, документи 1С летять у чат PDF-кою, бот сам доводить клієнта до оплати.',
         'Даша AI отвечает и читает фото заказов, документы 1С уходят в чат PDF-кой, бот сам доводит клиента до оплаты.'))}
for m in M:
    path = f'/{m["slug"]}/'
    x = EXTRA[m["key"]]
    # 23.11: блок-гайд і додаткові FAQ від Claude (articles_claude.module_guide)
    MG = module_guide(m["key"], LANG)
    faq = x["faq"] + [tuple(q) for q in (MG or {}).get("faq", [])] + GEN_FAQ
    HAS_VIDEO = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'video', m["slug"] + '.mp4'))
    VF = VIDEO_FULL.get(m["slug"])
    art =[a for a in ARTICLES if a["module"] == m["key"]]
    ld = {"@context": "https://schema.org", "@graph": [ORG,
        {"@type": "SoftwareApplication", "name": m["card"] + " " + ("для 1С і BAS" if not RU else "для 1С и BAS"), "description": m["desc"],
         "applicationCategory": "BusinessApplication", "applicationSubCategory": "Extension for 1C:Enterprise / BAS",
         "operatingSystem": "1C:Enterprise 8.3", "inLanguage": LANG, "url": SITE + path,
         "publisher": {"@id": BASE + "/#org"},
         "offers": offer(m)},
        ] + ([{"@type": "VideoObject", "name": m["h1"] + (": демо" if not RU else ": демо"), "description": m["desc"],
         "thumbnailUrl": f'{BASE}/video/{m["slug"]}.jpg', "contentUrl": f'{BASE}/video/{m["slug"]}.mp4',
         "uploadDate": VIDEO_META.get(m["slug"], ("2026-11-07T00:00:00+02:00", "PT20S"))[0],
         "duration": VIDEO_META.get(m["slug"], ("2026-11-07T00:00:00+02:00", "PT20S"))[1], "inLanguage": "uk", "publisher": {"@id": BASE + "/#org"}}] if HAS_VIDEO else []) + (
        [{"@type": "VideoObject", "name": VF["h"][1 if RU else 0], "description": VF["sub"][1 if RU else 0],
          "thumbnailUrl": f'{BASE}/video/{VF["file"]}.jpg', "contentUrl": f'{BASE}/video/{VF["file"]}.mp4', "embedUrl": VF["yt"],
          "uploadDate": VF["date"], "duration": VF["dur"], "inLanguage": "uk", "publisher": {"@id": BASE + "/#org"}}] if VF else []) + [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Модулі", "item": SITE + '/'},
            {"@type": "ListItem", "position": 2, "name": m["card"], "item": SITE + path}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    mt = f'{m["title"]} | {BRAND}'
    s = head(mt, m["desc"], path, ld, '../', module=m["card"])
    s += header('../', back=True)
    pains = ''.join(f'<li>{WARN}<span>{e(p)}</span></li>' for p in m["pains"])
    feats = ''.join(f'<li>{CHECK}<span>{e(f)}</span></li>' for f in m["features"])
    others = ''.join(f'<a href="../{o["slug"]}/">{e(o["card"])}</a>' for o in M if o is not m)
    how = ''.join(f'<li>{e(t)}</li>' for t in x["how"])
    need = ''.join(f'<li>{CHECK}<span>{e(t)}</span></li>' for t in x["need"])
    faqhtml = ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)
    arthtml = (f'<section class="wrap sec tight"><h2 class="h2 sm">{"Статті на тему" if not RU else "Статьи по теме"}</h2><div class="artgrid">' + ''.join(f'<a class="artlink" href="../statti/{a["slug"]}/"><span class="tag">{"Стаття" if not RU else "Статья"}</span><b>{e(a["title"])}</b></a>' for a in art) + '</div></section>') if art else ''
    video_html = (f'<section class="wrap sec"><h2 class="h2">{"Дивитись у дії" if not RU else "Смотреть в действии"}</h2><div class="vwrap"><video class="demo" muted loop preload="metadata" playsinline webkit-playsinline disablepictureinpicture poster="/video/{m["slug"]}.jpg"><source src="/video/{m["slug"]}.mp4" type="video/mp4"></video></div></section>\n'
                  if HAS_VIDEO else '')
    if VF:
        video_html += (f'<section class="wrap sec vfull"><div class="vfhead"><div><span class="vbadge">▶ {VF["mins"]}</span>'
                       f'<h2 class="h2">{e(VF["h"][1 if RU else 0])}</h2><p class="lead">{e(VF["sub"][1 if RU else 0])}</p></div>'
                       f'<a class="btn ghost" href="{VF["yt"]}" rel="noopener">{"Смотреть на YouTube" if RU else "Дивитись на YouTube"}</a></div>'
                       f'<div class="vwrap"><video class="demo full" controls preload="none" playsinline poster="/video/{VF["file"]}.jpg"><source src="/video/{VF["file"]}.mp4" type="video/mp4"></video></div></section>\n')
    guide_html = (f'<section class="wrap sec"><h2 class="h2">{e(MG["h"])}</h2><div class="prose mguide">' + ''.join(f'<h3>{e(h)}</h3>' + ''.join(f'<p>{e(p)}</p>' for p in ps) for h, ps in MG["sections"]) + '</div></section>\n') if MG else ''
    promo_note = f'<span class="pnote">{PROMO}</span>' if PROMO else ''
    s += f'''<main>
<section class="wrap hero">
<div class="grow"><p class="kicker">{e(m["group"])}</p><h1>{e(m["h1"])}</h1><p class="lead">{e(m["lead"])}</p></div>
<aside class="pricebox"><span class="muted">Разова оплата, модуль ваш назавжди</span><b>{price_html(m)}</b>{promo_note}<span>Встановлення, налаштування, навчання і 30 днів виправлень уже в ціні.</span><a class="btn lime" href="{CUR_TG}">Подивитись демо</a></aside>
</section>
{video_html}{AUTOPLAY_JS if HAS_VIDEO else ''}<section class="white"><div class="wrap sec"><h2 class="h2">Що зараз забирає час</h2><ul class="list pains">{pains}</ul></div></section>
<section class="wrap sec"><h2 class="h2">Що робить модуль</h2><ul class="list feats">{feats}</ul></section>
<section class="wrap sec"><h2 class="h2">Як це працює</h2><ol class="flow">{how}</ol></section>
<section class="wrap sec"><h2 class="h2">Що потрібно для підключення</h2><ul class="need">{need}</ul></section>
{guide_html}<section class="wrap sec"><div class="box lime grid3">
<div><i>01</i><h3>Демо наживо</h3><p>Показую модуль у роботі через демонстрацію екрана, до оплати.</p></div>
<div><i>02</i><h3>Встановлення</h3><p>Сам ставлю віддалено: спершу на копію бази, потім на робочу.</p></div>
<div><i>03</i><h3>Навчання</h3><p>Показую вашим людям, як працювати, і 30 днів виправляю, якщо щось не так.</p></div>
</div></section>
<section class="wrap sec"><h2 class="h2">Питання</h2>{faqhtml}</section>{arthtml}
<section class="wrap sec"><p class="note"><b>{AKA[LANG]["head"]}:</b> {e(AKA[LANG][m["key"]])}</p></section>
<section class="wrap sec"><h2 class="h2 sm">Інші модулі</h2><div class="others">{others}</div></section>
</main>
'''
    s += cta('Покажу, як це працює, за 15 хвилин', 'Напишіть у Telegram, яка у вас система, — домовимось про демо.')
    s += footer()
    write(path, s)

def price_rows(root, tag='h2'):
    """Прайс блоками за категоріями, весь рядок клікабельний. Спільний для /tsiny/ і статті про вартість."""
    gs = list(dict.fromkeys(m['group'] for m in M))
    return ''.join(f'<div class="pgroup"><{tag} class="pg-h">{e(g)}</{tag}>' + ''.join(
        f'<a class="prow" href="{root}{m["slug"]}/"><span class="pr-name">{e(m["card"])}</span><span class="pr-short">{e(m["short"])}</span>'
        f'<span class="pr-price">{price_html(m)}</span><span class="pr-go" aria-hidden="true">→</span></a>' for m in M if m['group'] == g) + '</div>' for g in gs)

def para(p, root):
    if p == '[[TG]]':   # кнопка заявки посеред статті
        return f'<p><a class="btn dark" href="{CUR_TG}">' + ('Узнать точную цену' if RU else 'Дізнатися точну ціну') + '</a></p>'
    return f'<div class="plist">{price_rows(root, "h3")}</div>' if p == '[[PRICES]]' else f'<p>{e(p)}</p>'

# ---------- articles ----------
MB = {m["key"]: m for m in M}
for a in ARTICLES:
    path = f'/statti/{a["slug"]}/'
    mod = MB[a["module"]]
    ld = {"@context": "https://schema.org", "@graph": [ORG,
        {"@type": "Article", "headline": a["title"], "description": a["desc"], "datePublished": a["date"], "dateModified": LM.get(path, {}).get('d', a["date"]),
         "inLanguage": LANG, "image": BASE + "/og.png", "author": {"@id": BASE + "/#org"},
         "publisher": {"@id": BASE + "/#org"}, "mainEntityOfPage": SITE + path},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": SITE + '/'},
            {"@type": "ListItem", "position": 2, "name": "Статті", "item": SITE + '/statti/'},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": SITE + path}]}]}
    # 20.11: словник термінів — DefinedTermSet (для Google і ШІ-асистентів)
    if a['slug'].startswith('slovnyk-'):
        ld["@graph"].append({"@type": "DefinedTermSet", "name": a['title'], "url": SITE + path,
            "hasDefinedTerm": [{"@type": "DefinedTerm", "name": t, "description": ' '.join(p)} for t, p in a['body']]})
    afaq = a.get('faq') or []
    if afaq:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in afaq]})
    at = f'{a["title"]} | {BRAND}'
    if len(at) > 60:
        at = a["title"]
    s = head(at, a["desc"], path, ld, '../../', module=mod["card"])
    s += header('../../', back=True)
    # 20.11: візуальна ієрархія — «Коротко» зверху, нумеровані розділи, картка модуля після 2-го розділу
    _secs = [f'<section class="asec"><h2><span class="num">{i + 1:02d}</span>{e(h)}</h2>' + ''.join(para(p, '../../') for p in ps) + '</section>' for i, (h, ps) in enumerate(a["body"])]
    _mid = (f'<a class="modcard" href="../../{mod["slug"]}/"><span class="tag">{"Готовий модуль" if not RU else "Готовый модуль"}</span>'
            f'<b>{e(mod["card"])}</b><span class="mc-short">{e(mod["short"])}</span><span class="mc-price">{price_html(mod)} <small>{"разово" if not RU else "разово"}</small> →</span></a>')
    if len(_secs) > 3:
        _secs.insert(2, _mid)
    body = (f'<div class="tldr"><b>{"Коротко" if not RU else "Коротко"}</b><p>{e(a["desc"])}</p></div>') + ''.join(_secs)
    if afaq:
        body += '<h2>' + HX['faq_h'] + '</h2>' + ''.join(f'<details><summary>{e(q)}</summary><p>{e(ans)}</p></details>' for q, ans in afaq)
    # схожі статті: той самий модуль, потім та сама тема, далі решта — по колу від поточної, щоб добірка різнилась
    _ia, _n = ARTICLES.index(a), len(ARTICLES)
    def _tier(x):
        return 0 if x['module'] == a['module'] else 1 if TOPIC[x['module']] == TOPIC[a['module']] else 2
    rel = sorted((x for x in ARTICLES if x is not a), key=lambda x: (_tier(x), (ARTICLES.index(x) - _ia) % _n))
    relhtml = ''.join(f'<a class="artlink" href="../{x["slug"]}/"><span class="tag">{"Стаття" if not RU else "Статья"}</span><b>{e(x["title"])}</b></a>' for x in rel[:3])
    body += f'<h2>{HX["related"]}</h2><div class="related">{relhtml}</div>'
    if a['slug'] == SERV_ART:
        _cta = f'<div class="box lime artcta"><h3>{e(SV["h1"])}</h3><p>{e(SV["rate"])}. {e(SV["box_note"])}</p><a class="btn dark" href="../../{SERV_SLUG}/">{e(SV["home"])}</a></div>'
    elif a['slug'] in MARKET_ARTS:
        _cta = f'<div class="box lime artcta"><h3>{e(MK["home"])}</h3><p>{e(MK["lead"])}</p><a class="btn dark" href="../../{MARKET_SLUG}/">{e(MK["btn"])}</a></div>'
    else:
        _cta = f'<div class="box lime artcta"><h3>Готовий модуль: {e(mod["h1"])}</h3><p>{e(mod["short"])} {e(mod["price"])} разово, встановлення під ключ.</p><a class="btn dark" href="../../{mod["slug"]}/">Детальніше про модуль</a></div>'
    s += f'''<main><article class="wrap sec prose">
<p class="kicker"><a href="../">Статті</a> · {a["date"][8:10]}.{a["date"][5:7]}.{a["date"][:4]}</p>
<h1>{e(a["title"])}</h1><p class="lead">{e(a["lead"])}</p>
{body}
{_cta}
</article></main>
'''
    s += cta('Є схожа задача?', 'Напишіть у Telegram, яка у вас система, — підкажу, як це зробити.')
    s += footer()
    write(path, s)

ld = {"@context": "https://schema.org", "@graph": [ORG, {"@type": "CollectionPage", "name": "Статті про автоматизацію інтернет-магазину", "url": SITE + '/statti/', "inLanguage": LANG}]}
s = head(f'Статті: автоматизація інтернет-магазину з 1С і BAS | {BRAND}', 'Практичні інструкції для інтернет-магазину: оплата monobank у 1С, накладений платіж NovaPay, залишки на сайт, Нова Пошта в обліку, чати й маржа.', '/statti/', ld, '../')
s += header('../', back=True)
items = ''.join(f'<a class="card" href="{a["slug"]}/"><span class="tag">Інструкція</span><h2>{e(a["title"])}</h2><p>{e(a["desc"])}</p></a>' for a in ARTICLES)
s += f'<main><section class="wrap hero"><div class="grow"><p class="kicker">Статті</p><h1>Автоматизація інтернет-магазину: практичні інструкції</h1><p class="lead">Як прибрати ручну роботу з оплатами, доставкою й обміном із сайтом у 1С та BAS.</p></div></section><section class="wrap sec"><div class="cards">{items}</div></section></main>\n'
s += cta('Хочете так само у себе?', 'Напишіть у Telegram, яка у вас система.')
s += footer()
write('/statti/', s)

# ---------- сторінка цін ----------
PX = PRICES[LANG]
ld = {"@context": "https://schema.org", "@graph": [ORG,
    {"@type": "WebPage", "name": PX['title'], "url": SITE + '/tsiny/', "inLanguage": LANG},
    {"@type": "ItemList", "name": PX['h1'], "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "item": {"@type": "SoftwareApplication", "name": m["h1"], "url": f'{SITE}/{m["slug"]}/',
          "applicationCategory": "BusinessApplication", "operatingSystem": "1C:Enterprise 8.3",
          "offers": offer(m)}} for i, m in enumerate(M)]},
    {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Лад" if not RU else "Лад", "item": SITE + '/'},
        {"@type": "ListItem", "position": 2, "name": PX['crumb'], "item": SITE + '/tsiny/'}]}]}
s = head(f'{PX["title"]} | {BRAND}', PX['desc'], '/tsiny/', ld, '../')
s += header('../', back=True)
rows = price_rows('../')
terms = f'<div class="tldr terms"><b>{PROMO}</b><p>{PROMO_TERMS}</p></div>' if PROMO else ''
extra = ''.join(f'<p>{e(t)}</p>' for t in PX['extra'])
how = ''.join(f'<li>{e(t)}</li>' for t in PX['how'])
s += f'''<main>
<section class="wrap hero"><div class="grow"><p class="kicker">{e(PX["crumb"])}</p><h1>{e(PX["h1"])}</h1><p class="lead">{e(PX["lead"])}</p></div></section>
<section class="wrap sec tight">{terms}<div class="plist">{rows}</div></section>
<section class="wrap sec"><h2 class="h2 sm">{e(PX["extra_h"])}</h2><div class="prose">{extra}<p><a href="../{MARKET_SLUG}/">{MK["home"]}</a> · <a href="../{SERV_SLUG}/">{SV["home"]}</a> · <a href="../statti/{COST}/">{SV["cost"]}</a></p></div></section>
<section class="wrap sec"><h2 class="h2 sm">{e(PX["how_h"])}</h2><ol class="flow">{how}</ol></section>
</main>
'''
s += cta(PX['how_h'], PX['extra'][1])
s += footer()
write('/tsiny/', s)

# ---------- сторінки послуг (23.12): програміст 1С і BAS; доробки інтернет-магазину без 1С ----------
_pr = {m['slug']: price_html(m) for m in M}
def feats(items):
    return '<ul class="list feats">' + ''.join(f'<li>{CHECK}<span>{e(t)}</span></li>' for t in items) + '</ul>'

def service_page(slug, d, middle, note='', hourly=True):
    """Спільний каркас: ціна, що робимо (middle), етапи, питання, заявка. hourly=False — ціна договірна, без Offer."""
    path = f'/{slug}/'
    ld = {"@context": "https://schema.org", "@graph": [ORG,
        {"@type": "Service", "name": d['h1'], "description": d['desc'], "url": SITE + path, "areaServed": "UA", "provider": {"@id": BASE + "/#org"},
         **({"offers": {"@type": "Offer", "priceSpecification": {"@type": "UnitPriceSpecification", "price": 600, "priceCurrency": "UAH", "unitCode": "HUR"}}} if hourly else {})},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in d['faq']]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + '/'},
            {"@type": "ListItem", "position": 2, "name": d['crumb'], "item": SITE + path}]}]}
    s = head(f'{d["title"]} | {BRAND}', d['desc'], path, ld, '../', tg=d.get('tg'))
    s += header('../', back=True)
    sec = lambda h, body, cls='': f'<section class="wrap sec{cls}"><h2 class="h2">{e(h)}</h2>{body}</section>\n'
    s += f'''<main>
<section class="wrap hero"><div class="grow"><p class="kicker">{e(d["crumb"])}</p><h1>{e(d["h1"])}</h1><p class="lead">{e(d["lead"])}</p></div>
<aside class="pricebox"><span class="muted">{e(d["box"])}</span><b>{e(d["price"])}</b><span>{e(d["box_note"])}</span><a class="btn lime" href="{CUR_TG}">{e(d["btn"])}</a></aside></section>
'''
    s += ''.join(sec(h, body, ' tight' if n == 0 else '') for n, (h, body) in enumerate(middle))
    s += sec(d['how_h'], '<ol class="flow">' + ''.join(f'<li>{e(t)}</li>' for t in d['how']) + '</ol>')
    s += sec(d['faq_h'], ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in d['faq']) + note)
    write(path, s + '</main>\n' + cta(d['cta_h'], d['cta_t']) + footer())

_jobs = '<div>' + ''.join(f'<a class="prow" href="../{sl}/"><span class="pr-name">{e(n)}</span><span class="pr-short">{e(p)}</span><span class="pr-price">{_pr[sl]}</span><span class="pr-go" aria-hidden="true">→</span></a>' for p, n, sl in SV['jobs']) + '</div>'
service_page(SERV_SLUG, SV, [(SV['jobs_h'], _jobs), (SV['safe_h'], feats(SV['safe']))],
    f'<p class="note"><a href="../statti/{_case["slug"]}/">{e(SV["case"])}</a> · <a href="../statti/{COST}/">{e(SV["cost"])}</a> · <a href="../{SHOP_SLUG}/">{e(SH["home"])}</a><br>{e(SV["more"])}, <a href="../statti/{SERV_ART}/">{e(SV["more_a"])}</a>.</p>')
service_page(SHOP_SLUG, SH, [(SH['does_h'], feats(SH['does'])), (SH['exp_h'], feats(SH['exp'])), (SH['bot_h'], feats(SH['bot']))],
    f'<p class="note"><a href="../{MARKET_SLUG}/">{e(MK["home"])}</a> · <a href="../{SERV_SLUG}/">{e(SV["home"])}</a></p>')
_plat = '<div>' + ''.join(f'<div class="prow"><span class="pr-name">{e(n)}</span><span class="pr-short">{e(t)}</span></div>' for n, t in MK['plat']) + f'</div><p class="note">{e(MK["plat_note"])}</p>'
_marts = [a for a in ARTICLES if a['slug'] in MARKET_ARTS]
service_page(MARKET_SLUG, MK, [(MK['feed_h'], feats(MK['feed'])), (MK['does_h'], feats(MK['does'])), (MK['plat_h'], _plat), (MK['sys_h'], feats(MK['sys'])), (MK['trap_h'], feats(MK['trap']))],
    '<p class="note">' + ' · '.join(f'<a href="../statti/{a["slug"]}/">{e(a["title"])}</a>' for a in _marts) + '</p>', hourly=False)

# заглушка зі старого адреси /ceny/ (був доступний кілька хвилин)
_stub = f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><title>{PX["crumb"]} | {BRAND}</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{SITE}/tsiny/"><meta http-equiv="refresh" content="0;url={PFX}/tsiny/"></head><body><a href="{PFX}/tsiny/">{PX["crumb"]}</a></body></html>'
os.makedirs(os.path.join(OUT, 'ceny'), exist_ok=True)
open(os.path.join(OUT, 'ceny', 'index.html'), 'w', encoding='utf-8').write(_stub)

# заглушка зі старого slug monopay
_old='integratsiya-monopay-1c-bas'
_s2=f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><title>Еквайринг monobank | {BRAND}</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{SITE}/ekvairynh-monobank-1c/"><meta http-equiv="refresh" content="0;url={PFX}/ekvairynh-monobank-1c/"></head><body><a href="{PFX}/ekvairynh-monobank-1c/">Еквайринг monobank</a></body></html>'
os.makedirs(os.path.join(OUT,_old),exist_ok=True)
open(os.path.join(OUT,_old,'index.html'),'w',encoding='utf-8').write(_s2)

# 20.11: сповіщення увійшли в модуль чатів — стара адреса веде на чати
_old = 'spovishchennya-viber-telegram-1c'
_s3 = f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><title>{"Чати й сповіщення" if not RU else "Чаты и уведомления"} | {BRAND}</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{SITE}/chaty-viber-telegram-1c/"><meta http-equiv="refresh" content="0;url={PFX}/chaty-viber-telegram-1c/"></head><body><a href="{PFX}/chaty-viber-telegram-1c/">{"Чати й сповіщення" if not RU else "Чаты и уведомления"}</a></body></html>'
os.makedirs(os.path.join(OUT, _old), exist_ok=True)
open(os.path.join(OUT, _old, 'index.html'), 'w', encoding='utf-8').write(_s3)

# ---------- питання й відповіді ----------
FQ = FAQP[LANG]
_groups = [(FQ['general'], HX['faq'] + GEN_FAQ)] + [(m['card'], EXTRA[m['key']]['faq']) for m in M] + [(FQ['articles'], [qa for a in ARTICLES for qa in (a.get('faq') or [])])]
_seen = set(); G = []
for _h, _items in _groups:
    _u = []
    for _q, _a in _items:
        if _q not in _seen:
            _seen.add(_q); _u.append((_q, _a))
    if _u:
        G.append((_h, _u))
_all = [qa for _h, _i in G for qa in _i]
ld = {"@context": "https://schema.org", "@graph": [ORG,
    {"@type": "FAQPage", "name": FQ['h1'], "url": SITE + '/pytannia/', "inLanguage": LANG,
     "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in _all]},
    {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + '/'},
        {"@type": "ListItem", "position": 2, "name": FQ['crumb'], "item": SITE + '/pytannia/'}]}]}
s = head(f'{FQ["title"]} | {BRAND}', FQ['desc'], '/pytannia/', ld, '../')
s += header('../', back=True)
_body = ''.join(f'<h2 class="h2 sm">{e(h)}</h2>' + ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in i) for h, i in G)
s += f'<main><section class="wrap hero"><div class="grow"><p class="kicker">{e(FQ["crumb"])}</p><h1>{e(FQ["h1"])}</h1><p class="lead">{e(FQ["lead"])}</p></div></section><section class="wrap sec prose">{_body}</section></main>\n'
s += cta(FQ['cta_h'], FQ['cta_t'])
s += footer()
write('/pytannia/', s)

if RU:
    print('ok ru ->', SITE)
    sys.exit(0)

# ---------- sitemap, robots, 404, favicon ----------
urls = ['/'] + [f'/{m["slug"]}/' for m in M] + ['/tsiny/', f'/{MARKET_SLUG}/', f'/{SERV_SLUG}/', f'/{SHOP_SLUG}/', '/pytannia/', '/statti/'] + [f'/statti/{a["slug"]}/' for a in ARTICLES]
def alt(u):
    return (f'<xhtml:link rel="alternate" hreflang="uk" href="{BASE}{u}"/><xhtml:link rel="alternate" hreflang="ru" href="{BASE}/ru{u}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{u}"/>')
# lastmod міняється лише коли змінився вміст сторінки (хеш), а не при кожній збірці (LM завантажено на початку)
for u in urls:
    h = HASHES.get(u)
    if h and LM.get(u, {}).get('h') != h:
        LM[u] = {'h': h, 'd': TODAY}
json.dump(LM, open(LM_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
def lm(u):
    return LM.get(u, {}).get('d', TODAY)
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + ''.join(
    f'  <url><loc>{BASE}{p}{u}</loc><lastmod>{lm(u)}</lastmod>{alt(u)}</url>\n' for u in urls for p in ('', '/ru')) + f'  <url><loc>{BASE}/povtor/</loc></url>\n' + '</urlset>\n'
open(os.path.join(OUT, 'sitemap.xml'), 'w').write(sm)
open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
open(os.path.join(OUT, 'favicon.svg'), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#16181D"/><path d="M6 16h6l4-9 4 18 4-9h2" fill="none" stroke="#C6F26B" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
nf = head('Сторінку не знайдено — ' + BRAND, 'Сторінку не знайдено.', '/404.html', None, SITE + '/', robots='noindex', indexable=False)
nf += header(SITE + '/') + f'<main class="wrap sec"><h1>Сторінку не знайдено</h1><p class="lead"><a href="{BASE}/">На головну</a></p></main>' + footer()
open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(nf)
# ---------- llms.txt / llms-full.txt (для AI-асистентів і пошуку) ----------
def llms():
    L = [f'# {BRAND}', '',
         '> Готові модулі (розширення) для 1С:УНФ і BAS Малий бізнес, які автоматизують інтернет-магазин: оплати monobank і NovaPay, Нова Пошта, обмін із сайтом і постачальниками, AI-помічниця в 1С. Разова оплата, встановлення під ключ, 30 днів виправлень. Один розробник від дзвінка до підтримки. Україна.', '',
         f'Контакт: {TG} (Telegram @yadhtl). Перша розмова й оцінка безкоштовні, доробки — 600 грн/год.', '', '## Модулі', '']
    for m in M:
        L.append(f'- [{m["h1"]}]({BASE}/{m["slug"]}/): {m["short"]} Ціна {m["price"]}, разово{f" ({PROMO}, звичайна {m['old']})" if PROMO else ""}.')
    L += ['', f'- [Ціни на всі модулі]({BASE}/tsiny/)', f'- [{MK["h1"]}]({BASE}/{MARKET_SLUG}/): {MK["lead"]} Ціна договірна.', f'- [{SV["h1"]}]({BASE}/{SERV_SLUG}/): 600 грн/год, перша розмова й оцінка безкоштовні', f'- [{SH["h1"]}]({BASE}/{SHOP_SLUG}/): без 1С, 600 грн/год', f'- [Питання й відповіді]({BASE}/pytannia/)', '', '## Статті', '']
    for a in ARTICLES:
        L.append(f'- [{a["title"]}]({BASE}/statti/{a["slug"]}/): {a["desc"]}')
    L += ['', '## Додатково', '', f'- [Російська версія]({BASE}/ru/)', f'- [Sitemap]({BASE}/sitemap.xml)', '']
    return '\n'.join(L)

def llms_full():
    L = [f'# {BRAND}: повний опис модулів і статей', '', f'Сайт: {BASE}/ · Telegram: {TG}', '']
    L += [f'## {MK["h1"]}', f'URL: {BASE}/{MARKET_SLUG}/', 'Ціна: договірна.', '', MK['lead'], '', *(f'- {n}: {t}' for n, t in MK['plat']), '']
    for q, ans in MK['faq']:
        L += [f'Питання: {q}', f'Відповідь: {ans}', '']
    for m in M:
        x = EXTRA[m['key']]
        L += [f'## {m["h1"]}', f'URL: {BASE}/{m["slug"]}/', f'Ціна: {m["price"]} разово (входить встановлення, налаштування, навчання, 30 днів виправлень).', '', m['lead'], '',
              'Що забирає час без модуля: ' + '; '.join(m['pains']) + '.', 'Що робить модуль: ' + '; '.join(m['features']) + '.',
              'Як працює: ' + ' '.join(f'{i + 1}) {t}' for i, t in enumerate(x['how'])), 'Що потрібно: ' + '; '.join(x['need']) + '.', '']
        for q, ans in x['faq'] + GEN_FAQ:
            L += [f'Питання: {q}', f'Відповідь: {ans}', '']
    for a in ARTICLES:
        L += [f'## {a["title"]}', f'URL: {BASE}/statti/{a["slug"]}/', '', a['lead'], '']
        for h, ps in a['body']:
            L += [f'### {h}'] + [x for p in ps for x in ([f'- {m["card"]}: {m["price"]}' for m in M] if p == '[[PRICES]]' else [] if p == '[[TG]]' else [p])] + ['']
        for q, ans in (a.get('faq') or []):
            L += [f'Питання: {q}', f'Відповідь: {ans}', '']
    return '\n'.join(L)
open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8').write(llms())
open(os.path.join(OUT, 'llms-full.txt'), 'w', encoding='utf-8').write(llms_full())
INDEXNOW = '6f1c2b9e4d7a4e0f9b3c8a51d2e7f640'
open(os.path.join(OUT, INDEXNOW + '.txt'), 'w').write(INDEXNOW)
print('ok', len(urls), 'pages ->', BASE)
