"""Test alle interactieve experimenten van de cursussen.

Gebruik:  python3 -m http.server 8765   (in de root van de site)
          python3 tests/check_courses.py [cursus ...]   (standaard: alle cursussen)

Per module en tabblad: laadt het experiment, klikt alle knoppen, zet alle schuifjes op
min/midden/max, zet vinkjes aan en uit, klikt en sleept over de figuur en drukt op 'Opnieuw'.
Met DEMO=1 speelt het ook de demo-animatie van elk experiment af (ONLY_DEMO=1: alleen de demo's).
Meldt JavaScript-fouten, experimenten die niet laden, lege figuren en 'NaN'/'undefined'
in de uitkomsten. Vereist: pip install playwright && playwright install chromium
"""
import asyncio, sys, os, re
from playwright.async_api import async_playwright
BASE = os.environ.get("BASE", "http://localhost:8765/cursussen/")
COURSES = sys.argv[1:] or ["gis-remote-sensing", "fme", "move3"]
PAGE = {"fme": "voorbeeld.html"}  # FME staat in voorbereiding; index.html is de binnenkort-pagina
BAD = re.compile(r"\bNaN\b|undefined|\[object Object\]")

async def blank(pg):
    return await pg.evaluate("""()=>{const c=document.querySelector('#stage canvas');if(!c||c.style.display==='none')return false;
      const x=c.getContext('2d'),w=c.width,h=c.height;if(!w||!h)return true;const d=x.getImageData(0,0,w,h).data;let n=0;
      for(let i=3;i<d.length;i+=4*97)if(d[i]>0)n++;return n<5}""")

async def fuzz(pg, where, problems):
    ctl = "#stage .ctl"
    async def check(step):
        t = await pg.inner_text(ctl)
        m = BAD.search(t)
        if m: problems.append(f"{where} na '{step}': '{m.group(0)}' in uitkomst")
    for b in await pg.query_selector_all(f"{ctl} .seg button"):
        try: await b.click(timeout=2000); await pg.wait_for_timeout(120); await check("knop "+(await b.inner_text())[:20])
        except Exception: pass
    for r in await pg.query_selector_all(f"{ctl} input[type=range]"):
        for f in (0, .5, 1):
            await r.evaluate(f"e=>{{e.value=+e.min+({f})*(e.max-e.min);e.dispatchEvent(new Event('input'))}}")
            await pg.wait_for_timeout(120); await check(f"schuif {f}")
    for c in await pg.query_selector_all(f"{ctl} input[type=checkbox]"):
        for _ in (0, 1):
            try: await c.click(timeout=2000); await pg.wait_for_timeout(120); await check("vinkje")
            except Exception: pass
    for s in await pg.query_selector_all(f"{ctl} select"):
        opts = await s.eval_on_selector_all("option", "o=>o.map(x=>x.value)")
        for v in opts[::max(1, len(opts)//4)]:
            await s.select_option(v); await pg.wait_for_timeout(100); await check("keuzelijst")
    cv = await pg.query_selector("#stage canvas")
    if cv and await cv.is_visible():
        await pg.evaluate("document.querySelector('#stage').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(150)
        bb = await cv.bounding_box()
        for fx, fy in [(.2,.2),(.5,.5),(.8,.3),(.3,.8),(.7,.7)]:
            await pg.mouse.click(bb["x"]+bb["width"]*fx, bb["y"]+bb["height"]*fy); await pg.wait_for_timeout(80)
        await pg.mouse.move(bb["x"]+bb["width"]*.3, bb["y"]+bb["height"]*.4); await pg.mouse.down()
        await pg.mouse.move(bb["x"]+bb["width"]*.6, bb["y"]+bb["height"]*.6, steps=6); await pg.mouse.up()
        await pg.wait_for_timeout(200); await check("klikken/slepen")
    rb = await pg.query_selector("#stage .tbar [data-a=r]")
    if rb: await rb.click(); await pg.wait_for_timeout(300)

async def main():
    total = []
    async with async_playwright() as p:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b = await p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        for course in COURSES:
            pg = await b.new_page(viewport={"width": 1360, "height": 900}); problems = []; n = 0
            pg.set_default_timeout(5000)
            pg.on("pageerror", lambda e: problems.append(f"{pg.url.split('#')[-1]}: JS-fout {str(e)[:160]}"))
            pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto(BASE + course + "/" + PAGE.get(course, "index.html") + "#start"); await pg.wait_for_timeout(1000)
            ids = [i for i in await pg.eval_on_selector_all("#nav a", "e=>e.map(a=>a.getAttribute('href').slice(1))") if i not in ("eindtoets", "woordenlijst", "resultaten")]
            for m in ids:
                await pg.goto(BASE + course + "/" + PAGE.get(course, "index.html") + "#" + m); await pg.wait_for_timeout(500)
                k_tabs = len(await pg.query_selector_all(".tabs button")) or 1
                for k in range(k_tabs):
                    tabs = await pg.query_selector_all(".tabs button")
                    if k_tabs > 1 and len(tabs) <= k: problems.append(f"{course}#{m}: tabbladen verdwenen"); break
                    if tabs: await tabs[k].click(); await pg.wait_for_timeout(700)
                    where = f"{course}#{m} tab {k+1}"; n += 1
                    if not await pg.query_selector("#stage"): problems.append(where+": geen experiment"); continue
                    if "kon niet laden" in await pg.inner_text("#stage .ctl"): problems.append(where+": laadt niet"); continue
                    if await blank(pg): problems.append(where+": figuur is leeg")
                    if os.environ.get("DEMO"):
                        if not await pg.query_selector("#howto [data-demo]"): problems.append(where+": geen uitleg/demo")
                        else:
                            await pg.evaluate("window.DEMO_SPEED=8;document.getElementById('howto').open=true;document.querySelector('#howto [data-demo]').click()")
                            for _ in range(40):
                                await pg.wait_for_timeout(250)
                                if not await pg.query_selector(".ghost"): break
                            else: problems.append(where+": demo stopt niet")
                            await pg.evaluate("document.getElementById('howto').open=false")
                    if not os.environ.get("ONLY_DEMO"):
                        try: await fuzz(pg, where, problems)
                        except Exception as e:
                            problems.append(f"{where}: bediening verdween tijdens de test ({str(e).splitlines()[0][:90]}) url={pg.url.split('#')[-1]}")
                            await pg.goto(BASE + course + "/" + PAGE.get(course, "index.html") + "#" + m); await pg.wait_for_timeout(500)
            for extra in ("woordenlijst", "eindtoets", "resultaten"):
                await pg.goto(BASE + course + "/" + PAGE.get(course, "index.html") + "#" + extra); await pg.wait_for_timeout(400)
            print(f"{course}: {n} experimenten getest, {len(problems)} problemen")
            for x in problems: print("  -", x)
            total += problems; await pg.close()
        await b.close()
    sys.exit(1 if total else 0)

asyncio.run(main())
