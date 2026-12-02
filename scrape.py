#!/usr/bin/env python3
"""Velario Wear: Telegram kanaldan mahsulotlarni yig'ib, data/products.json ga yozadi.

Oddiy ishga tushirish: faqat yangi postlarni qo'shadi (har soatda).
FULL=1 bilan: butun kanalni qayta o'qiydi (kuniga bir marta) — rasm havolalari
yangilanadi, o'chirilgan postlar saytdan ham olib tashlanadi.
"""
import json, os, re, sys, time, html
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

CHANNEL = os.environ.get("CHANNEL", "velario_wear")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "products.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"

# Ma'lum brendlar: matnda uchrasa to'g'ri yozilishi shu bo'ladi
BRANDS = """Nike|Adidas|Puma|Reebok|New Balance|Asics|Skechers|Li-Ning|Anta|Under Armour|Fila|Converse|Vans|Jordan|
Saucony|Mizuno|Salomon|Merrell|Columbia|The North Face|Timberland|Dr. Martens|Lacoste|Tommy Hilfiger|Calvin Klein|
Hugo Boss|Boss|Armani|Emporio Armani|Ralph Lauren|Polo Ralph Lauren|Champion|Kappa|Umbro|Diadora|Le Coq Sportif|
Hoka|On|Brooks|Xtep|361|Peak|Erke|Qiaodan|Kailas|Camel|Jack Wolfskin|Mammut|Arc'teryx|Patagonia|Canada Goose|
Moncler|Stone Island|Napapijri|Superdry|Levi's|Wrangler|Lee|Diesel|Guess|Zara|H&M|Uniqlo|Mango|Bershka|
Pull&Bear|Massimo Dutti|Gucci|Prada|Balenciaga|Louis Vuitton|Dior|Versace|Burberry|Fendi|Givenchy|Valentino|
Off-White|Alexander McQueen|Golden Goose|Ecco|Clarks|Geox|Crocs|UGG|Birkenstock|Kangol|Ellesse|Sergio Tacchini|
Onitsuka Tiger|Karrimor|Helly Hansen|Descente|Mlb|New Era|Carhartt|Dickies|Stussy|Supreme|Bape|Palm Angels|
Polo|Fred Perry|Ben Sherman|Asics Tiger|Yonex|Victor|Wilson|Babolat|Head|Spalding|Molten|Mikasa|Joma|
Hummel|Lotto|Kelme|Nautica|Gant|Hollister|Abercrombie|American Eagle|Gap|Tom Ford|Bally|Ferragamo""".replace("\n", "")
BRAND_LIST = [b.strip() for b in BRANDS.split("|") if b.strip()]
ALIASES = {
    "lining": "Li-Ning", "li ning": "Li-Ning", "li-ning": "Li-Ning", "li_ning": "Li-Ning",
    "underarmour": "Under Armour", "under armor": "Under Armour", "ua": "Under Armour",
    "nb": "New Balance", "newbalance": "New Balance", "tnf": "The North Face", "north face": "The North Face",
    "adiddas": "Adidas", "addidas": "Adidas", "naik": "Nike", "skecher": "Skechers", "sketchers": "Skechers",
    "skechers": "Skechers", "puma": "Puma", "mlb": "MLB", "ugg": "UGG", "uggi": "UGG",
    "le coq": "Le Coq Sportif", "lecoq": "Le Coq Sportif", "лининг": "Li-Ning", "скечерс": "Skechers",
    "найк": "Nike", "адидас": "Adidas", "пума": "Puma", "анта": "Anta",
}
# brend emas, mahsulot turi yoki e'lon so'zlari
NOT_BRAND = set("""krossovka kurtka shim kepka futbolka triko jaket jiletka puxovik sumka nalichida nalichda nalichdiyam bor
yangi aksiya skidka sale kolleksiya zakaz кроссовка кроссовки куртка кепка футболка трико наличида наличие бор
есть новинка скидка акция финка шапка""".split())
CANON = {b.lower(): b for b in BRAND_LIST}
CANON.update(ALIASES)

EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿️‍]+")
PRICE = re.compile(r"(\d{1,4}(?:[.,]\d{1,2})?)\s*\$|\$\s*(\d{1,4}(?:[.,]\d{1,2})?)")
JUNK = re.compile(r"((kargo|cargo)(\s*ichida)?|\(?orginal\)?|\(?original\)?|\(?оригинал\)?)", re.I)
CONTACT = re.compile(r"(тел|tel[:.]|админ|admin|@velario|\+?998|\d{2}\s?\d{3}-\d{2}-\d{2}|время доставки|предоплата|доставка|t\.me/|https?://|yetkazib|oldindan)", re.I)


def get(url, tries=4):
    for i in range(tries):
        try:
            with urlopen(Request(url, headers={"User-Agent": UA, "Accept-Language": "en"}), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # tarmoq xatosi bo'lsa biroz kutib qayta urinamiz
            print("retry", url, e, file=sys.stderr)
            time.sleep(3 * (i + 1))
    raise RuntimeError("fetch failed: " + url)


def bg(el):
    m = re.search(r"url\(['\"]?([^'\")]+)", el.get("style", "") or "")
    return m.group(1) if m else None


def text_of(node):
    if not node:
        return ""
    for br in node.find_all("br"):
        br.replace_with("\n")
    return html.unescape(node.get_text()).strip()


def parse_page(src):
    soup = BeautifulSoup(src, "html.parser")
    out = []
    for m in soup.select(".tgme_widget_message[data-post]"):
        try:
            pid = int(m["data-post"].split("/")[-1])
        except ValueError:
            continue
        photos, links = [], []
        for a in m.select(".tgme_widget_message_photo_wrap"):
            u = bg(a)
            if u:
                photos.append(u)
                h = re.search(r"/(\d+)(?:\?|$)", a.get("href", "") or "")
                links.append(int(h.group(1)) if h else pid)
        thumbs = [u for u in (bg(a) for a in m.select(".tgme_widget_message_video_thumb")) if u]
        t = m.select_one(".tgme_widget_message_date time")
        out.append({
            "id": pid,
            "txt": text_of(m.select_one(".tgme_widget_message_text")),
            "ph": photos,
            "pl": links,
            "vt": thumbs,
            "date": t["datetime"] if t and t.has_attr("datetime") else None,
        })
    return out


def find_brand(txt):
    head = re.sub(r"\s*-\s*(?=[A-Za-z])", "-", EMOJI.sub(" ", txt))
    # birinchi narxgacha bo'lgan qism — odatda brend nomi
    cut = re.split(r"\d|\$|\(|\n|👇", head, maxsplit=1)[0]
    cut = re.sub(r"[^\w\s\-&'.]", " ", cut).strip(" -.")
    cut = re.sub(r"\s+", " ", cut)
    low = cut.lower()
    if low in CANON:
        return CANON[low]
    # matnning istalgan joyida ma'lum brend bo'lsa
    full = " " + re.sub(r"[^\w\s\-&'.]", " ", head.lower()) + " "
    for key in sorted(CANON, key=len, reverse=True):
        if len(key) >= 3 and re.search(r"(?<![\w])" + re.escape(key) + r"(?![\w])", full):
            return CANON[key]
    # notanish, lekin qisqa brend nomi — o'zini olamiz (masalan yangi brend)
    if cut and 2 <= len(cut) <= 24 and len(cut.split()) <= 3 and not cut.isdigit() \
            and not any(w.lower() in NOT_BRAND for w in cut.split()):
        return " ".join(w if w.isupper() and len(w) <= 4 else w[:1].upper() + w[1:] for w in cut.split())
    return "Boshqa"


def to_product(p):
    txt = p["txt"]
    imgs = p["ph"] or p["vt"]
    if not imgs:
        return None
    if "$" not in txt and not re.search(r"orginal|original", txt, re.I):
        return None  # mahsulot posti emas (e'lon, matn va h.k.)
    prices = []
    for a, b in PRICE.findall(txt):
        try:
            v = float((a or b).replace(",", "."))
            if 1 <= v <= 5000:
                prices.append(v)
        except ValueError:
            pass
    lines = []
    for ln in txt.split("\n"):
        s = ln.strip()
        if not s or CONTACT.search(s):
            continue
        s = re.sub(r"\s+", " ", JUNK.sub("", s)).strip(" -·,")
        if s and re.search(r"[A-Za-zА-Яа-я0-9]", EMOJI.sub("", s).replace("$", "")):
            lines.append(s)
    brand = find_brand(txt)
    note = "\n".join(lines)
    # birinchi qatordagi "Brend 58$" qismini tavsifdan olib tashlaymiz
    if brand != "Boshqa" and note:
        first, _, rest = note.partition("\n")
        pre = re.split(r"\d|\$|\(", first, maxsplit=1)[0]
        if pre.strip() and find_brand(pre) == brand:
            first = first[len(pre):]
        note = (first + "\n" + rest).strip()
    note = re.sub(r"^\s*\d{1,4}\s*\$\s*", "", note).strip()
    note = "\n".join(l for l in note.split("\n") if re.search(r"[A-Za-zА-Яа-я0-9]", l)).strip()
    price = min(prices) if prices else None
    if price is not None and price == int(price):
        price = int(price)
    return {
        "id": p["id"], "b": brand, "p": price, "multi": len(set(prices)) > 1,
        "n": note[:300], "img": imgs[:10], "pl": (p.get("pl") or [])[:10] if p["ph"] else [], "v": bool(p["vt"] and not p["ph"]), "d": p["date"],
    }


def crawl(stop_at=None, max_pages=400):
    """Kanal sahifalarini yangidan eskiga o'qiydi. stop_at — shu id dan eskiroqqa yetganda to'xtaydi."""
    posts, before, pages = {}, None, 0
    while pages < max_pages:
        url = f"https://t.me/s/{CHANNEL}" + (f"?before={before}" if before else "")
        ps = parse_page(get(url))
        if not ps:
            break
        for p in ps:
            posts[p["id"]] = p
        mn = min(p["id"] for p in ps)
        pages += 1
        if before is not None and mn >= before:
            break
        before = mn
        if stop_at is not None and mn <= stop_at and pages >= 2:
            break
        if mn <= 1:
            break
        time.sleep(0.6)
    print(f"pages={pages} posts={len(posts)}", file=sys.stderr)
    return posts


def main():
    old = []
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f).get("items", [])
    full = os.environ.get("FULL") == "1" or not old or datetime.now(timezone.utc).hour == 3
    known = {x["id"]: x for x in old}
    raw = crawl(None if full else max(known))
    fresh = {}
    for p in raw.values():
        x = to_product(p)
        if x:
            fresh[x["id"]] = x
    if full:
        items = fresh  # to'liq o'qishda kanalda yo'q postlar saytdan ham ketadi
        if old and len(items) < 0.5 * len(old):
            print("Juda kam post topildi — xavfsizlik uchun eski ro'yxat saqlanadi", file=sys.stderr)
            items = {**known, **fresh}
    else:
        items = {**known, **fresh}
    lst = sorted(items.values(), key=lambda x: -x["id"])
    data = {"channel": CHANNEL, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": lst}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    new_txt = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    old_items = json.dumps(old, ensure_ascii=False, separators=(",", ":"))
    if json.dumps(lst, ensure_ascii=False, separators=(",", ":")) == old_items:
        print("o'zgarish yo'q")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(new_txt)
    print(f"yozildi: {len(lst)} mahsulot ({'to‘liq' if full else 'yangilar'})")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Velario Wear: Telegram kanaldan mahsulotlarni yig'ib, data/products.json ga yozadi.

Oddiy ishga tushirish: faqat yangi postlarni qo'shadi (har soatda).
FULL=1 bilan: butun kanalni qayta o'qiydi (kuniga bir marta) — rasm havolalari
yangilanadi, o'chirilgan postlar saytdan ham olib tashlanadi.
"""
import json, os, re, sys, time, html
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

CHANNEL = os.environ.get("CHANNEL", "velario_wear")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "products.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"

# Ma'lum brendlar: matnda uchrasa to'g'ri yozilishi shu bo'ladi
BRANDS = """Nike|Adidas|Puma|Reebok|New Balance|Asics|Skechers|Li-Ning|Anta|Under Armour|Fila|Converse|Vans|Jordan|
Saucony|Mizuno|Salomon|Merrell|Columbia|The North Face|Timberland|Dr. Martens|Lacoste|Tommy Hilfiger|Calvin Klein|
Hugo Boss|Boss|Armani|Emporio Armani|Ralph Lauren|Polo Ralph Lauren|Champion|Kappa|Umbro|Diadora|Le Coq Sportif|
Hoka|On|Brooks|Xtep|361|Peak|Erke|Qiaodan|Kailas|Camel|Jack Wolfskin|Mammut|Arc'teryx|Patagonia|Canada Goose|
Moncler|Stone Island|Napapijri|Superdry|Levi's|Wrangler|Lee|Diesel|Guess|Zara|H&M|Uniqlo|Mango|Bershka|
Pull&Bear|Massimo Dutti|Gucci|Prada|Balenciaga|Louis Vuitton|Dior|Versace|Burberry|Fendi|Givenchy|Valentino|
Off-White|Alexander McQueen|Golden Goose|Ecco|Clarks|Geox|Crocs|UGG|Birkenstock|Kangol|Ellesse|Sergio Tacchini|
Onitsuka Tiger|Karrimor|Helly Hansen|Descente|Mlb|New Era|Carhartt|Dickies|Stussy|Supreme|Bape|Palm Angels|
Polo|Fred Perry|Ben Sherman|Asics Tiger|Yonex|Victor|Wilson|Babolat|Head|Spalding|Molten|Mikasa|Joma|
Hummel|Lotto|Kelme|Nautica|Gant|Hollister|Abercrombie|American Eagle|Gap|Tom Ford|Bally|Ferragamo""".replace("\n", "")
BRAND_LIST = [b.strip() for b in BRANDS.split("|") if b.strip()]
ALIASES = {
    "lining": "Li-Ning", "li ning": "Li-Ning", "li-ning": "Li-Ning", "li_ning": "Li-Ning",
    "underarmour": "Under Armour", "under armor": "Under Armour", "ua": "Under Armour",
    "nb": "New Balance", "newbalance": "New Balance", "tnf": "The North Face", "north face": "The North Face",
    "adiddas": "Adidas", "addidas": "Adidas", "naik": "Nike", "skecher": "Skechers", "sketchers": "Skechers",
    "skechers": "Skechers", "puma": "Puma", "mlb": "MLB", "ugg": "UGG",
}
CANON = {b.lower(): b for b in BRAND_LIST}
CANON.update(ALIASES)

EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿️‍]+")
PRICE = re.compile(r"(\d{1,4}(?:[.,]\d{1,2})?)\s*\$|\$\s*(\d{1,4}(?:[.,]\d{1,2})?)")
JUNK = re.compile(r"((kargo|cargo)(\s*ichida)?|\(?orginal\)?|\(?original\)?)", re.I)
CONTACT = re.compile(r"(тел|tel[:.]|админ|admin|@velario|\+?998|\d{2}\s?\d{3}-\d{2}-\d{2})", re.I)


def get(url, tries=4):
    for i in range(tries):
        try:
            with urlopen(Request(url, headers={"User-Agent": UA, "Accept-Language": "en"}), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # tarmoq xatosi bo'lsa biroz kutib qayta urinamiz
            print("retry", url, e, file=sys.stderr)
            time.sleep(3 * (i + 1))
    raise RuntimeError("fetch failed: " + url)


def bg(el):
    m = re.search(r"url\(['\"]?([^'\")]+)", el.get("style", "") or "")
    return m.group(1) if m else None


def text_of(node):
    if not node:
        return ""
    for br in node.find_all("br"):
        br.replace_with("\n")
    return html.unescape(node.get_text()).strip()


def parse_page(src):
    soup = BeautifulSoup(src, "html.parser")
    out = []
    for m in soup.select(".tgme_widget_message[data-post]"):
        try:
            pid = int(m["data-post"].split("/")[-1])
        except ValueError:
            continue
        photos, links = [], []
        for a in m.select(".tgme_widget_message_photo_wrap"):
            u = bg(a)
            if u:
                photos.append(u)
                h = re.search(r"/(\d+)(?:\?|$)", a.get("href", "") or "")
                links.append(int(h.group(1)) if h else pid)
        thumbs = [u for u in (bg(a) for a in m.select(".tgme_widget_message_video_thumb")) if u]
        t = m.select_one(".tgme_widget_message_date time")
        out.append({
            "id": pid,
            "txt": text_of(m.select_one(".tgme_widget_message_text")),
            "ph": photos,
            "pl": links,
            "vt": thumbs,
            "date": t["datetime"] if t and t.has_attr("datetime") else None,
        })
    return out


def find_brand(txt):
    head = EMOJI.sub(" ", txt)
    # birinchi narxgacha bo'lgan qism — odatda brend nomi
    cut = re.split(r"\d|\$|\(|\n|👇", head, maxsplit=1)[0]
    cut = re.sub(r"[^\w\s\-&'.]", " ", cut).strip(" -.")
    cut = re.sub(r"\s+", " ", cut)
    low = cut.lower()
    if low in CANON:
        return CANON[low]
    # matnning istalgan joyida ma'lum brend bo'lsa
    full = " " + re.sub(r"[^\w\s\-&'.]", " ", head.lower()) + " "
    for key in sorted(CANON, key=len, reverse=True):
        if len(key) >= 3 and re.search(r"(?<![\w])" + re.escape(key) + r"(?![\w])", full):
            return CANON[key]
    # notanish, lekin qisqa brend nomi — o'zini olamiz (masalan yangi brend)
    if cut and 2 <= len(cut) <= 24 and len(cut.split()) <= 3 and not cut.isdigit():
        return " ".join(w if w.isupper() and len(w) <= 4 else w[:1].upper() + w[1:] for w in cut.split())
    return "Boshqa"


def to_product(p):
    txt = p["txt"]
    imgs = p["ph"] or p["vt"]
    if not imgs:
        return None
    if "$" not in txt and not re.search(r"orginal|original", txt, re.I):
        return None  # mahsulot posti emas (e'lon, matn va h.k.)
    prices = []
    for a, b in PRICE.findall(txt):
        try:
            v = float((a or b).replace(",", "."))
            if 1 <= v <= 5000:
                prices.append(v)
        except ValueError:
            pass
    lines = []
    for ln in txt.split("\n"):
        s = ln.strip()
        if not s or CONTACT.search(s):
            continue
        s = re.sub(r"\s+", " ", JUNK.sub("", s)).strip(" -·,")
        if s and re.search(r"[A-Za-zА-Яа-я0-9]", EMOJI.sub("", s).replace("$", "")):
            lines.append(s)
    brand = find_brand(txt)
    note = "\n".join(lines)
    # birinchi qatordagi "Brend 58$" qismini tavsifdan olib tashlaymiz
    note = re.sub(r"^\s*" + re.escape(brand) + r"\s*", "", note, flags=re.I) if brand != "Boshqa" else note
    note = re.sub(r"^\s*\d{1,4}\s*\$\s*", "", note).strip()
    note = "\n".join(l for l in note.split("\n") if re.search(r"[A-Za-zА-Яа-я0-9]", l)).strip()
    price = min(prices) if prices else None
    if price is not None and price == int(price):
        price = int(price)
    return {
        "id": p["id"], "b": brand, "p": price, "multi": len(set(prices)) > 1,
        "n": note[:300], "img": imgs[:10], "pl": (p.get("pl") or [])[:10] if p["ph"] else [], "v": bool(p["vt"] and not p["ph"]), "d": p["date"],
    }


def crawl(stop_at=None, max_pages=400):
    """Kanal sahifalarini yangidan eskiga o'qiydi. stop_at — shu id dan eskiroqqa yetganda to'xtaydi."""
    posts, before, pages = {}, None, 0
    while pages < max_pages:
        url = f"https://t.me/s/{CHANNEL}" + (f"?before={before}" if before else "")
        ps = parse_page(get(url))
        if not ps:
            break
        for p in ps:
            posts[p["id"]] = p
        mn = min(p["id"] for p in ps)
        pages += 1
        if before is not None and mn >= before:
            break
        before = mn
        if stop_at is not None and mn <= stop_at and pages >= 2:
            break
        if mn <= 1:
            break
        time.sleep(0.6)
    print(f"pages={pages} posts={len(posts)}", file=sys.stderr)
    return posts


def main():
    old = []
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f).get("items", [])
    full = os.environ.get("FULL") == "1" or not old or datetime.now(timezone.utc).hour == 3
    known = {x["id"]: x for x in old}
    raw = crawl(None if full else max(known))
    fresh = {}
    for p in raw.values():
        x = to_product(p)
        if x:
            fresh[x["id"]] = x
    if full:
        items = fresh  # to'liq o'qishda kanalda yo'q postlar saytdan ham ketadi
        if old and len(items) < 0.5 * len(old):
            print("Juda kam post topildi — xavfsizlik uchun eski ro'yxat saqlanadi", file=sys.stderr)
            items = {**known, **fresh}
    else:
        items = {**known, **fresh}
    lst = sorted(items.values(), key=lambda x: -x["id"])
    data = {"channel": CHANNEL, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": lst}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    new_txt = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    old_items = json.dumps(old, ensure_ascii=False, separators=(",", ":"))
    if json.dumps(lst, ensure_ascii=False, separators=(",", ":")) == old_items:
        print("o'zgarish yo'q")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(new_txt)
    print(f"yozildi: {len(lst)} mahsulot ({'to‘liq' if full else 'yangilar'})")


if __name__ == "__main__":
    main()
