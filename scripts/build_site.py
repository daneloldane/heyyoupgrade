"""Turns deals.json into the published site (_site).

 1. Cleans listings: tidy titles, one name per shop, no duplicate rows.
 2. Reads specs from titles (socket, DDR type, wattage, brand...) for the filters.
 3. Matches the same product across shops, by barcode, part number or model name.
 4. Writes catalog.json (small file the page loads), version.json (tiny file it polls),
    a static page per model and per matched product (for search engines), and sitemap.xml.
"""
import hashlib
import html
import json
import os
import re
import shutil
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fetch_deals import norm_cpu_full, norm_gpu, model_keys, parse_date  # noqa: E402

SITE = os.environ.get("SITE_URL", "https://upgrady.co.uk/").rstrip("/") + "/"

ALIAS = {"Box": "Box.co.uk", "Overclockers": "Overclockers UK", "CCL": "CCL Computers", "Scan": "Scan (3XS)",
         "Scan Computers": "Scan (3XS)", "IT-Supplies (UK)": "IT-Supplies", "PCHUB.UK": "PCHUB", "Mesh": "Mesh Computers",
         "Mesh Affiliate Programme": "Mesh Computers", "ASUS": "ASUS Store", "Acer UK": "Acer Store", "AO": "AO.com",
         "Ebuyer.com": "Ebuyer", "Inside-Tech": "Inside Tech", "Currys PC World": "Currys", "Amazon": "Amazon UK", "eBay": "eBay UK"}

# These shops publish the same products at the same prices to the penny, so agreeing with each
# other is not a comparison. They count as one source for "cheapest of N shops".
SAME_LIST = {"PCHUB": "IT-Supplies"}


def sources(xs):
    return len({SAME_LIST.get(x["r"], x["r"]) for x in xs})


CATS = {"gpu": "Graphics cards", "cpu": "CPUs", "memory": "Memory", "motherboard": "Motherboards",
        "psu": "Power supplies", "case": "Cases", "cooling": "Cooling", "pc": "Gaming PCs"}

BRANDS = [  # (name shown, pattern); first match in the title wins by position
    ("ADATA", r"adata|xpg"), ("Aerocool", r"aerocool"), ("AMD", r"amd"), ("Antec", r"antec"), ("APNX", r"apnx"), ("Arctic", r"arctic"),
    ("ASRock", r"asrock"), ("ASUS", r"asus|rog"), ("be quiet!", r"be quiet"), ("BitFenix", r"bitfenix"), ("Biostar", r"biostar"),
    ("CiT", r"cit"), ("Cooler Master", r"cooler ?master"), ("Corsair", r"corsair"), ("Crucial", r"crucial|micron"),
    ("DeepCool", r"deep ?cool"), ("EK", r"ek|ekwb"), ("Endorfy", r"endorfy"), ("Evo Labs", r"evo labs"), ("EVGA", r"evga"),
    ("Fractal Design", r"fractal"), ("FSP", r"fsp"), ("G.Skill", r"g\.? ?skill"), ("Gainward", r"gainward"), ("GameMax", r"game ?max"),
    ("Gigabyte", r"gigabyte|aorus"), ("HAVN", r"havn"), ("HP", r"hp"), ("HYTE", r"hyte"), ("ID-Cooling", r"id-cooling"),
    ("Inno3D", r"inno3d"), ("Integral", r"integral"), ("Intel", r"intel"), ("InWin", r"in ?win"), ("Jonsbo", r"jonsbo"),
    ("Kingston", r"kingston"), ("KLEVV", r"klevv"), ("Kolink", r"kolink"), ("Lexar", r"lexar"), ("Lian Li", r"lian[- ]?li"),
    ("Montech", r"montech"), ("MSI", r"msi"), ("Noctua", r"noctua"), ("NVIDIA", r"nvidia"), ("NZXT", r"nzxt"), ("Palit", r"palit"),
    ("Patriot", r"patriot"), ("Phanteks", r"phanteks"), ("PNY", r"pny"), ("PowerColor", r"power ?color"), ("Samsung", r"samsung"),
    ("Sapphire", r"sapphire"), ("Seasonic", r"seasonic"), ("Sharkoon", r"sharkoon"), ("SilverStone", r"silverstone"), ("Super Flower", r"super ?flower"),
    ("Team Group", r"team ?group|t-force|t-create"), ("Thermalright", r"thermalright"), ("Thermaltake", r"thermaltake"), ("TRYX", r"tryx"),
    ("V-Color", r"v-color"), ("XFX", r"xfx"), ("Zotac", r"zotac"), ("Alpenfohn", r"alpenfohn"), ("Ocypus", r"ocypus"), ("Cougar", r"cougar"),
    ("Sparkle", r"sparkle"), ("Acer", r"acer"), ("Silicon Power", r"silicon power"), ("Valkyrie", r"valkyrie"), ("Vida", r"vida"), ("Hyperam", r"hyperam|hypertec"),
]
BRAND_RX = [(n, re.compile(r"(?<![a-z0-9])(?:%s)(?![a-z0-9])" % p, re.I)) for n, p in BRANDS]
CHIP_MAKERS = {"NVIDIA", "AMD", "Intel"}

PRO_GPU = re.compile(r"\bada\b|quadro|rtx pro|rtx\s?a?\d000\b(?!.*geforce)|\bt\d{3,4}\b|\ba\d{3,4}\b(?!.*arc)|radeon (ai )?pro|arc pro|tesla|firepro|\bh[12]00\b", re.I)
CHIPSET = re.compile(r"\b([ABHXZ])(\d{3})(E|M|I)?(?=[^0-9]|$)", re.I)
SOCKETS = {}
for sock, ddr, chips in [
    ("AM4", "DDR4", "A320 B350 X370 B450 X470 A520 B550 X570"), ("AM5", "DDR5", "A620 B650 X670 B840 B850 X870"),
    ("LGA 1700", None, "H610 B660 H670 Z690 B760 H770 Z790"), ("LGA 1851", "DDR5", "H810 B860 Z890"),
    ("LGA 1200", "DDR4", "H410 B460 H470 Z490 H510 B560 H570 Z590"), ("LGA 1151", "DDR4", "H310 B360 B365 H370 Z370 Z390")]:
    for c in chips.split():
        SOCKETS[c] = (sock, ddr)
COLOURS = [("White", r"white|snow|ice\b"), ("Black", r"black|charcoal|obsidian"), ("Grey", r"grey|gray|silver|graphite"),
           ("Pink", r"pink|sakura"), ("Blue", r"blue"), ("Green", r"green|matcha"), ("Red", r"\bred\b"), ("Wood", r"wood|walnut|oak")]


def clean_title(t):
    t = html.unescape(html.unescape(t or ""))
    t = re.sub("[\u2122\u00ae]", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -,|")
    m = re.match(r"^(.{2,20}?) - (.*)$", t)
    if m and m.group(2).lower().startswith(m.group(1).lower()):
        t = m.group(2)
    return t


def brand_of(title, cat):
    hits = []
    for name, rx in BRAND_RX:
        m = rx.search(title)
        if m:
            hits.append((m.start(), name))
    hits.sort()
    if cat == "cpu":
        return "AMD" if re.search(r"ryzen|threadripper|athlon|epyc|\bamd\b", title, re.I) else "Intel" if re.search(r"intel|core|xeon|pentium|celeron", title, re.I) else None
    names = [n for _, n in hits]
    makers = [n for n in names if n not in CHIP_MAKERS]
    return (makers or names or [None])[0]


def colour_of(t):
    return next((n for n, p in COLOURS if re.search(p, t, re.I)), None)


def cpu_socket(title):
    m = re.search(r"\b(am[45]|str5|swrx8|strx4)\b", title, re.I)
    if m:
        return m.group(1).upper().replace("STR", "sTR").replace("SWRX", "sWRX")
    m = re.search(r"(?:lga|socket|fclga)[- ]?(1851|1700|1200|1151)\b", title, re.I)
    if m:
        return "LGA " + m.group(1)
    c = norm_cpu_full(title) or ""
    m = re.match(r"Ryzen \d (\d)\d{3}", c)
    if m:
        return "AM5" if m.group(1) in "789" else "AM4"
    if re.match(r"Core Ultra \d 2\d\d", c):
        return "LGA 1851"
    m = re.match(r"Core i\d (\d{4,5})", c)
    if m:
        gen = int(m.group(1)[:-3])
        return "LGA 1700" if gen in (12, 13, 14) else "LGA 1200" if gen in (10, 11) else "LGA 1151" if gen in (6, 7, 8, 9) else None
    return None


def total_gb(text):
    m = re.search(r"\b(\d)\s?x\s?(\d{1,3})\s?gb", text, re.I)
    if m:
        return int(m.group(1)) * int(m.group(2))
    m = re.search(r"\b(\d{1,3})\s?gb", text, re.I)
    return int(m.group(1)) if m else None


def specs(cat, t, d):
    f, low = {}, t.lower()
    if cat != "pc":
        f["brand"] = brand_of(t, cat)
    if cat == "gpu":
        pro = bool(PRO_GPU.search(t))
        chip = norm_gpu(t)
        if not chip:
            m = re.search(r"\b(\d{4})\s?(xtx|xt|gre)\b", low)
            chip = "RX %s %s" % (m.group(1), m.group(2).upper()) if m else None
        if not chip:
            m = re.search(r"\b(gtx?)\s?-?(\d{3,4})(\s?ti)?\b", low)
            chip = ("%s %s%s" % (m.group(1).upper(), m.group(2), " Ti" if m.group(3) else "")) if m else None
        f["type"] = "Workstation" if pro else "Gaming"
        f["chip"] = None if pro else chip
        f["maker"] = ("AMD" if re.search(r"radeon|\brx\s?\d{4}|\bamd\b", low) else "Intel" if re.search(r"\barc\b", low)
                      else "NVIDIA" if re.search(r"geforce|nvidia|rtx|gtx|quadro|\bgt\s?\d", low) else "AMD" if (chip or "").startswith("RX") else None)
        m = re.search(r"\b(\d{1,2})\s?gb?\b(?!\s?bps)", low)
        f["vram"] = "%s GB" % m.group(1) if m and int(m.group(1)) in (1, 2, 3, 4, 6, 8, 10, 11, 12, 16, 20, 24, 32, 48, 96) else None
        f["colour"] = "White" if re.search(r"white|\bice\b|snow|aero", low) else None
    elif cat == "cpu":
        c = norm_cpu_full(t)
        f["model"] = c
        m = re.match(r"(Ryzen \d|Core Ultra \d|Core i\d)", c or "")
        f["range"] = m.group(1) if m else "Threadripper" if "threadripper" in low else "Xeon / EPYC" if re.search(r"xeon|epyc", low) else None
        f["socket"] = cpu_socket(t)
        f["pack"] = "Tray (no box or cooler)" if re.search(r"\btray\b|\boem\b", low) else None
    elif cat == "motherboard":
        m = next((x for x in CHIPSET.finditer(t) if (x.group(1) + x.group(2)).upper() in SOCKETS), None)
        if m:
            base = (m.group(1) + m.group(2)).upper()
            f["chipset"] = base + ("E" if (m.group(3) or "").upper() == "E" else "")
            f["socket"], f["ddr"] = SOCKETS[base]
        else:
            f["socket"] = cpu_socket(t)
        m = re.search(r"\bddr([45])\b", low)
        if m:
            f["ddr"] = "DDR" + m.group(1)
        elif re.search(r"\bd4\b", low):
            f["ddr"] = "DDR4"
        f["form"] = ("Mini-ITX" if re.search(r"mini[- ]?itx|\bitx\b", low) else "Micro-ATX" if re.search(r"micro[- ]?atx|m-?atx|\bmatx\b", low) or re.search(r"\b[abhxz]\d{3}m", low)
                     else "E-ATX" if re.search(r"e-?atx", low) else "ATX" if re.search(r"\batx\b", low) else None)
        f["wifi"] = "Wi-Fi 7" if re.search(r"wi-?fi ?7", low) else "Wi-Fi" if re.search(r"wi-?fi|\bax\b", low) else None
    elif cat == "memory":
        m = re.search(r"ddr([345])", low)
        f["ddr"] = "DDR" + m.group(1) if m else None
        gb = total_gb(t)
        f["size"] = "%d GB" % gb if gb else None
        m = re.search(r"\b(\d{4,5})\s?(?:mhz|mt/?s|mts)\b", low) or re.search(r"\bddr[45][- ](\d{4,5})\b", low) or re.search(r"\bf[45]-(\d{4})", low)
        f["speed"] = "%s MT/s" % m.group(1) if m and 1600 <= int(m.group(1)) <= 10000 else None
        m = re.search(r"\b(\d)\s?x\s?\d{1,3}\s?gb|kit of (\d)", low)
        n = (m.group(1) or m.group(2)) if m else None
        f["kit"] = "%s stick%s" % (n, "" if n == "1" else "s") if n else None
        f["colour"] = "White" if "white" in low else None
        f["rgb"] = "RGB" if "rgb" in low else None
    elif cat == "psu":
        m = re.search(r"\b(\d{3,4})\s?w(?:att)?s?\b", low) or re.search(r"\b[a-z]{1,4}-?(\d{3,4})[a-z]{0,3}\b", low)
        w = int(m.group(1)) if m else 0
        f["watt"] = "%d W" % w if 200 <= w <= 3000 else None
        m = re.search(r"\b(titanium|platinum|gold|silver|bronze)\b", low)
        f["rating"] = m.group(1).capitalize() if m else None
        f["form"] = "SFX" if re.search(r"\bsfx", low) else "ATX"
        f["modular"] = "Semi-modular" if re.search(r"semi[- ]?modular", low) else "Modular" if "modular" in low else None
        f["colour"] = "White" if re.search(r"white|\bice\b|snow", low) else None
    elif cat == "case":
        f["form"] = ("Mini-ITX" if re.search(r"mini[- ]?itx|\bitx\b", low) else "Micro-ATX" if re.search(r"micro[- ]?atx|\bm-?atx\b|micro tower|mini tower", low)
                     else "Full tower" if re.search(r"full[- ]?tower|e-?atx", low) else "Mid tower" if re.search(r"mid[- ]?(i-)?tower|midi|\batx\b", low) else None)
        f["colour"] = colour_of(t)
        f["side"] = "Glass" if re.search(r"glass|\btg\b", low) else "Mesh" if "mesh" in low else None
    elif cat == "cooling":
        fan = re.search(r"\bfans?\b", low) and not re.search(r"cooler|aio|liquid|heatsink|all[- ]in", low)
        aio = re.search(r"aio|liquid|water|all[- ]in[- ]one|kraken|panorama", low)
        f["type"] = "Case fans" if fan else "Liquid (AIO)" if aio else "Air cooler"
        m = re.search(r"\b(120|140|240|280|360|420)\s?m?m?\b", low)
        f["size"] = "%s mm" % m.group(1) if m else None
        f["colour"] = "White" if "white" in low else "Black" if "black" in low else None
    elif cat == "pc":
        f["kind"] = "Parts bundle" if d.get("t") == "bundle" else "Pre-built PC"
        f["chip"] = d.get("gpu") or norm_gpu(t)
        f["cpu"] = d.get("cpu") or norm_cpu_full(t)
        cp = f["cpu"] or ""
        f["maker"] = "AMD Ryzen" if cp.startswith("Ryzen") else "Intel Core" if cp.startswith("Core") else None
        gb = total_gb(d.get("ram") or "")
        f["ram"] = "%d GB" % gb if gb and gb >= 8 else None
        m = re.search(r"(\d+(?:\.\d+)?)\s?(tb|gb)", d.get("sto") or "", re.I)
        f["storage"] = "%s %s" % (m.group(1), m.group(2).upper()) if m else None
    return {k: v for k, v in f.items() if v}


# --------------------------------------------------------- same product at different shops
NOISE = {
    "motherboard": r"\b(motherboards?|mainboard|socket|lga|am4|am5|v1|1700|1851|1200|1151|intel|amd|ddr5|atx|e-atx|micro|micro-atx|mini|mini-itx|itx|matx|m-atx|gaming motherboard|ultra durable|for|cpus?|processors?|ryzen|core)\b",
    "psu": r"\b(power|supply|supplies|unit|psu|atx|atx12v|atx3|sfx|80|plus|80plus|bronze|silver|gold|platinum|titanium|certified|cybenetics|fully|full|semi|modular|pcie?|gen|ready|pin|24-pin|230v|\d+cm|\d+mm|netzteil|ultra quiet|quiet|gaming|black|\d\.\d|[35]|\d{3,4}w?|w)\b",
    "case": r"\b(cases?|pc|computer|gaming|desktop|chassis|mid|midi|mid-tower|full|tower|atx|e-atx|panel|side|window|tempered|usb|type|type-c|with|and)\b",
    "cooling": r"\b(cpu|cooler|coolers|cooling|aio|all|in|one|all-in-one|liquid|water|air|fan|fans|pwm|with|for|and|mm|processor|kit|lcd display)\b",
}
VARIANT = {"ice": "white", "snow": "white", "grey": "gray", "wi": "", "fi": ""}


def name_key(cat, title, f):
    """A strict key: brand plus every word that tells one model from another. Shops that word a
    title differently simply do not match, which is safer than matching the wrong product."""
    if cat not in NOISE or not f.get("brand"):
        return None
    low = re.sub(r"20\+4( pin)?|80 ?\+", " ", title.lower())
    if len(title) >= 66:
        low = low.rsplit(" ", 1)[0]          # feeds cut long titles mid-word
    low = re.split(r" - (?:supports|amd|intel)|\bsupports\b|,\s*(?:supports|amd|intel|pcie|usb)", low)[0]
    low = re.sub(r"wi-?fi ?(\d)e?", r"wifi\1", low)
    low = re.sub(r"wi-?fi", "wifi", low)
    low = re.sub(r"\([^)]*socket[^)]*\)|\(lga[^)]*\)", " ", low)
    low = re.sub(r"[()\[\],:;|/]", " ", low)
    low = re.sub(NOISE[cat], " ", low)
    for n, rx in BRAND_RX:
        if n == f["brand"] and n != "ASUS":
            low = rx.sub(" ", low, count=1)
    if f["brand"] == "ASUS":
        low = re.sub(r"\basus\b", " ", low)
    if f["brand"] == "Gigabyte" and "aorus" in title.lower():
        low += " aorus"
    toks = {w.strip("-.+!") for w in low.split()}
    toks = {w for w in toks if w and not re.fullmatch(r"[^a-z0-9]+", w)}
    if cat == "motherboard":
        chips = [w for w in toks if re.fullmatch(r"[abhxz]\d{3}", w)]
        for c in chips:
            if any(w != c and w.startswith(c) for w in toks):
                toks.discard(c)
        if f.get("ddr") != "DDR4":
            toks.discard("ddr4")
        elif "LGA 1700" == f.get("socket"):
            toks.add("ddr4")
            toks.discard("d4")
        if not any(re.match(r"[abhxz]\d{3}", w) for w in toks) or len(toks) < 2:
            return None
    if cat == "psu":
        if not f.get("watt"):
            return None
        toks.add(f["watt"].replace(" ", "").lower())
        toks.add((f.get("rating") or "norating").lower())
        if len(toks) < 2:
            return None
    if cat in ("case", "cooling"):
        if len(toks) < 2:
            return None
        if cat == "cooling" and f.get("size"):
            toks.add(f["size"].replace(" ", ""))
            toks.discard(f["size"].split()[0])
    return "%s|%s|%s" % (cat, f["brand"].lower(), " ".join(sorted(toks)))


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:80]


def build_groups(items):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for it in items:
        for k in it["_keys"]:
            parent[find("i:" + it["id"])] = find(k)
    groups = defaultdict(list)
    for it in items:
        if it["_keys"]:
            groups[find("i:" + it["id"])].append(it)
    out = {}
    for root, g in groups.items():
        if len(g) < 2:
            continue
        med = statistics.median(x["p"] for x in g)
        g = [x for x in g if 0.55 * med <= x["p"] <= 1.9 * med]   # a wildly different price is a mismatch
        if len(g) < 2:
            continue
        ns = sources(g)
        names = sorted(k for x in g for k in x["_keys"] if not k.startswith(("ean:", "mpn:", "title:")))
        gid = slugify(names[0].replace("|", " ").split(" ", 1)[1] if names else min(k for x in g for k in x["_keys"]).split(":")[1])
        if gid in out:
            gid += "-" + hashlib.sha1(root.encode()).hexdigest()[:4]
        out[gid] = g
        for x in g:
            x["g"], x["ns"] = gid, ns
    return out


def prepare(data):
    items, seen = [], {}
    for d in data.get("deals", []):
        cat = d.get("cat") if d.get("t") == "part" else "pc"
        if cat not in CATS or not d.get("p"):
            continue
        t = clean_title(d.get("title"))
        r = ALIAS.get(d.get("retailer"), d.get("retailer") or "Unknown retailer")
        if cat == "pc" and re.search(r"thinkstation|precision|pro max|zbook|workstation|\bada\b|rtx pro|rtx a?\d000\b", t, re.I):
            continue
        dup = (r, t.lower(), d["p"])
        if dup in seen:
            continue
        seen[dup] = 1
        f = specs(cat, t, d)
        used = bool(re.search(r"\bb[- ]?grade|refurb|open box|ex[- ]demo|renewed", t, re.I))
        if used:
            f["cond"] = "B-grade or refurbished"
        mk, _label, xk = model_keys(cat, t) if cat != "pc" else (None, None, None)
        if cat == "gpu" and (f.get("type") == "Workstation" or not f.get("chip")):
            mk = xk = None
        keys = []
        if xk:
            # a loose "tray" CPU is not the same product as a boxed one; Eco and Solo are separate cards
            extra = "|tray" if cat == "cpu" and f.get("pack") else "".join("|" + w for w in ("eco", "solo", "elite", "founders", "plus", "ultra", "v2", "wood", "white") if (cat == "gpu" or w == "white" and cat == "psu") and re.search(r"\b%s\b" % w, t, re.I))
            keys.append("%s|%s%s" % (cat, xk, extra))
        nk = name_key(cat, t, f)
        if nk:
            keys.append(nk)
        if len(t) >= 30:
            keys.append("title:%s-%s" % (cat, t.lower()))      # word-for-word the same listing
        if cat != "pc" and re.fullmatch(r"\d{12,14}", str(d.get("ean") or "")) and int(d["ean"]) > 0:
            keys.append("ean:" + str(d["ean"]).lstrip("0"))
        if cat != "pc" and len(str(d.get("mpn") or "")) >= 6 and re.search(r"\d", str(d["mpn"])):
            keys.append("mpn:%s:%s" % ((f.get("brand") or "").lower(), re.sub(r"[^a-z0-9]", "", str(d["mpn"]).lower())))
        if used:
            keys = []           # never compared with new stock
        ph = d.get("ph") or []
        items.append({
            "id": d["id"], "r": r, "u": d.get("url"), "c": cat, "n": t, "p": d["p"], "was": d.get("was"),
            "del": d.get("del"), "s": d.get("stock") or "unknown", "im": d.get("img"), "pf": d.get("perf") if cat in ("gpu", "cpu", "pc") else None,
            "ph": ph if len(ph) > 1 else None, "t0": ph[0][0] if ph else None, "v": d.get("verified"), "dr": d.get("dropped_at"),
            "pp": d.get("prev_p"), "f": f, "mk": mk, "rk": d.get("rank"), "nt": d.get("note"), "fin": d.get("fin"), "th": d.get("thread"),
            "ts": d.get("posted"), "_keys": keys})
    return items


# --------------------------------------------------------- static pages
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def gbp(n):
    return "\u00a3{:,.2f}".format(n) if n % 1 else "\u00a3{:,.0f}".format(n)


STOCK = {"in": "In stock", "low": "Low stock", "preorder": "Made to order", "out": "Out of stock"}


def static_page(path, h1, items, cat, intro, css, related, updated):
    items = sorted(items, key=lambda x: (x["s"] == "out", x["p"]))
    lo, hi, shops = items[0], max(x["p"] for x in items), len({x["r"] for x in items})
    hist = [(q[1], q[0]) for x in items for q in (x["ph"] or []) if len(q) > 1]
    low_seen = min(hist) if hist else None
    title = "%s price UK: from %s at %d shop%s | Upgrady" % (h1, gbp(lo["p"]), shops, "" if shops == 1 else "s")
    desc = "Compare %s prices at %d UK shop%s. Cheapest today is %s at %s. Checked through the day, with price history." % (
        h1, shops, "" if shops == 1 else "s", gbp(lo["p"]), lo["r"])
    img = next((x["im"] for x in items if str(x["im"] or "").startswith("https://")), None)
    ld = {"@context": "https://schema.org", "@type": "Product", "name": h1, "description": desc,
          "offers": {"@type": "AggregateOffer", "priceCurrency": "GBP", "lowPrice": "%.2f" % lo["p"], "highPrice": "%.2f" % hi, "offerCount": len(items)}}
    if img:
        ld["image"] = img
    if lo["f"].get("brand"):
        ld["brand"] = {"@type": "Brand", "name": lo["f"]["brand"]}
    rows = "".join(
        '<tr%s><td><b>%s</b><span>%s</span></td><td>%s</td><td class="cp">%s</td><td><a class="btn" href="%s" target="_blank" rel="sponsored noopener">View<span class="sr"> at %s</span></a></td></tr>' % (
            ' class="low"' if i == 0 else "", esc(x["r"]), esc(x["n"]), esc(STOCK.get(x["s"], "Check stock")), gbp(x["p"]), esc(x["u"]), esc(x["r"]))
        for i, x in enumerate(items[:60]))
    rel = "".join('<a href="/%s">%s<b>from %s</b></a>' % (p, esc(n), gbp(v)) for p, n, v in related)
    seen = '<p class="fine">Lowest price we have recorded: <b>%s</b> on %s.</p>' % (gbp(low_seen[0]), low_seen[1]) if low_seen else ""
    return """<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%sog-image.png"><meta name="theme-color" content="#1B1145">
<link rel="icon" href="/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="/%s">
<script>try{var t=localStorage.getItem("upgrady-theme");if(t)document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
<script type="application/ld+json">%s</script></head><body>
<header class="top"><div class="top-in"><a class="logo" href="/"><img src="/mark.svg" alt="" width="34" height="34">Upgrady</a><a class="toplink" href="/#%s">All %s</a></div></header>
<main class="wrap static"><p class="crumb"><a href="/">Home</a> / <a href="/#%s">%s</a></p><h1>%s</h1><p class="lead">%s</p>%s
<p class="fine">Some links earn us a commission, at no extra cost to you. It never changes the order: this list is cheapest first.</p>
<div class="tw"><table class="offers"><thead><tr><th>Shop</th><th>Stock</th><th>Price</th><th></th></tr></thead><tbody>%s</tbody></table></div>
<p class="fine">Prices updated %s. Delivery is not included. Confirm the price on the shop's page before you buy.</p>
%s</main></body></html>""" % (
        esc(title), esc(desc), SITE, path, esc(title), esc(desc), SITE, css, json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"),
        "deals" if cat == "pc" else cat, esc(CATS[cat].lower() if cat != "cpu" else "CPUs"), "deals" if cat == "pc" else cat, esc(CATS[cat]), esc(h1), intro, seen, rows, esc(updated),
        '<h2>Similar</h2><div class="rel">%s</div>' % rel if rel else "")


def main(out="_site", src="deals.json"):
    data = json.load(open(os.path.join(ROOT, src) if not os.path.isabs(src) else src, encoding="utf-8"))
    items = prepare(data)
    groups = build_groups(items)
    os.makedirs(out, exist_ok=True)

    def put(path, text):
        full = os.path.join(out, path)
        os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    # css and js carry a content hash, so browsers pick up new versions straight away
    names = {}
    for fn in ("app.css", "app.js"):
        body = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        names[fn] = "%s?v=%s" % (fn, hashlib.sha1(body.encode()).hexdigest()[:8])
        put(fn, body)
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for fn, new in names.items():
        page = page.replace('"%s"' % fn, '"/%s"' % new)
    put("index.html", page)
    put("404.html", page.replace("<head>", '<head>\n<meta name="robots" content="noindex">\n<base href="/">', 1))
    for fn in ("robots.txt", "og-image.png", "feed.xml", "retailer-feed-example.csv", "retailer-feed-example.json"):
        if os.path.exists(os.path.join(ROOT, fn)):
            shutil.copy(os.path.join(ROOT, fn), os.path.join(out, fn))
    shutil.copy(os.path.join(ROOT, "upgrady-C-pixel-U-mark.svg"), os.path.join(out, "mark.svg"))
    shutil.copy(os.path.join(ROOT, src) if not os.path.isabs(src) else src, os.path.join(out, "deals.json"))  # full copy: the next run starts from it

    now = parse_date(data.get("updated")) or datetime.now(timezone.utc)
    updated = now.strftime("%-d %B %Y at %H:%M UTC")

    # model pages (every RTX 5070 12GB) and product pages (one exact card at several shops)
    models = defaultdict(list)
    for x in items:
        if x["mk"] and x["c"] in ("gpu", "cpu", "memory", "psu"):
            models[(x["c"], x["mk"])].append(x)
    pages, urls = [], []
    for (cat, mk), xs in models.items():
        if len(xs) >= 2:
            pages.append(("%s/%s/" % (cat, slugify(mk)), mk + (" power supply" if cat == "psu" else " RAM" if cat == "memory" else ""), xs, cat, mk))
    by_cat = defaultdict(list)
    for p in pages:
        by_cat[p[3]].append((p[0], p[1], min(x["p"] for x in p[2]), p[2]))
        for x in p[2]:
            x["mp"] = p[0]
    for path, h1, xs, cat, mk in pages:
        lowest = min(x["p"] for x in xs)
        near = sorted((q for q in by_cat[cat] if q[0] != path), key=lambda q: abs(q[2] - lowest))[:8]
        intro = "%d listing%s from %d UK shop%s, cheapest first." % (len(xs), "" if len(xs) == 1 else "s", len({x["r"] for x in xs}), "" if len({x["r"] for x in xs}) == 1 else "s")
        put(path + "index.html", static_page(path, h1, xs, cat, intro, names["app.css"], [q[:3] for q in near], updated))
        urls.append(path)
    for gid, xs in groups.items():
        cat, best = xs[0]["c"], min(xs, key=lambda x: x["p"])
        if cat == "cpu" or xs[0]["ns"] < 2:
            continue   # the CPU model page already is the product page
        path = "p/%s/" % gid
        name = min((x["n"] for x in xs), key=len)
        intro = "The same product at %d UK shops, cheapest first." % len({x["r"] for x in xs})
        rel = [(best["mp"], best["mk"], min(y["p"] for y in models[(cat, best["mk"])]))] if best.get("mp") else []
        put(path + "index.html", static_page(path, name, xs, cat, intro, names["app.css"], rel, updated))
        for x in xs:
            x["gp"] = path
        urls.append(path)

    slim = [{k: v for k, v in x.items() if not k.startswith("_") and v not in (None, "", {}, [])} for x in items]
    stamp = data.get("updated") or ""
    put("catalog.json", json.dumps({"updated": stamp, "sources": data.get("sources", []), "deals": slim}, ensure_ascii=False, separators=(",", ":")))
    put("version.json", json.dumps({"updated": stamp, "app": names["app.js"]}))
    day = now.strftime("%Y-%m-%d")
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(
        "<url><loc>%s%s</loc><lastmod>%s</lastmod></url>" % (SITE, u, day) for u in [""] + sorted(urls)) + "\n</urlset>\n")
    print("Site built: %d listings, %d matched products across shops, %d pages, catalog %d KB" % (
        len(items), sum(1 for g in groups.values() if g[0]["ns"] > 1), len(urls), os.path.getsize(os.path.join(out, "catalog.json")) // 1024))
    return items, groups


if __name__ == "__main__":
    main(*(sys.argv[1:3]))
