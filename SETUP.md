# Upgrady: how it is set up

The files live on GitHub. Every 10 minutes GitHub Actions checks the shops, builds the site and
publishes it to Cloudflare, which hosts https://upgrady.co.uk. Both are free.

The site moved from GitHub Pages to Cloudflare on 23 December 2026, because GitHub Pages is not meant
for sites that are mainly about buying things. The first setup steps below are kept for the record.

## What is in this folder

| File | What it does |
| --- | --- |
| `index.html` | The website |
| `deals.json` | Starting copy of the deals list. The live copy (with price history) is kept in GitHub's Actions cache and on the site, not committed every run |
| `sources.json` | Where the fetcher looks for deals. You can edit it |
| `scripts/fetch_deals.py` | The fetcher |
| `update.yml` | The schedule that runs the fetcher every 10 minutes |
| `scripts/pick_state.py` | Starts each run from the newest saved prices (cache, live site, or repository copy) |

## Step 1: Make a free GitHub account

Go to https://github.com/signup and sign up. Skip this if you already have one.

## Step 2: Create a repository

1. Click the **+** at the top right, then **New repository**.
2. Name it `heyyoupgrade`.
3. Choose **Public**. This matters: public repositories get unlimited free automation time.
4. Tick **Add a README file**, then click **Create repository**.

## Step 3: Upload the files

1. Unzip the download on your computer.
2. In your new repository click **Add file**, then **Upload files**.
3. Drag in `index.html`, `deals.json`, `sources.json` and the whole `scripts` folder.
   Do not upload `update.yml` here. It needs a special place (next step).
4. Click **Commit changes**.

## Step 4: Add the schedule file

1. Click **Add file**, then **Create new file**.
2. In the name box type exactly: `.github/workflows/update.yml`
   (typing each `/` creates the folders for you).
3. Open `update.yml` from the unzipped folder in any text editor, select everything,
   copy it and paste it into the big box on GitHub.
4. Click **Commit changes**, then **Commit changes** again.

## Step 5: Turn on the website

1. Go to **Settings**, then **Pages** (left menu).
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.

## Step 6: Let the schedule save its results

1. Go to **Settings**, then **Actions**, then **General**.
2. Scroll to **Workflow permissions**, choose **Read and write permissions**, click **Save**.

## Step 7: Run it for the first time

1. Click the **Actions** tab.
2. Click **Update deals** in the left list, then **Run workflow**, then the green **Run workflow** button.
3. Wait about a minute until you see a green tick.
4. Your site is now live at `https://YOUR-USERNAME.github.io/heyyoupgrade/` (this one now uses its own domain, see below)

From now on it runs by itself every 10 minutes. If nothing new was found, it does not
redeploy, so it stays quiet.

## Your domain: upgrady.co.uk

The site lives at https://upgrady.co.uk. The domain is registered at Cloudflare and renews every year
(keep auto-renew on).

How it is wired up, in case it ever needs redoing:
- **Hosting:** Cloudflare, **Workers & Pages**, `upgrady`. Settings are in `wrangler.jsonc`, security headers in `_headers`.
- **Domain:** the `upgrady` Worker has the route `upgrady.co.uk/*` (under **Domains**).
- **DNS records:** `upgrady.co.uk` and `www` are **Proxied** (orange cloud). Leave them that way: on "DNS only", visitors would skip Cloudflare and miss the site. The addresses behind them are only placeholders now.
- **www:** the redirect rule "www to upgrady.co.uk" (under **Rules, Redirect Rules**).
- **Https:** **SSL/TLS, Edge Certificates, Always Use HTTPS** is on.
- **Publishing key:** GitHub secrets `CLOUDFLARE_API_TOKEN` (can only edit Workers) and `CLOUDFLARE_ACCOUNT_ID`.
  If publishing ever fails with an "Authentication error", make a new token in Cloudflare and replace that secret.
- **Old links:** GitHub Pages only shows a "we have moved" page (`old-address/`).

## Check that it is working

Open the site and scroll to **Where prices come from**. Each source shows
**Working**, **Failing** or **Not set up**, with the reason. A green "Live" bar at
the top means real deals are loaded. A yellow "Example listings" bar means no real
deals have been found yet.

## Full catalogues

The site reads every product it can from each shop, not just a top 10:
- **Overclockers:** every page of each category (`"all_pages": true` in `sources.json`). Page 1 is read every run;
  the deeper pages every 2 hours (`deep_every_minutes`), so the shop is not hit with hundreds of requests every 10 minutes.
- **Box:** the 24 products its category pages carry. The rest load by script from an address Box asks bots not to use,
  so the full Box range will come through its Awin feed once Box approves you.
- **Awin and Webgains feeds, WooCommerce shops:** everything relevant in the feed or catalogue.

Each tab shows 40 at a time with a **Show more** button, plus model buttons (RTX 5070, RX 9070 XT...) to narrow the list.

## Sections and Bundle Basket

The purple bar has a section for each part type, plus the Bundle Basket on the right.
Part lists come from the **Top 10 by category** source in `sources.json`. Each entry in its
`pages` list is a retailer category page. The fetcher reads the first 10 products in the
shop's own order and refreshes them every 10 minutes. If a page cannot be read, its last
saved list stays on screen, and **Where prices come from** says which page failed.
To add a page, copy one entry and change `url`, `cat` (gpu, cpu, memory, motherboard,
psu, case or cooling), `retailer` and `rank_by`.

The basket stores your pins in your own browser. It is not shared between devices.

## If updates fall behind

GitHub runs free scheduled jobs when it has spare capacity, so "every 10 minutes" can
become every few hours. The page says so when the last check is over 2 hours old.
To force a steady 10 minutes, use a free outside timer to start the workflow:

1. On GitHub open **Settings, Developer settings, Personal access tokens, Fine-grained tokens**.
   Create one for the `heyyoupgrade` repository only, with **Actions: Read and write**.
2. Sign up free at https://cron-job.org and create a job that runs every 10 minutes.
3. URL: `https://api.github.com/repos/YOUR-USERNAME/heyyoupgrade/actions/workflows/update.yml/dispatches`
   Method: POST. Body: `{"ref":"main"}`
   Headers: `Authorization: Bearer YOUR_TOKEN`, `Accept: application/vnd.github+json`.
4. Keep the token private. Anyone with it can start your workflow.

## Alerts and price history

- **RSS feed.** The site publishes `feed.xml` with new deals, big discounts and fresh price
  drops. Add `https://upgrady.co.uk/feed.xml` to any RSS reader.
- **Browser notifications.** The "Notify me of new drops" button at the bottom of the page
  asks your browser for permission. These only arrive while the page is open in a tab.
- **Price history.** The fetcher saves a deal's price whenever it changes, and every few days if
  it stays the same, for up to 90 days. Every card has a **Price history** drop-down with a
  chart of the lowest and highest price seen. History only starts from when the site first saw
  a deal, so the 3-month view fills in over time. After about three days, deals can also show
  "30-day low" or "% under 30-day avg".
- **Basket box.** The box on the right of every page lists what you have pinned, with a total.
  On narrower screens it opens from the Basket button in the corner.

## Getting Currys, Scan and other big shops

Big shops (Currys, Scan, CCL, Ebuyer) block automatic page reading from GitHub. Instead they give
approved partners a product file called a **feed**, with every price, stock level and picture,
updated daily. Price comparison sites get their data this way, and you earn commission on sales.

1. Sign up as a publisher at https://www.awin.com. It costs £1, refunded with your first payment.
   Describe the site as "UK PC parts price comparison" and give your site address.
2. In Awin, apply to each shop: **Currys** (ID 1599), **Scan** (15473), **Overclockers** (28821),
   **CCL**, **Laptops Direct** (74730). Each shop approves you separately.
3. When some approve you, open **Create-a-Feed** in Awin. Tick every approved shop, pick the
   computer component and desktop PC categories, choose **CSV**, and copy the feed link.
4. In GitHub open **Settings, Secrets and variables, Actions, New repository secret**.
   Name: `AWIN_FEED_1`. Value: the feed link. Never put this link in a normal file.
5. Open **Actions, Update deals, Run workflow**.

One feed holds all your Awin shops. Each shop fills the part tabs with up to 30 products per tab,
and **Where prices come from** shows how many it found. When a new shop approves you, edit the feed
in Awin to tick it. The link stays the same.

**Ebuyer** is on Webgains, not Awin. Sign up at https://www.webgains.com, apply to Ebuyer, create a
CSV product feed and save its link as a secret named `WEBGAINS_FEED`.

**Amazon** only opens its price data to partners with 10 sales in the last 30 days, so leave it for later.

**Small shops on Shopify.** Many small UK PC shops publish their catalogue at
`https://SHOP/collections/NAME/products.json`. If that address shows product data in your browser,
add the shop to `sources.json` (type `shopify_json`; there is an example in the fetcher's code comments).

**Small shops on WooCommerce.** Many small UK builders run WooCommerce, which publishes products at
`https://SHOP/wp-json/wc/store/v1/products`. If that address shows product data in your browser, add the
shop to the "Small shops (WooCommerce)" source in `sources.json` with its category slugs (Inside Tech is
there as an example).

**Turning on commission for a shop that approves you.** Open `sources.json`, find the shop under
`affiliate`, and change `"enabled": false` to `"enabled": true`. Its links on the site become Awin tracked
links on the next update. Shops that come in through the Awin feed are tracked already.

**Prices at other shops.** Each part card compares the same product's price at every shop the site
reads, and shows "Cheapest of N shops" on the cheapest. More shops means more matches.
A shop page that keeps failing has its saved prices removed after 7 days, so old prices never show as current.

## Things to know

- **Timing.** GitHub's 10-minute schedule is best effort. At busy times a run can start
  5 to 30 minutes late. Deals appear within minutes of a post, not within seconds.
- **Pausing.** GitHub switches off scheduled runs in a repository with no activity for
  60 days. If that happens, open the **Actions** tab and click **Enable workflow**.
- **Reddit.** Reddit blocks the plain feed from GitHub's servers, so the site uses Reddit's
  official API instead. It is free but needs a one-off setup:
  1. Log in to Reddit, open https://www.reddit.com/prefs/apps and click **create another app**.
  2. Name it `heyyoupgrade`, choose **script**, set the redirect URI to `http://localhost`, and create it.
  3. Copy the short code under the app name (the client id) and the **secret**.
  4. In GitHub go to **Settings, Secrets and variables, Actions, New repository secret**.
     Add `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET`.
  5. Run the workflow from the **Actions** tab.
  Reddit's terms limit commercial use of its data. If the site will earn affiliate money,
  check them first. Posts about single parts appear in the matching section as "Community deal".
- **HotUKDeals.** The site uses the documented Pepper Public API (the platform behind HotUKDeals)
  to pull the hottest deals for each section. Its docs do not say how access, rate limits or
  commercial use work, so check **Where prices come from** after the first run. If it shows
  "Failing" with HTTP 401 or 403, the API needs credentials, and you would need to ask Pepper
  for access. Read their terms before you earn money from the site.
- **Accuracy.** Specs are read from post titles by pattern matching, so a few will be
  wrong or blank. The page always links to the original post or retailer page so
  people can check before they buy.
- **Affiliate links.** In the UK you must make it clear when links earn you commission.
  Add a short line to the footer when you start using them.

## Visitor counter and click counts (GoatCounter, free)
1. Go to goatcounter.com, choose "Sign up", and pick a site code (for example `heyyoupgrade`). Your stats live at `heyyoupgrade.goatcounter.com`.
2. In GoatCounter go to Settings, tick "Allow adding visitor counts on your website", and save.
3. In `index.html` find `var GC_CODE = "";` and put your code between the quotes, then upload `index.html`.
4. The footer then shows "N page views so far" and each "View at ..." click is counted per shop. The figure is cached for a few hours, so it is not a live "online now" number. Check GoatCounter's terms for your plan (the free plan may be for non-commercial use only).

## Getting shops onto the site
- The "For retailers" page explains the feed format. Shops open a public GitHub request with their feed address.
- To add one: open `sources.json`, find "Retailer feeds", add `{"retailer": "Shop name", "url": "https://shop.co.uk/feed.csv"}` inside `shops`, and set `"enabled": true`. Only links on the shop's own website are accepted, and each shop is capped at 30 products per category.
- eBay UK (optional, untested): create a free account at developer.ebay.com, copy the Client ID and Client Secret into repo secrets `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET`, then set the "eBay UK" source to `"enabled": true`.

## Rules we follow

See `GUIDELINES.md`. `scripts/check_rules.py` enforces the main ones before every publish.

## How the site is built (December 2026)

- `index.html`, `app.css`, `app.js`: the page itself.
- `scripts/fetch_deals.py`: reads the shops and writes `deals.json`.
- `scripts/build_site.py`: tidies listings, reads specs for the filters, matches products across shops, and writes `catalog.json`, one page per model and per matched product, and `sitemap.xml`.
- If a build fails, nothing is published and the live site stays as it was.
