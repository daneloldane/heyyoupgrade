"""Start each run from the newest saved prices.

The running price file (deals.json, with price history) is not committed to git every run,
because thousands of products every 10 minutes would bloat the repository. Instead it is kept
in GitHub's Actions cache and on the live site. This picks the newest of:
  1. the copy restored from the Actions cache (state/deals.json)
  2. the copy on the live site
  3. the copy in the repository (only used if both of the above are missing)
"""
import json
import os
import urllib.request

SITE = os.environ.get("SITE_URL", "https://upgrady.co.uk/").rstrip("/") + "/deals.json"
cands = []


def consider(name, data):
    try:
        d = json.loads(data)
    except ValueError:
        print("%s: not valid JSON, ignored" % name)
        return
    if not isinstance(d, dict) or "deals" not in d:
        return
    cands.append((d.get("updated") or "", len(d.get("deals") or []), name, data))


if os.path.exists("state/deals.json"):
    consider("cache", open("state/deals.json", "rb").read())
try:
    req = urllib.request.Request(SITE, headers={"User-Agent": "HeyYoUpgradeBot/1.0", "Cache-Control": "no-cache"})
    consider("live site", urllib.request.urlopen(req, timeout=30).read())
except Exception as exc:
    print("live site: %s" % exc)
if os.path.exists("deals.json"):
    consider("repository", open("deals.json", "rb").read())

if cands:
    cands.sort(key=lambda c: (c[0], c[1]))
    updated, count, name, data = cands[-1]
    with open("deals.json", "wb") as fh:
        fh.write(data)
    print("Starting from the %s copy: %d deals, updated %s" % (name, count, updated or "unknown"))
else:
    print("No saved prices found; starting fresh")
