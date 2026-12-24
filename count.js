/* Visit counter (Cloudflare Web Analytics): no cookies, totals only. UK rules let it be on from the start if visitors are
   told about it and can switch it off at any time. The switch is on /contact/#counting; every page's footer links there. */
(() => {
  const KEY = "upgrady-count", TOKEN = "88fe2bd71dcd43caa345d99c0a039647";
  const off = () => { try { return localStorage.getItem(KEY) === "off"; } catch { return false; } };
  const signal = navigator.globalPrivacyControl === true || navigator.doNotTrack === "1";   // browser already says no
  const machine = navigator.webdriver || /\bClaude\//.test(navigator.userAgent);              // our own checks are not visitors
  if (!off() && !signal && !machine && location.hostname === "upgrady.co.uk") {
    const s = document.createElement("script");
    s.type = "module"; s.src = "https://static.cloudflareinsights.com/beacon.min.js";
    s.setAttribute("data-cf-beacon", JSON.stringify({ token: TOKEN }));
    document.head.append(s);
  }
  const show = () => {
    const box = document.getElementById("countBox"); if (!box) return;
    box.innerHTML = `<label class="sw"><input type="checkbox" id="countOn" ${off() || signal ? "" : "checked"} ${signal ? "disabled" : ""}> <b>Count my visits</b></label>
      <p class="fine">${signal ? "Your browser asks sites not to track, so your visits are not counted." : off() ? "Off. Your visits from this browser are not counted." : "On. Untick to stop."}</p>`;
    document.getElementById("countOn").addEventListener("change", (e) => {
      try { e.target.checked ? localStorage.removeItem(KEY) : localStorage.setItem(KEY, "off"); } catch { /* storage blocked */ }
      location.reload();   // reloading drops the counter from this page straight away
    });
  };
  document.readyState === "loading" ? addEventListener("DOMContentLoaded", show) : show();
})();
