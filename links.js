/* Commission links (Awin). The law and Awin's terms both want visitors to agree before a commission cookie is set.
   Every Awin link is published with cons=0, which tells Awin to set no cookie. The first time someone clicks one we ask,
   and only a clear yes turns that into cons=1. Both answers go to the same shop page. */
(() => {
  const KEY = "upgrady-ad-cookies", KEEP = 182 * 864e5, IS = /^https:\/\/www\.awin1\.com\//;
  const read = () => { try { const c = JSON.parse(localStorage.getItem(KEY)); return c && Date.now() - c.t < KEEP ? c.v : null; } catch { return null; } };
  const save = (v) => { try { v === null ? localStorage.removeItem(KEY) : localStorage.setItem(KEY, JSON.stringify({ v, t: Date.now() })); } catch { /* private mode: we just ask again */ } show(); };
  const withChoice = (href, v) => { const u = new URL(href); u.searchParams.set("cons", v === 1 ? "1" : "0"); return u.href; };
  const linkOf = (e) => { const a = e.target.closest && e.target.closest("a[href]"); return a && IS.test(a.href) ? a : null; };
  // keep the address right for middle clicks, new tabs and copied links too
  addEventListener("pointerdown", (e) => { const a = linkOf(e); if (a) a.href = withChoice(a.href, read()); }, true);
  addEventListener("click", (e) => {
    const a = linkOf(e); if (!a) return;
    const v = read(); a.href = withChoice(a.href, v);
    if (v !== null || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault(); ask(a.href);
  }, true);
  function ask(href) {
    const d = document.createElement("dialog"); d.className = "ck"; d.setAttribute("aria-labelledby", "ckT");
    d.innerHTML = `<div class="ckin"><h2 id="ckT">Allow a commission cookie?</h2>
      <p>This is an ad link. If you allow it, the affiliate network Awin and the shop use cookies or similar technology to record that you came from Upgrady, so we earn commission if you buy.</p>
      <p>The price and the page are the same either way. We remember your answer for 6 months, and you can change it on the <a href="/contact/#cookies">contact and privacy page</a>.</p>
      <div class="ckb"><button type="button" class="btn" data-v="1">Allow and go to shop</button><button type="button" class="btn" data-v="0">Don't allow, go to shop</button></div>
      <button type="button" class="linkbtn" data-v="">Stay on this page</button></div>`;
    d.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.v !== "") { const v = +b.dataset.v; save(v); window.open(withChoice(href, v), "_blank", "noopener"); }
      d.close();
    });
    d.addEventListener("close", () => d.remove());
    document.body.append(d); d.showModal();
  }
  function show() {
    const box = document.getElementById("ckState"); if (!box) return;
    const v = read();
    box.innerHTML = `<p><b>Your choice now:</b> ${v === 1 ? "commission cookies allowed" : v === 0 ? "commission cookies not allowed" : "not asked yet, so none are set"}.</p>
      <div class="ckb"><button type="button" class="btn alt" data-ck="1">Allow</button><button type="button" class="btn alt" data-ck="0">Don't allow</button></div>`;
  }
  addEventListener("click", (e) => { const b = e.target.closest && e.target.closest("[data-ck]"); if (b) save(+b.dataset.ck); });
  document.readyState === "loading" ? addEventListener("DOMContentLoaded", show) : show();
})();
