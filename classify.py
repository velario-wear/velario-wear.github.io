#!/usr/bin/env python3
"""Mahsulot turini rasmidan aniqlaydi: oyoq kiyim (shoe), kiyim (cloth) yoki aksessuar (acc).

data/products.json dagi turi aniqlanmagan ("t" yo'q) mahsulotlar uchun ishlaydi.
--need  : aniqlanmagan mahsulot bo'lsa 0, bo'lmasa 1 qaytaradi (kutubxonani o'rnatish kerakmi).
"""
import io, json, os, re, sys
from urllib.request import Request, urlopen

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "products.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"

PROMPTS = {
    "shoe": ["a photo of sneakers", "a photo of running shoes", "a photo of winter boots",
             "a product photo of a pair of shoes", "a photo of slip-on shoes"],
    "cloth": ["a photo of a jacket", "a photo of a puffer jacket", "a photo of a hoodie",
              "a photo of a t-shirt", "a photo of sweatpants", "a photo of a tracksuit",
              "a photo of a sweater", "a photo of a vest", "a photo of a person wearing a jacket",
              "a photo of trousers", "a photo of a shirt"],
    "acc": ["a photo of a baseball cap", "a photo of a beanie hat", "a photo of a bucket hat",
            "a photo of a bag", "a photo of a backpack", "a photo of socks"],
}
SHOE_W = re.compile(r"krass?ovka|krossovka|кроссов|botinka|ботин|sneaker|tufli|туфл|кед", re.I)
CLOTH_W = re.compile(r"kurtka|куртк|jaket|jacket|triko|трико|futbolka|футбол|shim|штан|svitr|свитер|"
                     r"jiletka|жилет|kardigan|кардиган|puxovik|пуховик|sportivka|hudi|худи|kofta|кофт", re.I)


def need(items):
    return any("t" not in x for x in items)


def text_type(x):
    n = x.get("n", "")
    s, c = bool(SHOE_W.search(n)), bool(CLOTH_W.search(n))
    if s and c:
        return "mix"
    return "shoe" if s else "cloth" if c else None


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"]
    if "--need" in sys.argv:
        sys.exit(0 if need(items) else 1)
    todo = [x for x in items if "t" not in x]
    print(f"aniqlanadi: {len(todo)}")
    if not todo:
        return
    import torch, open_clip
    from PIL import Image
    model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    tok = open_clip.get_tokenizer("ViT-B-32")
    model.eval()
    labels, texts = [], []
    for k, ps in PROMPTS.items():
        for p in ps:
            labels.append(k)
            texts.append(p)
    with torch.no_grad():
        tf = model.encode_text(tok(texts))
        tf /= tf.norm(dim=-1, keepdim=True)
    done = 0
    for x in todo:
        tt = text_type(x)
        if tt == "mix":
            x["t"] = "mix"
            continue
        votes = {}
        for url in x["img"][:2]:
            try:
                with urlopen(Request(url, headers={"User-Agent": UA}), timeout=20) as r:
                    im = Image.open(io.BytesIO(r.read())).convert("RGB")
                with torch.no_grad():
                    f = model.encode_image(pre(im).unsqueeze(0))
                    f /= f.norm(dim=-1, keepdim=True)
                    sim = (100 * f @ tf.T).softmax(dim=-1)[0]
                for i, k in enumerate(labels):
                    votes[k] = votes.get(k, 0) + float(sim[i])
            except Exception as e:
                print("rasm xatosi", x["id"], e, file=sys.stderr)
        if votes:
            best = max(votes, key=votes.get)
            # matnda aniq so'z bo'lsa, o'shani ustun qo'yamiz
            x["t"] = tt if tt and votes.get(tt, 0) > 0.15 * sum(votes.values()) else best
        elif tt:
            x["t"] = tt
        done += 1
        if done % 100 == 0:
            print(done, file=sys.stderr)
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print("natija:", Counter(x.get("t") for x in items))


if __name__ == "__main__":
    main()
