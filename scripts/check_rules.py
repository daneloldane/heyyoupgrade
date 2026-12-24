"""Runs before every publish. If the built site breaks one of the rules in GUIDELINES.md, this stops the
publish and the live site stays as it was."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AD_LINK = re.compile(r"(?:awin1|webgains|zenaps)\.com/")


def main(site="_site"):
    bad = []
    conf = json.load(open(os.path.join(ROOT, "sources.json"), encoding="utf-8"))
    cat = json.load(open(os.path.join(site, "catalog.json"), encoding="utf-8"))
    banned = conf["rules"]["do_not_list"]
    commission = conf["affiliate"].get("commission", True)
    names, hosts = {x["name"] for x in banned}, [x["host"] for x in banned]
    for d in cat["deals"]:
        url = d.get("u") or ""
        if d["r"] in names or any(h in url for h in hosts):
            bad.append("listed without permission: %s, %s" % (d["r"], d["n"][:50]))
        if AD_LINK.search(url) and "cons=0" not in url:
            bad.append("commission link would set cookies without asking: %s" % d["n"][:50])
        if commission and AD_LINK.search(url) and not d.get("ad"):
            bad.append("commission link not marked as an ad: %s" % d["n"][:50])
        if re.search(r"voucher|discount code|promo code", d["n"], re.I):
            bad.append("voucher wording: %s" % d["n"][:50])
        if d["r"] in ("Overclockers", "Box", "OCUK"):
            bad.append("shop name not written the way the shop asks: %s" % d["r"])
    raw = open(os.path.join(site, "deals.json"), encoding="utf-8").read()
    for h in hosts:
        if h in raw:
            bad.append("raw data file still holds a shop we must not list: %s" % h)
    feed = os.path.join(site, "feed.xml")
    if os.path.exists(feed) and re.search(r" at (Overclockers|Box)</title>", open(feed, encoding="utf-8").read()):
        bad.append("feed.xml does not use the shop's proper name")
    for s in conf["sources"]:
        if s.get("enabled", True) and any(h in json.dumps({k: v for k, v in s.items() if k != "note"}) for h in hosts):
            bad.append("source switched on for a shop we must not list: %s" % s["name"])
    pages = [p for p in glob.glob(os.path.join(site, "**", "index.html"), recursive=True) if os.path.dirname(p) != site.rstrip("/")]
    for p in pages:
        t, rel = open(p, encoding="utf-8").read(), os.path.relpath(p, site)
        for a in re.findall(r"<a [^>]*href=\"[^\"]*\"[^>]*>.{0,40}", t):
            if AD_LINK.search(a) and "cons=0" not in a:
                bad.append("page link would set cookies without asking: %s" % rel)
            if commission and AD_LINK.search(a) and ('class="ad"' not in a or "sponsored" not in a):
                bad.append("page link not marked as an ad: %s" % rel)
        if '"@type": "Product"' in t and not rel.startswith(("p" + os.sep, "cpu" + os.sep)):
            bad.append("product markup on a page that is not one product: %s" % rel)
    # who runs the site and how to reach them must be on every page, and nothing may load from trackers or font hosts
    who = conf["site"]
    if not who.get("owner") or not who.get("email"):
        bad.append("sources.json has no owner name or email for the site")
    for p in pages + [os.path.join(site, "index.html")]:
        t, rel = open(p, encoding="utf-8").read(), os.path.relpath(p, site)
        if who["owner"] not in t or who["email"] not in t or 'href="/contact/"' not in t and not rel.startswith("contact"):
            bad.append("page does not say who runs the site: %s" % rel)
        if re.search(r"fonts\.googleapis|fonts\.gstatic|cloudflareinsights|google-analytics|googletagmanager", t):
            bad.append("page loads an outside font or tracker: %s" % rel)
        if "/count.js?v=" not in t or 'href="/contact/#counting"' not in t:
            bad.append("page does not tell visitors about the counter and how to turn it off: %s" % rel)
        if commission and "/links.js?v=" not in t:
            bad.append("page has no cookie choice for commission links: %s" % rel)
    if bad:
        print("RULES CHECK FAILED (%d). Nothing will be published.\n- %s" % (len(bad), "\n- ".join(sorted(set(bad))[:25])))
        return 1
    print("Rules check passed: %d listings, %d pages, %d commission links marked." % (len(cat["deals"]), len(pages), sum(1 for d in cat["deals"] if d.get("ad"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
