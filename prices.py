"""Єдине джерело цін модулів і акції. У текстах замість суми стоїть мітка [[key]] ([[min]] — найдешевший модуль),
fill() підставляє чинну ціну. Після PROMO['until'] збірка сама повертає звичайні ціни (.github/workflows/promo-end.yml)."""
import datetime, os, re

# звичайна ціна, грн; True — ціна «від»
BASE_PRICE = {
    'monopay': (6500, False), 'novapay': (5900, False), 'privat': (4500, False), 'novaposhta': (4500, False),
    'hub': (15000, True), 'stock': (6000, False), 'supplier': (9000, True), 'generator': (6000, False),
    'fop': (9000, False), 'desk': (18000, False), 'ai': (30000, True), 'chats': (25000, True),
    'finance': (10000, False), 'parts': (7000, False),
}

PROMO = dict(pct=50, since='2026-12-26', until='2027-02-28')

_KYIV = datetime.timezone(datetime.timedelta(hours=2))   # акція взимку: Київ = UTC+2
TODAY = os.environ.get('LAD_TODAY') or datetime.datetime.now(_KYIV).date().isoformat()   # LAD_TODAY — перевірити збірку на іншу дату
ACTIVE = PROMO['since'] <= TODAY <= PROMO['until']
SINCE, UNTIL = ('.'.join(reversed(PROMO[k].split('-'))) for k in ('since', 'until'))   # 28.02.2027


def amount(key):
    full = BASE_PRICE[key][0]
    return full * (100 - PROMO['pct']) // 100 if ACTIVE else full


def grn(n):
    return f'{n:,}'.replace(',', ' ') + ' грн'


def set_prices(M, ru):
    """Додає модулю amount / price (чинна ціна) і old (звичайна ціна, лише під час акції)."""
    for m in M:
        full, frm = BASE_PRICE[m['key']]
        pre = ('от ' if ru else 'від ') if frm else ''
        m.update(frm=frm, amount=amount(m['key']), price=pre + grn(amount(m['key'])), old=grn(full) if ACTIVE else '')
    return M


def _sub(mt):
    k = mt.group(1)
    return grn(min(map(amount, BASE_PRICE)) if k == 'min' else amount(k))


def fill(x):
    if isinstance(x, str):
        return re.sub(r'\[\[([a-z]+)\]\]', _sub, x)
    if isinstance(x, dict):
        return {k: fill(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(fill(i) for i in x)
    return x
