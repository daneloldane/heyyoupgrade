/* Upgrady front end. Reads catalog.json (made by scripts/build_site.py) and draws everything. */
(() => {
"use strict";
const SHOPS = [
    { name: "Direct Computers", url: "https://directcomputers.co.uk", kind: "Specialist", d: "Parts and DCG gaming PCs" },
    { name: "Quzo", url: "https://quzo.co.uk", kind: "Specialist", d: "Components, laptops and PCs" },
    { name: "Joybuy UK", url: "https://www.joybuy.co.uk", kind: "Big retailer", d: "Gaming PCs and graphics cards" },
    { name: "EE", url: "https://ee.co.uk/gaming/pc-and-laptop-gaming", kind: "Big retailer", d: "Gaming PCs" },
    { name: "Overclockers UK", url: "https://www.overclockers.co.uk", kind: "Specialist", d: "Next-day option on pre-builts before 4pm" },
    { name: "Scan (3XS)", url: "https://www.scan.co.uk", kind: "Specialist", d: "3XS systems built in the UK, 3-year warranty" },
    { name: "CCL Computers", url: "https://www.cclonline.com", kind: "Specialist", d: "Stocks Chillblast, collect and return warranty" },
    { name: "Box.co.uk", url: "https://www.box.co.uk", kind: "Specialist", d: "Fast dispatch on stocked parts" },
    { name: "Ebuyer", url: "https://www.ebuyer.com", kind: "Big retailer", d: "Wide range of systems and components" },
    { name: "PC Specialist", url: "https://www.pcspecialist.co.uk", kind: "Builder", d: "Custom configured, built to order" },
    { name: "Chillblast", url: "https://www.chillblast.com", kind: "Builder", d: "UK builder, also sold through CCL" },
    { name: "AWD-IT", url: "https://www.awd-it.co.uk", kind: "Independent", d: "Value pre-builts, popular on UK forums" },
    { name: "Novatech", url: "https://www.novatech.co.uk", kind: "Specialist", d: "Pre-builts, finance on larger orders" },
    { name: "Aria PC", url: "https://www.aria.co.uk", kind: "Specialist", d: "Manchester based, parts and bundles" },
    { name: "CyberPowerPC UK", url: "https://www.cyberpowersystem.co.uk", kind: "Builder", d: "UK arm of a large US builder" },
    { name: "Mesh Computers", url: "https://www.meshcomputers.com", kind: "Builder", d: "UK builder, configurable systems" },
    { name: "Currys", url: "https://www.currys.co.uk", kind: "High street", d: "Collect in store or home delivery" },
    { name: "Argos", url: "https://www.argos.co.uk", kind: "High street", d: "Same-day collection in many stores" },
    { name: "Amazon UK", url: "https://www.amazon.co.uk", kind: "Marketplace", d: "Check the seller, not just the listing" },
    { name: "Laptops Direct", url: "https://www.laptopsdirect.co.uk", kind: "Big retailer", d: "Systems and monitors, finance available" },
    { name: "AO.com", url: "https://ao.com", kind: "Big retailer", d: "UK electricals retailer, sells gaming PCs and laptops" },
    { name: "Very", url: "https://www.very.co.uk", kind: "Big retailer", d: "Online department store, sells gaming PCs and laptops" },
    { name: "John Lewis", url: "https://www.johnlewis.com", kind: "High street", d: "Department store, sells desktops and laptops" },
    { name: "Costco UK", url: "https://www.costco.co.uk", kind: "High street", d: "Members-only warehouse, sells desktops online" },
    { name: "eBay UK", url: "https://www.ebay.co.uk", kind: "Marketplace", d: "Check the seller's rating and returns" },
    { name: "IT-Supplies", url: "https://www.it-supplies.co.uk", kind: "Specialist", d: "Online tech retailer: components, desktops and peripherals" },
    { name: "PCHUB", url: "https://www.pchub.uk", kind: "Specialist", d: "Online retailer of PC components and systems" },
    { name: "GamingKit", url: "https://www.gamingkit.co.uk", kind: "Builder", d: "Gaming PCs and gaming gear" },
    { name: "Stormforce Gaming", url: "https://www.stormforcegaming.co.uk", kind: "Builder", d: "UK builder of custom gaming PCs" },
    { name: "Palicomp", url: "https://www.palicomp.co.uk", kind: "Builder", d: "UK builder of gaming PCs" },
    { name: "Fierce PC", url: "https://fiercepc.co.uk", kind: "Builder", d: "UK builder, pre-builts and part bundles" },
    { name: "Wired2Fire", url: "https://wired2fire.co.uk", kind: "Builder", d: "UK builder of custom gaming PCs" },
    { name: "Laptop Outlet", url: "https://www.laptopoutlet.co.uk", kind: "Big retailer", d: "Laptops and desktops, new and refurbished" },
    { name: "ASUS Store", url: "https://www.asus.com/uk/", kind: "Brand store", d: "Official ASUS store: graphics cards, motherboards, ROG PCs" },
    { name: "Acer Store", url: "https://store.acer.com/en-gb/", kind: "Brand store", d: "Official Acer store: Predator and Nitro gaming desktops" },
    { name: "Dell and Alienware", url: "https://www.dell.com/en-uk", kind: "Brand store", d: "Dell desktops and Alienware gaming PCs" },
    { name: "HP Store", url: "https://www.hp.com/gb-en/shop", kind: "Brand store", d: "Official HP store: OMEN and Victus gaming PCs" },
    { name: "Lenovo", url: "https://www.lenovo.com/gb/en/", kind: "Brand store", d: "Official Lenovo store: Legion gaming PCs" },
    { name: "Inside Tech", url: "https://inside-tech.co.uk", kind: "Builder", d: "UK builder: gaming PCs, parts and bundles" }
  ];

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const gbp = (n) => "£" + (+n).toLocaleString("en-GB", { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });
const nf = (n) => n.toLocaleString("en-GB");
const link = (u) => /^https?:\/\//.test(u || "") ? u : "#";
const plural = (n, w) => nf(n) + " " + (n === 1 ? w : /[^aeiou]y$/.test(w) ? w.slice(0, -1) + "ies" : w + "s");
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
const ago = (ms) => { const m = Math.max(0, Math.round(ms / 6e4)); return m < 1 ? "just now" : m < 60 ? m + " min ago" : m < 1440 ? Math.round(m / 60) + "h ago" : plural(Math.round(m / 1440), "day") + " ago"; };

/* Sections. "f" lists the filters: [spec key, heading, how to order]. "sp" is what a card shows. */
const T = [
  { k: "home", n: "Home" },
  { k: "deals", c: "pc", n: "Gaming PCs", one: "PC", f: [["kind", "Type"], ["chip", "Graphics card"], ["maker", "Processor brand"], ["cpu", "Processor"], ["ram", "Memory", "num"], ["storage", "Storage", "size"]], sp: ["cpu", "chip", "ram", "storage"], quick: "chip" },
  { k: "gpu", c: "gpu", n: "Graphics cards", one: "graphics card", f: [["chip", "Model"], ["maker", "Chip maker"], ["vram", "Video memory", "num"], ["brand", "Brand"], ["type", "Use"], ["colour", "Colour"]], sp: ["chip", "vram"], quick: "chip" },
  { k: "cpu", c: "cpu", n: "CPUs", one: "CPU", f: [["brand", "Brand"], ["range", "Range", "az"], ["socket", "Socket"], ["model", "Model"], ["pack", "Packaging"], ["cond", "Condition"]], sp: ["model", "socket", "pack", "cond"], quick: "range" },
  { k: "memory", c: "memory", n: "Memory", one: "memory kit", f: [["ddr", "Type", "az"], ["size", "Total size", "num"], ["speed", "Speed", "num"], ["kit", "Sticks", "az"], ["brand", "Brand"], ["rgb", "Lighting"], ["colour", "Colour"], ["use", "Made for"]], sp: ["size", "ddr", "speed", "kit"], quick: "size" },
  { k: "storage", c: "storage", n: "Storage", one: "drive", f: [["type", "Type"], ["size", "Size", "size"], ["gen", "Speed", "az"], ["brand", "Brand"], ["form", "Shape"], ["use", "Made for"]], sp: ["size", "type", "gen"], quick: "size" },
  { k: "motherboard", c: "motherboard", n: "Motherboards", one: "motherboard", f: [["socket", "CPU socket"], ["chipset", "Chipset"], ["form", "Size"], ["ddr", "Memory type", "az"], ["wifi", "Wi-Fi"], ["brand", "Brand"]], sp: ["socket", "form", "ddr", "wifi"], quick: "socket" },
  { k: "psu", c: "psu", n: "Power supplies", one: "power supply", f: [["watt", "Wattage", "num"], ["rating", "80 Plus rating"], ["modular", "Cables"], ["form", "Size"], ["brand", "Brand"], ["colour", "Colour"]], sp: ["watt", "rating", "modular", "form"], quick: "watt" },
  { k: "case", c: "case", n: "Cases", one: "case", f: [["form", "Size"], ["colour", "Colour"], ["side", "Panels"], ["brand", "Brand"]], sp: ["form", "colour", "side"], quick: "form" },
  { k: "cooling", c: "cooling", n: "Cooling", one: "cooler", f: [["type", "Type"], ["size", "Fan or radiator size", "num"], ["brand", "Brand"], ["colour", "Colour"]], sp: ["type", "size", "colour"], quick: "type" }
];
const byK = Object.fromEntries(T.map((t) => [t.k, t])), byC = Object.fromEntries(T.filter((t) => t.c).map((t) => [t.c, t]));
const LABEL = {}; T.forEach((t) => (t.f || []).forEach(([k, l]) => { LABEL[t.c + k] = l; }));
const SAME_LIST = { PCHUB: "IT-Supplies" };   /* identical price lists: count as one source */
const src = (r) => SAME_LIST[r] || r;

let ALL = [], byId = {}, META = null, PROD = {}, stamp = "";
const S = { tab: "home", sel: {}, shops: [], min: null, max: null, stock: false, sort: "", q: "", limit: 48, ids: null };
let view = store.get("upgrady-view", "grid"), pins = store.get("heyyoupgrade-pins", []), paid = store.get("upgrady-added", {}), cmp = [], openFac = {}, full = {};
if (!Array.isArray(pins)) pins = [];

/* ------------------------------------------------ data */
function ingest(data) {
  META = data; ALL = data.deals || []; byId = {}; PROD = {};
  const raws = {};
  for (const d of ALL) {
    d.f = d.f || {}; d.ip = d.ip ?? d.p; d.tot = d.p + (d.df || 0);   /* p already includes a known delivery charge; df is the lowest likely one */ byId[d.id] = d;
    d.hay = [d.n, d.r, byC[d.c].n, ...Object.values(d.f)].join(" ").toLowerCase(); d.hay2 = d.hay.replace(/[\s-]+/g, "");
    if (d.pf) { d.raw = d.pf / d.tot; (raws[d.c] = raws[d.c] || []).push(d.raw); }
    const key = d.g || d.id; (PROD[key] = PROD[key] || []).push(d);
  }
  /* 95th percentile, so one oddly priced listing cannot squash every other score */
  for (const c in raws) { raws[c].sort((a, b) => a - b); raws[c] = raws[c][Math.floor((raws[c].length - 1) * .95)]; }
  for (const d of ALL) if (d.raw) d.vs = Math.min(100, Math.round(100 * d.raw / raws[d.c]));
}
const usable = (d) => d.s !== "out" && Date.now() - Date.parse(d.v || d.ts || 0) < 48 * 36e5;
/* One card per product: the cheapest listing leads, the other shops sit behind it. */
function products(list) {
  const m = new Map();
  for (const d of list) { const k = d.g || d.id; m.has(k) ? m.get(k).push(d) : m.set(k, [d]); }
  return [...m.values()].map((xs) => {
    xs.sort((a, b) => (a.s === "out") - (b.s === "out") || a.tot - b.tot);
    const lead = xs[0], every = (PROD[lead.g || lead.id] || xs).filter(usable).sort((a, b) => a.tot - b.tot);
    const next = every.find((x) => src(x.r) !== src(every[0].r)), ns = new Set(every.map((x) => src(x.r))).size;
    const best = every[0] || lead;
    return { d: lead, all: every.length ? every : xs, ns, best, gap: next ? next.tot - best.tot : 0, pct: next ? Math.round((next.tot - best.tot) / next.tot * 100) : 0,
      pop: Math.min(...every.map((x) => x.rk || 400), 400) - 30 * (ns - 1) + (lead.s === "in" ? 0 : 60) + (lead.im ? 0 : 80) + (/^Spare/.test(lead.f.use) ? 500 : 0) };
  });
}
const isDrop = (d) => d.dr && d.pp - d.ip >= 1 && (d.pp - d.ip) / d.pp >= .01 && Date.now() - Date.parse(d.dr) < 48 * 36e5;

/* ------------------------------------------------ address bar: every filter is a shareable link */
function parse() {
  let h = decodeURIComponent((location.hash || "").slice(1).replace(/\+/g, "%20"));
  let item = null; const ti = h.lastIndexOf("~"); if (ti >= 0) { item = h.slice(ti + 1); h = h.slice(0, ti); }
  const [t, qs = ""] = h.split("?");
  let tab = t || "home"; if (tab === "basket") tab = "build";
  if (!byK[tab] && !["search", "build", "about", "retailers"].includes(tab)) tab = "home";
  Object.assign(S, { tab, sel: {}, shops: [], min: null, max: null, stock: false, sort: "", q: "", ids: null, kit: null });
  for (const part of qs.split("&")) {
    const i = part.indexOf("="); if (i < 0) continue; const k = part.slice(0, i), v = part.slice(i + 1); if (!v) continue;
    if (k === "min" || k === "max") S[k] = parseFloat(v) || null; else if (k === "stock") S.stock = true; else if (k === "sort") S.sort = v; else if (k === "q") S.q = v;
    else if (k === "shop") S.shops = v.split("|"); else if (k === "ids") S.ids = v.split(","); else if (k === "kit") S.kit = v; else S.sel[k] = v.split("|");
  }
  return item;
}
function hashOf() {
  const q = []; const e = (v) => encodeURIComponent(v).replace(/%20/g, "+").replace(/%7C/g, "|");
  if (S.kit) q.push("kit=" + S.kit); else if (S.ids) q.push("ids=" + S.ids.join(","));
  if (S.q && S.tab === "search") q.push("q=" + e(S.q));
  for (const k in S.sel) if (S.sel[k].length) q.push(k + "=" + e(S.sel[k].join("|")));
  if (S.shops.length) q.push("shop=" + e(S.shops.join("|")));
  if (S.min) q.push("min=" + S.min); if (S.max) q.push("max=" + S.max); if (S.stock) q.push("stock=1"); if (S.sort) q.push("sort=" + S.sort);
  return "#" + S.tab + (q.length ? "?" + q.join("&") : "");
}
let lastRoute = null;
function sync() { history.replaceState(null, "", hashOf()); lastRoute = hashOf(); S.limit = 48; draw(); }
function route() {
  const item = parse(), h = hashOf(); 
  if (h !== lastRoute) { lastRoute = h; S.limit = 48; if (S.tab !== "search") $("q").value = ""; else if (document.activeElement !== $("q")) $("q").value = S.q; draw(); window.scrollTo(0, 0); }
  if (item && byId[item]) showItem(item); else if ($("dlg").open && $("dlg").dataset.kind === "item") $("dlg").close();
}
function openItem(id) { history.pushState(null, "", (lastRoute || "#home") + "~" + id); showItem(id); }

/* ------------------------------------------------ filtering */
function pool() {
  if (S.tab === "search") {
    const w = S.q.toLowerCase().trim().split(/\s+/).filter(Boolean); if (!w.length) return [];
    return ALL.filter((d) => w.every((x) => d.hay.includes(x) || (x.length > 3 && d.hay2.includes(x.replace(/-/g, "")))));
  }
  return ALL.filter((d) => d.c === byK[S.tab].c);
}
function pass(d, skip) {
  if (skip !== "price" && ((S.min && d.p < S.min) || (S.max && d.p > S.max))) return false;
  if (S.stock && d.s !== "in" && d.s !== "low") return false;
  if (skip !== "shop" && S.shops.length && !S.shops.includes(d.r)) return false;
  for (const k in S.sel) if (k !== skip && S.sel[k].length && !S.sel[k].includes(k === "sec" ? byC[d.c].n : d.f[k])) return false;
  return true;
}
const SORTS = { pop: "Featured", low: "Price: low to high", high: "Price: high to low", gap: "Biggest gap between shops", value: "Best performance per £", tb: "Cheapest per TB", drop: "Recent price drops", new: "Newest listings" };
function sorted(ps) {
  const s = S.sort || "pop", by = { pop: (a, b) => a.pop - b.pop || a.d.tot - b.d.tot, low: (a, b) => a.d.tot - b.d.tot, high: (a, b) => b.d.tot - a.d.tot, gap: (a, b) => b.gap - a.gap || a.pop - b.pop,
    value: (a, b) => (b.d.vs || 0) - (a.d.vs || 0), tb: (a, b) => (a.d.tb || 1e9) - (b.d.tb || 1e9), drop: (a, b) => isDrop(b.d) - isDrop(a.d) || a.pop - b.pop, new: (a, b) => String(b.d.t0 || "").localeCompare(a.d.t0 || "") || a.pop - b.pop }[s];
  return ps.sort(by || ((a, b) => a.pop - b.pop));
}
function counts(list, key, get) { const c = {}; for (const d of list) { const v = get(d); if (v && pass(d, key)) c[v] = (c[v] || 0) + 1; } return c; }
const sizeOf = (v) => parseFloat(v) * (/TB/.test(v) ? 1000 : 1);
function ordered(c, how) {
  const k = Object.keys(c);
  return how === "num" || how === "size" ? k.sort((a, b) => sizeOf(a) - sizeOf(b)) : how === "az" ? k.sort((a, b) => a.localeCompare(b, "en", { numeric: true })) : k.sort((a, b) => c[b] - c[a] || a.localeCompare(b));
}
function facet(list, key, head, how, get, chosen) {
  const c = counts(list, key, get); chosen.forEach((v) => { c[v] = c[v] || 0; });
  let opts = ordered(c, how); if (opts.length < 2 && !chosen.length) return "";
  const cut = 8, long = opts.length > cut + 2 && !full[key];
  if (long) { const top = new Set([...ordered(c).slice(0, cut), ...chosen]); opts = opts.filter((o) => top.has(o)); }
  const open = openFac[S.tab + key] ?? (chosen.length > 0 || facet.n < 4); facet.n++;
  return `<details class="fac" data-fac="${esc(key)}"${open ? " open" : ""}><summary>${esc(head)}</summary><div class="opts">` + opts.map((o) =>
    `<label class="opt"><input type="checkbox" data-f="${esc(key)}" value="${esc(o)}"${chosen.includes(o) ? " checked" : ""}>${esc(o)}<span class="num">${nf(c[o])}</span></label>`).join("") +
    (long ? `<button type="button" class="linkbtn" data-full="${esc(key)}">Show all ${Object.keys(c).length}</button>` : "") + "</div></details>";
}
function rail(list) {
  facet.n = 0;
  const t = byK[S.tab], fs = t ? t.f.map(([k, l, how]) => [k, l, how, (d) => d.f[k]]) : [["sec", "Section", "", (d) => byC[d.c].n]];
  const first = fs.slice(0, 3).map((f) => facet(list, f[0], f[1], f[2], f[3], S.sel[f[0]] || [])).join(""), rest = fs.slice(3).map((f) => facet(list, f[0], f[1], f[2], f[3], S.sel[f[0]] || [])).join("");
  return `<div class="rail-head"><span>Filters</span><button type="button" class="x" data-rail aria-label="Close filters">&times;</button></div>
    <div class="fac" style="border:0;padding-bottom:12px"><div style="font:700 15px var(--display);padding:4px 2px 9px">Price</div><div class="pr"><input id="pmin" type="number" min="0" inputmode="numeric" placeholder="£ min" aria-label="Lowest price" value="${S.min || ""}"><span>to</span><input id="pmax" type="number" min="0" inputmode="numeric" placeholder="£ max" aria-label="Highest price" value="${S.max || ""}"></div>
    <label class="opt" style="margin-top:8px"><input type="checkbox" id="stock"${S.stock ? " checked" : ""}>In stock only</label></div>` + first + rest + facet(list, "shop", "Shop", "", (d) => d.r, S.shops) +
    `<div class="rail-foot"><button type="button" class="btn" data-rail>Show ${plural(products(list.filter((d) => pass(d))).length, "product")}</button></div>`;
}

/* ------------------------------------------------ cards */
const PIN = '<svg viewBox="0 0 32 32" aria-hidden="true"><path class="stem" d="M16 8 C16 5.5 17 4.5 19 4"/><path class="body" d="M16 8 C10 5.5 3.5 9 3.5 17 C3.5 24 9 28 16 28 C23 28 28.5 24 28.5 17 C28.5 9 22 5.5 16 8 Z"/><path class="face" d="M9 14 L13 14 L11 18 Z M19 14 L23 14 L21 18 Z M10 22 L12.5 21 L14.5 23 L17.5 23 L19.5 21 L22 22 C21 25 11 25 10 22 Z"/></svg>';
const pinned = (d) => pins.includes(d.id);
const pinBtn = (d) => `<button type="button" class="pin" data-pin="${esc(d.id)}" aria-pressed="${pinned(d)}" aria-label="${pinned(d) ? "Remove from" : "Add to"} my build" title="${pinned(d) ? "Remove from" : "Add to"} my build">${PIN}</button>`;
const img = (d) => d.im && /^https?:/.test(d.im) ? `<img src="${esc(d.im)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.outerHTML='<span class=none>No picture</span>'">` : '<span class="none">No picture</span>';
const stockTxt = (d) => ({ in: '<span class="st-in">In stock</span>', low: '<span class="st-warn">Low stock</span>', preorder: '<span class="st-warn">Made to order</span>', out: '<span class="st-warn">Out of stock</span>' }[d.s] || "Check stock");
const specLine = (d) => [...byC[d.c].sp.map((k) => d.f[k]), d.tb && parseFloat(d.f.size) && /TB/.test(d.f.size) ? gbp(Math.round(d.tb)) + " per TB" : ""].filter(Boolean).join(" · ");
const AD = '<i class="ad" title="Commission link">Ad</i>';
const rel = (d) => d.ad ? "sponsored noopener" : "noopener";
const buy = (d, txt, cls) => `<a class="btn ${cls || ""}" href="${esc(link(d.u))}" target="_blank" rel="${rel(d)}">${d.ad ? AD : ""}${txt || "View at " + esc(d.r)}</a>`;
const adNote = (more) => ALL.some((d) => d.ad) ? `<p class="fine adnote">Links marked ${AD} can earn us commission if you buy, at no extra cost to you. Commission never changes prices or the order. ${more || ""}<a href="#about">More</a></p>` : more ? `<p class="fine adnote">${more}Shop links earn us nothing. <a href="#about">More</a></p>` : "";
const dl = (d) => d.del === 0 ? "Free delivery" : d.del ? `Includes ${gbp(d.del)} delivery` : d.df ? `+ delivery from ${gbp(d.df)}` : "+ delivery, shown at the shop";
/* Several items: delivery is charged once per shop. */
function basket(items) {
  const by = {}; items.forEach((d) => { (by[d.r] = by[d.r] || []).push(d); }); let parts = 0, ship = 0, exact = true; const lines = [];
  for (const r in by) { const a = by[r].reduce((t, d) => t + d.ip, 0), u = (META.delivery || {})[r] || {}, heavy = by[r].some((d) => d.c === "case" || d.c === "pc"); parts += a;
    const free = u.free_over && a >= u.free_over, fee = free ? 0 : u.fee, low = heavy ? u.heavy || u.from : u.from;
    if (fee === undefined) { exact = false; ship += low || 0; lines.push([r, low ? "from " + gbp(low) : "shown at checkout"]); } else { ship += fee; lines.push([r, fee ? gbp(fee) : "free"]); } }
  return { parts, ship, total: parts + ship, exact, lines };
}
function card(p) {
  const d = p.d, cheapest = p.best.id === d.id, others = p.all.filter((x) => x.r !== d.r), shops = [...new Set(others.map((x) => x.r))];
  const stale = Date.now() - Date.parse(d.v || d.ts || 0) > 24 * 36e5;
  const flag = p.ns > 1 && p.gap >= (d.del == null && !d.df ? 12 : 5) && p.pct >= 3 && cheapest ? `${gbp(Math.round(p.gap))} cheaper` : isDrop(d) ? `Down ${gbp(Math.round(d.pp - d.ip))}` : "";
  let more = "";
  if (p.ns > 1) more = `<button type="button" class="others" data-item="${esc(d.id)}">${cheapest ? "Compare " + p.ns + " shops" : "From " + gbp(p.best.p) + " at " + esc(p.best.r)}</button>`;
  else if (shops.length) more = `<button type="button" class="others" data-item="${esc(d.id)}">Also at ${esc(shops.join(", "))}</button>`;
  return `<article class="card"><button type="button" class="pic" data-item="${esc(d.id)}" tabindex="-1" aria-hidden="true">${img(d)}</button>${flag ? `<span class="flag">${flag}</span>` : ""}${pinBtn(d)}
    <div class="cbody"><button type="button" class="tt" data-item="${esc(d.id)}">${esc(d.n)}</button><div class="sp">${esc(specLine(d))}${d.vs >= 75 ? ` · <span title="Rough performance per pound compared with the rest of this section">Value ${d.vs}/100</span>` : ""}</div>
    <div class="money"><div class="price">${gbp(d.p)}${d.was > d.p ? `<s>${gbp(d.was)}</s>` : ""}</div><div class="dl1">${dl(d)}</div><div class="at">${esc(d.r)} · ${stockTxt(d)}${stale ? ` · <span class="st-warn">checked ${ago(Date.now() - Date.parse(d.v || d.ts))}</span>` : ""}</div>
    <div class="acts">${buy(d, "View deal")}<label class="cmp"><input type="checkbox" data-cmp="${esc(d.id)}"${cmp.includes(d.id) ? " checked" : ""}>Compare</label></div></div>${more}</div></article>`;
}

/* ------------------------------------------------ pages */
function liveLine() {
  const t = Math.max(0, ...(META.sources || []).map((s) => Date.parse(s.checked || 0) || 0), Date.parse(META.updated) || 0), lag = Date.now() - t;
  return `<div class="live${lag > 3 * 36e5 ? " warn" : ""}"><i></i>${lag > 3 * 36e5 ? "Updates are running behind. Last" : "Prices last"} checked ${ago(lag)}</div>`;
}
function home() {
  const shops = new Set(ALL.map((d) => d.r)), P = products(ALL.filter(usable));
  const cats = T.filter((t) => t.c).map((t) => {
    const xs = P.filter((p) => p.d.c === t.c); if (!xs.length) return ""; const pic = xs.filter((p) => p.d.im).sort((a, b) => a.pop - b.pop)[0];
    return `<a class="cat" href="#${t.k}"><div class="ph">${pic ? img(pic.d) : ""}</div><b>${t.n}</b><span>${nf(xs.length)} from ${gbp(Math.min(...xs.map((p) => p.d.p)))}</span></a>`;
  }).join("");
  const gaps = P.filter((p) => p.ns > 1 && p.gap >= 10 && p.pct >= 5 && p.pct <= 40).sort((a, b) => b.pct * Math.sqrt(b.gap) - a.pct * Math.sqrt(a.gap))
    .filter(((seen) => (p) => { const m = p.d.f.chip || p.d.f.model || p.d.id; if (seen[m] || (seen[p.d.c] || 0) >= 3) return false; seen[m] = 1; seen[p.d.c] = (seen[p.d.c] || 0) + 1; return true; })({})).slice(0, 8);   /* a mix, not eight versions of one card */
  const drops = P.filter((p) => isDrop(p.d) && (p.d.pp - p.d.ip) / p.d.pp >= .02).sort((a, b) => (b.d.pp - b.d.ip) / b.d.pp - (a.d.pp - a.d.ip) / a.d.pp).slice(0, 8);
  const ladder = (c, key, want) => want.map((m) => {
    const xs = ALL.filter((d) => d.c === c && usable(d) && d.f[key] === m && d.s !== "preorder" && !d.f.pack && !d.f.cond).sort((a, b) => a.tot - b.tot); if (!xs.length) return "";
    return `<tr><td><a href="#${c}?${key}=${encodeURIComponent(m).replace(/%20/g, "+")}&sort=low"><b>${esc(m)}</b><span class="num">${gbp(xs[0].p)}</span><small>${esc(xs[0].r)}</small><small>${plural(xs.length, "listing")}</small></a></td></tr>`;
  }).join("");
  const G = ladder("gpu", "chip", ["RTX 5050", "RTX 5060", "RX 9060 XT", "RTX 5060 Ti", "RX 9070 GRE", "RX 9070", "RTX 5070", "RX 9070 XT", "RTX 5070 Ti", "RTX 5080", "RTX 5090"]);
  const C = ladder("cpu", "model", ["Ryzen 5 5600", "Core i5 14400F", "Ryzen 5 7500F", "Ryzen 5 9600X", "Ryzen 7 9700X", "Core Ultra 7 265KF", "Ryzen 7 7800X3D", "Ryzen 7 9800X3D", "Ryzen 7 9850X3D", "Core Ultra 7 270K Plus", "Ryzen 9 9950X3D"]);
  const pcs = P.filter((p) => p.d.c === "pc" && p.d.f.kind !== "Parts bundle");
  const bud = [800, 1000, 1500, 2000, 3000].map((m) => { const n = pcs.filter((p) => p.d.p <= m).length; return n ? `<a href="#deals?kind=Pre-built+PC&max=${m}&sort=value">Under ${gbp(m)}<small>${plural(n, "PC")}</small></a>` : ""; }).join("");
  const live = [...shops].sort((a, b) => a.localeCompare(b)).map((r) => { const i = SHOPS.find((s) => s.name === r) || {}; return `<div class="shop">${i.url ? `<a href="${esc(i.url)}" target="_blank" rel="noopener">${esc(r)}</a>` : `<b>${esc(r)}</b>`}<p>${plural(ALL.filter((d) => d.r === r).length, "listing")}</p></div>`; }).join("");
  const soon = SHOPS.filter((s) => !shops.has(s.name)).map((s) => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>`).join(", ");
  return `<section class="hero"><h1>Compare UK prices on PC parts and gaming PCs</h1><p>${nf(ALL.length)} live listings from ${shops.size} UK shops, matched up so you can see which of them is cheapest and whether your build fits together.</p></section>${liveLine()}${adNote()}
  <section class="sec" style="margin-top:20px"><div class="cats">${cats}</div></section>
  ${gaps.length ? `<section class="sec"><header><div><h2>Same product, much cheaper at one shop</h2><p>Exact matches at two or more of the shops we track, compared with delivery.</p></div></header><div class="grid four">${gaps.map(card).join("")}</div></section>` : ""}
  <section class="sec two"><div class="panel"><h2>Cheapest graphics card by model</h2><table class="ladder"><tbody>${G}</tbody></table></div><div class="panel"><h2>Cheapest processor by model</h2><table class="ladder"><tbody>${C}</tbody></table></div></section>
  ${(META.builds || []).length ? `<section class="sec"><header><div><h2>Ready-made builds for your budget</h2><p>Compatible parts, in stock, picked from today's prices. Totals include delivery, not Windows.</p></div></header><div class="kits">${META.builds.map(kitCard).join("")}</div></section>` : ""}
  ${bud ? `<section class="sec"><header><div><h2>Pre-built gaming PCs by budget</h2><p>Sorted by rough performance per pound.</p></div></header><div class="budget">${bud}</div></section>` : ""}
  ${drops.length ? `<section class="sec"><header><div><h2>Price drops in the last two days</h2><p>Compared with the price we recorded before.</p></div></header><div class="grid four">${drops.map(card).join("")}</div></section>` : ""}
  <section class="sec"><header><div><h2>Shops with live prices</h2></div></header><div class="shops">${live}</div><p class="fine">We do not have live prices from these shops yet, so check them yourself: ${soon}.</p>
  <details class="src"><summary>Status of each price source</summary><ul>${(META.sources || []).filter((s) => !s.skipped).map((s) => `<li><b>${esc(s.name)}</b>: ${s.ok ? "working" : "not working"}. ${esc(s.note || s.error || "")}</li>`).join("")}</ul></details></section>`;
}
function listing() {
  const list = pool(), hit = list.filter((d) => pass(d)), ps = sorted(products(hit)), t = byK[S.tab], one = t ? t.one : "result";
  const hasV = t && ["pc", "gpu", "cpu"].includes(t.c);
  let quick = "";
  if (t && t.quick) {
    const k = t.quick, c = counts(list, k, (d) => d.f[k]), how = (t.f.find((f) => f[0] === k) || [])[2], top = new Set(ordered(c).slice(0, 9)), on = S.sel[k] || [];
    quick = `<div class="quick">${ordered(c, how).filter((v) => top.has(v)).map((v) => `<button type="button" class="qk" data-q="${esc(k)}" data-v="${esc(v)}" aria-pressed="${on.includes(v)}">${esc(v)} <small class="num">${nf(c[v])}</small></button>`).join("")}</div>`;
  }
  const act = []; for (const k in S.sel) S.sel[k].forEach((v) => act.push([k, v, v])); S.shops.forEach((v) => act.push(["shop", v, v]));
  if (S.min) act.push(["min", "", "From " + gbp(S.min)]); if (S.max) act.push(["max", "", "Up to " + gbp(S.max)]); if (S.stock) act.push(["stock", "", "In stock"]);
  const shown = ps.slice(0, S.limit), left = ps.length - shown.length;
  return `<div class="lhead"><div><h1>${S.tab === "search" ? `Results for “${esc(S.q)}”` : t.n}</h1><p>${plural(ps.length, S.tab === "search" ? "product" : one)}${hit.length > ps.length ? ` across ${plural(hit.length, "listing")}` : ""}, ${plural(new Set(hit.map((d) => d.r)).size, "shop")}</p></div>${liveLine()}</div>${adNote("Prices are for UK mainland. ")}
  <div class="cols"><aside class="rail${rail.open ? " open" : ""}" id="rail" aria-label="Filters">${rail(list)}</aside><section aria-label="Products">${quick}
  <div class="bar"><button type="button" class="fbtn" data-rail>Filters${act.length ? " (" + act.length + ")" : ""}</button><span class="count"></span><label><span class="sr">Sort by</span><select id="sort">${Object.entries(SORTS).filter(([k]) => (k !== "value" || hasV) && (k !== "tb" || S.tab === "storage")).map(([k, l]) => `<option value="${k}"${(S.sort || "pop") === k ? " selected" : ""}>${l}</option>`).join("")}</select></label>
  <div class="seg" role="group" aria-label="Layout"><button type="button" data-view="grid" aria-pressed="${view === "grid"}" aria-label="Grid"><svg viewBox="0 0 18 18"><path d="M1 1h7v7H1zM10 1h7v7h-7zM1 10h7v7H1zM10 10h7v7h-7z"/></svg></button><button type="button" data-view="list" aria-pressed="${view === "list"}" aria-label="List"><svg viewBox="0 0 18 18"><path d="M1 2h16v3H1zM1 7.5h16v3H1zM1 13h16v3H1z"/></svg></button></div></div>
  ${act.length ? `<div class="active">${act.map(([k, v, l]) => `<button type="button" data-rm="${esc(k)}" data-v="${esc(v)}" aria-label="Remove filter ${esc(l)}">${esc(l)}</button>`).join("")}<button type="button" class="clear" data-clear>Clear all</button></div>` : ""}
  ${ps.length ? `<div class="${view === "list" ? "list" : "grid"}">${shown.map(card).join("")}</div>` : `<div class="empty">Nothing matches. ${act.length ? 'Remove a filter or <button type="button" class="linkbtn" data-clear>clear them all</button>.' : "Try a shorter search, such as a model number."}</div>`}
  ${left > 0 ? `<button type="button" class="btn alt more" data-more>Show ${Math.min(48, left)} more of ${nf(left)}</button>` : ""}</section></div>`;
}

/* ------------------------------------------------ build and fit check */
function fit(items) {
  const g = (c) => items.filter((d) => d.c === c), out = [], [cpu] = g("cpu"), [mb] = g("motherboard"), [ram] = g("memory"), [gpu] = g("gpu"), [psu] = g("psu"), [cs] = g("case");
  const add = (k, t) => out.push([k, t]);
  if (cpu && mb) cpu.f.socket && mb.f.socket ? cpu.f.socket === mb.f.socket ? add("ok", `CPU and motherboard both use ${cpu.f.socket}`) : add("no", `The CPU needs ${cpu.f.socket} but the motherboard is ${mb.f.socket}`) : add("q", "Check the CPU and motherboard sockets match");
  if (ram && mb) ram.f.ddr && mb.f.ddr ? ram.f.ddr === mb.f.ddr ? add("ok", `Memory and motherboard are both ${ram.f.ddr}`) : add("no", `The memory is ${ram.f.ddr} but the motherboard takes ${mb.f.ddr}`) : add("q", "Check whether the motherboard takes DDR4 or DDR5");
  if (gpu && psu) { const need = (META.psu || {})[gpu.f.chip], w = parseInt(psu.f.watt); need && w ? w >= need ? add("ok", `${w} W covers the ${need} W usually advised for an ${gpu.f.chip}`) : add("no", `An ${gpu.f.chip} usually needs about ${need} W and this power supply is ${w} W`) : add("q", "Check the graphics card's advised wattage"); }
  if (mb && cs) { const o = { "Mini-ITX": 1, "Micro-ATX": 2, ATX: 3, "Mid tower": 3, "E-ATX": 4, "Full tower": 4 }, a = o[mb.f.form], b = o[cs.f.form]; a && b ? a <= b ? add("ok", `The ${mb.f.form} board should fit this case`) : add("no", `The ${mb.f.form} board may be too big for a ${cs.f.form} case`) : add("q", "Check the case takes this motherboard size"); }
  if (cpu && cpu.f.pack) add("q", "This CPU is a tray version, with no cooler or retail box");
  return out;
}
const kitCard = (b) => { const d = byId[b.ids[3]]; return `<a class="kit" href="#build?kit=${b.k}"><div class="ph">${d ? img(d) : ""}</div><div><b>${gbp(+b.k)} build</b><span>${esc(b.gpu)}, ${esc(b.cpu)}</span><span>${esc(b.ram)}, ${esc(b.ssd)} SSD</span><strong class="num">${b.x ? "" : "From "}${gbp(b.t)}</strong><small>${b.pre ? `Cheapest ready-built with this card: ${gbp(b.pre.p)}` : `Parts from ${plural(b.shops, "shop")}`}</small></div></a>`; };
function build() {
  const kit = S.kit && (META.builds || []).find((b) => b.k === S.kit); if (kit) S.ids = kit.ids;
  const shared = S.ids, items = (shared || pins).map((i) => byId[i]).filter(Boolean), gone = (shared || pins).length - items.length;
  const order = ["cpu", "motherboard", "memory", "gpu", "storage", "psu", "case", "cooling", "pc"];
  const slots = order.map((c) => {
    const xs = items.filter((d) => d.c === c), t = byC[c];
    if (!xs.length) return c === "pc" ? "" : `<div class="slot none"><b>${t.n}</b><span>Nothing chosen</span><a href="#${t.k}${suggest(c, items)}">Choose</a></div>`;
    return xs.map((d) => {
      const was = paid[d.id], diff = was ? +(d.p - was).toFixed(2) : 0, best = (PROD[d.g || d.id] || []).filter(usable).sort((a, b) => a.tot - b.tot)[0];
      return `<div class="slot"><b>${t.n}</b><div class="im">${img(d)}</div><div><button type="button" class="tt" data-item="${esc(d.id)}">${esc(d.n)}</button><div class="sp">${esc(d.r)} · ${stockTxt(d)}${diff ? ` · <span class="${diff < 0 ? "st-in" : "st-warn"}">${gbp(Math.abs(diff))} ${diff < 0 ? "cheaper" : "dearer"} since you added it</span>` : ""}</div>${best && best.tot < d.tot - .5 && !shared ? `<button type="button" class="linkbtn" data-swap="${esc(d.id)}" data-to="${esc(best.id)}">Switch to ${esc(best.r)} and save ${gbp(+(d.tot - best.tot).toFixed(2))}</button>` : ""}</div>
      <div class="r"><div class="num">${gbp(d.ip)}</div><a href="${esc(link(d.u))}" target="_blank" rel="${rel(d)}">${d.ad ? AD : ""}View</a>${shared ? "" : `<br><button type="button" class="linkbtn" data-pin="${esc(d.id)}">Remove</button>`}</div></div>`;
    }).join("");
  }).join("");
  const checks = fit(items), bk = basket(items), notif = "Notification" in window, on = notif && Notification.permission === "granted" && store.get("upgrady-notify", false);
  return `<div class="lhead"><div><h1>${kit ? gbp(+kit.k) + " gaming PC build" : shared ? "Shared build" : "My build"}</h1><p>${kit ? `The strongest compatible build we can find for the money today. Copy it, then swap any part.${kit.pre ? ` Cheapest ready-built PC with an ${esc(kit.gpu)}: <button type="button" class="linkbtn" data-item="${esc(kit.pre.id)}">${gbp(kit.pre.p)} at ${esc(kit.pre.r)}</button>` : ""}` : shared ? "Someone sent you this list." : "Saved in this browser. Add parts with the pumpkin button."}</p></div></div>${!shared && !items.length && (META.builds || []).length ? `<h2>Start from a ready-made build</h2><div class="kits">${META.builds.map(kitCard).join("")}</div><h2>Or choose your own parts</h2>` : ""}<div class="build"><div>${slots}</div>
  <aside class="side panel"><div class="fine">Total with UK mainland delivery</div><div class="total num">${bk.exact ? "" : "<small>from</small> "}${gbp(+bk.total.toFixed(2))}</div>${items.length ? `<p class="fine">Parts ${gbp(+bk.parts.toFixed(2))}. Delivery: ${bk.lines.map(([r, t]) => esc(r) + " " + t).join(", ")}.</p>${items.some((d) => d.ad) ? adNote() : ""}` : ""}${gone ? `<p class="fine">${plural(gone, "item")} no longer listed by the shop.</p>` : ""}
  ${checks.length ? `<ul class="chk">${checks.map(([k, t]) => `<li class="${k}">${esc(t)}</li>`).join("")}</ul><p class="fine">Read from product titles. Always check the full specs before you buy.</p>` : '<p class="fine">Add a CPU, motherboard and memory and we will check they fit together.</p>'}
  <div class="dacts">${shared ? '<button type="button" class="btn" data-adopt>Copy to my build</button>' : items.length ? `<button type="button" class="btn" data-share>Copy link to share</button><button type="button" class="btn alt" data-empty>Clear</button>` : ""}</div>
  ${!shared && notif ? `<p style="margin-bottom:0"><label class="opt"><input type="checkbox" id="notify"${on ? " checked" : ""}>Tell me when these drop in price</label><span class="fine">Works while Upgrady is open in a tab.</span></p>` : ""}</aside></div>`;
}
function suggest(c, items) {
  const cpu = items.find((d) => d.c === "cpu"), mb = items.find((d) => d.c === "motherboard"), e = (v) => encodeURIComponent(v).replace(/%20/g, "+");
  const s = (cpu || mb || { f: {} }).f.socket; const m = mb && mb.f.ddr;
  return (c === "cpu" || c === "motherboard") && s ? "?socket=" + e(s) : c === "memory" && m ? "?ddr=" + e(m) : "";
}

/* ------------------------------------------------ product window */
const day = (s) => Date.parse(s + "T00:00:00Z"), sd = (t) => new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
function chart(d) {
  const pts = (d.ph || []).map((x) => ({ t: day(x[0]), p: +x[1] })).filter((x) => x.t).sort((a, b) => a.t - b.t); pts.push({ t: Date.now(), p: d.ip });
  if (pts.length < 2 || pts[pts.length - 1].t - pts[0].t < 864e5) return `<p class="fine">We started tracking this${d.t0 ? " on " + sd(day(d.t0)) : ""}. A chart appears once the price has been recorded on more days.</p>`;
  const W = 700, H = 180, L = 62, R = 12, TT = 16, B = 26, lo = pts.reduce((a, b) => b.p < a.p ? b : a), hi = Math.max(...pts.map((x) => x.p)), pad = (hi - lo.p) * .15 || hi * .02, a = lo.p - pad, b = hi + pad, t0 = pts[0].t, t1 = pts[pts.length - 1].t;
  const x = (t) => (L + (t - t0) / (t1 - t0) * (W - L - R)).toFixed(1), y = (p) => (TT + (1 - (p - a) / (b - a)) * (H - TT - B)).toFixed(1);
  let path = "M" + x(t0) + " " + y(pts[0].p); for (let i = 1; i < pts.length; i++) path += "H" + x(pts[i].t) + "V" + y(pts[i].p);
  return `<svg class="phsvg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Lowest ${gbp(lo.p)} on ${sd(lo.t)}, highest ${gbp(hi)}, now ${gbp(d.ip)}"><line class="grid-l" x1="${L}" x2="${W - R}" y1="${y(hi)}" y2="${y(hi)}"/><line class="grid-l" x1="${L}" x2="${W - R}" y1="${y(lo.p)}" y2="${y(lo.p)}"/><path class="area" d="${path}V${H - B}H${L}Z"/><path class="line" d="${path}"/><circle class="low" cx="${x(lo.t)}" cy="${y(lo.p)}" r="5"/><circle class="now" cx="${x(t1)}" cy="${y(d.p)}" r="4"/>
  <text x="${L - 6}" y="${+y(hi) + 4}" text-anchor="end">${gbp(hi)}</text>${hi - lo.p > pad ? `<text x="${L - 6}" y="${+y(lo.p) + 4}" text-anchor="end">${gbp(lo.p)}</text>` : ""}<text x="${L}" y="${H - 7}">${sd(t0)}</text><text x="${W - R}" y="${H - 7}" text-anchor="end">Today</text></svg><p class="fine">Price at ${esc(d.r)} before delivery. Lowest we have recorded: ${gbp(lo.p)} on ${sd(lo.t)}.</p>`;
}
const offers = (xs, cur) => `<div class="tw"><table class="offers"><thead><tr><th>Shop</th><th>Stock</th><th>Price</th><th><span class="sr">Link</span></th></tr></thead><tbody>${xs.map((x, i) => `<tr class="${i ? "" : "low"}"><td><b>${esc(x.r)}</b>${x.id === cur ? "" : `<span>${esc(x.n)}</span>`}</td><td>${stockTxt(x)}</td><td class="cp">${gbp(x.p)}<span>${dl(x)}</span></td><td>${buy(x, 'View<span class="sr"> at ' + esc(x.r) + "</span>")}</td></tr>`).join("")}</tbody></table></div>`;
function dialog(kind, html) { const g = $("dlg"); g.dataset.kind = kind; g.innerHTML = html; if (!g.open) g.showModal(); g.scrollTop = 0; }
function showItem(id) {
  const d = byId[id]; if (!d) return; const p = products([d])[0], all = p.all.some((x) => x.id === d.id) ? p.all : [d, ...p.all], t = byC[d.c];
  const sim = d.mk ? products(ALL.filter((x) => x.mk === d.mk && x.c === d.c && x.id !== d.id && (!d.g || x.g !== d.g) && usable(x))).map((q) => q.d).sort((a, b) => a.tot - b.tot).slice(0, 6) : [];
  const rows = t.f.map(([k, l]) => d.f[k] ? `<dt>${l}</dt><dd>${esc(d.f[k])}</dd>` : "").join("");
  dialog("item", `<div class="dh"><h2 id="dlgT">${esc(d.n)}</h2><button type="button" class="x" data-close aria-label="Close">&times;</button></div><div class="db"><div class="dtop"><div class="pic">${img(d)}</div><div><div class="price" style="font-size:34px">${gbp(d.p)}${d.was > d.p ? `<s>${gbp(d.was)}</s>` : ""}</div><div class="dl1">${dl(d)}</div><div class="at">${esc(d.r)} · ${stockTxt(d)}</div>
  ${p.ns > 1 && p.gap >= 1 ? `<p class="save" style="margin:8px 0 0">${p.best.id === d.id ? `${gbp(+p.gap.toFixed(2))} cheaper than the next shop we track` : `${gbp(+(d.tot - p.best.tot).toFixed(2))} cheaper at ${esc(p.best.r)}`}</p>` : ""}<dl class="dl">${rows}${d.tb ? `<dt>Price per TB</dt><dd>${gbp(Math.round(d.tb))}</dd>` : ""}${d.vs ? `<dt>Value score</dt><dd>${d.vs}/100 (rough performance per pound)</dd>` : ""}<dt>Checked</dt><dd>${ago(Date.now() - Date.parse(d.v || d.ts))}</dd></dl>${d.nt ? `<p class="fine">${esc(d.nt)}</p>` : ""}
  <div class="dacts">${buy(d)}<button type="button" class="btn alt" data-pin="${esc(d.id)}">${pinned(d) ? "Remove from my build" : "Add to my build"}</button></div>${d.ad ? adNote() : ""}</div></div>
  ${all.length > 1 ? `<h3>This product at ${plural(new Set(all.map((x) => x.r)).size, "shop")}</h3>${offers(all, d.id)}` : ""}<h3>Price history</h3>${chart(d)}
  ${sim.length ? `<h3>Cheapest other ${esc(d.mk)} options</h3>${offers(sim, "")}${d.mp ? `<p><a href="/${esc(d.mp)}">See every ${esc(d.mk)} we track</a></p>` : ""}` : ""}</div>`);
}
function showCompare() {
  const xs = cmp.map((i) => byId[i]).filter(Boolean), keys = [...new Set(xs.flatMap((d) => byC[d.c].f.map((f) => f[0])))].filter((k) => xs.some((d) => d.f[k]));
  const lo = Math.min(...xs.map((d) => d.tot)), hv = Math.max(...xs.map((d) => d.vs || 0)), row = (l, f, best) => `<tr><th scope="row">${l}</th>${xs.map((d) => `<td class="${best && best(d) ? "best" : ""}">${f(d)}</td>`).join("")}</tr>`;
  dialog("cmp", `<div class="dh"><h2 id="dlgT">Compare</h2><button type="button" class="x" data-close aria-label="Close">&times;</button></div><div class="db"><div class="tw"><table class="cmpt"><tbody>${row("", (d) => `<div class="pic" style="height:110px">${img(d)}</div><b>${esc(d.n)}</b>`)}${row("Price", (d) => `<span class="num">${gbp(d.p)}</span><br><span class="fine">${dl(d)}</span>`, (d) => d.tot === lo)}${row("Shop", (d) => esc(d.r) + "<br>" + stockTxt(d))}${hv ? row("Value score", (d) => d.vs ? d.vs + "/100" : "Not scored", (d) => d.vs === hv) : ""}${keys.map((k) => row(esc(LABEL[xs.find((d) => LABEL[d.c + k]).c + k]), (d) => esc(d.f[k] || "Not stated"))).join("")}${row("", (d) => buy(d, "View deal"))}</tbody></table></div></div>`);
}

/* ------------------------------------------------ drawing */
function chrome() {
  $("tabs").innerHTML = T.map((t) => `<a href="#${t.k}"${t.k === S.tab ? ' aria-current="page"' : ""}>${t.n}</a>`).join("");
  $("bn").textContent = pins.length;
  $("tray").hidden = !cmp.length;
  $("tray").innerHTML = `<span>${cmp.length} of 4 to compare</span><button type="button" class="go" data-compare${cmp.length < 2 ? " disabled" : ""}>Compare</button><button type="button" data-cmpclear>Clear</button>`;
}
function draw() {
  chrome();
  $("pageRet").hidden = S.tab !== "retailers"; $("pageAbout").hidden = S.tab !== "about";
  const page = S.tab === "retailers" || S.tab === "about"; $("view").hidden = page;
  document.title = (S.tab === "home" ? "Upgrady: UK PC parts and gaming PC price comparison" : S.tab === "build" ? "My build | Upgrady" : S.tab === "search" ? "Search | Upgrady" : page ? "Upgrady" : byK[S.tab].n + ": compare UK prices | Upgrady");
  if (S.tab === "retailers" && META) { const c = {}; ALL.forEach((d) => { c[d.r] = (c[d.r] || 0) + 1; }); $("shopList").innerHTML = Object.keys(c).sort().map((n) => `<li>${esc(n)} (${nf(c[n])})</li>`).join(""); }
  if (page || !META) return;
  const r = $("rail"), y = r ? r.scrollTop : 0;
  $("view").innerHTML = S.tab === "home" ? home() : S.tab === "build" ? build() : listing();
  if ($("rail")) $("rail").scrollTop = y;
}
function redraw() { const y = window.scrollY; draw(); window.scrollTo(0, y); }
let tm; function toast(h) { document.querySelector(".toast")?.remove(); const e = document.createElement("div"); e.className = "toast"; e.setAttribute("role", "status"); e.innerHTML = h; document.body.append(e); clearTimeout(tm); tm = setTimeout(() => e.remove(), 3500); }
function togglePin(id) {
  if (pins.includes(id)) { pins = pins.filter((x) => x !== id); delete paid[id]; toast("Removed from your build"); } else { pins.push(id); if (byId[id]) paid[id] = byId[id].p; toast('Added to your build <a href="#build">View</a>'); }
  store.set("heyyoupgrade-pins", pins); store.set("upgrady-added", paid);
}

document.addEventListener("click", (e) => {
  const at = (a) => e.target.closest("[" + a + "]"), v = (el, a) => el.getAttribute(a); let el;
  if ((el = at("data-pin"))) { const id = v(el, "data-pin"); togglePin(id); redraw(); if ($("dlg").open && $("dlg").dataset.kind === "item" && $("dlg").contains(el)) showItem(id); return; }
  if ((el = at("data-item"))) { openItem(v(el, "data-item")); return; }
  if (at("data-close") || e.target === $("dlg")) { $("dlg").close(); return; }
  if (at("data-more")) { S.limit += 48; redraw(); return; }
  if ((el = at("data-view"))) { view = v(el, "data-view"); store.set("upgrady-view", view); redraw(); return; }
  if ((el = at("data-q"))) { const k = v(el, "data-q"), x = v(el, "data-v"), s = S.sel[k] || []; S.sel[k] = s.includes(x) ? s.filter((y) => y !== x) : [...s, x]; sync(); return; }
  if ((el = at("data-rm"))) { const k = v(el, "data-rm"), x = v(el, "data-v"); if (k === "min" || k === "max") S[k] = null; else if (k === "stock") S.stock = false; else if (k === "shop") S.shops = S.shops.filter((y) => y !== x); else S.sel[k] = S.sel[k].filter((y) => y !== x); sync(); return; }
  if (at("data-clear")) { Object.assign(S, { sel: {}, shops: [], min: null, max: null, stock: false }); sync(); return; }
  if ((el = at("data-full"))) { full[v(el, "data-full")] = 1; redraw(); return; }
  if (at("data-rail")) { rail.open = !rail.open; $("rail").classList.toggle("open", rail.open); document.body.style.overflow = rail.open ? "hidden" : ""; return; }
  if (at("data-compare")) { showCompare(); return; }
  if (at("data-cmpclear")) { cmp = []; redraw(); return; }
  if ((el = at("data-swap"))) { const a = v(el, "data-swap"), b = v(el, "data-to"); pins = pins.map((x) => x === a ? b : x); paid[b] = byId[b].p; store.set("heyyoupgrade-pins", pins); store.set("upgrady-added", paid); redraw(); return; }
  if (at("data-empty")) { if (confirm("Remove everything from your build?")) { pins = []; paid = {}; store.set("heyyoupgrade-pins", pins); store.set("upgrady-added", paid); redraw(); } return; }
  if (at("data-adopt")) { S.ids.forEach((i) => { if (byId[i] && !pins.includes(i)) { pins.push(i); paid[i] = byId[i].p; } }); store.set("heyyoupgrade-pins", pins); store.set("upgrady-added", paid); location.hash = "#build"; return; }
  if (at("data-share")) { const u = location.origin + "/#build?ids=" + pins.join(","); (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => toast("Link copied"), () => prompt("Copy this link:", u)); return; }
  if (e.target.closest("#theme")) { const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; r.dataset.theme = dark ? "light" : "dark"; try { localStorage.setItem("upgrady-theme", r.dataset.theme); } catch (x) {} }
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.dataset.f) { const k = t.dataset.f, x = t.value, cur = k === "shop" ? S.shops : S.sel[k] || [], nx = t.checked ? [...cur, x] : cur.filter((y) => y !== x); if (k === "shop") S.shops = nx; else S.sel[k] = nx; sync(); }
  else if (t.id === "stock") { S.stock = t.checked; sync(); }
  else if (t.id === "pmin" || t.id === "pmax") { S[t.id.slice(1)] = parseFloat(t.value) || null; sync(); }
  else if (t.id === "sort") { S.sort = t.value === "pop" ? "" : t.value; sync(); }
  else if (t.dataset.cmp) { if (t.checked && cmp.length >= 4) { t.checked = false; toast("You can compare up to 4 at once"); return; } cmp = t.checked ? [...cmp, t.dataset.cmp] : cmp.filter((x) => x !== t.dataset.cmp); chrome(); }
  else if (t.id === "notify") { if (!t.checked) { store.set("upgrady-notify", false); return; } Notification.requestPermission().then((p) => { store.set("upgrady-notify", p === "granted"); if (p !== "granted") { t.checked = false; toast("Your browser is blocking notifications for this site"); } }); }
});
document.addEventListener("toggle", (e) => { const f = e.target.dataset && e.target.dataset.fac; if (f) openFac[S.tab + f] = e.target.open; }, true);
/* closing the product window (button, Esc or outside click) takes the item off the address */
$("dlg").addEventListener("close", () => { if (location.hash.includes("~")) history.replaceState(null, "", lastRoute); });
let st; const search = () => { const q = $("q").value.trim(); if (q) { if (S.tab !== "search") { history.pushState(null, "", "#search?q=" + encodeURIComponent(q)); Object.assign(S, { tab: "search", sel: {}, shops: [], min: null, max: null, stock: false, sort: "" }); } S.q = q; sync(); window.scrollTo(0, 0); } else if (S.tab === "search") location.hash = "#home"; };
$("q").addEventListener("input", () => { clearTimeout(st); st = setTimeout(search, 180); });
$("sform").addEventListener("submit", (e) => { e.preventDefault(); clearTimeout(st); search(); $("q").blur(); });
$("shopForm").addEventListener("submit", (e) => { e.preventDefault(); const b = `Shop: ${$("sfName").value}\nWebsite: ${$("sfSite").value}\nFeed: ${$("sfFeed").value}\n\nNotes:\n${$("sfNote").value}`; location.href = "mailto:hello@upgrady.co.uk?subject=" + encodeURIComponent("Add shop: " + $("sfName").value) + "&body=" + encodeURIComponent(b); });
window.addEventListener("hashchange", () => { rail.open = false; document.body.style.overflow = ""; route(); });

/* ------------------------------------------------ loading: a tiny version file is polled, the catalogue only re-downloaded when it changed */
const get = (u, o) => fetch(u, o).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
async function load(first) {
  try {
    const v = await get("/version.json?t=" + Date.now(), { cache: "no-store" }); if (v.updated === stamp) return;
    const data = await get("/catalog.json?v=" + encodeURIComponent(v.updated)), before = Object.fromEntries(pins.filter((i) => byId[i]).map((i) => [i, byId[i].p]));
    ingest(data); stamp = v.updated;
    if (first) { route(); return; }
    const down = pins.filter((i) => byId[i] && before[i] && byId[i].p < before[i] - .005);
    if (down.length && store.get("upgrady-notify", false) && "Notification" in window && Notification.permission === "granted") new Notification("Price drop in your build", { body: down.map((i) => byId[i].n.slice(0, 60) + " is now " + gbp(byId[i].p)).join("\n") });
    if (!$("dlg").open && !["INPUT", "SELECT"].includes(document.activeElement.tagName) && !rail.open) redraw();
  } catch (e) { if (first) $("view").innerHTML = '<p class="empty">Prices could not be loaded. Check your connection and refresh the page.</p>'; }
}
parse(); chrome(); if (S.tab === "about" || S.tab === "retailers") draw();
load(true); setInterval(() => { if (!document.hidden) load(); }, 12e4);
document.addEventListener("visibilitychange", () => { if (!document.hidden && META) load(); });
})();
