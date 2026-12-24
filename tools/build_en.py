#!/usr/bin/env python3
"""Build the English pages of medemir.github.io from the Dutch originals.

Run from the repo root:  python3 tools/build_en.py
Every translation pair must match exactly once or more; a missing pair stops the build,
so changes in the Dutch pages are noticed instead of silently left untranslated.
"""
import re, posixpath, sys

ROOT = "."
# Dutch page -> English page (site-absolute paths)
PAGES = {
    "/index.html": "/en/index.html",
    "/projecten/index.html": "/en/projects/index.html",
    "/notities/portfolio.html": "/en/projects/portfolio.html",
    "/notities/index.html": "/en/articles/index.html",
    "/cursussen/index.html": "/en/courses/index.html",
}

def relurl(target_abs, from_page_abs):
    """Express a site-absolute path relative to the directory of from_page_abs."""
    d = posixpath.dirname(from_page_abs)
    return posixpath.relpath(target_abs, d) if target_abs != d else "./"

def rewrite_urls(html, src_page, dst_page):
    def fix(m):
        attr, q, url = m.group(1), m.group(2), m.group(3)
        if re.match(r"^(https?:|mailto:|#|//|data:|javascript:)", url) or url == "":
            return m.group(0)
        path, sep, frag = url.partition("#")
        absu = posixpath.normpath(posixpath.join(posixpath.dirname(src_page), path))
        if path.endswith("/") or path == "":
            absu += "/"
        absu = PAGES.get(absu, absu)
        new = relurl(absu, dst_page)
        if frag or sep:
            new += "#" + frag
        return f'{attr}={q}{new}{q}'
    return re.sub(r'\b(src|href|data-src|poster)=(["\'])([^"\']*)\2', fix, html)

def sub(html, pairs, where):
    for a, b in pairs:
        if a not in html:
            sys.exit(f"[{where}] niet gevonden: {a[:90]!r}")
        html = html.replace(a, b)
    return html

LANG_STYLE = 'margin-left:18px;padding:2px 8px;border:1px solid currentColor;border-radius:6px;font-weight:600;font-size:.85rem'

def add_switch(html, href, label, hreflang):
    """Put a language link next to the last menu item (stays visible on phones)."""
    html = re.sub(r'\s*<a class="lang-switch"[^>]*>[^<]*</a>', "", html)
    m = re.search(r'(<nav class="(?:nav|site-nav)" aria-label="[^"]+">.*?)(</a>)(</li>\s*</ul>)', html, re.S)
    if not m:
        sys.exit("menu niet gevonden")
    link = f' <a class="lang-switch" href="{href}" hreflang="{hreflang}" lang="{hreflang}" style="{LANG_STYLE}" title="{"English version" if hreflang=="en" else "Nederlandse versie"}">{label}</a>'
    return html[:m.end(2)] + link + html[m.end(2):]

def add_alternates(html, nl_abs, en_abs):
    html = re.sub(r'\s*<link rel="alternate" hreflang="[^"]+" href="[^"]+" />', "", html)
    base = "https://medemir.github.io"
    tags = (f'\n  <link rel="alternate" hreflang="nl" href="{base}{nl_abs.replace("index.html", "")}" />'
            f'\n  <link rel="alternate" hreflang="en" href="{base}{en_abs.replace("index.html", "")}" />')
    return html.replace("</title>", "</title>" + tags, 1)

# ---------------------------------------------------------------- shared
NAV = [
    ('aria-label="Hoofdmenu"', 'aria-label="Main menu"'),
    ('>Vakgebied</a>', '>Expertise</a>'),
    ('>Ervaring</a>', '>Experience</a>'),
    ('>Over mij</a>', '>About</a>'),
    ('>Projecten</a>', '>Projects</a>'),
    ('>Artikelen</a>', '>Articles</a>'),
    ('>Cursussen</a>', '>Courses</a>'),
    ('alt="Enes Demir, geo-informatie en technisch tekenen"', 'alt="Enes Demir, geo-information and technical drawing"'),
    ('bezoeken worden anoniem geteld, zonder cookies', 'visits are counted anonymously, without cookies'),
]

# ---------------------------------------------------------------- homepage
INFO = [  # inside data-info attributes of the demo map (longest first where they overlap)
    ("Waterdeel", "Water area"), ("Type: watergang", "Type: watercourse"), ("Status: bestaand", "Status: existing"),
    ("Wegdeel", "Road section"), ("Functie: fietspad", "Function: cycle path"), ("Functie: rijbaan lokale weg", "Function: local road"),
    ("Fysiek voorkomen: open verharding", "Surface: open paving"), ("Fysiek voorkomen: gesloten verharding", "Surface: closed paving"),
    ("Onbegroeid terreindeel", "Unvegetated land"), ("Begroeid terreindeel", "Vegetated land"),
    ("Fysiek voorkomen: grasland agrarisch", "Surface: agricultural grassland"), ("Fysiek voorkomen: grasland overig", "Surface: other grassland"),
    ("Fysiek voorkomen: groenvoorziening", "Surface: public green"), ("Fysiek voorkomen: struiken", "Surface: shrubs"), ("Fysiek voorkomen: erf", "Surface: yard"),
    ("Pand|", "Building|"), ("Bouwjaar", "Year built"), ("Status: pand in gebruik", "Status: in use"), ("Status: bouw gestart", "Status: under construction"),
    ("Adres:", "Address:"), ("Boom|", "Tree|"), ("Soort: Tilia", "Species: Tilia"), ("Soort: Acer", "Species: Acer"), ("Soort: Quercus", "Species: Quercus"), ("Soort: Betula", "Species: Betula"),
    ("Conditie: goed", "Condition: good"), ("Conditie: redelijk", "Condition: fair"), ("Conditie: matig", "Condition: moderate"),
    ("Snoeicyclus", "Pruning cycle"), (" jaar", " years"), ("Lichtmast", "Street light"), ("Hoogte", "Height"), ("Armatuur", "Fixture"),
    ("Beheerder: gemeente", "Managed by: municipality"), ("Beheerder: netbeheerder", "Managed by: grid operator"),
    ("Beheerder: waterbedrijf", "Managed by: water company"), ("Beheerder: warmtenet", "Managed by: heat network"),
    ("Zitbank", "Bench"), ("Materiaal: hardhout", "Material: hardwood"), ("Materiaal:", "Material:"),
    ("Elektriciteitskabel", "Power cable"), ("|Leidingen|", "|Utilities|"), ("Soort: middenspanning", "Type: medium voltage"),
    ("Soort: aanvoer en retour", "Type: supply and return"), ("Diepte:", "Depth:"), (" m -mv", " m below ground"),
    ("Huisaansluiting drinkwater", "Service pipe, drinking water"), ("Huisaansluiting gas", "Service pipe, gas"),
    ("Drinkwaterleiding", "Drinking water main"), ("Gasleiding", "Gas main"), ("Warmteleiding", "District heating pipe"),
    ("Afsluiter|", "Valve|"), ("Drinkwater, schuifafsluiter", "Drinking water, gate valve"), ("Diameter:", "Diameter:"),
    ("Streng ", "Sewer pipe "), ("|Riolering|", "|Sewerage|"), ("Afvalwater (DWA)", "Foul water (DWA)"), ("Hemelwater (HWA)", "Stormwater (HWA)"),
    ("beton", "concrete"), ("Lengte:", "Length:"), ("Verhang:", "Gradient:"), ("Uitlaatleiding", "Outfall pipe"),
    ("Hemelwater naar oppervlaktewater", "Stormwater to surface water"), ("Uitlaat|", "Outfall|"),
    ("Hemelwater loost op de watergang", "Stormwater discharges into the watercourse"), ("BOB:", "Invert level:"),
    ("Kolk|", "Gully|"), ("Straatkolk, vangt regenwater op", "Street gully, collects rainwater"), ("Aangesloten op: hemelwaterriool", "Connected to: stormwater sewer"),
    ("Put ", "Manhole "), ("Maaiveld:", "Ground level:"),
]

def tr_info(html):
    def fix(m):
        s = m.group(1)
        for a, b in INFO:
            s = s.replace(a, b)
        s = re.sub(r"(\d),(\d)", r"\1.\2", s)
        return f'data-info="{s}"'
    return re.sub(r'data-info="([^"]*)"', fix, html)

HOME = [
    ('<html lang="nl">', '<html lang="en">'),
    ('<title>Enes Demir, GIS-databeheerder, technisch tekenaar en landmeetkundig operator</title>',
     '<title>Enes Demir, GIS data manager, technical draughtsman and survey CAD operator</title>'),
    ('content="Enes Demir, GIS-databeheerder, technisch tekenaar en landmeetkundig operator. BAG, BGT, BOR (I-Asset), GIS-analyses, FME, Python en AutoCAD voor gemeenten, netbeheerders en ingenieursbureaus."',
     'content="Enes Demir, GIS data manager, technical draughtsman and survey CAD operator in the Netherlands. BAG, BGT, asset management data, GIS analysis, FME, Python and AutoCAD for municipalities, utilities and engineering firms."'),
    ('aria-label="Enes Demir, naar boven"', 'aria-label="Enes Demir, back to top"'),
    ('<h1>Geodata die klopt.</h1>', '<h1>Geodata you can trust.</h1>'),
    ('<p class="role">Hoi, ik ben Enes, GIS-databeheerder bij LevelProfessionals, technisch tekenaar, landmeetkundig operator en landmeter. Ik houd BAG, BGT en BOR op orde, werk tekeningen uit in AutoCAD en weet hoe het er buiten bij ligt. Dat doe ik al bijna acht jaar, vooral voor gemeenten en netbeheerders.</p>',
     '<p class="role">Hi, I\'m Enes: GIS data manager at LevelProfessionals, technical draughtsman, survey CAD operator and land surveyor. I keep the Dutch base registers (BAG, BGT) and asset management data in order, produce drawings in AutoCAD and know what things look like out in the field. I\'ve been doing this for almost eight years, mostly for municipalities and utility companies.</p>'),
    ('aria-label="Draaiende wereldbol met een gestippelde lijn van Izmir in Turkije naar Nederland, waar ik heb gewerkt in Groningen, Assen, Almere, Landsmeer, Rotterdam en Zevenaar."',
     'aria-label="Rotating globe with a dotted line from Izmir in Turkey to the Netherlands, where I have worked in Groningen, Assen, Almere, Landsmeer, Rotterdam and Zevenaar."'),
    ('<figcaption>Van Izmir naar Nederland. Sleep om te draaien.</figcaption>', '<figcaption>From Izmir to the Netherlands. Drag to rotate.</figcaption>'),
    ('aria-label="Interactieve kaartviewer"', 'aria-label="Interactive map viewer"'),
    ('<span class="viewer-title">Zo ziet mijn werk er ongeveer uit</span>', '<span class="viewer-title">Roughly what my work looks like</span>'),
    ('RD X 233.000,0  Y 557.460,0', 'RD X 233,000.0  Y 557,460.0'),
    ('aria-label="Kaartlagen"', 'aria-label="Map layers"'),
    ('<h3>Basisregistraties</h3>', '<h3>Base registers</h3>'),
    ('<h3>Beheer</h3>', '<h3>Asset management</h3>'),
    ('</i>Leidingen</button>', '</i>Utilities</button>'),
    ('<li><i style="background:#c0392b"></i>Elektriciteit</li><li><i style="background:#d39e00"></i>Gas</li><li><i style="background:#2b6cb0"></i>Drinkwater</li><li><i style="background:#8e44ad"></i>Warmte</li>',
     '<li><i style="background:#c0392b"></i>Electricity</li><li><i style="background:#d39e00"></i>Gas</li><li><i style="background:#2b6cb0"></i>Drinking water</li><li><i style="background:#8e44ad"></i>Heat</li>'),
    ('</i>Riolering</button>', '</i>Sewerage</button>'),
    ('<li><i style="background:#7a4a2a"></i>Afvalwater (DWA)</li><li><i style="background:#3a9cc4"></i>Hemelwater (HWA)</li><li><i class="sq" style="background:#555"></i>Kolk</li>',
     '<li><i style="background:#7a4a2a"></i>Foul water (DWA)</li><li><i style="background:#3a9cc4"></i>Stormwater (HWA)</li><li><i class="sq" style="background:#555"></i>Gully</li>'),
    ('<h3>Tekenen</h3>', '<h3>Drawing</h3>'),
    ('</i>Maatvoering</button>', '</i>Dimensions</button>'),
    ('</i>Uitzetpunten</button>', '</i>Setting-out points</button>'),
    ('aria-label="Kaartuitsnede met BGT-vlakken, BAG-panden, BOR-beheerobjecten, leidingen en uitzetpunten"',
     'aria-label="Map extract with BGT areas, BAG buildings, managed assets, utilities and setting-out points"'),
    ('<text x="117" y="204">15,00 m</text>', '<text x="117" y="204">15.00 m</text>'),
    ('<text x="352" y="140">11,00 m</text>', '<text x="352" y="140">11.00 m</text>'),
    ('<text x="568" y="26">14,00 m</text>', '<text x="568" y="26">14.00 m</text>'),
    ('<text x="476" y="118">+4,2</text><text x="392" y="196">+5,6</text>', '<text x="476" y="118">+4.2</text><text x="392" y="196">+5.6</text>'),
    ('<strong>Probeer maar</strong>', '<strong>Give it a try</strong>'),
    ('<span>klik op een pand, boom, put of meetpunt, of zet een laag aan en uit</span>', '<span>click a building, tree, manhole or survey point, or switch a layer on and off</span>'),
    ('<h2>Wat ik doe</h2>', '<h2>What I do</h2>'),
    ('<p>Mijn werk draait om goede geodata: beheren, controleren en tekenen. Hieronder zie je wat dat in de praktijk betekent.</p>',
     '<p>My work is all about good geodata: managing it, checking it and drawing it. Here is what that means in practice.</p>'),
    ('<h3 class="group-title">GIS-databeheer</h3>', '<h3 class="group-title">GIS data management</h3>'),
    ("<p class=\"group-intro\">Zorgen dat de basisregistraties en beheerdata kloppen, en dat collega's er makkelijk mee kunnen werken.</p>",
     '<p class="group-intro">Making sure the base registers and asset data are correct, and that colleagues can work with them easily.</p>'),
    ('<h4>BAG en BGT</h4>', '<h4>BAG and BGT</h4>'),
    ('<p>Ik controleer of panden, wegen en terreindelen goed liggen en kloppen met de bron. Zie ik iets geks, dan zoek ik het uit en stem ik het af met het team.</p>',
     "<p>BAG and BGT are the Dutch national registers of buildings and of the large-scale topography. I check that buildings, roads and land parcels are in the right place and match the source. If something looks off, I investigate and agree on a fix with the team.</p>"),
    ('<li>Mutaties</li>', '<li>Updates</li>'),
    ('<h4>BOR en beheerdata</h4>', '<h4>Asset management data (BOR)</h4>'),
    ('<p>Beheerpaspoorten vullen voor grijs en groen, data omzetten en conversietabellen afstemmen. Zodat beheerders weten wat er buiten staat.</p>',
     "<p>Filling in asset records for paving and green spaces, converting data and aligning conversion tables, so asset managers know what's actually out there.</p>"),
    ('<li>Dataconversie</li>', '<li>Data conversion</li>'),
    ('<h4>Databeheer en datakwaliteit</h4>', '<h4>Data management and quality</h4>'),
    ('<p>Geodata beheren in een geodatabase, delen via WMS en WFS, en controles automatiseren met FME of Python. Ik schrijf op wat ik doe, zodat je team zelf verder kan.</p>',
     '<p>Managing geodata in a geodatabase, sharing it through WMS and WFS, and automating checks with FME or Python. I document what I do, so the team can carry on without me.</p>'),
    ('<h4>Kaarten en analyses</h4>', '<h4>Maps and analysis</h4>'),
    ('<p>Een beheerder of beleidsmedewerker heeft een vraag, ik maak er een kaart of analyse van. Meestal in ArcGIS Online of ArcGIS Pro, soms een eigen webkaart.</p>',
     '<p>An asset manager or policy adviser has a question, and I turn it into a map or analysis. Usually in ArcGIS Online or ArcGIS Pro, sometimes as a custom web map.</p>'),
    ('<h3 class="group-title">Technisch tekenen</h3>', '<h3 class="group-title">Technical drawing</h3>'),
    ('<p class="group-intro">Tekeningen uitwerken in AutoCAD en Civil 3D. Door mijn ervaring als landmeter weet ik hoe ingemeten data in elkaar zit.</p>',
     '<p class="group-intro">Drawings in AutoCAD and Civil 3D. My background as a land surveyor means I know how survey data is put together.</p>'),
    ('<h4>Landmeetkundig operator</h4>', '<h4>Survey CAD operator</h4>'),
    ('<p>Uitzettekeningen, matenplannen, bestek- en exploitatietekeningen. Strak getekend en klaar voor de uitvoering.</p>',
     '<p>Setting-out drawings, dimension plans, tender and land development drawings. Clean, precise and ready for construction.</p>'),
    ('<li>Matenplan</li><li>Bestek</li><li>Exploitatie</li>', '<li>Dimension plan</li><li>Tender</li><li>Land development</li>'),
    ('<h4>Volumes en 3D</h4>', '<h4>Volumes and 3D</h4>'),
    ('<p>Volumeberekeningen van graafwerk en terreinen, ook op basis van drone- en lidardata. Wegontwerp in OpenRoads.</p>',
     '<p>Volume calculations for earthworks and terrain, including from drone and lidar data. Road design in OpenRoads.</p>'),
    ('<h4>Rioolmetingen</h4>', '<h4>Sewer surveys</h4>'),
    ('<p>BOB-metingen, putten en strengen inmeten en rioolinspecties verwerken. Zo klopt je rioolbestand met wat er echt in de grond ligt.</p>',
     "<p>Invert level measurements, surveying manholes and sewer pipes, and processing sewer inspections. So the sewer database matches what's really in the ground.</p>"),
    ('<li>BOB-metingen</li><li>Rioolinspectie</li><li>Putten en strengen</li>', '<li>Invert levels</li><li>Sewer inspection</li><li>Manholes and pipes</li>'),
    ('<h4>Van tekening naar GIS</h4>', '<h4>From drawing to GIS</h4>'),
    ('<p>Ingemeten CAD-tekeningen omzetten naar bruikbare GIS-data, zoals ik doe voor de areaalgegevens van een waterbedrijf.</p>',
     "<p>Turning surveyed CAD drawings into usable GIS data, as I do for a water company's asset inventory.</p>"),
    ('<li>CAD naar GIS</li><li>Areaalgegevens</li>', '<li>CAD to GIS</li><li>Asset inventory</li>'),
    ('aria-label="Organisaties waar ik heb gewerkt"', 'aria-label="Organisations I have worked for"'),
    ('<p>Via mijn werkgever <a href="https://www.levelprofessionals.nl">LevelProfessionals</a> werkte ik onder andere voor</p>',
     '<p>Through my employer <a href="https://www.levelprofessionals.nl">LevelProfessionals</a> I have worked for, among others</p>'),
    ('<li>Gemeente Landsmeer</li>', '<li>Municipality of Landsmeer</li>'), ('<li>Gemeente Almere</li>', '<li>Municipality of Almere</li>'),
    ('<li>Gemeente Zevenaar</li>', '<li>Municipality of Zevenaar</li>'), ('<li>Gemeente Rotterdam</li>', '<li>City of Rotterdam</li>'),
    ('<h2>Ervaring</h2>', '<h2>Experience</h2>'),
    ('<p>Bijna acht jaar meten, tekenen en data beheren, in Nederland en daarvoor in Turkije.</p>',
     '<p>Almost eight years of surveying, drawing and managing data, in the Netherlands and before that in Turkey.</p>'),
    ('<div class="when">2026 – heden</div>', '<div class="when">2026 – present</div>'),
    ('<h3>GIS-databeheerder</h3>', '<h3>GIS data manager</h3>'),
    ('<p class="where">LevelProfessionals · gedetacheerd bij Gemeente Landsmeer, Gemeente Zevenaar, WMD, Gemeente Rotterdam en Utrechtse Heuvelrug</p>',
     '<p class="where">LevelProfessionals · seconded to the municipalities of Landsmeer, Zevenaar, Rotterdam and Utrechtse Heuvelrug, and to WMD</p>'),
    ('<li>Beheer en controle van geodata, zoals BAG, BGT en BOR</li>', '<li>Managing and checking geodata such as BAG, BGT and asset data</li>'),
    ('<li>Kaarten, analyses en beheerdata voor de openbare ruimte</li>', '<li>Maps, analyses and asset data for public spaces</li>'),
    ('<li>Tekenwerk in AutoCAD en kwaliteitscontroles met Python</li>', '<li>Drawings in AutoCAD and quality checks with Python</li>'),
    ('<h3>Geo/GIS-specialist</h3>', '<h3>Geo/GIS specialist</h3>'),
    ('<p class="where">Gemeente Almere</p>', '<p class="where">Municipality of Almere</p>'),
    ('<li>Uitzet-, matenplan- en huisnummertekeningen</li>', '<li>Setting-out, dimension plan and house numbering drawings</li>'),
    ('<li>Controle van BAG- en BGT-gegevens</li>', '<li>Checking BAG and BGT data</li>'),
    ('<li>Automatische controles met FME</li>', '<li>Automated checks with FME</li>'),
    ('<h3>Geo-specialist</h3>', '<h3>Geo specialist</h3>'),
    ('<p class="where">LevelProfessionals · voor Gasunie, De Romein (Veendam) en WMD</p>', '<p class="where">LevelProfessionals · for Gasunie, De Romein (Veendam) and WMD</p>'),
    ('<li>Volumeberekeningen in Civil 3D, ook op basis van drone- en lidardata</li>', '<li>Volume calculations in Civil 3D, including from drone and lidar data</li>'),
    ('<li>Landmeten en tekenwerk in AutoCAD</li>', '<li>Land surveying and drawings in AutoCAD</li>'),
    ('<h3>Landmeter en technisch tekenaar</h3>', '<h3>Land surveyor and technical draughtsman</h3>'),
    ('<p class="where">Onderaannemers van Renaissance Construction, Izmir en Marmaris</p>', '<p class="where">Subcontractors of Renaissance Construction, Izmir and Marmaris</p>'),
    ('<li>Maatvoering en tekenwerk voor 2000+ aluminium kozijnen en 6 glazen gevelconstructies</li>', '<li>Setting out and drawings for 2,000+ aluminium frames and 6 glass façade structures</li>'),
    ('<li>Laatste 6 maanden als site manager</li>', '<li>Site manager for the last 6 months</li>'),
    ('alt="Portret van Enes Demir"', 'alt="Portrait of Enes Demir"'),
    ('<h2 style="margin-bottom:20px">Over mij</h2>', '<h2 style="margin-bottom:20px">About me</h2>'),
    ('<p>Ik heb landmeetkunde gestudeerd in Izmir en daarna in Groningen een master gedaan in Smart Systems Engineering. In Turkije stond ik als landmeter op de bouw. Nu werk ik bij LevelProfessionals en ben ik gedetacheerd bij gemeenten en netbeheerders.</p>',
     '<p>I studied geomatics engineering in Izmir and then did a master\'s in Smart Systems Engineering in Groningen. In Turkey I worked as a land surveyor on construction sites. Today I work for LevelProfessionals and am seconded to municipalities and utility companies.</p>'),
    ('<p>In mijn vrije tijd ontdek ik de kracht van AI, ICT en programmeren. Wat ik daarbij leer en bouw, deel ik hier: cursussen, artikelen en open-source tools. Dit zijn eigen projecten, los van mijn werk voor LevelProfessionals en opdrachtgevers.</p>',
     '<p>In my spare time I explore what AI, IT and programming can do. What I learn and build along the way, I share here: courses, articles and open-source tools. These are personal projects, separate from my work for LevelProfessionals and its clients.</p>'),
    ('<p>Wat ik mooi vind aan dit vak? Dat je iets buiten inmeet en het een paar dagen later terugziet op de kaart. Ik werk graag precies, stel liever één vraag te veel dan te weinig en schrijf dingen op, zodat anderen er ook mee verder kunnen.</p>',
     "<p>What I love about this field? You measure something outside and a few days later you see it back on the map. I like to work precisely, I'd rather ask one question too many than one too few, and I write things down so others can build on them.</p>"),
    ('<h3>Opleiding</h3>', '<h3>Education</h3>'),
    ('<h3>Cursussen</h3>', '<h3>Courses</h3>'),
    ('<li>Spatial Databases met PostGIS en QGIS (2023)</li>', '<li>Spatial Databases with PostGIS and QGIS (2023)</li>'),
    ('<h3>Talen</h3>', '<h3>Languages</h3>'),
    ('<p>Nederlands en Engels zeer goed, Turks moedertaal</p>', '<p>Dutch and English fluent, Turkish native</p>'),
    ('<h2>Projecten</h2>', '<h2>Projects</h2>'),
    ('<p>Projecten waar ik aan heb gewerkt, in het veld en achter het scherm. Meer staat in mijn <a href="notities/portfolio.html">portfolio</a>.</p>',
     '<p>Projects I have worked on, in the field and behind the screen. More in my <a href="notities/portfolio.html">portfolio</a>.</p>'),
    ('alt="Wereldkaart met de toegang tot elektriciteit per land in 2022"', 'alt="World map showing access to electricity by country in 2022"'),
    ('<p class="date">GIS-animatie · Wereldbank-data</p>', '<p class="date">GIS animation · World Bank data</p>'),
    ('>Toegang tot elektriciteit, 1990 tot 2022</a></h3>', '>Access to electricity, 1990 to 2022</a></h3>'),
    ('<p>Een geanimeerde wereldkaart: dertig jaar groei in toegang tot stroom, in minder dan een minuut.</p>', '<p>An animated world map: thirty years of growth in access to electricity, in under a minute.</p>'),
    ('<span class="more" aria-hidden="true">Bekijk de animatie</span>', '<span class="more" aria-hidden="true">Watch the animation</span>'),
    ('alt="Python-notebook met geluidsclassificatie"', 'alt="Python notebook with sound classification"'),
    ('>Geluidsopnames classificeren</a></h3>', '>Classifying sound recordings</a></h3>'),
    ('<p>2000 geluidsopnames ingedeeld in vijf klassen met een Support Vector Machine en k-means.</p>', '<p>2,000 sound recordings sorted into five classes with a Support Vector Machine and k-means.</p>'),
    ('<span class="more" aria-hidden="true">Bekijk het project</span>', '<span class="more" aria-hidden="true">View the project</span>'),
    ('alt="Glazen dakconstructie van Hilltown Mall"', 'alt="Glass roof structure of Hilltown Mall"'),
    ('<p class="date">Landmeten · 2018–2020</p>', '<p class="date">Land surveying · 2018–2020</p>'),
    ('>Glazen dak Hilltown Mall</a></h3>', '>Glass roof of Hilltown Mall</a></h3>'),
    ("<p>Als hoofdlandmeter zette ik zo'n 2000 glas- en aluminiumdelen uit voor het dak van dit winkelcentrum.</p>",
     '<p>As lead surveyor I set out some 2,000 glass and aluminium parts for the roof of this shopping centre.</p>'),
    ('<span class="more" aria-hidden="true">Meer in mijn portfolio</span>', '<span class="more" aria-hidden="true">More in my portfolio</span>'),
    ('>Alle projecten</a></p>', '>All projects</a></p>'),
    ('<h2>Artikelen</h2>', '<h2>Articles</h2>'),
    ('<p>Wat ik de laatste tijd heb geschreven over geo-informatie, meettechniek en software.</p>',
     '<p>What I have written lately about geo-information, measurement and software. The articles themselves are in Dutch; your browser can translate them.</p>'),
    ('alt="Schema van geo-informatie in Nederland: een gedeeld fundament met tien werkvelden eromheen"', 'alt="Diagram of geo-information in the Netherlands: a shared foundation with ten fields around it"'),
    ('<p class="date">19 november 2026</p>', '<p class="date">19 November 2026 · in Dutch</p>'),
    ('>Geo-informatie in Nederland: een overzicht</a></h3>', '>Geo-information in the Netherlands: an overview</a></h3>'),
    ('<p>Van gemeenten en waterschappen tot het KNMI en de Dienst der Hydrografie: waar geo-informatie overal in zit, en welk fundament al die werkvelden delen.</p>',
     '<p>From municipalities and water boards to the national weather service and the hydrographic office: where geo-information is used, and the foundation all those fields share.</p>'),
    ('<span class="more" aria-hidden="true">Lees verder</span>', '<span class="more" aria-hidden="true">Read more</span>'),
    ('alt="Geanimeerde uitsnede van de kaart De Bureaustad: een bureau van bovenaf, verdeeld in zones"', 'alt="Animated extract of the map Desk City: a desk seen from above, divided into zones"'),
    ('<p class="date">10 november 2026</p>', '<p class="date">10 November 2026 · in Dutch</p>'),
    ('>De Bureaustad: een kaart van mijn bureau</a></h3>', '>Desk City: a map of my desk</a></h3>'),
    ('<p>Ik besloot het gebied te karteren dat ik het beste ken: mijn eigen bureau. Een stad zonder reistijd, met één koffieknooppunt en een coördinatenstelsel dat altijd klopt.</p>',
     '<p>I decided to map the area I know best: my own desk. A city with no commute, one coffee hub and a coordinate system that is always right.</p>'),
    ('alt="Schema van een processor die opdrachten uit het geheugen haalt en uitvoert"', 'alt="Diagram of a processor fetching and executing instructions from memory"'),
    ('<p class="date">7 oktober 2026</p>', '<p class="date">7 October 2026 · in Dutch</p>'),
    ('>Van schakelaar tot processor: hoe je laptop rekent</a></h3>', '>From switch to processor: how your laptop computes</a></h3>'),
    ('<p>Logische poorten om zelf aan te klikken, optellen in bits en wat de processor miljarden keren per seconde doet.</p>',
     '<p>Logic gates you can click yourself, adding in bits, and what the processor does billions of times a second.</p>'),
    ('>Alle artikelen</a></p>', '>All articles</a></p>'),
    ('<h2>Cursussen</h2>', '<h2>Courses</h2>'),
    ('<p>Leer het vak zelf, met kaarten en visualisaties die je zelf bedient.</p>', '<p>Learn the trade yourself, with maps and visualisations you control. The courses are in Dutch.</p>'),
    ('alt="Startscherm van de cursus GIS en Remote Sensing met gestapelde kaartlagen"', 'alt="Start screen of the GIS and Remote Sensing course with stacked map layers"'),
    ('<p class="date">Interactieve cursus · 15 modules</p>', '<p class="date">Interactive course · 15 modules · in Dutch</p>'),
    ('<p>Van RD en Lambert tot terreinanalyse, satellietbeelden en GNSS. Met live visualisaties, een woordenlijst, praktijkproblemen en projecten.</p>',
     '<p>From the Dutch and Belgian coordinate systems to terrain analysis, satellite imagery and GNSS. With live visualisations, a glossary, practice problems and projects.</p>'),
    ('<span class="more" aria-hidden="true">Start de cursus</span>', '<span class="more" aria-hidden="true">Start the course</span>'),
    ('alt="Startscherm van de cursus MOVE3 met een meetnet en foutellipsen"', 'alt="Start screen of the MOVE3 course with a survey network and error ellipses"'),
    ('<p class="date">Interactieve cursus · 16 modules</p>', '<p class="date">Interactive course · 16 modules · in Dutch</p>'),
    ('>MOVE3: netwerken vereffenen en toetsen</a></h3>', '>MOVE3: adjusting and testing survey networks</a></h3>'),
    ('<p>Van je eerste meetnet tot datasnooping, MDB, BNR, 3D en GNSS. Met een live vereffening, oefendata voor MOVE3 die automatisch wordt nagekeken, twaalf praktijkprojecten en een eindtoets.</p>',
     '<p>From your first survey network to data snooping, MDB, BNR, 3D and GNSS. With a live adjustment, MOVE3 practice data that is checked automatically, twelve practical projects and a final test.</p>'),
    ('aria-label="FME: van beginner tot expert, binnenkort beschikbaar"', 'aria-label="FME: from beginner to expert, coming soon"'),
    ('alt="Startscherm van de cursus FME met een workspace waar features doorheen stromen"', 'alt="Start screen of the FME course with a workspace that features flow through"'),
    ('<span class="lockbadge" aria-hidden="true">🔒 Binnenkort</span>', '<span class="lockbadge" aria-hidden="true">🔒 Coming soon</span>'),
    ('<p class="date">Interactieve cursus · binnenkort</p>', '<p class="date">Interactive course · coming soon</p>'),
    ('<h3>FME: van beginner tot expert</h3>', '<h3>FME: from beginner to expert</h3>'),
    ('<p>Van je eerste workspace tot FME Flow. Met experimenten, oefenopdrachten in echte FME die automatisch worden nagekeken, en een eindtoets.</p>',
     '<p>From your first workspace to FME Flow. With experiments, exercises in real FME that are checked automatically, and a final test.</p>'),
    ('<span class="more">🔒 Binnenkort beschikbaar</span>', '<span class="more">🔒 Coming soon</span>'),
    ('>Alle cursussen</a></p>', '>All courses</a></p>'),
    ('<h2>Notities</h2>', '<h2>Notes</h2>'),
    ('<p>Samenvattingen en aantekeningen over mijn vak. Meer staat bij <a href="notities/index.html">alle artikelen</a>.</p>',
     '<p>Summaries and notes about my field, in Dutch. More under <a href="notities/index.html">all articles</a>.</p>'),
    ('alt="Schema van IMU, AHRS en INS"', 'alt="Diagram of IMU, AHRS and INS"'),
    ('<h3>IMU, AHRS en INS</h3>', '<h3>IMU, AHRS and INS</h3>'),
    ('<p>Wat is het verschil, en waarom doet het ertoe bij drone- en lidardata? Mijn samenvatting.</p>', '<p>What is the difference, and why does it matter for drone and lidar data? My summary.</p>'),
    ('>Lees de notitie</a>', '>Read the note</a>'),
    ('alt="Werkplek met kaarten"', 'alt="Workspace with maps"'),
    ('<p>Mijn aantekeningen bij een paper over AI in de geomatica.</p>', '<p>My notes on a paper about AI in geomatics.</p>'),
    ('<p>Wil je praten over geo-informatie, een van mijn artikelen of een cursus? Stuur me een bericht.</p>',
     '<p>Want to talk about geo-information, one of my articles or a course? Send me a message.</p>'),
    ("fmt(n) { return n.toLocaleString('nl-NL'", "fmt(n) { return n.toLocaleString('en-GB'"),
    ("'Uitzetpunt P' + (i + 1) + '|Uitzetten|X ' + fmt(c.x) + '|Y ' + fmt(c.y) + '|Stelsel: RD New'",
     "'Setting-out point P' + (i + 1) + '|Setting out|X ' + fmt(c.x) + '|Y ' + fmt(c.y) + '|System: RD New (Dutch grid)'"),
]

# ---------------------------------------------------------------- projects
PROJECTS = [
    ('<html lang="nl">', '<html lang="en">'),
    ('<title>Projecten, Enes Demir</title>', '<title>Projects, Enes Demir</title>'),
    ('content="Projecten van Enes Demir in geo-informatie, landmeten en machine learning, van een geanimeerde wereldkaart tot het glazen dak van Hilltown Mall."',
     'content="Projects by Enes Demir in geo-information, land surveying and machine learning, from an animated world map to the glass roof of Hilltown Mall."'),
    ('<h1>Projecten</h1>', '<h1>Projects</h1>'),
    ('<p>Al mijn projecten op één plek, in het veld en achter het scherm: van een geanimeerde wereldkaart tot de maatvoering van een glazen dak. Per project staat erbij hoe het gemaakt is en met welke data.</p>',
     '<p>All my projects in one place, in the field and behind the screen: from an animated world map to setting out a glass roof. Each project explains how it was made and with which data.</p>'),
    ('<span class="tag">3D-viewer · open geodata · gemaakt met AI · 2026</span>', '<span class="tag">3D viewer · open geodata · made with AI · 2026</span>'),
    ('>Landsmeer in 3D</a></h2>', '>Landsmeer in 3D</a></h2>'),
    ('<p>Een 3D-model van een hele gemeente uit open geodata: panden, openbare ruimte, verkeersborden, percelen, zon en schaduw. Zoeken, meten en per laag objecten selecteren.</p>',
     '<p>A 3D model of an entire municipality built from open geodata: buildings, public space, traffic signs, land parcels, sun and shadow. Search, measure and select objects by layer. The viewer is in Dutch.</p>'),
    ('<li>🔒 Met wachtwoord</li>', '<li>🔒 Password protected</li>'), ('<li>Kadaster</li>', '<li>Land registry</li>'),
    ('<span class="more" aria-hidden="true">Openen met wachtwoord</span>', '<span class="more" aria-hidden="true">Open with password</span>'),
    ('alt="Wereldkaart met de toegang tot elektriciteit per land in 2022"', 'alt="World map showing access to electricity by country in 2022"'),
    ('<span class="tag">GIS-animatie · Wereldbank-data</span>', '<span class="tag">GIS animation · World Bank data</span>'),
    ('>Toegang tot elektriciteit, 1990 tot 2022</a></h2>', '>Access to electricity, 1990 to 2022</a></h2>'),
    ('<p>Een geanimeerde wereldkaart die laat zien hoe de toegang tot stroom per land groeide. Dertig jaar trend in minder dan een minuut.</p>',
     '<p>An animated world map showing how access to electricity grew in each country. A thirty-year trend in under a minute.</p>'),
    ('<li>Cartografie</li><li>Animatie</li>', '<li>Cartography</li><li>Animation</li>'),
    ('<span class="more" aria-hidden="true">Bekijk de animatie</span>', '<span class="more" aria-hidden="true">Watch the animation</span>'),
    ('alt="Python-notebook met geluidsclassificatie"', 'alt="Python notebook with sound classification"'),
    ('>Geluidsopnames classificeren</a></h2>', '>Classifying sound recordings</a></h2>'),
    ('<p>2000 geluidsopnames ingedeeld in vijf klassen met een Support Vector Machine en k-means, en vergeleken hoe instellingen en kenmerken het resultaat veranderen.</p>',
     '<p>2,000 sound recordings sorted into five classes with a Support Vector Machine and k-means, comparing how settings and features change the result.</p>'),
    ('<span class="more" aria-hidden="true">Bekijk het project</span>', '<span class="more" aria-hidden="true">View the project</span>'),
    ('alt="Glazen dakconstructie van Hilltown Mall"', 'alt="Glass roof structure of Hilltown Mall"'),
    ('<span class="tag">Landmeten · uitzetten · 2018–2020</span>', '<span class="tag">Land surveying · setting out · 2018–2020</span>'),
    ('>Glazen dak Hilltown Mall, Izmir</a></h2>', '>Glass roof of Hilltown Mall, Izmir</a></h2>'),
    ("<p>Als hoofdlandmeter en tekenaar zette ik zo'n 2000 glas- en aluminiumdelen uit voor het glazen dak van een van de grootste winkelcentra van Turkije, plus de maatvoering van 6 grote gevelconstructies.</p>",
     "<p>As lead surveyor and draughtsman I set out some 2,000 glass and aluminium parts for the glass roof of one of Turkey's largest shopping centres, plus the dimensions of 6 large façade structures.</p>"),
    ('<li>Landmeten</li><li>AutoCAD</li><li>Maatvoering</li>', '<li>Land surveying</li><li>AutoCAD</li><li>Setting out</li>'),
    ('alt="Ontwerp van een wegknooppunt op een terreinmodel in OpenRoads"', 'alt="Design of a road junction on a terrain model in OpenRoads"'),
    ('<span class="tag">OpenRoads Designer · puntenwolk</span>', '<span class="tag">OpenRoads Designer · point cloud</span>'),
    ('>Terreinmodel uit een puntenwolk</a></h2>', '>Terrain model from a point cloud</a></h2>'),
    ('<p>Een terreinmodel gemaakt uit een puntenwolk (.pod) in OpenRoads Designer, als basis voor wegontwerp.</p>',
     '<p>A terrain model built from a point cloud (.pod) in OpenRoads Designer, as the basis for road design.</p>'),
    ('<li>OpenRoads</li><li>Puntenwolk</li><li>DTM</li>', '<li>OpenRoads</li><li>Point cloud</li><li>DTM</li>'),
    ('>Mijn portfolio</a></h2>', '>My portfolio</a></h2>'),
    ("<p>Alle projecten die ik mag delen op één pagina, met video's, foto's en uitleg over hoe ze gemaakt zijn. Werk voor gemeenten en bedrijven staat hier meestal niet bij.</p>",
     '<p>All the projects I can share on one page, with videos, photos and an explanation of how they were made. Work for municipalities and companies is usually not included.</p>'),
    ("<li>4 projecten</li><li>Video</li><li>Foto's</li>", '<li>4 projects</li><li>Video</li><li>Photos</li>'),
    ('<span class="more" aria-hidden="true">Open het portfolio</span>', '<span class="more" aria-hidden="true">Open the portfolio</span>'),
]

PORTFOLIO = [
    ('<html lang="nl">', '<html lang="en">'),
    ('<title>Portfolio | Enes Demir</title>', '<title>Portfolio | Enes Demir</title>'),
    ('content="Projecten van Enes Demir: een GIS-animatie van de toegang tot elektriciteit, machine learning op geluidsdata, de maatvoering van een glazen dak en een terreinmodel uit een puntenwolk."',
     'content="Projects by Enes Demir: a GIS animation of access to electricity, machine learning on sound data, setting out a glass roof and a terrain model from a point cloud."'),
    ('>Alle projecten</a>', '>All projects</a>'),
    ('<p class="lead">Een paar projecten waar ik aan heb gewerkt, van een geanimeerde wereldkaart tot de maatvoering van een glazen dak. Werk voor gemeenten en bedrijven kan ik meestal niet laten zien, dit zijn projecten die ik wel mag delen.</p>',
     "<p class=\"lead\">A few projects I have worked on, from an animated world map to setting out a glass roof. I usually can't show work for municipalities and companies; these are projects I am free to share.</p>"),
    ('<h2>Toegang tot elektriciteit, 1990 tot 2022</h2>', '<h2>Access to electricity, 1990 to 2022</h2>'),
    ('<p class="facts-line">GIS-animatie · data van de Wereldbank</p>', '<p class="facts-line">GIS animation · World Bank data</p>'),
    ('Je browser kan deze video niet afspelen.', "Your browser can't play this video."),
    ('<figcaption>Elk beeld is een jaar. Hoe donkerder het land, hoe kleiner het deel van de bevolking met elektriciteit.</figcaption>',
     '<figcaption>Each frame is one year. The darker the country, the smaller the share of the population with electricity.</figcaption>'),
    ('<p>Deze kaart laat zien hoe de toegang tot elektriciteit wereldwijd groeide tussen 1990 en 2022. Ik gebruikte de cijfers van de Wereldbank en kleurde elk land per jaar naar het percentage van de bevolking met stroom.</p>',
     "<p>This map shows how access to electricity grew worldwide between 1990 and 2022. I used World Bank figures and coloured each country, year by year, by the percentage of its population with electricity.</p>"),
    ("<p>Je ziet vooral in Afrika ten zuiden van de Sahara en delen van Azië dat de toegang lang achterbleef en daarna flink verbeterde. Zo'n animatie maakt een trend van dertig jaar in minder dan een minuut zichtbaar.</p>",
     '<p>Especially in sub-Saharan Africa and parts of Asia you can see access lagging behind for a long time and then improving sharply. An animation like this makes a thirty-year trend visible in under a minute.</p>'),
    ('<h2>Geluidsopnames classificeren met machine learning</h2>', '<h2>Classifying sound recordings with machine learning</h2>'),
    ('<p class="facts-line">Python · Support Vector Machine en k-means</p>', '<p class="facts-line">Python · Support Vector Machine and k-means</p>'),
    ('<figcaption>Een korte rondleiding door het notebook.</figcaption>', '<figcaption>A short tour of the notebook.</figcaption>'),
    ('<p>In dit project heb ik 2000 geluidsopnames ingedeeld in vijf klassen. Ik haalde kenmerken uit het geluid en trainde daarmee twee modellen: een Support Vector Machine, die leert van gelabelde voorbeelden, en k-means, dat zelf groepen zoekt.</p>',
     '<p>In this project I sorted 2,000 sound recordings into five classes. I extracted features from the audio and trained two models with them: a Support Vector Machine, which learns from labelled examples, and k-means, which finds groups on its own.</p>'),
    ('<p>Daarna heb ik gekeken hoe de resultaten veranderen als je andere algoritmes, instellingen of kenmerken kiest. Het werk zit in een Python-notebook met onder andere librosa en scikit-learn.</p>',
     '<p>Then I looked at how the results change when you choose different algorithms, settings or features. The work is in a Python notebook using librosa and scikit-learn, among others.</p>'),
    ('<h2>Glazen dak van Hilltown Mall, Izmir</h2>', '<h2>Glass roof of Hilltown Mall, Izmir</h2>'),
    ('<p class="facts-line">Maatvoering · hoofdlandmeter</p>', '<p class="facts-line">Setting out · lead surveyor</p>'),
    ('alt="Glazen dakconstructie van winkelcentrum Hilltown in Izmir"', 'alt="Glass roof structure of the Hilltown shopping centre in Izmir"'),
    ("<p>Voor dit winkelcentrum was ik hoofdlandmeter bij het plaatsen van het glazen dak. Ik zette zo'n 2000 glas- en aluminiumdelen uit en deed het tekenwerk voor de kozijnen en zes glazen gevelconstructies. Een project waar elke millimeter telde.</p>",
     '<p>For this shopping centre I was lead surveyor during the installation of the glass roof. I set out some 2,000 glass and aluminium parts and did the drawings for the frames and six glass façade structures. A project where every millimetre counted.</p>'),
    ('<h2>Terreinmodel uit een puntenwolk</h2>', '<h2>Terrain model from a point cloud</h2>'),
    ('<p class="facts-line">OpenRoads Designer · puntenwolk (.pod)</p>', '<p class="facts-line">OpenRoads Designer · point cloud (.pod)</p>'),
    ('<p>In OpenRoads Designer maakte ik een terreinmodel op basis van een puntenwolk. Hoe dat werkt en waar je op let, staat in <a href="openroads.html">mijn notitie over OpenRoads</a>.</p>',
     '<p>In OpenRoads Designer I built a terrain model from a point cloud. How that works and what to watch out for is in <a href="openroads.html">my note on OpenRoads</a> (in Dutch).</p>'),
]

ARTICLES = [
    ('<html lang="nl">', '<html lang="en">'),
    ('<title>Artikelen, Enes Demir</title>', '<title>Articles, Enes Demir</title>'),
    ('content="Artikelen van Enes Demir over geo-informatie, meettechniek en software, met animaties en interactieve uitleg."',
     'content="Articles by Enes Demir about geo-information, measurement and software, with animations and interactive explanations."'),
    ('<h1>Artikelen</h1>', '<h1>Articles</h1>'),
    ('<p>Wat ik schrijf over geo-informatie, meettechniek en software: uitleg met animaties en dingen om zelf aan te klikken, samenvattingen van papers en werknotities. Mijn projecten staan bij <a href="../projecten/index.html">Projecten</a>.</p>',
     '<p>What I write about geo-information, measurement and software: explanations with animations and things to click yourself, paper summaries and work notes. The articles are written in Dutch; your browser can translate them for you. My projects are under <a href="../projecten/index.html">Projects</a>.</p>'),
    ('aria-label="Filter op onderwerp"', 'aria-label="Filter by topic"'),
    ('data-f="">Alles</button>', 'data-f="">All</button>'),
    ('data-f="Geo-informatie">Geo-informatie</button>', 'data-f="geo">Geo-information</button>'),
    ('data-f="Meettechniek">Meettechniek</button>', 'data-f="measure">Measurement</button>'),
    ('data-f="Techniek uitgelegd">Techniek uitgelegd</button>', 'data-f="explained">Technology explained</button>'),
    ('data-f="Werknotitie">Werknotitie</button>', 'data-f="work">Work notes</button>'),
    ('data-f="Persoonlijk">Persoonlijk</button>', 'data-f="personal">Personal</button>'),
    ('data-cat="Geo-informatie"', 'data-cat="geo"'), ('data-cat="Meettechniek"', 'data-cat="measure"'),
    ('data-cat="Techniek uitgelegd"', 'data-cat="explained"'), ('data-cat="Werknotitie"', 'data-cat="work"'), ('data-cat="Persoonlijk"', 'data-cat="personal"'),
    ('<span class="tag">Geo-informatie · 19 november 2026</span>', '<span class="tag">Geo-information · 19 November 2026</span>'),
    ('alt="Schema van geo-informatie in Nederland met tien werkvelden"', 'alt="Diagram of geo-information in the Netherlands with ten fields"'),
    ('>Geo-informatie in Nederland: een overzicht</a></h2>', '>Geo-information in the Netherlands: an overview</a></h2>'),
    ('<p>Het gedeelde fundament en tien werkvelden: gemeenten, water, weer, ondergrond, kabels, mobiliteit, landbouw, veiligheid, statistiek en vastgoed.</p>',
     '<p>The shared foundation and ten fields: municipalities, water, weather, subsurface, cables, mobility, agriculture, safety, statistics and real estate.</p>'),
    ('<span class="more" aria-hidden="true">Lees verder</span>', '<span class="more" aria-hidden="true">Read (in Dutch)</span>'),
    ('alt="Geanimeerde kaart van een bureau, verdeeld in zones"', 'alt="Animated map of a desk, divided into zones"'),
    ('<span class="tag">Geo-informatie · 10 november 2026</span>', '<span class="tag">Geo-information · 10 November 2026</span>'),
    ('>De Bureaustad: een kaart van mijn bureau</a></h2>', '>Desk City: a map of my desk</a></h2>'),
    ('<p>Een knipoog-kaart van de werkplek van een GIS-medewerker, met zones, kerninfrastructuur en stadsstatistieken.</p>',
     "<p>A tongue-in-cheek map of a GIS worker's desk, with zones, core infrastructure and city statistics.</p>"),
    ('<li>Cartografie</li><li>Animatie</li>', '<li>Cartography</li><li>Animation</li>'),
    ('alt="Schema van een processor"', 'alt="Diagram of a processor"'),
    ('<span class="tag">Techniek uitgelegd · 7 oktober 2026</span>', '<span class="tag">Technology explained · 7 October 2026</span>'),
    ('>Van schakelaar tot processor: hoe je laptop rekent</a></h2>', '>From switch to processor: how your laptop computes</a></h2>'),
    ('<p>Logische poorten om zelf aan te klikken, optellen in bits en wat de processor miljarden keren per seconde doet.</p>',
     '<p>Logic gates you can click yourself, adding in bits, and what the processor does billions of times a second.</p>'),
    ('<li>Logische poorten</li><li>Bits</li>', '<li>Logic gates</li><li>Bits</li>'),
    ('alt="Grafiek van kleinste kwadraten"', 'alt="Least squares chart"'),
    ('<span class="tag">Meettechniek · 19 augustus 2026</span>', '<span class="tag">Measurement · 19 August 2026</span>'),
    ('>Numerieke analyse in de geomatica, simpel uitgelegd</a></h2>', '>Numerical analysis in geomatics, simply explained</a></h2>'),
    ('<p>Waarom coördinaten centimeters kwijtraken, hoe meetfouten doorwerken, kleinste kwadraten, interpoleren en volumes berekenen.</p>',
     '<p>Why coordinates lose centimetres, how measurement errors propagate, least squares, interpolation and volume calculation.</p>'),
    ('<li>Kleinste kwadraten</li><li>Interpolatie</li>', '<li>Least squares</li><li>Interpolation</li>'),
    ('alt="Animatie van sinusgolven die samen een blokgolf vormen"', 'alt="Animation of sine waves combining into a square wave"'),
    ('<span class="tag">Techniek uitgelegd · 10 juni 2026</span>', '<span class="tag">Technology explained · 10 June 2026</span>'),
    ('>De Fouriertransformatie, simpel uitgelegd</a></h2>', '>The Fourier transform, simply explained</a></h2>'),
    ('<p>Van signaal naar recept: golven mengen, ruis wegfilteren en het ritme van lopen uit echte data halen.</p>',
     '<p>From signal to recipe: mixing waves, filtering out noise and extracting the rhythm of walking from real data.</p>'),
    ('<li>Signaalverwerking</li><li>Interactief</li>', '<li>Signal processing</li><li>Interactive</li>'),
    ('alt="Grafiek van een voorspelling en meting die samen een schatting geven"', 'alt="Chart of a prediction and a measurement combining into an estimate"'),
    ('<span class="tag">Meettechniek · 15 april 2026</span>', '<span class="tag">Measurement · 15 April 2026</span>'),
    ('>Het Kalmanfilter, simpel uitgelegd</a></h2>', '>The Kalman filter, simply explained</a></h2>'),
    ('<p>Voorspellen, meten en combineren, met een gif en een simulatie waar je zelf aan de knoppen draait.</p>',
     '<p>Predict, measure and combine, with a GIF and a simulation where you turn the knobs yourself.</p>'),
    ('<li>Kalmanfilter</li><li>Simulatie</li>', '<li>Kalman filter</li><li>Simulation</li>'),
    ('alt="Gemeten looproute van een voetganger"', 'alt="Measured walking route of a pedestrian"'),
    ('<span class="tag">Meettechniek · 11 maart 2026</span>', '<span class="tag">Measurement · 11 March 2026</span>'),
    ('>Voetgangersnavigatie met één bewegingssensor</a></h2>', '>Pedestrian navigation with a single motion sensor</a></h2>'),
    ('<p>Mijn eindopdracht Data Fusion Architectures: een voetganger volgen met een IMU en een Kalmanfilter. Met echte meetdata en een eerlijke terugblik.</p>',
     '<p>My final assignment for Data Fusion Architectures: tracking a pedestrian with an IMU and a Kalman filter. With real measurement data and an honest look back.</p>'),
    ('alt="Luchtfoto van graafmachines in een groeve"', 'alt="Aerial photo of excavators in a quarry"'),
    ('<span class="tag">Meettechniek · 18 februari 2026</span>', '<span class="tag">Measurement · 18 February 2026</span>'),
    ('>Hoe werkt een INS? Specificaties en praktijk, simpel uitgelegd</a></h2>', '>How does an INS work? Specifications and practice, simply explained</a></h2>'),
    ('<p>Wat betekenen gyro-bias, random walk, RTK en CEP, en hoe werkt een INS in een drone of meetauto? Met bewegende voorbeelden.</p>',
     '<p>What do gyro bias, random walk, RTK and CEP mean, and how does an INS work in a drone or survey vehicle? With animated examples.</p>'),
    ('alt="Schema van IMU, AHRS en INS"', 'alt="Diagram of IMU, AHRS and INS"'),
    ('<span class="tag">Meettechniek · 14 januari 2026</span>', '<span class="tag">Measurement · 14 January 2026</span>'),
    ('>IMU, AHRS en INS: wat is het verschil?</a></h2>', '>IMU, AHRS and INS: what is the difference?</a></h2>'),
    ('<p>Drie termen die vaak door elkaar lopen bij drones, mobile mapping en robots. Wat er in elk systeem zit en wat je eruit krijgt.</p>',
     '<p>Three terms that often get mixed up in drones, mobile mapping and robotics. What is inside each system and what you get out of it.</p>'),
    ('alt="Bord met de tekst Love to learn"', 'alt="Sign with the text Love to learn"'),
    ('<span class="tag">Persoonlijk · 2023</span>', '<span class="tag">Personal · 2023</span>'),
    ('>Mijn doelen voor 2023</a></h2>', '>My goals for 2023</a></h2>'),
    ('<p>Wat ik dat jaar wilde leren, van PostGIS tot het Kalmanfilter, met een terugblik.</p>',
     '<p>What I wanted to learn that year, from PostGIS to the Kalman filter, with a look back.</p>'),
    ('<li>Leren</li><li>PostGIS</li>', '<li>Learning</li><li>PostGIS</li>'),
    ('alt="Handen die een kaart bestuderen"', 'alt="Hands studying a map"'),
    ('<span class="tag">Geo-informatie · 29 december 2022</span>', '<span class="tag">Geo-information · 29 December 2022</span>'),
    ('>GeoAI: kunstmatige intelligentie voor geodata</a></h2>', '>GeoAI: artificial intelligence for geodata</a></h2>'),
    ('<p>Samenvatting van een reviewpaper: welke AI-methodes werken voor beelden en puntenwolken, en wat nog niet goed gaat.</p>',
     "<p>Summary of a review paper: which AI methods work for imagery and point clouds, and what doesn't work well yet.</p>"),
    ('<li>AI</li><li>Puntenwolken</li>', '<li>AI</li><li>Point clouds</li>'),
    ('alt="Wegontwerp op een terreinmodel in OpenRoads"', 'alt="Road design on a terrain model in OpenRoads"'),
    ('<span class="tag">Werknotitie</span>\n          <h2><a href="openroads.html">OpenRoads Designer: een terreinmodel uit een puntenwolk</a></h2>',
     '<span class="tag">Work note</span>\n          <h2><a href="openroads.html">OpenRoads Designer: a terrain model from a point cloud</a></h2>'),
    ('<p>Hoe je van een .pod-puntenwolk een terreinmodel maakt, en waar je op let bij het filteren.</p>',
     '<p>How to turn a .pod point cloud into a terrain model, and what to watch for when filtering.</p>'),
    ('<li>OpenRoads</li><li>Puntenwolk</li>', '<li>OpenRoads</li><li>Point cloud</li>'),
    ('alt="Notitieblok en koffie op een bureau"', 'alt="Notebook and coffee on a desk"'),
    ('<span class="tag">Werknotitie</span>\n          <h2><a href="mac-sneltoetsen.html">Sneltoetsen voor je Mac</a></h2>',
     '<span class="tag">Work note</span>\n          <h2><a href="mac-sneltoetsen.html">Keyboard shortcuts for your Mac</a></h2>'),
    ('<p>De sneltoetsen die ik elke dag gebruik.</p>', '<p>The shortcuts I use every day.</p>'),
]

COURSES = [
    ('<html lang="nl">', '<html lang="en">'),
    ('<title>Cursussen, Enes Demir</title>', '<title>Courses, Enes Demir</title>'),
    ('content="Gratis interactieve cursussen van Enes Demir over GIS, remote sensing, FME, MOVE3 en geo-informatie."',
     'content="Free interactive courses by Enes Demir on GIS, remote sensing, FME, MOVE3 and geo-information (in Dutch)."'),
    ('content="Gratis cursus GIS & Remote Sensing"', 'content="Free GIS & Remote Sensing course"'),
    ('content="14 interactieve modules: van projecties en terreinanalyse tot satellietbeelden en GNSS. Met live kaarten, quizzen en bronnen."',
     'content="Interactive modules, from projections and terrain analysis to satellite imagery and GNSS. With live maps, quizzes and sources (in Dutch)."'),
    ('<h1>Cursussen</h1>', '<h1>Courses</h1>'),
    ('<p>Gratis cursussen om het vak zelf te leren, met kaarten en visualisaties die je zelf bedient. Je voortgang wordt alleen in je eigen browser bewaard.</p>',
     '<p>Free courses to learn the trade yourself, with maps and visualisations you control. Your progress is stored only in your own browser. The courses are taught in Dutch, with examples from the Netherlands and Belgium.</p>'),
    ('alt="Startscherm van de cursus GIS en Remote Sensing met gestapelde kaartlagen"', 'alt="Start screen of the GIS and Remote Sensing course with stacked map layers"'),
    ('<span class="tag">15 modules · woordenlijst met 188 begrippen · voorbeelden uit NL en BE</span>', '<span class="tag">15 modules · glossary of 188 terms · examples from NL and BE · in Dutch</span>'),
    ('<p>Van datatypen en projecties tot terreinanalyse, interpolatie, satellietbeelden, classificatie en GNSS. Elke module heeft een live visualisatie, een voorbeeld uit Nederland of België, praktijkproblemen, een quiz en bronnen. Met animatie over RD en Lambert, een woordenlijst en een module Projecten.</p>',
     '<p>From data types and projections to terrain analysis, interpolation, satellite imagery, classification and GNSS. Each module has a live visualisation, an example from the Netherlands or Belgium, practice problems, a quiz and sources. With an animation of the Dutch (RD) and Belgian (Lambert) coordinate systems, a glossary and a projects module.</p>'),
    ('<li>Interactief</li><li>Woordenlijst</li><li>NL &amp; BE</li><li>Praktijkproblemen</li><li>Projecten</li>',
     '<li>Interactive</li><li>Glossary</li><li>NL &amp; BE</li><li>Practice problems</li><li>Projects</li>'),
    ('<span class="more" aria-hidden="true">Start de cursus</span>', '<span class="more" aria-hidden="true">Start the course</span>'),
    ('alt="Startscherm van de cursus MOVE3 met een meetnet en foutellipsen"', 'alt="Start screen of the MOVE3 course with a survey network and error ellipses"'),
    ('<span class="tag">16 modules · woordenlijst met 103 begrippen · 13 praktijkprojecten · oefensimulator · oefendata</span>',
     '<span class="tag">16 modules · glossary of 103 terms · 13 practical projects · practice simulator · practice data · in Dutch</span>'),
    ('>MOVE3: netwerken vereffenen en toetsen</a></h2>', '>MOVE3: adjusting and testing survey networks</a></h2>'),
    ("<p>Van je eerste meetnet tot een complete vereffening: alle waarnemingstypen, excentrische metingen en schaalfactoren, kleinste kwadraten, vrij en aangesloten vereffenen, foutellipsen, F-, W- en T-toets, MDB en BNR, netwerkontwerp, waterpassing, 3D en refractie, GNSS met RD/NAP, bestanden en hulpprogramma's. Elke module rekent live, met oefenopdrachten in MOVE3 die automatisch worden nagekeken. Met twaalf praktijkprojecten, een praktijkcase, eindtoets en woordenlijst.</p>",
     '<p>From your first survey network to a complete adjustment: all observation types, eccentric observations and scale factors, least squares, free and constrained adjustment, error ellipses, F, W and T tests, MDB and BNR, network design, levelling, 3D and refraction, GNSS with the Dutch RD/NAP datums, files and utilities. Every module calculates live, with MOVE3 exercises that are checked automatically. With twelve practical projects, a case study, a final test and a glossary.</p>'),
    ('<li>Live vereffening</li><li>Oefenen in MOVE3</li><li>Praktijkprojecten</li><li>Praktijkcase</li><li>Eindtoets</li>',
     '<li>Live adjustment</li><li>Practise in MOVE3</li><li>Practical projects</li><li>Case study</li><li>Final test</li>'),
    ('aria-label="FME: van beginner tot expert, binnenkort beschikbaar"', 'aria-label="FME: from beginner to expert, coming soon"'),
    ('alt="Startscherm van de cursus FME met een workspace waar features doorheen stromen"', 'alt="Start screen of the FME course with a workspace that features flow through"'),
    ('<span class="lockbadge" aria-hidden="true">🔒 Binnenkort</span>', '<span class="lockbadge" aria-hidden="true">🔒 Coming soon</span>'),
    ('<span class="tag">In voorbereiding · opent over een paar weken</span>', '<span class="tag">In preparation · opens in a few weeks</span>'),
    ('<h2>FME: van beginner tot expert</h2>', '<h2>FME: from beginner to expert</h2>'),
    ("<p>Van je eerste workspace tot FME Flow: schema, transformers, joins, coördinaatsystemen, ruimtelijke analyse, Python, API's, change detection, performance en projecten. Elke module heeft een experiment, een oefenopdracht in echte FME met automatische controle, praktijkproblemen en een quiz. Met eindtoets en woordenlijst.</p>",
     '<p>From your first workspace to FME Flow: schemas, transformers, joins, coordinate systems, spatial analysis, Python, APIs, change detection, performance and projects. Each module has an experiment, an exercise in real FME with automatic checking, practice problems and a quiz. With a final test and a glossary.</p>'),
    ('<li>Experimenten</li><li>Oefenen in FME</li><li>Eindtoets</li>', '<li>Experiments</li><li>Practise in FME</li><li>Final test</li>'),
    ('<span class="more">🔒 Binnenkort beschikbaar · in voorbereiding</span>', '<span class="more">🔒 Coming soon · in preparation</span>'),
]

TABLE = {"/index.html": HOME, "/projecten/index.html": PROJECTS, "/notities/portfolio.html": PORTFOLIO,
         "/notities/index.html": ARTICLES, "/cursussen/index.html": COURSES}

def build():
    for nl, en in PAGES.items():
        html = open(ROOT + nl, encoding="utf-8").read()
        html = re.sub(r'\s*<a class="lang-switch"[^>]*>[^<]*</a>', "", html)
        html = sub(html, TABLE[nl], nl)
        html = sub(html, [p for p in NAV if p[0] in html], nl)
        if nl == "/index.html":
            html = tr_info(html)
        html = rewrite_urls(html, nl, en)
        html = html.replace('logo.svg"', 'logo-en.svg"')
        html = add_switch(html, relurl(nl, en).replace("index.html", "") or "../", "NL", "nl")
        html = add_alternates(html, nl, en)
        import os
        os.makedirs(os.path.dirname(ROOT + en), exist_ok=True)
        open(ROOT + en, "w", encoding="utf-8").write(html)
        print("schreef", en)

def switch_dutch():
    """Add the EN link to every Dutch page that has the main menu."""
    import subprocess
    files = subprocess.check_output(["git", "ls-files", "*.html"], text=True).splitlines()
    for f in files:
        absf = "/" + f
        if absf.startswith("/en/") or absf.startswith("/woorden/"):
            continue
        html = open(f, encoding="utf-8").read()
        if not re.search(r'<nav class="(?:nav|site-nav)" aria-label="Hoofdmenu">', html):
            continue
        if absf in PAGES: target = PAGES[absf]
        elif absf.startswith("/projecten/"): target = "/en/projects/index.html"
        elif absf.startswith("/notities/"): target = "/en/articles/index.html"
        elif absf.startswith("/cursussen/"): target = "/en/courses/index.html"
        else: target = "/en/index.html"
        html = add_switch(html, relurl(target, absf).replace("index.html", "") or "./", "EN", "en")
        if absf in PAGES:
            html = add_alternates(html, absf, PAGES[absf])
        open(f, "w", encoding="utf-8").write(html)

if __name__ == "__main__":
    build()
    switch_dutch()
