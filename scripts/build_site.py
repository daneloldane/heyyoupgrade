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
from fetch_deals import CPU_PERF, GPU_PERF, norm_cpu_full, norm_gpu, model_keys, parse_date, part_relevant  # noqa: E402

SITE = os.environ.get("SITE_URL", "https://upgrady.co.uk/").rstrip("/") + "/"

ALIAS = {"Box": "Box.co.uk", "Overclockers": "Overclockers UK", "CCL": "CCL Computers", "Scan": "Scan (3XS)",
         "Scan Computers": "Scan (3XS)", "IT-Supplies (UK)": "IT-Supplies", "PCHUB.UK": "PCHUB", "Mesh": "Mesh Computers",
         "Mesh Affiliate Programme": "Mesh Computers", "ASUS": "ASUS Store", "Acer UK": "Acer Store", "AO": "AO.com",
         "Ebuyer.com": "Ebuyer", "Inside-Tech": "Inside Tech", "Currys PC World": "Currys", "Amazon": "Amazon UK", "eBay": "eBay UK"}

# These shops publish the same products at the same prices to the penny, so agreeing with each
# other is not a comparison. They count as one source for "cheapest of N shops".
SAME_LIST = {"PCHUB": "IT-Supplies"}


# Standard UK mainland delivery, from each shop's own delivery page (checked 23 December 2026).
# fee: a known charge. free_over: free from this order value. from / heavy: the lowest charge for a small or large parcel,
# used when the exact charge depends on weight. A shop with no entry is shown as "+ delivery".
DELIVERY = {
    "IT-Supplies": {"fee": 0}, "PCHUB": {"fee": 0}, "AWD-IT": {"fee": 0},
    "Box.co.uk": {"fee": 4.95, "free_over": 200},
    "Overclockers UK": {"from": 3.99, "heavy": 7.99},
    "Inside Tech": {"free_over": 360},          # charged under 300 pounds ex VAT; the amount is only shown at checkout
}


def delivery(shop, amount, heavy=False):
    """(known charge or None, lowest likely charge or None) for an order of this value."""
    r = DELIVERY.get(shop) or {}
    if r.get("free_over") and amount >= r["free_over"]:
        return 0, None
    if "fee" in r:
        return r["fee"], None
    return None, (r.get("heavy") if heavy else r.get("from")) or None


def basket(xs):
    """Total for several items: delivery is charged once per shop. Returns (total, True if every charge is known)."""
    total, exact, shops = 0, True, defaultdict(list)
    for x in xs:
        shops[x["r"]].append(x)
    for shop, g in shops.items():
        amount = sum(x.get("ip") or x["p"] for x in g)
        fee, low = delivery(shop, amount, any(x["c"] in ("case", "pc") for x in g))
        total += amount + (fee if fee is not None else low or 0)
        exact = exact and fee is not None
    return round(total, 2), exact


COMMISSION = json.load(open(os.path.join(ROOT, "sources.json"), encoding="utf-8")).get("affiliate", {}).get("commission", True)
NETWORK = re.compile(r"(?:awin1|awin|webgains|track\.webgains|zenaps)\.com/")


def is_ad(url):
    """Links that earn commission must be marked as ads."""
    return bool(COMMISSION and NETWORK.search(url or ""))


def no_cookie(url):
    """Publish every Awin link as "no consent" (cons=0). links.js changes it only after the visitor says yes."""
    if url and "awin1.com/" in url and "cons=" not in url:
        return re.sub(r"\?", "?cons=0&", url, count=1)
    return url


AD = '<i class="ad">Ad</i>'
AD_NOTE = ('<p class="fine adnote">Links marked %s can earn us commission if you buy, at no extra cost to you. Commission never changes prices or the order.</p>' % AD) if COMMISSION else ""
MONEY = ('Links marked %s are affiliate links. If you agree to a commission cookie and then buy, the shop pays us a commission, at no extra cost to you. Other shop links earn us nothing. Commission never changes prices, scores or the order of results.' % AD
         ) if COMMISSION else "It doesn't at the moment. Upgrady is a hobby site and none of its links earn commission. Some shop links pass through the affiliate network Awin, with its cookies turned off."


def link_attrs(url):
    return 'href="%s" target="_blank" rel="%s"' % (esc(url), "sponsored noopener" if is_ad(url) else "noopener")


def delivery_text(x):
    if x.get("del") == 0:
        return "Free delivery"
    if x.get("del"):
        return "Includes %s delivery" % gbp(x["del"])
    return "+ delivery from %s" % gbp(x["df"]) if x.get("df") else "+ delivery, shown at the shop"


def sources(xs):
    return len({SAME_LIST.get(x["r"], x["r"]) for x in xs})


CATS = {"gpu": "Graphics cards", "cpu": "CPUs", "memory": "Memory", "motherboard": "Motherboards",
        "psu": "Power supplies", "case": "Cases", "cooling": "Cooling", "storage": "Storage", "pc": "Gaming PCs"}
TAB = {"pc": "deals"}   # the page calls the gaming PC tab #deals

BRANDS = [  # (name shown, pattern); first match in the title wins by position
    ("ADATA", r"adata|xpg"), ("Aerocool", r"aerocool"), ("AMD", r"amd"), ("Antec", r"antec"), ("APNX", r"apnx"), ("Arctic", r"arctic"),
    ("ASRock", r"asrock"), ("ASUS", r"asus|rog"), ("be quiet!", r"be ?quiet"), ("BitFenix", r"bitfenix"), ("Biostar", r"biostar"),
    ("CiT", r"cit"), ("Cooler Master", r"cooler ?master"), ("Corsair", r"corsair"), ("Crucial", r"crucial|micron"),
    ("DeepCool", r"deep ?cool"), ("EK", r"ek|ekwb"), ("Endorfy", r"endorfy"), ("Evo Labs", r"evo labs"), ("EVGA", r"evga"),
    ("Fractal Design", r"fractal"), ("FSP", r"fsp"), ("G.Skill", r"g\.? ?skill"), ("Gainward", r"gainward"), ("GameMax", r"game ?max"),
    ("Gigabyte", r"gigabyte|aorus"), ("HAVN", r"havn"), ("HP", r"hp"), ("HYTE", r"hyte"), ("ID-Cooling", r"id-cooling"),
    ("Inno3D", r"inno3d"), ("Integral", r"integral"), ("Intel", r"intel"), ("InWin", r"in ?win"), ("Jonsbo", r"jonsbo"),
    ("Kingston", r"kingston"), ("KLEVV", r"klevv"), ("Kolink", r"kolink"), ("Lexar", r"lexar"), ("Lian Li", r"lian[- ]?li"),
    ("Montech", r"montech"), ("MSI", r"msi"), ("Noctua", r"noctua"), ("NVIDIA", r"nvidia"), ("NZXT", r"nzxt"), ("Palit", r"palit"),
    ("Patriot", r"patriot"), ("Phanteks", r"phanteks"), ("PNY", r"pny"), ("PowerColor", r"power ?color"), ("Samsung", r"samsung"),
    ("Sapphire", r"sapphire"), ("Seasonic", r"seasonic"), ("Sharkoon", r"sharkoon"), ("SilverStone", r"silverstone"), ("Super Flower", r"super ?flower"),
    ("Team Group", r"team ?group|t-force|t-create|team"), ("Thermalright", r"thermalright"), ("Thermaltake", r"thermaltake"), ("TRYX", r"tryx"),
    ("V-Color", r"v-color"), ("XFX", r"xfx"), ("Zotac", r"zotac"), ("Alpenfohn", r"alpenfohn"), ("Ocypus", r"ocypus"), ("Cougar", r"cougar"),
    ("Sparkle", r"sparkle"), ("Acer", r"acer"), ("Silicon Power", r"silicon power"), ("Valkyrie", r"valkyrie"), ("Vida", r"vida"), ("Hypertec", r"hyperam|hypertec"),
    ("2-Power", r"2-power"), ("Origin Storage", r"origin storage"), ("Seagate", r"seagate"), ("Western Digital", r"wd|western digital"), ("Toshiba", r"toshiba"),
    ("Kioxia", r"kioxia"), ("SanDisk", r"sandisk"), ("Synology", r"synology"), ("Colorful", r"colorful"), ("Verbatim", r"verbatim"), ("Goodram", r"goodram"),
    ("Hikvision", r"hikvision|hiksemi"), ("Netac", r"netac"), ("Xilence", r"xilence"), ("Chieftec", r"chieftec|chieftronic"), ("Gamdias", r"gamdias"), ("Enermax", r"enermax"),
    ("Zalman", r"zalman"), ("Inter-Tech", r"inter-tech"), ("LC-Power", r"lc-power"), ("Raijintek", r"raijintek"), ("CoreParts", r"coreparts"), ("Transcend", r"transcend"), ("Apacer", r"apacer"), ("Alphacool", r"alphacool"), ("SAMA", r"sama"), ("Akyga", r"akyga"), ("Dell", r"dell"), ("Lenovo", r"lenovo"),
    ("HPE", r"hpe"), ("Fujitsu", r"fujitsu"), ("Cisco", r"cisco"), ("Marvo", r"marvo"), ("Tecware", r"tecware"), ("Yeston", r"yeston"), ("Ballistix", r"ballistix"),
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


# Spares made to match a laptop or server maker's own part, not something you would pick for a gaming PC.
SPARES = {"CoreParts", "2-Power", "Origin Storage", "Hypertec", "HP", "HPE", "Dell", "Lenovo", "Fujitsu", "Cisco"}
SPARE_WORDS = re.compile(r"\beqv\b|equivalent|\breplaces\b", re.I)
# Server and laptop memory that a title does not own up to, spotted by its part number.
WRONG_RAM = re.compile(r"^(2p-)?(ktl-ts|kth-pl|ktd-pe|ksm|kcs-uc|ucs-|m386|m393|m321|m391|m471|m425|mta(18|36|72)|kvr\d+s|kcp\d+s|ct\d+g\dsf|ct\d+g\d+c\d+s|om\d+g\d+(so|r\d|lr)|in\dt\d+gner|snp.*[cr]/)", re.I)


def norm_mpn(m):
    return re.sub(r"[^a-z0-9]", "", str(m or "").lower())


def real_mpn(n):
    return len(n) >= 7 and bool(re.search(r"[a-z]", n)) and bool(re.search(r"\d", n))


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
        if not chip:       # "PALIT 5060 TI 8GB DUAL" leaves out the RTX
            m = re.search(r"\b([345]0[5-9]0)\s?(ti)?\s?(super)?\b", low)
            chip = "RTX %s%s%s" % (m.group(1), " Ti" if m.group(2) else "", " Super" if m.group(3) else "") if m else None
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
        f["use"] = "Spare for branded PCs" if f["brand"] in SPARES or SPARE_WORDS.search(t) else "Retail"
    elif cat == "storage":
        hdd = re.search(r"\d\s?rpm|hard (disk )?drive|\bhdd\b|ironwolf|barracuda|skyhawk|exos", low) and "ssd" not in low
        f["type"] = "Hard drive" if hdd else "SATA SSD" if re.search(r"sata|serial ata|\b2\.5", low) else "NVMe SSD"
        gbs = [float(a) * (1000 if u == "tb" else 1) for a, u in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)\s?(tb|gb|g)\b(?!\s?/\s?s|\s?cache)", low)]
        gbs = [g for g in gbs if 100 <= g <= 40000]
        if gbs:
            g = max(gbs)
            g = {1024: 1000, 2048: 2000, 4096: 4000}.get(g, g)
            f["size"] = ("%g TB" % (g / 1000)) if g >= 1000 else "%g GB" % g
        m = None if hdd else re.search(r"(?:pci[- ]?e(?:xpress)?|\bgen)\s?(?:gen)?\s?([345])(?:\.0)?", low)
        f["gen"] = "PCIe %s.0" % m.group(1) if m else None
        f["form"] = "3.5 inch" if re.search(r"3\.5", low) or hdd and re.search(r"7200", low) and not re.search(r"2\.5", low) else "2.5 inch" if re.search(r"2\.5", low) else "M.2" if f["type"] == "NVMe SSD" or "m.2" in low else None
        f["use"] = "Spare for branded PCs" if f["brand"] in SPARES or SPARE_WORDS.search(t) else "Retail"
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
        m = m or re.search(r"\b(\d+(?:\.\d+)?)\s?(tb|gb)\s?(?:m\.?2|nvme|ssd|pcie)", t, re.I)
        f["storage"] = "%s %s" % (m.group(1), m.group(2).upper()) if m else None
        if not f["chip"]:
            m = re.search(r"\b(gtx)\s?(\d{3,4})(\s?ti)?\b", low)
            f["chip"] = "GTX %s%s" % (m.group(2), " Ti" if m.group(3) else "") if m else None
    return {k: v for k, v in f.items() if v}


# --------------------------------------------------------- same product at different shops
NOISE = {
    "motherboard": r"\b(motherboards?|mainboard|socket|lga|am4|am5|v1|1700|1851|1200|1151|intel|amd|ddr5|atx|e-atx|micro|micro-atx|mini|mini-itx|itx|matx|m-atx|gaming motherboard|ultra durable|for|cpus?|processors?|ryzen|core)\b",
    "psu": r"\b(power|supply|supplies|unit|psu|atx|atx12v|atx3|sfx|80|plus|80plus|bronze|silver|gold|platinum|titanium|certified|cybenetics|fully|full|semi|modular|pcie?|gen|ready|pin|24-pin|230v|\d+cm|\d+mm|netzteil|ultra quiet|quiet|gaming|black|\d\.\d|[35]|\d{3,4}w?|w)\b",
    "case": r"\b(cases?|pc|computer|gaming|desktop|chassis|mid|midi|mid-tower|full|tower|atx|e-atx|panel|side|window|tempered|usb|type|type-c|with|and)\b",
    "storage": r"\b(ssd|hdd|nvme|m\.?2|2280|pci-?e?|pci-e|express|gen\d?|x[24]|\d\.\d|solid|state|drives?|internal|hard|disk|sata|iii|serial|ata|\d?gb/s|6gb|inch|interface|tlc|qlc|3d|nand|up|to|with|\d*rpm|cache|\d+mb|surveillance|nas|technology|memory|for|desktop|pc|black|3|[45]|1|pc\(s\))\b",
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
    if cat == "storage":
        low = re.sub(r"\((?=[^)]*\d)[a-z0-9/\-. ]{6,}\)", " ", low)      # the part number in brackets
        low = re.sub(r"\b\d+(\.\d+)?\s?(tb|gb|mb|rpm|g|mm)(/s)?\b", " ", low)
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
    if cat == "storage":
        if not f.get("size"):
            return None
        toks = {w for w in toks if not re.fullmatch(r"\d{1,2}|\d\.\d|tb|gb|mb|rpm", w)}      # keep 990 in "990 EVO"
        if not toks:
            return None
        toks.add(f["size"].replace(" ", "").lower())
        toks.add(f["type"].split()[0].lower())
    if cat in ("case", "cooling"):
        if len(toks) < 2:
            return None
        if cat == "cooling" and f.get("size"):
            toks.add(f["size"].replace(" ", ""))
            toks.discard(f["size"].split()[0])
    return "%s|%s|%s" % (cat, f["brand"].lower(), " ".join(sorted(toks)))


# Two listings are never the same product when these differ.
MUST_AGREE = {"psu": ("watt",), "memory": ("size", "ddr", "speed", "kit"), "gpu": ("chip", "vram"), "motherboard": ("chipset", "ddr"),
              "storage": ("size", "type", "form"), "cooling": ("size",), "case": ("colour",), "cpu": ("model",)}


def split_conflicts(g, keys):
    if not keys or len(g) < 2:
        return [g]
    vals = defaultdict(list)
    for x in g:
        vals[x["f"].get(keys[0])].append(x)
    known = [v for v in vals if v]
    if len(known) <= 1:
        return split_conflicts(g, keys[1:])
    return [p for v in known for p in split_conflicts(vals[v], keys[1:])]     # listings that do not say are left out


def drop_vague_keys(items):
    """A name that one shop uses for several part numbers at different prices (RAM kits whose titles
    are cut short, for example) cannot identify a product. Part numbers and barcodes still can."""
    seen = defaultdict(lambda: defaultdict(list))
    for x in items:
        if x["c"] != "cpu":
            for k in x["_keys"]:
                if not k.startswith(("mpn:", "ean:")):
                    seen[k][x["r"]].append(x)
    vague = set()
    for k, shops in seen.items():
        for xs in shops.values():
            ps, ms = [x["p"] for x in xs], {x["_mpn"] for x in xs}
            if len(xs) > 1 and max(ps) > 1.05 * min(ps) and (len(ms) > 1 or ms == {""}):
                vague.add(k)
    for x in items:
        x["_keys"] = [k for k in x["_keys"] if k not in vague]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:80]


def build_groups(items):
    drop_vague_keys(items)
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
    for root, g in [(r, p) for r, whole in groups.items() for p in split_conflicts(whole, MUST_AGREE.get(whole[0]["c"], ()))]:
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


def BANNED():
    rules = (json.load(open(os.path.join(ROOT, "sources.json"), encoding="utf-8")).get("rules") or {}).get("do_not_list") or []
    return {x["name"] for x in rules}, [x["host"] for x in rules]


def prepare(data):
    items, seen = [], {}
    stamp = parse_date(data.get("updated")) or datetime.now(timezone.utc)
    banned = BANNED()
    # part numbers the shops give us, so the same number inside another shop's title can be recognised
    known, eans = set(), defaultdict(set)
    for d in data.get("deals", []):
        n = norm_mpn(d.get("mpn"))
        if real_mpn(n):
            known.add(n)
        if d.get("ean"):
            eans[str(d["ean"]).lstrip("0")].add(n)
    for d in data.get("deals", []):
        cat = d.get("cat") if d.get("t") == "part" else "pc"
        if cat not in CATS or not d.get("p"):
            continue
        checked = parse_date(d.get("verified") or d.get("posted"))
        if checked and (stamp - checked).total_seconds() > 48 * 3600:       # shops ask for current prices only
            continue
        t = clean_title(d.get("title"))
        if re.search(r"voucher|discount code|promo code|gift card", t, re.I):
            continue
        r = ALIAS.get(d.get("retailer"), d.get("retailer") or "Unknown retailer")
        if r in banned[0] or any(h in (d.get("url") or "") for h in banned[1]):
            continue
        if cat == "pc" and re.search(r"thinkstation|precision|pro max|zbook|workstation|\bada\b|rtx pro|rtx a?\d000\b", t, re.I):
            continue
        if cat != "pc" and not part_relevant(cat, t, d["p"]) or cat == "memory" and WRONG_RAM.search(str(d.get("mpn") or "")):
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
        if cat == "psu" and f.get("brand") in SPARES:       # made for that maker's own servers and desktops
            continue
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
        ean, mpn = str(d.get("ean") or "").lstrip("0"), norm_mpn(d.get("mpn"))
        if cat != "pc" and re.fullmatch(r"\d{11,14}", ean) and len(eans[ean]) == 1:      # one supplier puts 012345678912 on everything
            keys.append("ean:" + ean)
        if cat != "pc":
            nums = {mpn} if real_mpn(mpn) else set()
            for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-/.]{5,}", t):
                n = norm_mpn(w)
                if real_mpn(n) and (n in known or cat in ("storage", "memory") and "(%s)" % w in t and not re.search(r"gb|ddr|mhz|rpm|gen|sata|pcie", n)):
                    nums.add(n)
            keys += ["mpn:" + n for n in sorted(nums)]
            if mpn and not real_mpn(mpn) and len(mpn) >= 5:
                keys.append("mpn:%s:%s" % ((f.get("brand") or "").lower(), mpn))
        if used:
            keys = []           # never compared with new stock
        ph = d.get("ph") or []
        fee, low = (d["del"], None) if d.get("del") is not None else delivery(r, d["p"], cat in ("case", "pc"))
        items.append({
            "id": d["id"], "r": r, "u": no_cookie(d.get("url")), "c": cat, "n": t, "p": round(d["p"] + (fee or 0), 2), "ip": d["p"] if fee else None, "was": d.get("was"),
            "ad": 1 if is_ad(d.get("url")) else None, "df": low, "_tot": round(d["p"] + (fee or low or 0), 2),
            "del": fee, "s": d.get("stock") or "unknown", "im": d.get("img"), "pf": d.get("perf") if cat in ("gpu", "cpu", "pc") else None,
            "ph": ph if len(ph) > 1 else None, "t0": ph[0][0] if ph else None, "v": d.get("verified"), "dr": d.get("dropped_at"),
            "pp": d.get("prev_p"), "f": f, "mk": mk, "rk": d.get("rank"), "nt": d.get("note"), "fin": d.get("fin"), "th": d.get("thread"),
            "ts": d.get("posted"), "_keys": keys, "_mpn": mpn})
        if cat == "storage" and f.get("size"):
            items[-1]["tb"] = round(d["p"] / (float(f["size"].split()[0]) / (1 if "TB" in f["size"] else 1000)), 2)
    return items


# --------------------------------------------------------- static pages
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def gbp(n):
    return "\u00a3{:,.2f}".format(n) if n % 1 else "\u00a3{:,.0f}".format(n)


STOCK = {"in": "In stock", "low": "Low stock", "preorder": "Made to order", "out": "Out of stock"}


def static_page(path, h1, items, cat, intro, css, related, updated, exact=False):
    items = sorted(items, key=lambda x: (x["s"] == "out", x["_tot"]))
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
        '<tr%s><td><b>%s</b><span>%s</span></td><td>%s</td><td class="cp">%s<span>%s</span></td><td><a class="btn" %s>%sView<span class="sr"> at %s</span></a></td></tr>' % (
            ' class="low"' if i == 0 else "", esc(x["r"]), esc(x["n"]), esc(STOCK.get(x["s"], "Check stock")), gbp(x["p"]), delivery_text(x), link_attrs(x["u"]), AD if x.get("ad") else "", esc(x["r"]))
        for i, x in enumerate(items[:60]))
    rel = "".join('<a href="/%s">%s<b>from %s</b></a>' % (p, esc(n), gbp(v)) for p, n, v in related)
    seen = '<p class="fine">Lowest price we have recorded, before delivery: <b>%s</b> on %s.</p>' % (gbp(low_seen[0]), low_seen[1]) if low_seen else ""
    return """<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%sog-image.png"><meta name="theme-color" content="#1B1145">
<link rel="icon" href="/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="/%s">
<script>try{var t=localStorage.getItem("upgrady-theme");if(t)document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
%s</head><body>
<header class="top"><div class="top-in"><a class="logo" href="/"><img src="/mark.svg" alt="" width="34" height="34">Upgrady</a><a class="toplink" href="/%s">All %s</a></div></header>
<main class="wrap static"><p class="crumb"><a href="/">Home</a> / <a href="/%s">%s</a></p><h1>%s</h1><p class="lead">%s</p>%s
%s
<div class="tw"><table class="offers"><thead><tr><th>Shop</th><th>Stock</th><th>Price</th><th></th></tr></thead><tbody>%s</tbody></table></div>
<p class="fine">Prices updated %s, for UK mainland. This compares the shops we track, not every UK shop. Confirm the price on the shop's page before you buy.</p>
%s<footer class="foot"><nav><a href="/builds/">Builds by budget</a><a href="/contact/">Contact and privacy</a></nav><p>%s</p></footer></main>%s</body></html>""" % (
        esc(title), esc(desc), SITE, path, esc(title), esc(desc), SITE, css, '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") if exact else "",   # Google: only for one specific product
        "%s/" % cat, esc(CATS[cat].lower() if cat != "cpu" else "CPUs"), "%s/" % cat, esc(CATS[cat]), esc(h1), intro, seen, AD_NOTE, rows, esc(updated),
        '<h2>Similar</h2><div class="rel">%s</div>' % rel if rel else "", run_by() + " " + COUNT_NOTE, links_js())


# --------------------------------------------------------- ready-made builds
PSU_FOR = {"RTX 5090": 1000, "RTX 5080": 850, "RTX 5070 Ti": 750, "RTX 5070": 650, "RTX 5060 Ti": 600, "RTX 5060": 550, "RTX 5050": 550, "RTX 4060": 550, "RTX 4070": 650,
           "RX 9070 XT": 750, "RX 9070": 650, "RX 9070 GRE": 650, "RX 9060 XT": 550, "RX 7900 XTX": 800, "RX 7800 XT": 700, "RX 7600": 550, "Arc B580": 600, "Arc B570": 600}
# A build should not hang an expensive card off an unknown power supply.
PSU_MAKERS = {"ADATA", "Antec", "ASUS", "be quiet!", "Cooler Master", "Corsair", "DeepCool", "Endorfy", "EVGA", "Fractal Design", "FSP", "Gigabyte", "Lian Li", "Montech", "MSI",
              "NZXT", "Phanteks", "Seasonic", "Sharkoon", "SilverStone", "Super Flower", "Thermaltake"}
BASIC_BOARDS = {"H610", "H810", "A520", "A620", "A320", "H510", "H410"}
BUDGETS = (800, 1000, 1250, 1500, 2000, 2500, 3000, 4000)
ORDER = ("cpu", "motherboard", "memory", "gpu", "storage", "psu", "case", "cooling")


def suggest_builds(items, now):
    """The strongest gaming PC the listed parts allow at each budget: new parts, in stock, checked in the
    last day, that fit together. Uses the same rough performance points as the value score."""
    def fresh(x):
        v = parse_date(x.get("v") or x.get("ts"))
        return v and (now - v).total_seconds() < 86400

    pool = defaultdict(list)
    for x in items:
        f = x["f"]
        if x["s"] == "in" and fresh(x) and f.get("brand") and not f.get("cond") and f.get("use") != "Spare for branded PCs":
            pool[x["c"]].append(x)

    def cheapest(xs):
        return min(xs, key=lambda x: x["_tot"], default=None)

    gpus = [g for g in (cheapest([x for x in pool["gpu"] if x["f"].get("chip") == c]) for c in PSU_FOR if c in GPU_PERF) if g]
    cpus = [c for c in (cheapest([x for x in pool["cpu"] if x["f"].get("model") == m and not x["f"].get("pack")]) for m in CPU_PERF if not re.search(r"Ryzen 9|i9|Ultra 9", m)) if c]
    boards = {}
    for x in pool["motherboard"]:
        f = x["f"]
        if f.get("socket") and f.get("ddr") and f.get("chipset") and f.get("form") in ("ATX", "Micro-ATX"):
            for basic_ok in (True, False):
                k = (f["socket"], f["ddr"], basic_ok)
                if (basic_ok or f["chipset"] not in BASIC_BOARDS) and (k not in boards or x["_tot"] < boards[k]["_tot"]):
                    boards[k] = x

    def ram(ddr, size):
        floor = 3000 if ddr == "DDR4" else 5200
        fit = [x for x in pool["memory"] if x["f"].get("ddr") == ddr and x["f"].get("size") == size and int((x["f"].get("speed") or "0").split()[0]) >= floor]
        return cheapest([x for x in fit if x["f"].get("kit") == "2 sticks"]) or cheapest(fit)

    def ssd(size):
        return cheapest([x for x in pool["storage"] if x["f"].get("type") == "NVMe SSD" and x["f"].get("size") == size])

    def psu(chip, basic_ok):
        ok = ("Bronze", "Silver", "Gold", "Platinum", "Titanium") if basic_ok else ("Gold", "Platinum", "Titanium")
        return cheapest([x for x in pool["psu"] if x["f"].get("rating") in ok and x["f"]["brand"] in PSU_MAKERS and x["f"].get("form") == "ATX" and int((x["f"].get("watt") or "0").split()[0]) >= PSU_FOR[chip]])

    towers = [x for x in pool["case"] if x["f"].get("form") == "Mid tower"]
    air = [x for x in pool["cooling"] if x["f"].get("type") == "Air cooler" and x["f"].get("size") == "120 mm"]
    small, big = cheapest([x for x in air if x["p"] >= 18]), cheapest([x for x in air if x["p"] >= 30])
    out, used = [], set()
    for budget in BUDGETS:
        best, basic = None, budget < 1250
        case = cheapest([x for x in towers if x["p"] >= (35 if basic else 55)])
        for size, disk in ((("32 GB", "1 TB"), ("16 GB", "1 TB")) if budget >= 1250 else (("16 GB", "1 TB"), ("16 GB", "500 GB"))):
            for cpu in cpus:
                cp = CPU_PERF[cpu["f"]["model"]]
                for ddr in ("DDR4", "DDR5"):
                    board, mem, sd = boards.get((cpu["f"].get("socket"), ddr, basic)), ram(ddr, size), ssd(disk)
                    cool = big if cp >= 112 else small
                    if not (board and mem and sd and case and cool):
                        continue
                    base = sum(x["_tot"] for x in (cpu, board, mem, sd, case, cool))
                    for g in gpus:
                        gp, ps = GPU_PERF[g["f"]["chip"]], psu(g["f"]["chip"], basic)
                        need = 45 + .35 * gp
                        if not ps or cp < need or base + g["_tot"] + ps["_tot"] > budget:
                            continue
                        total = base + g["_tot"] + ps["_tot"]
                        # a faster CPU than the card can use earns nothing, and money left over is a small plus
                        score = gp + .15 * min(cp, 1.2 * need) + (6 if size == "32 GB" else 0) + (3 if disk == "1 TB" else 0) - total / 100
                        if not best or (score, -total) > (best[0], -best[1]):
                            best = (score, total, [cpu, board, mem, g, sd, ps, case, cool])
        if not best or best[1] < .8 * budget:        # nothing better to buy at this budget, so do not pretend
            continue
        parts = dict(zip(ORDER, best[2]))
        sig = tuple(x["id"] for x in best[2])
        if sig in used:
            continue
        used.add(sig)
        chip = parts["gpu"]["f"]["chip"]
        pre = cheapest([x for x in items if x["c"] == "pc" and x["f"].get("kind") == "Pre-built PC" and x["f"].get("chip") == chip and x["s"] in ("in", "low", "preorder") and fresh(x)])
        total, known = basket(best[2])
        out.append({"k": str(budget), "t": total, "x": 1 if known else None, "ids": list(sig), "gpu": chip, "cpu": parts["cpu"]["f"]["model"], "ram": "%s %s" % (parts["memory"]["f"]["size"], parts["memory"]["f"]["ddr"]),
                    "ssd": parts["storage"]["f"]["size"], "shops": len({x["r"] for x in best[2]}), "pre": {"id": pre["id"], "p": pre["p"], "r": pre["r"]} if pre else None})
    return out


AWIN_POLICY = '<a href="https://www.awin.com/gb/privacy" rel="noopener">Awin privacy policy</a>'
AWIN_ON = ("<li><b>Links marked Ad:</b> these go through the affiliate network Awin. If you agree when asked, Awin and the shop use cookies or similar technology to record that you came from Upgrady, "
           "so we earn commission if you buy. If you don't agree, no commission cookie is set. Either way you reach the same page at the same price. We see that a sale happened and what we earned, not who you are. "
           "Awin decides how it uses its own records, as explained in the %s.</li>" % AWIN_POLICY)
AWIN_OFF = ("<li><b>Some shop links:</b> these pass through the affiliate network Awin with its cookies turned off, so no commission cookie is set and nothing is earned. "
            "Awin sees your IP address as you pass through. See the %s.</li>" % AWIN_POLICY)
CHOICE = """<h2 id="cookies">Commission cookies: your choice</h2>
<p>We ask before any commission cookie is set and remember your answer in your browser for 6 months. You can change it here at any time. Saying no stops new ones; to remove any already set, clear cookies in your browser.</p>
<div id="ckState"></div>
"""


def owner():
    return json.load(open(os.path.join(ROOT, "sources.json"), encoding="utf-8"))["site"]


def run_by():
    """Who runs the site, shown on every page (E-Commerce Regulations 2002, regulation 6)."""
    o = owner()
    return 'Upgrady is run by %s.%s Email: <a href="mailto:%s">%s</a>.' % (esc(o["owner"]), " %s." % esc(o["address"]) if o.get("address") else "", esc(o["email"]), esc(o["email"]))


COUNT_NOTE = 'We count visits, without cookies. <a href="/contact/#counting">How it works and how to turn it off</a>.'


def links_js():
    """The visit counter, plus the cookie question for commission links while commission is on."""
    out = ""
    for fn in ("count.js",) + (("links.js",) if COMMISSION else ()):
        body = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        out += '<script src="/%s?v=%s" defer></script>' % (fn, hashlib.sha1(body.encode()).hexdigest()[:8])
    return out


def contact_page(css):
    o = owner()
    mail = '<a href="mailto:%s">%s</a>' % (esc(o["email"]), esc(o["email"]))
    body = """<h1>Contact and privacy</h1>
<h2>Who runs Upgrady</h2>
<p>Upgrady is run by %s, one person in the UK. %s It does not sell anything itself, so for orders, returns and refunds please contact the shop you bought from.</p>%s
<h2>Get in touch</h2>
<p>Email %s to report a wrong price, ask for a shop to be added, or ask for your shop, product or picture to be changed or removed.</p>
<h2>Privacy: the short version</h2>
<p>There are no accounts, sign-ups or newsletters, nobody is followed around, and Upgrady never asks for your name, address or payment details. %s decides how the little information below is used.</p>
<h2>When you visit</h2>
<ul>
<li><b>Hosting:</b> Cloudflare delivers the site and sees your IP address and browser type to do that and to block attacks. We only see totals, not who visited.</li>
<li><b>Saved on your device:</b> your build, saved items and light or dark choice are kept in your own browser so the site works the way you left it. They are not sent to us. Clearing your browser data removes them.</li>
<li><b>Product pictures:</b> these load from the shops, so a shop's website can see your IP address when its picture appears.</li>
%s
<li><b>Other shop links:</b> once you leave, the shop's own privacy policy applies.</li>
</ul>
<h2 id="counting">Counting visits</h2>
<p>Upgrady uses a counter called Cloudflare Web Analytics to see how many visits it gets, which pages are read, how quickly they load, the site or search engine people came from, their country and their type of browser and device. This is only used to improve the site.</p>
<p>It sets no cookies and saves nothing on your device. Cloudflare runs it for us, drops your IP address and gives us totals, never a record of one person. It is on unless you turn it off here, and it stays off in this browser until you turn it back on or clear your browser data.</p>
<div id="countBox"><p class="fine">The switch needs JavaScript. Without JavaScript the counter doesn't run at all.</p></div>
%s<h2>If you email us</h2>
<p>We get your email address and whatever you write. It is used only to deal with your message, because we both have an interest in it being answered (the law calls this legitimate interests). The email passes through Cloudflare and is stored in Google's Gmail, which may keep data outside the UK under the safeguards UK law requires. It is deleted once it is dealt with, and within 6 months at the latest. It is never sold, shared or used for marketing.</p>
<h2>Your rights</h2>
<p>You can ask for a copy of anything held about you, ask for it to be corrected or deleted, or object to it being used. Email %s and you will get an answer within one month.</p>
<h2>Complaints about your information</h2>
<p>Email %s with "Data complaint" in the subject. We will confirm we have it within 30 days and tell you the outcome. You can also complain to the Information Commissioner's Office at <a href="https://ico.org.uk/make-a-complaint/" rel="noopener">ico.org.uk/make-a-complaint</a>.</p>
<p class="fine">Last updated 24 December 2026.</p>""" % (esc(o["owner"]), "It is a small hobby site, and links marked %s can earn it commission." % AD if COMMISSION else "It is a hobby site and does not earn commission at the moment.",
              "<p>Address: %s</p>" % esc(o["address"]) if o.get("address") else "", mail, esc(o["owner"]), AWIN_ON if COMMISSION else AWIN_OFF, CHOICE if COMMISSION else "", mail, mail)
    return shell("contact/", "Contact and privacy | Upgrady", "Who runs Upgrady, how to get in touch, and what happens to your information.", body, css, " / Contact and privacy")


def shell(path, title, desc, body, css, crumb=""):
    return """<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s%s">
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%sog-image.png"><meta name="theme-color" content="#1B1145">
<link rel="icon" href="/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="/%s">
<script>try{var t=localStorage.getItem("upgrady-theme");if(t)document.documentElement.setAttribute("data-theme",t)}catch(e){}</script></head><body>
<header class="top"><div class="top-in"><a class="logo" href="/"><img src="/mark.svg" alt="" width="34" height="34">Upgrady</a><a class="toplink" href="/#build">My build</a></div></header>
<main class="wrap static"><p class="crumb"><a href="/">Home</a>%s</p>%s
<footer class="foot"><nav>%s<a href="/builds/">Builds by budget</a><a href="/contact/">Contact and privacy</a></nav><p>Prices are read automatically and can change or be wrong, so check the shop's page before you buy.</p><p>%s</p></footer></main>%s</body></html>""" % (
        esc(title), esc(desc), SITE, path, esc(title), esc(desc), SITE, css, crumb, body, "".join('<a href="/%s/">%s</a>' % (c, n) for c, n in CATS.items() if c != "pc"), run_by() + " " + COUNT_NOTE, links_js())


def hub_page(cat, rows, items, css, updated):
    """One page per category: every model we have a page for, cheapest first, so people and search engines can reach them all."""
    xs = [x for x in items if x["c"] == cat]
    lo = min(xs, key=lambda x: x["p"])
    name = CATS[cat]
    title = "%s: UK prices compared at %d shops | Upgrady" % (name, len({x["r"] for x in xs}))
    desc = "Compare %d %s from %d UK shops, from %s. See which shop is cheapest for each model." % (len(xs), name.lower() if cat != "cpu" else "CPUs", len({x["r"] for x in xs}), gbp(lo["p"]))
    links = "".join('<a href="/%s">%s<b>from %s, %s</b></a>' % (p, esc(n), gbp(v), "%d shops" % k if k > 1 else "1 shop") for p, n, v, k in rows)
    body = '<h1>%s price comparison</h1><p class="lead">%s</p><p><a class="btn" style="display:inline-block" href="/#%s">Filter all %s listings</a></p><div class="rel">%s</div><p class="fine">Prices updated %s.</p>' % (
        esc(name), esc(desc), cat, "{:,}".format(len(xs)), links, esc(updated))
    return shell("%s/" % cat, title, desc, body, css, " / %s" % esc(name))


def builds_page(builds, by_id, css, updated):
    parts = []
    for b in builds:
        xs = [by_id[i] for i in b["ids"]]
        rows = "".join('<tr><td><b>%s</b><span>%s</span></td><td>%s</td><td class="cp">%s</td><td><a class="btn" %s>%sView<span class="sr"> %s</span></a></td></tr>' % (
            esc(CATS[x["c"]]), esc(x["n"]), esc(x["r"]), gbp(x.get("ip") or x["p"]), link_attrs(x["u"]), AD if x.get("ad") else "", esc(x["n"][:40])) for x in xs)
        pre = "<p>The cheapest ready-built PC we track with an %s is %s at %s.</p>" % (esc(b["gpu"]), gbp(b["pre"]["p"]), esc(b["pre"]["r"])) if b.get("pre") else ""
        parts.append('<h2 id="b%s">%s gaming PC build: %s and %s</h2><p>%s for all parts with delivery to the UK mainland, not including Windows. <a href="/#build?kit=%s">Open this build and swap parts</a>.</p>%s<div class="tw"><table class="offers"><thead><tr><th>Part</th><th>Shop</th><th>Price</th><th></th></tr></thead><tbody>%s</tbody></table></div>' % (
            b["k"], gbp(int(b["k"])), esc(b["gpu"]), esc(b["cpu"]), ("" if b.get("x") else "From ") + gbp(b["t"]), b["k"], pre, rows))
    title = "Gaming PC builds by budget, UK prices today | Upgrady"
    desc = "Full parts lists for UK gaming PC builds from %s to %s, worked out from today's prices at UK shops." % (gbp(int(builds[0]["k"])), gbp(int(builds[-1]["k"])))
    body = '<h1>Gaming PC builds by budget</h1><p class="lead">The strongest compatible build we can find at each price, using parts in stock at UK shops today.</p><p class="fine">Picked by a script from product titles and rough performance scores, not hand tested. Check sizes, sockets and the shop\'s page before you buy. Part prices are shown before delivery, which is added once per shop in the total.</p>' + AD_NOTE + '%s<p class="fine">Prices updated %s.</p>' % ("".join(parts), esc(updated))
    return shell("builds/", title, desc, body, css, " / Builds")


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
    page = page.replace("<!--runby-->", run_by())
    assert page.count("<!--money-->") == 1 and page.count("<!--linksjs-->") == 1
    page = page.replace("<!--money-->", MONEY).replace("<!--linksjs-->", links_js()).replace("<!--moneyfoot-->", "Links marked Ad can earn us commission. " if COMMISSION else "")
    assert page.count("<!--count-->") == 1
    page = page.replace("<!--count-->", COUNT_NOTE)
    for fn in ("count.js",) + (("links.js",) if COMMISSION else ()):
        shutil.copy(os.path.join(ROOT, fn), os.path.join(out, fn))
    shutil.copytree(os.path.join(ROOT, "fonts"), os.path.join(out, "fonts"), dirs_exist_ok=True)
    put("contact/index.html", contact_page(names["app.css"]))
    for fn in ("_headers", "robots.txt", "og-image.png", "feed.xml", "retailer-feed-example.csv", "retailer-feed-example.json"):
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
        if sources(xs) >= 2:        # a page for one shop's stock adds nothing a visitor could not get from the shop
            pages.append(("%s/%s/" % (cat, slugify(mk)), mk + (" power supply" if cat == "psu" else " RAM" if cat == "memory" else ""), xs, cat, mk))
    by_cat = defaultdict(list)
    for p in pages:
        by_cat[p[3]].append((p[0], p[1], min(x["p"] for x in p[2]), p[2]))
        for x in p[2]:
            x["mp"] = p[0]
    hub = defaultdict(list)
    for path, h1, xs, cat, mk in pages:
        hub[cat].append((path, h1, min(x["p"] for x in xs), len({x["r"] for x in xs})))
        lowest = min(x["p"] for x in xs)
        near = sorted((q for q in by_cat[cat] if q[0] != path), key=lambda q: abs(q[2] - lowest))[:8]
        intro = "%d listing%s from %d UK shop%s, cheapest first." % (len(xs), "" if len(xs) == 1 else "s", len({x["r"] for x in xs}), "" if len({x["r"] for x in xs}) == 1 else "s")
        put(path + "index.html", static_page(path, h1, xs, cat, intro, names["app.css"], [q[:3] for q in near], updated, exact=cat == "cpu"))
        urls.append(path)
    for gid, xs in groups.items():
        cat, best = xs[0]["c"], min(xs, key=lambda x: x["p"])
        if cat == "cpu" or xs[0]["ns"] < 2:
            continue   # the CPU model page already is the product page
        path = "p/%s/" % gid
        name = min((x["n"] for x in xs), key=len)
        intro = "The same product at %d UK shops, cheapest first." % len({x["r"] for x in xs})
        rel = [(best["mp"], best["mk"], min(y["p"] for y in models[(cat, best["mk"])]))] if best.get("mp") else []
        put(path + "index.html", static_page(path, name, xs, cat, intro, names["app.css"], rel, updated, exact=True))
        for x in xs:
            x["gp"] = path
        if cat not in ("gpu", "psu", "memory"):
            hub[cat].append((path, name, best["p"], len({x["r"] for x in xs})))
        urls.append(path)
    for cat, rows in hub.items():
        put("%s/index.html" % cat, hub_page(cat, sorted(rows, key=lambda r: r[2]), items, names["app.css"], updated))
        urls.append("%s/" % cat)
    builds = suggest_builds(items, now)
    if builds:
        put("builds/index.html", builds_page(builds, {x["id"]: x for x in items}, names["app.css"], updated))
        urls.append("builds/")

    # The home page ships with its headline and category prices already in it, so something useful shows
    # (and search engines have something to read) before the full catalogue arrives.
    tiles = ""
    for c in ("pc", "gpu", "cpu", "memory", "storage", "motherboard", "psu", "case", "cooling"):
        xs = [x for x in items if x["c"] == c and x["s"] != "out"]
        if xs:
            top = min((x for x in xs if str(x["im"] or "").startswith("https://")), key=lambda x: (x["s"] != "in", x["rk"] or 400), default=None)
            tiles += '<a class="cat" href="#%s"><div class="ph">%s</div><b>%s</b><span>from %s</span></a>' % (
                TAB.get(c, c), '<img src="%s" alt="" referrerpolicy="no-referrer" onerror="this.remove()">' % esc(top["im"]) if top else "", CATS[c], gbp(min(x["p"] for x in xs)))
    first = ('<section class="hero"><h1>Compare UK prices on PC parts and gaming PCs</h1><p>%s listings from %d UK shops, matched up so you can see which of them is cheapest and whether your build fits together.</p></section><div class="live"><i></i>Loading the latest prices</div>'
             '<section class="sec" style="margin-top:20px"><div class="cats">%s</div></section>') % ("{:,}".format(len(items)), len({x["r"] for x in items}), tiles)
    hold = '<p class="empty">Loading prices...</p>'
    assert page.count(hold) == 1
    blank = page
    page = page.replace(hold, first).replace('<!--first-->', '<script>if(location.hash.length>1&&location.hash!="#home")document.getElementById("view").innerHTML=\'<p class="empty">Loading prices...</p>\'</script>')
    put("index.html", page)
    put("404.html", blank.replace("<head>", '<head>\n<meta name="robots" content="noindex">\n<base href="/">', 1))

    slim = [{k: v for k, v in x.items() if not k.startswith("_") and v not in (None, "", {}, [])} for x in items]
    stamp = data.get("updated") or ""
    put("catalog.json", json.dumps({"updated": stamp, "sources": data.get("sources", []), "builds": builds, "psu": PSU_FOR, "delivery": DELIVERY, "commission": 1 if COMMISSION else 0, "deals": slim}, ensure_ascii=False, separators=(",", ":")))
    put("version.json", json.dumps({"updated": stamp, "app": names["app.js"]}))
    day = now.strftime("%Y-%m-%d")
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(
        "<url><loc>%s%s</loc><lastmod>%s</lastmod></url>" % (SITE, u, day) for u in ["", "contact/"] + sorted(urls)) + "\n</urlset>\n")
    print("Builds: %s" % "; ".join("%s: %s + %s = %.0f" % (b["k"], b["gpu"], b["cpu"], b["t"]) for b in builds))
    print("Site built: %d listings, %d matched products across shops, %d pages, catalog %d KB" % (
        len(items), sum(1 for g in groups.values() if g[0]["ns"] > 1), len(urls), os.path.getsize(os.path.join(out, "catalog.json")) // 1024))
    return items, groups


if __name__ == "__main__":
    main(*(sys.argv[1:3]))
