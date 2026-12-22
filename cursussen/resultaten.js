/* Cursusresultaten: keuze met naam (certificaat) of anoniem, opslag in Supabase,
   pagina "Mijn resultaten" en certificaat. Gedeeld door alle cursussen.
   De cursus zelf zet window.CURSUS = {id, naam, store(), mods(), eind, xp(), done(id)}
   en roept CursusSync.changed() aan na elke save(). */
(() => {
  "use strict";
  const LS = "cursus-deelnemer", MIN = 70;
  const cfg = () => { const s = window.SB || {}; return s.url && s.key ? { url: String(s.url).replace(/\/+$/, ""), key: String(s.key) } : null; };
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const load = () => { try { return JSON.parse(localStorage.getItem(LS)) || null; } catch (e) { return null; } };
  let me = load();
  const keep = () => { try { me ? localStorage.setItem(LS, JSON.stringify(me)) : localStorage.removeItem(LS); } catch (e) {} };
  const C = () => window.CURSUS;
  let status = "", busy = null, timer = null;

  const MSG = {
    naam_bezet: "Deze naam is al door iemand anders gekozen. Maak hem unieker, bijvoorbeeld met je achternaam of woonplaats.",
    naam_nodig: "Vul eerst een naam in.",
    naam_lengte: "Een naam heeft 2 tot 60 tekens.",
    email_vorm: "Dit e-mailadres klopt niet. Laat het veld leeg als je geen e-mail wilt opgeven.",
    nog_niet_gehaald: "Je hebt de eis voor het certificaat nog niet gehaald.",
    anoniem_geen_certificaat: "Anoniem testen geeft geen certificaat. Kies eerst een naam.",
    geen_resultaten: "Er zijn nog geen resultaten opgeslagen. Probeer het over een paar seconden opnieuw.",
    geen_database: "De resultatendatabase is nog niet gekoppeld.",
    netwerk: "Geen verbinding met de database. Je voortgang blijft op dit apparaat bewaard en wordt later verstuurd."
  };
  const say = e => { const m = String(e && e.message || e); for (const k in MSG) if (m.includes(k)) return MSG[k]; return /fetch|network|load failed/i.test(m) ? MSG.netwerk : "Er ging iets mis: " + m; };

  async function rpc(fn, body) {
    const c = cfg(); if (!c) throw new Error("geen_database");
    const h = { "Content-Type": "application/json", apikey: c.key };
    if (c.key.startsWith("eyJ")) h.Authorization = "Bearer " + c.key; // oude anon-sleutel
    const r = await fetch(c.url + "/rest/v1/rpc/" + fn, { method: "POST", headers: h, body: JSON.stringify(body || {}) });
    const t = await r.text(); let j = null; try { j = t ? JSON.parse(t) : null; } catch (e) {}
    if (!r.ok) throw new Error((j && (j.message || j.error_description || j.hint)) || "http_" + r.status);
    return j;
  }

  async function register(naam, email) {
    const body = { p_naam: naam || null, p_email: email || null };
    if (me && me.id) { body.p_id = me.id; body.p_sleutel = me.sleutel; }
    let r;
    try { r = await rpc("registreer", body); }
    catch (e) {
      if (String(e.message).includes("onbekende_deelnemer")) { delete body.p_id; delete body.p_sleutel; r = await rpc("registreer", body); }
      else throw e;
    }
    me = Object.assign({}, me && me.id === r.id ? me : {}, r, { gekozen: true });
    keep(); chip(); return me;
  }

  function summary() {
    const c = C(), st = c.store(), M = c.mods(); let goed = 0, tot = 0, af = 0;
    const mods = M.map(m => {
      const a = (st.ans || {})[m.id] || {}; let g = 0;
      for (const [q, v] of Object.entries(a)) if (m.quiz[q] && m.quiz[q][2] === v) g++;
      const d = !!c.done(m.id); goed += g; tot += m.quiz.length; if (d) af++;
      return { id: m.id, t: m.t, goed: g, totaal: m.quiz.length, gedaan: Object.keys(a).length, af: d };
    });
    const eind = c.eind ? (st.eind || 0) : null;
    const quizPct = tot ? Math.round(100 * goed / tot) : 0;
    const score = eind != null ? eind : (af >= M.length ? quizPct : null);
    return { mods, af, goed, tot, quizPct, eind, xp: c.xp(), score, gehaald: score != null && score >= MIN };
  }

  async function sync() {
    if (!cfg() || !C()) return;
    if (busy) { await busy; }
    busy = (async () => {
      const c = C(), s = summary();
      try {
        if (!me || !me.id) await register(null, null);
        const body = () => ({ p_id: me.id, p_sleutel: me.sleutel, p_cursus: c.id, p_modules_af: s.af, p_modules_totaal: s.mods.length,
          p_quiz_goed: s.goed, p_quiz_totaal: s.tot, p_eindtoets: s.eind, p_xp: s.xp,
          p_details: { modules: s.mods.map(m => [m.id, m.goed, m.totaal, m.af ? 1 : 0]), quiz_pct: s.quizPct } });
        try { await rpc("bewaar_voortgang", body()); }
        catch (e) {
          if (!String(e.message).includes("onbekende_deelnemer")) throw e;
          const oud = me; me = null; await register(oud && !oud.anoniem ? oud.naam : null, oud && oud.email);
          await rpc("bewaar_voortgang", body());
        }
        me.sync = me.sync || {}; me.sync[c.id] = Date.now(); keep(); status = "ok";
      } catch (e) { status = say(e); }
      refreshStatus();
    })();
    try { await busy; } finally { busy = null; }
  }

  function changed() {
    clearTimeout(timer); timer = setTimeout(sync, 2500);
    const c = C(); if (!c) return;
    try {
      const s = summary(); me = me || {};
      me.gemeld = me.gemeld || {};
      if (s.gehaald && !me.gemeld[c.id]) { me.gemeld[c.id] = 1; keep(); note(`Gefeliciteerd, je hebt de cursus gehaald! <a href="#resultaten">Bekijk je resultaten${me.anoniem === false ? " en certificaat" : ""}</a>`); }
    } catch (e) {}
  }

  /* ---------- opmaak ---------- */
  const css = `
.cs-chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line,#ccd);background:var(--paper,#fff);color:var(--ink,#123);border-radius:999px;padding:4px 10px;font:inherit;font-size:13px;cursor:pointer;white-space:nowrap;max-width:190px;overflow:hidden;text-overflow:ellipsis}
.cs-chip:hover{border-color:var(--water,#1d5b79)}.cs-chip i{font-style:normal}
@media(max-width:720px){.cs-chip span{display:none}}
.cs-ov{position:fixed;inset:0;background:rgba(10,20,40,.55);display:flex;align-items:center;justify-content:center;z-index:9999;padding:16px}
.cs-box{background:var(--paper,#fff);color:var(--ink,#123);border-radius:14px;max-width:760px;width:100%;max-height:calc(100vh - 32px);overflow:auto;padding:22px 24px;box-shadow:0 20px 60px rgba(0,0,0,.3);position:relative}
.cs-box h2{margin:0 0 6px;font-size:22px}.cs-box>p{margin:0 0 14px;color:var(--mute,#456)}
.cs-x{position:absolute;right:10px;top:8px;border:0;background:none;font-size:24px;cursor:pointer;color:var(--mute,#456)}
.cs-opts{display:grid;grid-template-columns:1.25fr 1fr;gap:14px}@media(max-width:640px){.cs-opts{grid-template-columns:1fr}}
.cs-opt{border:1px solid var(--line,#ccd);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:8px}
.cs-opt h3{margin:0;font-size:17px}.cs-opt p{margin:0;font-size:14px;color:var(--mute,#456)}
.cs-opt label{display:flex;flex-direction:column;gap:3px;font-size:14px;font-weight:600}
.cs-opt label span span{font-weight:400;color:var(--mute,#456)}.cs-lt{color:inherit}
.cs-opt input[type=checkbox]{-webkit-appearance:checkbox;appearance:auto;width:17px;height:17px;flex:none;margin:2px 0 0;accent-color:var(--water,#1d5b79)}
.cs-opt input[type=text],.cs-opt input[type=email]{font:inherit;font-weight:400;padding:8px 10px;border:1px solid var(--line,#ccd);border-radius:8px;background:#fff;color:#123}
.cs-opt label.cs-ck{flex-direction:row;align-items:flex-start;gap:8px;font-weight:400;font-size:13px}
.cs-opt .btn{align-self:flex-start;margin-top:auto}
.cs-err{color:var(--acc,#c0392b);font-size:13px;min-height:1em;margin:0}
.cs-small{font-size:12.5px;color:var(--mute,#456);margin:12px 0 0}
.cs-note{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);background:var(--ink,#123);color:#fff;padding:10px 16px;border-radius:10px;z-index:9998;box-shadow:0 8px 30px rgba(0,0,0,.25);font-size:14px;max-width:92vw}
.cs-note a{color:#ffd166}
.cs-page{max-width:980px}
.cs-tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0}@media(max-width:720px){.cs-tiles{grid-template-columns:repeat(2,1fr)}}
.cs-tile{background:var(--paper,#fff);border:1px solid var(--line,#ccd);border-radius:12px;padding:12px 14px}
.cs-tile b{display:block;font-size:26px;line-height:1.1}.cs-tile span{font-size:13px;color:var(--mute,#456)}
.cs-tbl{width:100%;border-collapse:collapse;background:var(--paper,#fff);border:1px solid var(--line,#ccd);border-radius:12px;overflow:hidden;font-size:14px}
.cs-tbl th,.cs-tbl td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line,#ccd)}.cs-tbl th{font-size:12.5px;color:var(--mute,#456);font-weight:600}
.cs-tbl td.n{text-align:right;white-space:nowrap}.cs-ok{color:var(--ok,#2f7d4f);font-weight:600}
.cs-bar{display:inline-block;width:70px;height:7px;border-radius:4px;background:var(--line,#ccd);vertical-align:middle;margin-left:6px;overflow:hidden}.cs-bar i{display:block;height:100%;background:var(--water,#1d5b79)}
.cs-sec{background:var(--paper,#fff);border:1px solid var(--line,#ccd);border-radius:12px;padding:16px 18px;margin:18px 0}
.cs-sec h2{margin:0 0 8px;font-size:19px}.cs-sec p{margin:6px 0}
.cs-row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:10px}
.cs-stat{font-size:13px;color:var(--mute,#456)}
.cs-link{background:none;border:0;padding:0;color:var(--acc,#c0392b);text-decoration:underline;cursor:pointer;font:inherit;font-size:13px}
.cs-cert{margin:16px 0;background:#fffdf7;color:#14213d;border:2px solid #14213d;border-radius:6px;padding:10px;aspect-ratio:1.414;max-width:760px;box-sizing:border-box}
@media(max-width:600px){.cs-cert{aspect-ratio:auto}.cs-cert-in{padding:22px 14px}}
.cs-cert-in{border:1px solid #b08d57;height:100%;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:4% 7%;gap:.6em;font-family:Georgia,"Times New Roman",serif}
.cs-cert .k{letter-spacing:.3em;text-transform:uppercase;font-size:clamp(11px,1.6vw,14px);color:#b08d57;margin:0}
.cs-cert h3{margin:0;font-size:clamp(20px,3.6vw,34px)}.cs-cert .n{font-size:clamp(22px,4.4vw,40px);font-style:italic;margin:.1em 0;border-bottom:1px solid #b08d57;padding:0 .6em .1em}
.cs-cert p{margin:0;font-size:clamp(12px,1.8vw,16px)}.cs-cert .f{display:flex;justify-content:space-between;width:100%;margin-top:1.2em;font-size:clamp(10px,1.4vw,13px);font-family:system-ui,sans-serif;color:#46506a;gap:8px;flex-wrap:wrap}
@media print{@page{size:A4 landscape;margin:10mm}body.cs-print *{visibility:hidden!important}body.cs-print .cs-cert,body.cs-print .cs-cert *{visibility:visible!important}
body.cs-print .cs-cert h3{font-size:30pt}body.cs-print .cs-cert .n{font-size:34pt}body.cs-print .cs-cert p{font-size:13pt}body.cs-print .cs-cert .k{font-size:12pt}body.cs-print .cs-cert .f{font-size:10pt}
body.cs-print .cs-cert{position:fixed;left:0;top:0;width:100%;max-width:none;height:100%;aspect-ratio:auto;margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}}`;

  let note_t = null;
  function note(html) {
    let n = document.querySelector(".cs-note"); if (!n) { n = document.createElement("div"); n.className = "cs-note"; n.setAttribute("role", "status"); document.body.appendChild(n); }
    n.innerHTML = html; n.hidden = false; clearTimeout(note_t); note_t = setTimeout(() => { n.hidden = true; }, 9000);
    n.onclick = e => { if (e.target.tagName === "A") n.hidden = true; };
  }

  function chip() {
    const top = document.querySelector("header.top"); if (!top) return;
    let b = document.getElementById("cs-chip");
    if (!b) {
      b = document.createElement("button"); b.type = "button"; b.id = "cs-chip"; b.className = "cs-chip";
      const xp = document.getElementById("xp"); top.insertBefore(b, xp || null);
      b.onclick = () => { location.hash = "#resultaten"; };
    }
    const named = me && me.naam && !me.anoniem;
    b.innerHTML = `<i aria-hidden="true">${named ? "🎓" : "👤"}</i><span>${named ? esc(me.naam) : "Mijn resultaten"}</span>`;
    b.title = named ? "Mijn resultaten (" + me.naam + ")" : "Mijn resultaten";
    b.setAttribute("aria-label", b.title);
  }

  /* ---------- keuzevenster ---------- */
  function choose(opts) {
    opts = opts || {};
    if (document.querySelector(".cs-ov")) return;
    const ov = document.createElement("div"); ov.className = "cs-ov";
    ov.innerHTML = `<div class="cs-box" role="dialog" aria-modal="true" aria-labelledby="cs-h">
<button type="button" class="cs-x" aria-label="Sluiten">×</button>
<h2 id="cs-h">${opts.upgrade ? "Kies een naam voor je certificaat" : "Hoe wil je deze cursus volgen?"}</h2>
<p>${opts.upgrade ? "Je resultaten tot nu toe blijven behouden." : "Je resultaten worden bewaard, zodat je ze aan het eind van de cursus kunt terugzien."}</p>
<div class="cs-opts">
<form class="cs-opt" id="cs-named" novalidate><h3>🎓 Met naam en certificaat</h3>
<p>Kies een unieke naam. Haal je de cursus (70% of meer), dan krijg je een certificaat met een controlecode.</p>
<label>Naam<input type="text" name="naam" minlength="2" maxlength="60" autocomplete="name" required value="${esc(me && !me.anoniem ? me.naam : "")}"></label>
<label><span class="cs-lt">E-mail <span>(optioneel)</span></span><input type="email" name="email" maxlength="120" autocomplete="email" value="${esc(me && me.email || "")}"></label>
<label class="cs-ck"><input type="checkbox" name="ok"> Ik ga akkoord dat mijn naam, e-mail (als ingevuld) en cursusresultaten worden opgeslagen voor deze cursus en het certificaat.</label>
<button type="submit" class="btn pri">Start met naam</button><p class="cs-err" aria-live="polite"></p></form>
${opts.upgrade ? "" : `<div class="cs-opt"><h3>👤 Anoniem testen</h3><p>Zonder naam, gewoon uitproberen. Je resultaten tellen anoniem mee, maar je krijgt geen certificaat. Later kun je alsnog een naam kiezen.</p><button type="button" class="btn" id="cs-anon">Anoniem testen</button></div>`}
</div><p class="cs-small">Je kunt je gegevens altijd zelf verwijderen via <b>Mijn resultaten</b>.${cfg() ? "" : " (De database is nog niet gekoppeld: je resultaten blijven nu alleen op dit apparaat.)"}</p></div>`;
    document.body.appendChild(ov);
    const f = ov.querySelector("#cs-named"), err = f.querySelector(".cs-err");
    const close = anon => {
      ov.remove(); document.removeEventListener("keydown", onkey);
      if (anon && !(me && me.gekozen)) { me = Object.assign(me || {}, { gekozen: true, anoniem: true }); keep(); chip(); sync(); }
      if (opts.done) opts.done();
    };
    const onkey = e => { if (e.key === "Escape") close(!opts.upgrade); };
    document.addEventListener("keydown", onkey);
    ov.querySelector(".cs-x").onclick = () => close(!opts.upgrade);
    const an = ov.querySelector("#cs-anon"); if (an) an.onclick = () => close(true);
    f.onsubmit = async e => {
      e.preventDefault(); err.textContent = "";
      const naam = f.naam.value.trim().replace(/\s+/g, " "), email = f.email.value.trim();
      if (naam.length < 2) { err.textContent = MSG.naam_lengte; f.naam.focus(); return; }
      if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { err.textContent = MSG.email_vorm; f.email.focus(); return; }
      if (!f.ok.checked) { err.textContent = "Vink aan dat je akkoord gaat met het opslaan van je gegevens."; return; }
      if (!cfg()) { err.textContent = MSG.geen_database + " Kies voorlopig ‘Anoniem testen’."; return; }
      const btn = f.querySelector("button[type=submit]"); btn.disabled = true; btn.textContent = "Bezig…";
      try { await register(naam, email); close(false); sync(); note(`Welkom, ${esc(me.naam)}! Je resultaten worden opgeslagen.`); }
      catch (x) { err.textContent = say(x); btn.disabled = false; btn.textContent = "Start met naam"; }
    };
    setTimeout(() => f.naam.focus(), 30);
  }

  /* ---------- resultatenpagina ---------- */
  let pageEl = null;
  function refreshStatus() {
    const el = document.getElementById("cs-status"); if (!el) return;
    el.textContent = statusText();
  }
  function statusText() {
    if (!cfg()) return "Je resultaten staan op dit apparaat. (De database is nog niet gekoppeld.)";
    const c = C(), t = me && me.sync && c && me.sync[c.id];
    if (status && status !== "ok") return status;
    return t ? "Opgeslagen in de database om " + new Date(t).toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" }) + "." : "Wordt opgeslagen…";
  }

  function page(el) {
    pageEl = el; const c = C(); if (!c || !el) return;
    const s = summary(), named = me && me.naam && !me.anoniem;
    const req = c.eind ? `de eindtoets met ${MIN}% of meer halen` : `alle ${s.mods.length} modules afronden met ${MIN}% of meer van de quizvragen goed`;
    const cert = (me && me.cert && me.cert[c.id]) || null;
    el.innerHTML = `<div class="cs-page"><div class="mhead"><div><p class="kicker">Cursus ${esc(c.naam)}</p><h1>Mijn resultaten</h1>
<p class="lead">${named ? `Deelnemer: <b>${esc(me.naam)}</b>${me.email ? " · " + esc(me.email) : ""}` : "Je volgt deze cursus <b>anoniem</b>. Je resultaten tellen mee, maar zonder naam is er geen certificaat."}</p>
<p class="cs-stat" id="cs-status" aria-live="polite">${esc(statusText())}</p></div></div>
<div class="cs-tiles">
<div class="cs-tile"><b>${s.af}/${s.mods.length}</b><span>modules afgerond</span></div>
<div class="cs-tile"><b>${s.quizPct}%</b><span>quizvragen goed (${s.goed} van ${s.tot})</span></div>
<div class="cs-tile"><b>${c.eind ? (s.eind ? s.eind + "%" : "–") : "n.v.t."}</b><span>${c.eind ? "beste score eindtoets" : "geen eindtoets in deze cursus"}</span></div>
<div class="cs-tile"><b>${s.xp}</b><span>XP verdiend</span></div></div>
<section class="cs-sec" id="cs-cert-sec"><h2>Certificaat</h2>
${certBlock(s, named, req, cert)}</section>
<table class="cs-tbl"><thead><tr><th>#</th><th>Module</th><th>Quiz goed</th><th>Status</th></tr></thead><tbody>
${s.mods.map((m, i) => `<tr><td>${i + 1}</td><td><a href="#${esc(m.id)}">${esc(m.t)}</a></td><td class="n">${m.goed}/${m.totaal}<span class="cs-bar"><i style="width:${m.totaal ? Math.round(100 * m.goed / m.totaal) : 0}%"></i></span></td><td>${m.af ? '<span class="cs-ok">✓ af</span>' : m.gedaan ? "bezig" : "nog niet gestart"}</td></tr>`).join("")}
</tbody></table>
<section class="cs-sec"><h2>Je gegevens</h2>
<p>${named ? "Je naam" + (me.email ? ", e-mail" : "") + " en resultaten" : "Je anonieme resultaten"} ${cfg() ? "worden bewaard in de cursusdatabase. Alleen de beheerder van deze website kan ze zien." : "staan alleen in deze browser."} Dezelfde ${named ? "naam" : "deelnemerscode"} geldt voor alle cursussen op deze website, op dit apparaat.</p>
<div class="cs-row">${named ? `<button type="button" class="btn" id="cs-edit">Naam of e-mail wijzigen</button>` : `<button type="button" class="btn pri" id="cs-up">Toch een naam kiezen</button>`}
${cfg() && me && me.id ? `<button type="button" class="cs-link" id="cs-del">Mijn gegevens uit de database verwijderen</button>` : ""}</div></section></div>`;
    bind(el, s);
  }

  function certHTML(c, cert) {
    const url = new URL("../certificaat.html?code=" + encodeURIComponent(cert.code), location.href).href;
    const d = new Date(cert.uitgegeven || Date.now()).toLocaleDateString("nl-NL", { day: "numeric", month: "long", year: "numeric" });
    return `<div class="cs-cert" id="cs-cert"><div class="cs-cert-in"><p class="k">Certificaat</p><h3>Cursus ${esc(c.naam)}</h3><p>uitgereikt aan</p>
<p class="n">${esc(cert.naam)}</p><p>voor het met goed gevolg afronden van de interactieve cursus ${esc(c.naam)}, met een score van <b>${esc(cert.score)}%</b>.</p>
<div class="f"><span>${esc(d)}</span><span>Code: <b>${esc(cert.code)}</b></span><span>Controleren: ${esc(url.replace(/^https?:\/\//, ""))}</span></div></div></div>`;
  }

  function certBlock(s, named, req, cert) {
    const c = C();
    if (!named) return `<p>Om een certificaat te krijgen moet je ${req}, en een naam kiezen.</p><div class="cs-row"><button type="button" class="btn pri" id="cs-up2">Naam kiezen</button></div>`;
    if (!cfg()) return `<p>Certificaten zijn beschikbaar zodra de database gekoppeld is. Eis: ${req}.</p>`;
    if (cert) return `${certHTML(c, cert)}<div class="cs-row"><button type="button" class="btn pri" id="cs-print">Afdrukken of opslaan als PDF</button>${s.gehaald && s.score > cert.score ? `<button type="button" class="btn" id="cs-mk">Bijwerken met je nieuwe score (${s.score}%)</button>` : ""}<span class="cs-stat">Iedereen kan de code controleren op de controlepagina.</span></div><p class="cs-err" id="cs-cerr"></p>`;
    if (s.gehaald) return `<p class="cs-ok">Gehaald met ${s.score}%! Je kunt nu je certificaat maken.</p><div class="cs-row"><button type="button" class="btn pri" id="cs-mk">Certificaat maken</button></div><p class="cs-err" id="cs-cerr"></p>`;
    const nog = c.eind ? (s.eind ? `Je beste score is ${s.eind}%.` : "Je hebt de eindtoets nog niet gemaakt.") + ` <a href="#eindtoets">Naar de eindtoets</a>` : `Je hebt ${s.af} van ${s.mods.length} modules af en ${s.quizPct}% van de quizvragen goed.`;
    return `<p>Voor het certificaat moet je ${req}. ${nog}</p>`;
  }

  function bind(el, s) {
    const c = C();
    const up = () => choose({ upgrade: true, done: () => page(pageEl) });
    ["#cs-up", "#cs-up2", "#cs-edit"].forEach(q => { const b = el.querySelector(q); if (b) b.onclick = up; });
    const pr = el.querySelector("#cs-print");
    if (pr) pr.onclick = () => { document.body.classList.add("cs-print"); window.print(); setTimeout(() => document.body.classList.remove("cs-print"), 500); };
    const mk = el.querySelector("#cs-mk");
    if (mk) mk.onclick = async () => {
      const er = el.querySelector("#cs-cerr"); mk.disabled = true; mk.textContent = "Bezig…"; er.textContent = "";
      try {
        clearTimeout(timer); await sync(); if (status !== "ok") throw new Error(status);
        const r = await rpc("maak_certificaat", { p_id: me.id, p_sleutel: me.sleutel, p_cursus: c.id });
        me.cert = me.cert || {}; me.cert[c.id] = r; keep(); page(pageEl);
        const ce = document.getElementById("cs-cert"); if (ce) ce.scrollIntoView({ behavior: "smooth", block: "center" });
      } catch (x) { er.textContent = say(x); mk.disabled = false; mk.textContent = "Opnieuw proberen"; }
    };
    const del = el.querySelector("#cs-del");
    if (del) del.onclick = async () => {
      if (!confirm("Weet je het zeker? Je naam, e-mail, resultaten en certificaten van alle cursussen worden uit de database verwijderd. Je voortgang in deze browser blijft staan.")) return;
      try { await rpc("verwijder_mij", { p_id: me.id, p_sleutel: me.sleutel }); me = { gekozen: true, anoniem: true, verwijderd: true }; keep(); chip(); status = ""; note("Je gegevens zijn verwijderd uit de database."); page(pageEl); }
      catch (x) { note(esc(say(x))); }
    };
  }

  function init() {
    if (!document.getElementById("cs-style")) { const st = document.createElement("style"); st.id = "cs-style"; st.textContent = css; document.head.appendChild(st); }
    chip();
    if (cfg() && !(me && me.gekozen)) choose();
    if (me && me.verwijderd) return; // na verwijderen niet stilletjes opnieuw aanmelden
    if (cfg()) setTimeout(sync, 1500);
  }
  // Na verwijderen weer meedoen? Dan begint men opnieuw via de keuze.
  const origSync = sync;
  window.CursusSync = {
    changed: () => { if (me && me.verwijderd) return; changed(); },
    page, choose: () => { if (me && me.verwijderd) { me = null; keep(); } choose({ upgrade: false }); },
    sync: () => origSync(), _me: () => me
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
