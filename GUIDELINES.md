# Upgrady rules

Checked against each source on 23 December 2026. Items marked **auto** are enforced by
`scripts/check_rules.py`: if one is broken, nothing is published and the live site stays as it was.

## Which shops can be listed
- **auto** Only list a shop if its own terms allow it, or it has given permission or a product feed.
- **auto** Not allowed at the moment (list in `sources.json` under `rules`):
  - Direct Computers: terms 12.1 say nothing on the site may be copied unless invited.
  - Wired2Fire: terms 12 allow personal, non-commercial copying only, without written permission.
  - EE: its programme bans marketplace feeds in comparison tables.
  - Acer Store: its programme does not accept comparison sites.
- Shops that turn away automated reads (Scan, CCL, Fierce PC) are not read. They can join through a feed.
- Follow robots.txt and never pretend to be a normal browser.
- If a shop asks for a change or removal, do it.

## Commission links (UK advertising rules and the shops' terms)
- **auto** Every link that earns commission carries an "Ad" label on the link itself. A general note is not enough on its own.
- **auto** Commission links use rel="sponsored".
- Commission never changes prices, scores or the order.
- No paid search ads, no bidding on shop names, no Google Shopping ads, no emails, no pop-ups.
- **auto** No voucher codes, unless a shop gives us one through its programme.
- Do not alter shop banners or logos, and never look like the shop. Write names the shop's way: "Overclockers UK", "Box.co.uk", "Stormforce".

## Prices (UK pricing rules)
- Show VAT-inclusive prices. Include delivery where it is known, otherwise say it is extra and show the lowest listed charge.
- "Cheapest" compares prices with delivery, among the shops we track, and the site says so.
- Remove anything not re-checked within 2 days.
- No crossed-out "was" prices unless we recorded the old price ourselves.
- Re-check the shops' delivery pages every few months (`DELIVERY` in `scripts/build_site.py`).

## Search engines
- **auto** Product markup only on pages about one exact product.
- Only make a page when at least two separate shops sell it, so it adds a real comparison.

## Before joining a new programme
Read its terms for targets, exclusivity, fees and whether price comparison sites are accepted.

## Hosting
- The site is on Cloudflare Workers. Do not move it back to GitHub Pages: its terms rule out sites mainly about commercial transactions.
