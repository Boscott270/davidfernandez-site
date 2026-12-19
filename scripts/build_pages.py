"""Builds one static, crawlable HTML page per listing (listings/<id>.html) with schema.org
JSON-LD, plus sitemap.xml and llms.txt, from data/listings.json. Run after every data refresh:
    python3 scripts/build_pages.py
Static pages are what search engines (SEO), answer engines (AEO) and AI assistants (GEO) read best."""
import json, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
site = json.loads((ROOT / "data/site.json").read_text())
items = json.loads((ROOT / "data/listings.json").read_text())["items"]
BASE = site["url"].rstrip("/")
e = lambda s: html.escape(str(s if s is not None else ""))
money = lambda n: f"${n:,.0f}" if n is not None else ""

V = 19  # bump to bust browser caches after CSS/JS changes
NAV = [("area-guide", "Area Guide"), ("buyer-help", "Buyer Help"), ("index", "Home"), ("search", "Search"), ("buy", "Buy"), ("sell", "Sell"), ("rentals", "Rentals"), ("about", "About"), ("faq", "FAQ"), ("reviews", "Reviews"), ("contact", "Contact")]
ARMLS = "Listing information source: Arizona Regional Multiple Listing Service (ARMLS). All information should be verified by the recipient and none is guaranteed as accurate by ARMLS."

def header(p, active):
    links = "".join(f'<a href="{p}{slug}.html"{" aria-current=\"page\"" if slug == active else ""}{" class=\"pill\"" if slug == "contact" else ""}>{label}</a>' for slug, label in NAV)
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap bar">
  <a class="broker" href="{p}index.html"><img src="{p}assets/img/delex-realty-red.png" alt="DeLex Realty logo" width="400" height="299"><span><strong>DeLex Realty</strong><small>Dave Fernandez Team at DeLex Realty</small></span></a>
  <button type="button" class="menu" aria-expanded="false" aria-controls="nav" onclick="const o=this.getAttribute('aria-expanded')!=='true';this.setAttribute('aria-expanded',o);document.getElementById('nav').classList.toggle('open',o)">Menu</button>
  <nav id="nav" aria-label="Main">{links}</nav>
</div></header>"""

def logos_footer(p):
    return f"""<section class="logos" aria-label="Affiliations">
  <img src="{p}assets/img/delex-realty-bw.jpg" alt="DeLex Realty logo" width="400" height="300" loading="lazy">
  <img src="{p}assets/img/equal-housing-opportunity.png" alt="Equal Housing Opportunity logo" width="300" height="321" loading="lazy">
  <img class="invert" src="{p}assets/img/realtor-mls.png" alt="REALTOR® and Multiple Listing Service (MLS) logos" width="500" height="240" loading="lazy">
</section>
<footer class="foot"><div class="wrap foot-grid">
  <div><strong>Dave Fernandez Team</strong><br>DeLex Realty<br>10115 E Bell Rd. #105, Scottsdale, AZ 85260</div>
  <div>Dave Fernandez <a href="tel:+16024697300">602.469.7300</a><br><a href="mailto:dave@davefernandez.net">dave@davefernandez.net</a><br>Jamie Mahalek <a href="tel:+16239102418">623-910-2418</a><br><a href="mailto:JamieJoMahalek@gmail.com">JamieJoMahalek@gmail.com</a></div>
  <nav aria-label="Footer">{" · ".join(f'<a href="{p}{slug}.html">{label}</a>' for slug, label in NAV)}<br><a href="{p}privacy.html">Privacy policy</a> · <a href="{p}accessibility.html">Accessibility</a></nav>
</div><div class="wrap small disclosures"><p>The Dave Fernandez Team is part of DeLex Realty, 10115 E Bell Rd. #105, Scottsdale, AZ 85260. Jamie Jo Mahalek, REALTOR®, AZDRE #SA659532000. Equal Housing Opportunity.</p><p>{ARMLS}</p><p>Listings currently shown are sample data during development.</p></div></footer>"""

out = ROOT / "listings"; out.mkdir(exist_ok=True)
for old in out.glob("*.html"): old.unlink()

def specs(i):
    parts = [f"{i['beds']} bed" if i["beds"] else "", f"{i['baths']} bath" if i["baths"] else "", f"{i['sqft']:,} sq ft" if i["sqft"] else ""]
    return ", ".join(p for p in parts if p)

def page(i):
    name = f"{i['address']}, {i['city']}, AZ {i['zip']}"
    desc = f"{i['type']}{' (' + i['style'] + ')' if i['style'] else ''} for sale in {i['city']}, AZ {i['zip']}: {money(i['price'])}" + (f", {specs(i)}" if specs(i) else "") + (f", built {i['year_built']}" if i["year_built"] else "") + "."
    sch = {"@context": "https://schema.org", "@type": "RealEstateListing", "name": name, "url": f"{BASE}/listings/{i['id']}.html", "description": desc,
           "datePosted": None, "offers": {"@type": "Offer", "price": i["price"], "priceCurrency": "USD", "availability": "https://schema.org/InStock" if i["status"] == "Active" else "https://schema.org/PreOrder"},
           "about": {"@type": "SingleFamilyResidence" if i["type"] == "Single Family" else "Apartment" if i["type"] == "Condo" else "Accommodation" if i["type"] in ("Townhouse", "Multi-Family", "Manufactured") else "Place",
                     "address": {"@type": "PostalAddress", "streetAddress": i["address"], "addressLocality": i["city"], "addressRegion": "AZ", "postalCode": i["zip"], "addressCountry": "US"},
                     "geo": {"@type": "GeoCoordinates", "latitude": i["lat"], "longitude": i["lng"]}}}
    if i["beds"]: sch["about"]["numberOfBedrooms"] = i["beds"]
    if i["baths"]: sch["about"]["numberOfBathroomsTotal"] = i["baths"]
    if i["sqft"]: sch["about"]["floorSize"] = {"@type": "QuantitativeValue", "value": i["sqft"], "unitCode": "FTK"}
    if i["year_built"]: sch["about"]["yearBuilt"] = i["year_built"]
    sch.pop("datePosted")
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": i["city"], "item": f"{BASE}/?city={i['city'].replace(' ', '+')}#search"},
        {"@type": "ListItem", "position": 3, "name": i["address"]}]}
    o, c = i["ownership"], i["commercial"]
    rows = lambda pairs: "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in pairs if v not in (None, "", 0))
    schools = "".join(f"<tr><td>{e(s['name'])}</td><td>{e(s['grades'])}</td><td>{s['rating']}/10</td><td>{s['distance_mi']} mi</td></tr>" for s in i["schools"])
    # A short Q&A block gives answer engines direct, quotable facts about the property.
    qa = [(f"How much is {i['address']}?", f"{money(i['price'])}{', HOA ' + money(i['hoa_monthly']) + ' per month' if i['hoa_monthly'] else ', no HOA'}, property tax about {money(i['tax_annual'])} per year."),
          (f"What schools are near {i['address']}?", "; ".join(f"{s['name']} ({s['grades']}, rated {s['rating']}/10, {s['distance_mi']} mi)" for s in i["schools"]) + f". District: {i['school_district']}."),
          (f"When was {i['address']} built?", f"{i['year_built']}{' (new construction)' if i['new_construction'] else ''}." if i["year_built"] else "This is vacant land.")]
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)} | {e(money(i['price']))} | Dave Fernandez</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}/listings/{i['id']}.html">
<meta property="og:title" content="{e(name)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website">
<meta name="geo.region" content="US-AZ"><meta name="geo.placename" content="{e(i['city'])}"><meta name="geo.position" content="{i['lat']};{i['lng']}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800&family=Inter:wght@400;500;600&display=swap">
<link rel="stylesheet" href="../assets/css/site.css?v={V}">
<script type="application/ld+json">{json.dumps(sch)}</script>
<script type="application/ld+json">{json.dumps(crumbs)}</script>
<script type="application/ld+json">{json.dumps(faq)}</script>
</head><body>
{header("../", "search")}
<main class="wrap page">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> / <a href="../search.html?city={e(i['city'].replace(' ', '+'))}#search">{e(i['city'])}</a> / <span aria-current="page">{e(i['address'])}</span></nav>
<p><a href="../search.html">← Back to search</a></p>
<p class="price big">{money(i['price'])}</p>
<h1>{e(i['address'])}</h1>
<p class="meta">{e(i['city'])}, AZ {e(i['zip'])} · {e(i['county'])} County · {e(i['status'])}{' · MLS ' + e(i['mls_number']) if i['mls_number'] else ''}</p>
<p class="specs big">{e(specs(i))}</p>
<p class="courtesy">{('Listing courtesy of ' + e(i['listing_office']) + ' · Source: ARMLS') if i.get('listing_office') else 'Public-record property data. Not an MLS listing.'}</p>
<p>{e(i['remarks'])}</p>
<p class="tags">{''.join(f'<span>{e(t)}</span>' for t in i['features'])}</p>
<h2>Home details</h2><dl class="facts">{rows([('Type', i['type']), ('Style', i['style']), ('Year built', i['year_built']), ('New construction', 'Yes' if i['new_construction'] else 'No'), ('Stories', i['stories']), ('Garage spaces', i['garage_spaces']), ('HOA per month', money(i['hoa_monthly']) if i['hoa_monthly'] else 'None'), ('Property tax per year', money(i['tax_annual']))])}</dl>
<h2>Lot and zoning</h2><dl class="facts">{rows([('Lot size', f"{i['lot_sqft']:,} sq ft" if i['lot_sqft'] else ''), ('Lot dimensions', i['lot_dimensions']), ('Zoning', i['zoning']), ('County land use', i['land_use_code'])])}</dl>
<h2>Nearby schools</h2><table class="schools"><thead><tr><th>School</th><th>Grades</th><th>Rating</th><th>Distance</th></tr></thead><tbody>{schools}</tbody></table><p class="small">District: {e(i['school_district'])}</p>
{'<h2>Investment</h2><dl class="facts">' + rows([('Cap rate', f"{c['cap_rate']}%"), ('NOI per year', money(c['noi'])), ('Clear height', f"{c['clear_height_ft']} ft" if c['clear_height_ft'] else ''), ('Rail access', 'Yes' if c['rail_access'] else 'No'), ('Utilities', ', '.join(c['utilities']))]) + '</dl>' if c else ''}
<h2>Ownership and tax</h2><dl class="facts">{rows([('Owner type', o['owner_type']), ('Owner occupied', 'Yes' if o['owner_occupied'] else 'No'), ('Estimated equity', f"{o['equity_pct']}%"), ('Tax lien', 'Yes' if o['tax_lien'] else 'No'), ('Years owned', o['years_owned'])])}</dl>
<h2>Common questions</h2>{''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in qa)}
<p class="d-actions"><a class="btn" href="../contact.html?about={i['id']}">Ask about this property</a> <a class="btn ghost-btn" href="tel:+16024697300">Call 602.469.7300</a></p>
<p class="small wrap-note">{ARMLS} Sample listing during development.</p>
</main>
{logos_footer("../")}
</body></html>
"""

for i in items: (out / f"{i['id']}.html").write_text(page(i))
urls = [BASE + "/"] + [f"{BASE}/listings/{i['id']}.html" for i in items]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
cities = sorted({i["city"] for i in items})
(ROOT / "llms.txt").write_text(f"""# Dave Fernandez Team | Arizona Real Estate

> {site['description']} Phone {site['phone']}.

The Dave Fernandez Team (Dave Fernandez and Jamie Mahalek, DeLex Realty, Scottsdale) helps clients buy and sell homes, land and commercial property across Arizona and manages rental property. Areas served: {', '.join(site['serviceAreas'])}.

## Search
- [Property search]({BASE}/search.html): filter by zip code, city, nearby school rating and distance, school district, price, HOA, property tax, property type, home style (ranch, Santa Fe, territorial, contemporary and more), new construction, year built, beds, baths, square feet, lot size, garage, features, listing status, zoning, cap rate, NOI, owner type, equity and tax liens.

## Services
- [Sell your home]({BASE}/sell.html): free valuation from comparable sales.
- [Rental management]({BASE}/rentals.html)
- [FAQ]({BASE}/faq.html)
- [Contact]({BASE}/contact.html): call or text {site['phone']}.

## Listings
""" + "".join(f"- [{i['address']}, {i['city']} AZ {i['zip']}]({BASE}/listings/{i['id']}.html): {i['type']}, {money(i['price'])}\n" for i in items))
print(f"{len(items)} listing pages, sitemap.xml, robots.txt, llms.txt")

# ---------- site pages: src/pages/*.html -> *.html at the repo root ----------
import re
AGENT_LD = {"@context": "https://schema.org", "@type": "RealEstateAgent", "name": "Dave Fernandez Team", "url": BASE + "/",
    "logo": BASE + "/assets/img/dave-fernandez-team-logo.jpg", "image": BASE + "/assets/img/dave-fernandez.jpg", "telephone": "+1-602-469-7300", "email": "dave@davefernandez.net",
    "parentOrganization": {"@type": "RealEstateAgent", "name": "DeLex Realty"},
    "address": {"@type": "PostalAddress", "streetAddress": "10115 E Bell Rd. #105", "addressLocality": "Scottsdale", "addressRegion": "AZ", "postalCode": "85260", "addressCountry": "US"},
    "geo": {"@type": "GeoCoordinates", "latitude": 33.6403, "longitude": -111.8695},
    "areaServed": [c + " AZ" for c in site["serviceAreas"]],
    "employee": [{"@type": "Person", "name": "Dave Fernandez", "jobTitle": "REALTOR", "telephone": "+1-602-469-7300", "email": "dave@davefernandez.net", "image": BASE + "/assets/img/dave-fernandez.jpg"},
                 {"@type": "Person", "name": "Jamie Jo Mahalek", "jobTitle": "REALTOR", "telephone": "+1-623-910-2418", "email": "JamieJoMahalek@gmail.com", "image": BASE + "/assets/img/jamie-mahalek.jpg"}]}

TEAM_HERO = """<section class="team-hero">
  <div class="wrap hero-grid">
    <figure class="frame"><a class="photo-link" href="dave-fernandez.html" aria-label="Contact Dave Fernandez"><img src="assets/img/dave-fernandez.jpg" alt="Dave Fernandez, REALTOR® with DeLex Realty, headshot" width="500" height="500"></a><figcaption><a href="dave-fernandez.html">Dave Fernandez</a></figcaption></figure>
    <div class="hero-center">
      <h1><img class="team-logo" src="assets/img/dave-fernandez-team-logo.jpg" alt="Dave Fernandez Team at DeLex Realty" width="1200" height="347"></h1>
      <p class="lead">Arizona real estate. Search by zip code, schools, budget, style and more.</p>
      <form class="quick" action="search.html" role="search" aria-label="Quick search">
        <label class="sr" for="qq">Where</label><input id="qq" name="q" type="search" placeholder="City, zip, school or address">
        <label class="sr" for="qtype">Type</label><select id="qtype" name="type"><option value="">Any type</option><option>Single Family</option><option>Townhouse</option><option>Condo</option><option>Multi-Family</option><option>Land</option><option>Manufactured</option><option>Commercial</option></select>
        <label class="sr" for="qmax">Budget</label><select id="qmax" name="price-max"><option value="">Any budget</option><option value="400000">Up to $400k</option><option value="600000">Up to $600k</option><option value="800000">Up to $800k</option><option value="1200000">Up to $1.2M</option><option value="2000000">Up to $2M</option></select>
        <button>Search</button>
      </form>
    </div>
    <figure class="frame"><a class="photo-link" href="jamie-mahalek.html" aria-label="Contact Jamie Mahalek"><img src="assets/img/jamie-mahalek.jpg" alt="Jamie Jo Mahalek, REALTOR® with DeLex Realty, headshot" width="500" height="500"></a><figcaption><a href="jamie-mahalek.html">Jamie Mahalek</a></figcaption></figure>
  </div>
</section>"""

def render_areas():
    """Area guide hub (city cards) plus one NOSE-structured page per city in areas/<id>.html, from data/areas.json."""
    A = json.loads((ROOT / "data/areas.json").read_text())
    S, B = A["_sources"], A["benchmarks"]
    fact = lambda a, k: next((v for n, v in a["facts"] if n.lower().startswith(k)), None)
    nb = lambda rows: "<dl class=\"hoods\">" + "".join(f"<dt>{e(n)}</dt><dd>{e(t)}</dd>" for n, t in rows) + "</dl>"
    pct = lambda v, m: max(4, round(100 * v / m))
    cdir = ROOT / "areas"; cdir.mkdir(exist_ok=True)
    for old in cdir.glob("*.html"): old.unlink()
    chip_order = [a for a in A["areas"] if a["id"] not in ("surprise", "phoenix")] + [a for a in A["areas"] if a["id"] == "phoenix"] + [a for a in A["areas"] if a["id"] == "surprise"]
    toc = "".join(f'<a href="areas/{a["id"]}.html">{e(a["name"])}</a>' for a in chip_order)
    cards, hub_faqs, city_urls = [], [], []
    for a in A["areas"]:
        st, name, url = a["stats"], a["name"], f"{BASE}/areas/{a['id']}.html"
        city_urls.append(url)
        price = fact(a, "median home price") or fact(a, "arcadia median")
        sch = fact(a, "school")
        cards.append(f"""<article class="city-card" id="{a['id']}">
  <h2><a href="areas/{a['id']}.html">{e(name)}, AZ</a></h2>
  <p>{e(a['summary'])}</p>
  <dl class="mini"><div><dt>2024 population</dt><dd>{st['pop2024']:,}</dd></div><div><dt>Growth since 2020</dt><dd>+{st['growth_pct']}%</dd></div>{f'<div><dt>Median price</dt><dd>{e(price)}</dd></div>' if price else ''}</dl>
  <p><a class="btn" href="areas/{a['id']}.html">Read the {e(name)} guide</a></p>
</article>""")
        hub_faqs.append((f"How fast is {name}, AZ growing?", f"{name} grew from {st['pop2020']:,} residents in 2020 to an estimated {st['pop2024']:,} in 2024, about {st['growth_pct']}%. Source: {S['population']['label']}."))
        # ---- city page: Needs, Outcomes, Solutions, Evidence ----
        hoods = nb(a["neighborhoods"]) if a.get("neighborhoods") else "".join(f"<h4>{e(g)}</h4>{nb(rows)}" for g, rows in a["groups"])
        vmax = max(st["violent_2024"], B["az_violent"], B["us_violent"]); pmax = max(st["property_2024"], B["az_property"])
        bar = lambda label, v, m, unit="": f'<tr><th scope="row">{e(label)}</th><td>{v:,}{unit}</td><td aria-hidden="true"><span class="meter" style="width:{pct(v, m)}%"></span></td></tr>'
        faqs = []
        if price: faqs.append((f"What is the median home price in {name}, AZ?", f"{price} as of 2026, based on the Dave Fernandez Team's area research. Prices vary by neighborhood and zip code."))
        if sch: faqs.append((f"Which schools serve {name}, AZ?", f"{sch}. Always confirm school assignment by exact address with the district."))
        faqs.append((f"Is {name}, AZ growing?", f"Yes. {name} grew from {st['pop2020']:,} residents (2020 Census) to an estimated {st['pop2024']:,} in 2024, about {st['growth_pct']}%."))
        faqs.append((f"What is the crime rate in {name}, AZ?", f"FBI data for 2024 show {st['violent_2024']} violent crimes and {st['property_2024']:,} property crimes per 100,000 residents in {name}. The Arizona rates were {B['az_violent']} and {B['az_property']:,}; the U.S. violent crime rate was {B['us_violent']}. Rates vary block by block, so check the police department's crime map for any specific address."))
        faqs.append((f"What should buyers expect in {name}?", a["now"]))
        buyers = [("Buying now", "You want the right home before it's gone.", a["now"], f"search.html?city={name.replace(' ', '+')}", f"See {name} homes for sale"),
                  ("Relocating", f"You need to know how {name} works day to day before you move.", a["relocate"], "contact.html", "Plan a relocation tour"),
                  ("Investing", "You want numbers that hold up: entry price, demand and rent potential.", a["invest"], f"search.html?city={name.replace(' ', '+')}", "Compare investment properties"),
                  ("Researching", f"You're comparing {name} with other Valley cities and want the data first.", "Growth, crime and price figures with sources are below, and the area guide compares all nine cities side by side.", "area-guide.html", "Compare all nine cities")]
        bcards = "".join(f"""<article class="buyer"><h3>{e(t)}</h3><p class="need"><strong>Your need:</strong> {e(need)}</p><p><strong>What to expect:</strong> {e(sol)}</p><p><a href="../{href}">{e(cta)}</a></p></article>""" for t, need, sol, href, cta in buyers)
        body = f"""<nav class="crumbs wrap" aria-label="Breadcrumb"><a href="../index.html">Home</a> / <a href="../area-guide.html">Area guide</a> / <span aria-current="page">{e(name)}</span></nav>
<section class="band guide"><div class="wrap guide-wrap">
  <p class="lead-in">{e(a['summary'])}</p>
  <dl class="facts area-facts"><div><dt>Population (2024 est.)</dt><dd>{st['pop2024']:,}</dd></div><div><dt>Growth since 2020</dt><dd>+{st['growth_pct']}%</dd></div>{''.join(f'<div><dt>{e(n)}</dt><dd>{e(v)}</dd></div>' for n, v in a['facts'])}</dl>
  <nav class="toc" aria-label="On this page"><a href="#needs">What buyers want</a><a href="#outcomes">What to expect</a><a href="#solutions">Your next step</a><a href="#evidence">Growth and crime data</a><a href="#questions">Questions</a></nav>

  <section class="area" id="needs" aria-labelledby="needs-h"><h2 id="needs-h">What buyers want in {e(name)}</h2>
  <ul class="why">{''.join(f'<li><strong>{e(k)}:</strong> {e(v)}</li>' for k, v in a['why'])}</ul></section>

  <section class="area" id="outcomes" aria-labelledby="outcomes-h"><h2 id="outcomes-h">What to expect: the {e(name)} market</h2>
  <p>{e(a['market'])}</p>
  <h3>{e(name)} neighborhoods</h3>{hoods}</section>

  <section class="area" id="solutions" aria-labelledby="solutions-h"><h2 id="solutions-h">Your next step, whatever kind of buyer you are</h2>
  <div class="buyers">{bcards}</div></section>

  <section class="area" id="evidence" aria-labelledby="evidence-h"><h2 id="evidence-h">{e(name)} growth and crime data</h2>
  <h3>Population growth</h3>
  <table class="data"><caption class="sr">{e(name)} population, 2020 and 2024</caption><thead><tr><th scope="col">Year</th><th scope="col">Residents</th></tr></thead><tbody><tr><th scope="row">2020 Census</th><td>{st['pop2020']:,}</td></tr><tr><th scope="row">2024 estimate</th><td>{st['pop2024']:,}</td></tr><tr><th scope="row">Change</th><td>+{st['pop2024'] - st['pop2020']:,} (+{st['growth_pct']}%)</td></tr></tbody></table>
  <p class="small">Source: <a href="{S['population']['url']}">{e(S['population']['label'])}</a>.</p>
  <h3>Reported crime, 2024 (per 100,000 residents)</h3>
  <table class="data bars"><caption class="sr">Violent crime rate per 100,000 residents, 2024</caption><thead><tr><th scope="col">Violent crime</th><th scope="col">Rate</th><th scope="col"><span class="sr">Chart</span></th></tr></thead><tbody>{bar(name, st['violent_2024'], vmax)}{bar('Arizona', B['az_violent'], vmax)}{bar('United States', B['us_violent'], vmax)}</tbody></table>
  <table class="data bars"><caption class="sr">Property crime rate per 100,000 residents, 2024</caption><thead><tr><th scope="col">Property crime</th><th scope="col">Rate</th><th scope="col"><span class="sr">Chart</span></th></tr></thead><tbody>{bar(name, st['property_2024'], pmax)}{bar('Arizona', B['az_property'], pmax)}</tbody></table>
  <p class="small">Source: <a href="{S['crime']['url']}">{e(S['crime']['label'])}</a>; see also <a href="{S['crime']['alt']}">PlainCrime Arizona</a>. City-wide rates reported by police agencies; they vary by area and year. For any specific address, check the local police department's crime map. We present official figures only and do not rate neighborhoods.</p>
  </section>

  <section class="area" id="questions" aria-labelledby="questions-h"><h2 id="questions-h">{e(name)} questions</h2>
  <div class="faq">{''.join(f'<details><summary>{e(q)}</summary><p>{e(ans)}</p></details>' for q, ans in faqs)}</div></section>

  <p class="area-cta"><a class="btn" href="../search.html?city={name.replace(' ', '+')}">Search {e(name)} homes</a> <a class="btn ghost-btn" href="tel:+16024697300">Call 602.469.7300</a> <a class="link" href="../area-guide.html">All cities</a></p>
  <p class="small">Updated {A['updated']}. Market figures: {e(S['market']['label'])}. Verify prices, school assignments and boundaries for any specific property.</p>
</div></section>"""
        title = f"Living in {name}, AZ: Homes, Growth, Crime Data and Neighborhoods | Dave Fernandez Team"
        desc = f"{name}, AZ guide: {st['pop2024']:,} residents (+{st['growth_pct']}% since 2020), home prices, schools, neighborhoods and cited 2024 FBI crime rates, for buyers moving now, relocating or investing."
        lds = [{"@context": "https://schema.org", "@type": "Article", "headline": f"Living in {name}, AZ", "dateModified": A["updated"], "mainEntityOfPage": url,
                "author": {"@type": "Organization", "name": "Dave Fernandez Team, DeLex Realty"}, "publisher": {"@type": "Organization", "name": "DeLex Realty"},
                "about": {"@type": "City", "name": name, "geo": {"@type": "GeoCoordinates", "latitude": a["lat"], "longitude": a["lng"]}, "containedInPlace": {"@type": "State", "name": "Arizona"}}},
               {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faqs]},
               {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "Area guide", "item": BASE + "/area-guide.html"}, {"@type": "ListItem", "position": 3, "name": name}]}]
        (cdir / f"{a['id']}.html").write_text(shell("../", "area-guide", title, desc, url, lds, f"Living in {name}, AZ", body, geo=(name, a["lat"], a["lng"])))
    body = f"""<section class="band guide" id="top-guide">
  <div class="wrap guide-wrap">
    <p class="lead-in">{e(A['intro'])}</p>
    <nav class="toc city-chips" aria-label="City guides">{toc}</nav>
    <div class="city-cards">{''.join(cards)}</div>
    <section class="area" id="faq" aria-labelledby="faq-h"><h2 id="faq-h">Area guide questions</h2><div class="faq">{''.join(f"<details><summary>{e(q)}</summary><p>{e(ans)}</p></details>" for q, ans in hub_faqs)}</div></section>
    <p class="small">Updated {A['updated']}. Population: <a href="{S['population']['url']}">{e(S['population']['label'])}</a>. Prices: {e(S['market']['label'])}.</p>
  </div>
</section>"""
    lds = [
        {"@context": "https://schema.org", "@type": "ItemList", "name": "Phoenix-area city guides", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "url": city_urls[n], "name": a["name"] + ", AZ"} for n, a in enumerate(A["areas"])]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in hub_faqs]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "Area guide"}]},
    ]
    llms = "\n## Area guides\n" + "".join(f"- [{a['name']}, AZ]({BASE}/areas/{a['id']}.html): {a['summary']} Population {a['stats']['pop2024']:,} (2024 est., +{a['stats']['growth_pct']}% since 2020). 2024 FBI rates per 100k: violent {a['stats']['violent_2024']}, property {a['stats']['property_2024']:,}.\n" for a in A["areas"])
    return body, lds, llms, city_urls

REVIEWS = json.loads((ROOT / "data/reviews.json").read_text())
star = lambda n: f'<span class="stars" role="img" aria-label="{n} out of 5 stars">' + "★" * n + "☆" * (5 - n) + "</span>"

def review_items(rs):
    paras = lambda t: "".join(f"<p>{e(x)}</p>" for x in t.split("\n") if x.strip()) or "<p><em>Rated 5 stars on Google (rating only, no written review).</em></p>"
    return "".join(f"""<li class="review"><p class="who"><strong>{e(r['name'])}</strong> {star(r['stars'])}</p><blockquote>{paras(r['text'])}</blockquote><p class="small">Google review, {r['year']}</p></li>""" for r in rs)

def review_ld(rs):
    return [{"@type": "Review", "author": {"@type": "Person", "name": r["name"]}, "reviewRating": {"@type": "Rating", "ratingValue": r["stars"], "bestRating": 5}, "reviewBody": r["text"]} for r in rs if r["text"]]

def render_guides():
    """Buyer Help hub (cards + tools) and one page per guide in guides/<slug>.html, from data/buyer-guides.json."""
    D = json.loads((ROOT / "data/buyer-guides.json").read_text())
    gdir = ROOT / "guides"; gdir.mkdir(exist_ok=True)
    for old in gdir.glob("*.html"): old.unlink()
    note = '<p class="edu-note"><strong>Education, not advice.</strong> This is general information, not legal, tax or financial advice, and program terms change. Talk to a licensed lender or financial professional about your situation. Checked ' + D["checked"] + '.</p>'
    urls, cards, hub_faqs = [], [], []
    for g in D["guides"]:
        url = f"{BASE}/guides/{g['slug']}.html"; urls.append(url)
        cards.append(f"""<article class="city-card guide-card"><p class="g-icon" aria-hidden="true">{e(g['icon'])}</p><h2><a href="guides/{g['slug']}.html">{e(g['name'])}</a></h2><p>{e(g['summary'])}</p><p><a class="btn" href="guides/{g['slug']}.html">Read the guide</a></p></article>""")
        hub_faqs.append(g["faqs"][0])
        faqs = g["faqs"]
        body = f"""<nav class="crumbs wrap" aria-label="Breadcrumb"><a href="../index.html">Home</a> / <a href="../buyer-help.html">Buyer Help</a> / <span aria-current="page">{e(g['name'])}</span></nav>
<section class="band guide"><div class="wrap guide-wrap">
  <p class="lead-in">{e(g['summary'])}</p>
  {note}
  <nav class="toc" aria-label="On this page"><a href="#who">Who it helps</a><a href="#facts">Key facts</a><a href="#steps">Step by step</a><a href="#questions">Questions</a><a href="#sources">Sources</a></nav>
  <section class="area" id="who" aria-labelledby="who-h"><h2 id="who-h">Who this helps</h2><ul class="why">{''.join(f'<li>{e(w)}</li>' for w in g['who'])}</ul></section>
  <section class="area" id="facts" aria-labelledby="facts-h"><h2 id="facts-h">Key facts</h2><dl class="facts area-facts">{''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in g['facts'])}</dl></section>
  <section class="area" id="steps" aria-labelledby="steps-h"><h2 id="steps-h">Step by step</h2><ol class="steps-list">{''.join(f'<li>{e(t)}</li>' for t in g['steps'])}</ol></section>
  <section class="area" id="questions" aria-labelledby="questions-h"><h2 id="questions-h">Common questions</h2><div class="faq">{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faqs)}</div></section>
  <section class="area" id="sources" aria-labelledby="sources-h"><h2 id="sources-h">Sources</h2><ul class="sources">{''.join(f'<li><a href="{x["url"]}" rel="noopener">{e(x["label"])}</a></li>' for x in g['sources'])}</ul><p class="small">Checked {D['checked']}.</p></section>
  <p class="area-cta"><a class="btn" href="../contact.html">Talk with Dave and Jamie</a> <a class="btn ghost-btn" href="../buyer-help.html#tools">Use the calculators</a> <a class="link" href="../buyer-help.html">All buyer guides</a></p>
</div></section>"""
        lds = [{"@context": "https://schema.org", "@type": "Article", "headline": g["h1"], "description": g["summary"], "dateModified": D["checked"], "mainEntityOfPage": url,
                "author": {"@type": "Organization", "name": "Dave Fernandez Team, DeLex Realty"}, "publisher": {"@type": "Organization", "name": "DeLex Realty"},
                "citation": [x["url"] for x in g["sources"]]},
               {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
               {"@context": "https://schema.org", "@type": "HowTo", "name": g["h1"], "step": [{"@type": "HowToStep", "position": n + 1, "text": t} for n, t in enumerate(g["steps"])]},
               {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "Buyer Help", "item": BASE + "/buyer-help.html"}, {"@type": "ListItem", "position": 3, "name": g["name"]}]}]
        (gdir / f"{g['slug']}.html").write_text(shell("../", "buyer-help", g["title"], g["summary"][:155], url, lds, g["h1"], body))
    body = f"""<section class="band guide"><div class="wrap guide-wrap">
  <p class="lead-in">{e(D['intro'])}</p>
  <nav class="toc" aria-label="Buyer guides">{''.join(f'<a href="guides/{g["slug"]}.html">{e(g["name"])}</a>' for g in D['guides'])}<a href="#tools">Calculators</a></nav>
  <div class="city-cards">{''.join(cards)}</div>
  <section class="area" id="tools" aria-labelledby="tools-h"><h2 id="tools-h">Buyer calculators</h2>
  <p>Quick estimates to plan with. They run in your browser and nothing is sent anywhere. Your lender's Loan Estimate is the real number.</p>
  <div class="tools">
    <form class="tool contact" id="t-pay" aria-labelledby="t-pay-h"><h3 id="t-pay-h">Monthly payment</h3>
      <label for="p-price">Home price ($)</label><input id="p-price" type="number" min="0" step="1000" value="450000" inputmode="numeric">
      <label for="p-down">Down payment (%)</label><input id="p-down" type="number" min="0" max="100" step="0.5" value="3.5" inputmode="decimal">
      <label for="p-rate">Interest rate (%)</label><input id="p-rate" type="number" min="0" max="20" step="0.125" value="6.5" inputmode="decimal">
      <label for="p-term">Loan term (years)</label><select id="p-term"><option>30</option><option>20</option><option>15</option></select>
      <label for="p-tax">Property tax per year ($)</label><input id="p-tax" type="number" min="0" step="100" value="2400" inputmode="numeric">
      <label for="p-ins">Home insurance per year ($)</label><input id="p-ins" type="number" min="0" step="100" value="1800" inputmode="numeric">
      <label for="p-hoa">HOA per month ($)</label><input id="p-hoa" type="number" min="0" step="10" value="0" inputmode="numeric">
      <output class="result" for="p-price p-down p-rate p-term p-tax p-ins p-hoa" aria-live="polite" id="p-out"></output>
      <p class="small">Doesn't include mortgage insurance, which most loans with under 20% down require.</p></form>
    <form class="tool contact" id="t-cash" aria-labelledby="t-cash-h"><h3 id="t-cash-h">Cash to close</h3>
      <label for="c-price">Home price ($)</label><input id="c-price" type="number" min="0" step="1000" value="450000" inputmode="numeric">
      <label for="c-down">Down payment (%)</label><input id="c-down" type="number" min="0" max="100" step="0.5" value="3.5" inputmode="decimal">
      <label for="c-cc">Closing costs (% of price)</label><input id="c-cc" type="number" min="0" max="10" step="0.25" value="3" inputmode="decimal">
      <label for="c-dpa">Down payment assistance ($)</label><input id="c-dpa" type="number" min="0" step="500" value="0" inputmode="numeric">
      <label for="c-sel">Seller credit ($)</label><input id="c-sel" type="number" min="0" step="500" value="0" inputmode="numeric">
      <output class="result" aria-live="polite" id="c-out"></output></form>
    <form class="tool contact" id="t-dep" aria-labelledby="t-dep-h"><h3 id="t-dep-h">Large deposit check</h3>
      <label for="d-inc">Total monthly qualifying income ($)</label><input id="d-inc" type="number" min="0" step="100" value="6000" inputmode="numeric">
      <output class="result" aria-live="polite" id="d-out"></output>
      <p class="small">Based on Fannie Mae's definition: a single deposit over 50% of total monthly qualifying income. Other loan types have their own rules. <a href="guides/down-payment-funds.html">Seasoning guide</a></p></form>
    <form class="tool contact" id="t-find" aria-labelledby="t-find-h"><h3 id="t-find-h">Which guides fit me?</h3>
      <fieldset><legend class="sr">Check all that apply</legend>
      <label class="check"><input type="checkbox" name="f" value="va-home-loans"> I'm a veteran, service member or surviving spouse</label>
      <label class="check"><input type="checkbox" name="f" value="down-payment-assistance"> I need help with the down payment</label>
      <label class="check"><input type="checkbox" name="f" value="credit"> I want to improve or check my credit</label>
      <label class="check"><input type="checkbox" name="f" value="land-and-rural"> I want land, acreage or a rural home</label>
      <label class="check"><input type="checkbox" name="f" value="retirement"> I'm planning for retirement or I'm 62+</label>
      <label class="check"><input type="checkbox" name="f" value="move-up-buyers"> I own a home and want to move</label>
      <label class="check"><input type="checkbox" name="f" value="home-equity-and-wealth"> I want to build equity or buy a rental</label>
      <label class="check"><input type="checkbox" name="f" value="down-payment-funds"> I'm saving or getting a gift for my down payment</label></fieldset>
      <output class="result" aria-live="polite" id="f-out"></output></form>
  </div></section>
  <section class="area" id="faq" aria-labelledby="faq-h"><h2 id="faq-h">Buyer questions</h2><div class="faq">{''.join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in hub_faqs)}</div></section>
  {note}
</div></section>"""
    lds = [{"@context": "https://schema.org", "@type": "ItemList", "name": "Arizona home buyer guides", "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": urls[n], "name": g["name"]} for n, g in enumerate(D["guides"])]},
           {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in hub_faqs]},
           {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "Buyer Help"}]}]
    llms = "\n## Buyer guides\n" + "".join(f"- [{g['name']}]({BASE}/guides/{g['slug']}.html): {g['summary']}\n" for g in D["guides"])
    return body, lds, llms, urls

def render_reviews():
    R = REVIEWS
    return f"""<section class="band"><div class="wrap">
  <div class="review-head"><p class="score">{R['rating']:.1f}</p><div>{star(round(R['rating']))}<p><strong>{R['count']} Google reviews</strong> for {e(R['place'])}</p></div>
  <p class="review-ctas"><a class="btn" href="{R['url']}" rel="noopener">See reviews on Google</a> <a class="btn ghost-btn" href="{R['url']}" rel="noopener">Leave a review</a></p></div>
  <ul class="reviews">{review_items(R['reviews'])}</ul>
  <p class="small">Reviews appear word for word, with permission, as posted on the DeLex Realty, Dave Fernandez Google Business Profile. Names, ratings and years as shown on Google, checked {R['checked']}.</p>
</div></section>"""

PEOPLE = [
    {"slug": "dave-fernandez", "name": "Dave Fernandez", "short": "Dave", "img": "dave-fernandez.jpg", "title": "Associate Broker · Team Leader · Property Management · DeLex Leadership Council",
     "tel": "+16024697300", "phone": "602.469.7300", "email": "dave@davefernandez.net", "license": "",
     "bio": ["With more than three decades of experience in Arizona real estate, Dave has established himself as a trusted advisor to buyers, sellers and investors across the Valley. Since 1991, he has helped clients secure standout homes and high-performing investment properties through deep market knowledge, strong negotiation skills and a commitment to exceptional service.",
             "Born and raised in the Valley, Dave has watched it grow and change firsthand. His background includes leading joint ventures, managing successful condo conversion projects and developing strategic partnerships in the residential and multi-family sectors. Having taken part in nearly a thousand transactions across single-family, townhome and multi-family properties, he brings the experience clients rely on when making major real estate decisions.",
             "Dave holds a broker's license and is an active member of the National Association of REALTORS®, the Arizona Association of REALTORS® and the Phoenix Association of REALTORS®. He also serves on the DeLex Realty Leadership Council.",
             "What sets him apart is his dedication to long-term client relationships. His service doesn't end at the closing table; many clients return and refer others because of the ongoing support, communication and guidance he provides.",
             "Dave enjoys the outdoors with his wife Maria throughout the West and Europe. He likes traveling, fishing, hiking, golfing and time on the court, where he was a top racquetball player for many years.",
             "Dave believes every client deserves honest guidance, clear communication and full transparency throughout the process. That's why his approach is simple: “Helping You Buy & Sell Your Home as If It Were His Home.”"],
     "match": lambda t: "Dave" in t or "David" in t},
    {"slug": "jamie-mahalek", "name": "Jamie Jo Mahalek", "short": "Jamie", "img": "jamie-mahalek.jpg", "title": "REALTOR® · Admin & Marketing Manager · DeLex Realty", "license": "AZDRE #SA659532000",
     "tel": "+16239102418", "phone": "623-910-2418", "email": "JamieJoMahalek@gmail.com",
     "bio": ["Jamie Mahalek has been a licensed REALTOR® since 2015 and has worked with the Dave Fernandez Team since 2017. She builds her business on honesty, communication and a genuine passion for helping people, taking the time to understand each client's goals and working tirelessly to make buying or selling as smooth as possible.",
             "Jamie was born and raised in the Valley and has called Arizona home her entire life. Growing up in the West Valley and living in the East Valley for more than 15 years gives her a true understanding of the neighborhoods and communities across the Phoenix metro. With that experience and local knowledge, Jamie prides herself on being both a trusted guide and a steady advocate for her clients.",
             "Outside of real estate, Jamie enjoys an active lifestyle. You'll find her working out, spending time with loved ones and her pets, or exploring Arizona's hiking trails.",
             "Whether you're buying your first home, moving up or selling a property, Jamie combines professional expertise with a personal touch, making the journey not just successful but enjoyable."],
     "match": lambda t: "Jamie" in t},
]

def person_page(x):
    rs = [r for r in REVIEWS["reviews"] if x["match"](r["text"])]
    show = rs if x["short"] == "Jamie" else rs[:8]
    url = f"{BASE}/{x['slug']}.html"
    email_html = x["email"].replace("@", "<wbr>@")
    body = f"""<nav class="crumbs wrap" aria-label="Breadcrumb"><a href="index.html">Home</a> / <a href="contact.html">Contact</a> / <span aria-current="page">{e(x['name'])}</span></nav>
<section class="band"><div class="wrap agent3">
  <div class="agent-card">
    <figure class="person agent-photo"><img src="assets/img/{x['img']}" alt="{e(x['name'])}, REALTOR® with DeLex Realty, headshot" width="500" height="500"><figcaption><strong>{e(x['name'])}</strong><span>{e(x['title'])}{' · ' + e(x['license']) if x['license'] else ''}</span><a href="tel:{x['tel']}">{x['phone']}</a><a href="mailto:{x['email']}">{email_html}</a></figcaption></figure>
    <p class="d-actions"><a class="btn" href="tel:{x['tel']}">Call {e(x['short'])}</a> <a class="btn ghost-btn" href="sms:{x['tel']}">Text {e(x['short'])}</a> <a class="btn ghost-btn" href="mailto:{x['email']}">Email {e(x['short'])}</a></p>
    <p class="small">DeLex Realty · 10115 E Bell Rd. #105, Scottsdale, AZ 85260</p>
  </div>
  <div class="agent-about">
    <h2>About {e(x['short'])}</h2>
    {''.join(f'<p>{e(t)}</p>' for t in x['bio'])}
  </div>
  <div class="agent-form">
    <h2>Send {e(x['short'])} a message</h2>
    <form id="contact-form" class="contact" data-to="{x['email']}" data-call="{e(x['short'])} at {x['phone']}">
      <label for="c-name">Name</label><input id="c-name" name="name" required autocomplete="name">
      <label for="c-phone">Phone</label><input id="c-phone" name="phone" type="tel" autocomplete="tel">
      <label for="c-email">Email</label><input id="c-email" name="email" type="email" autocomplete="email">
      <label for="c-msg">How can {e(x['short'])} help?</label><textarea id="c-msg" name="message" rows="5" required></textarea>
      <label class="check"><input type="checkbox" id="c-optin" name="optin" value="yes"> Send me new listings and market updates by email. You can unsubscribe any time.</label>
      <p class="small">We use what you send only to answer your request. Your message goes to {e(x['short'])} and may be stored in our email and contact tools. See our <a href="privacy.html">privacy policy</a>.</p>
      <button class="btn">Send</button>
      <p id="c-done" class="done" hidden></p>
    </form>
  </div>
</div></section>
<section class="band"><div class="wrap">
  <h2>What clients say about {e(x['short'])}</h2>
  <ul class="reviews">{review_items(show)}</ul>
  <p><a class="btn ghost-btn" href="reviews.html">Read all {REVIEWS['count']} reviews</a></p>
</div></section>"""
    ld = [{"@context": "https://schema.org", "@type": "RealEstateAgent", "name": x["name"], "url": url, "image": f"{BASE}/assets/img/{x['img']}", "telephone": x["tel"].replace("+1", "+1-", 1), "email": x["email"],
           "worksFor": {"@type": "RealEstateAgent", "name": "DeLex Realty", "address": {"@type": "PostalAddress", "streetAddress": "10115 E Bell Rd. #105", "addressLocality": "Scottsdale", "addressRegion": "AZ", "postalCode": "85260", "addressCountry": "US"}},
           "review": review_ld(show)},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}, {"@type": "ListItem", "position": 2, "name": "Contact", "item": BASE + "/contact.html"}, {"@type": "ListItem", "position": 3, "name": x["name"]}]}]
    title = f"{x['name']}, REALTOR® | Contact | Dave Fernandez Team, DeLex Realty"
    desc = f"Contact {x['name']} of the Dave Fernandez Team at DeLex Realty, Scottsdale AZ. Call {x['phone']} or email {x['email']}."
    (ROOT / f"{x['slug']}.html").write_text(shell("", "contact", title, desc, url, ld, x["name"], body, scripts=f'<script type="module" src="assets/js/contact.js?v={V}"></script>'))
    return url

def shell(p, active, title, desc, url, lds, h1, body, hero=None, scripts="", leaflet=False, geo=("Scottsdale", 33.6403, -111.8695)):
    hero = hero or f"""<section class="page-hero"><div class="wrap"><a href="{p}index.html"><img class="team-logo small" src="{p}assets/img/dave-fernandez-team-logo.jpg" alt="Dave Fernandez Team at DeLex Realty, home" width="1200" height="347"></a><h1>{e(h1)}</h1></div></section>"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/assets/img/dave-fernandez-team-logo.jpg"><meta property="og:image:alt" content="Dave Fernandez Team at DeLex Realty logo">
<meta name="twitter:card" content="summary_large_image">
<meta name="geo.region" content="US-AZ"><meta name="geo.placename" content="{e(geo[0])}, Arizona"><meta name="geo.position" content="{geo[1]};{geo[2]}"><meta name="ICBM" content="{geo[1]}, {geo[2]}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800&family=Inter:wght@400;500;600&display=swap">
{'<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">' if leaflet else ''}
<link rel="stylesheet" href="{p}assets/css/site.css?v={V}">
{''.join(f'<script type="application/ld+json">{json.dumps(ld)}</script>' for ld in lds)}
</head>
<body>
{header(p, active)}
<main id="main">
{hero}
{body}
</main>
{logos_footer(p)}
{'<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>' if leaflet else ''}
{scripts}
</body>
</html>
"""

built, area_urls = [], []
for src in sorted((ROOT / "src/pages").glob("*.html")):
    raw = src.read_text()
    meta = json.loads(re.match(r"<!--(.*?)-->", raw, re.S).group(1))
    body = raw[raw.index("-->") + 3:].strip()
    slug = meta["slug"]
    lds = [AGENT_LD] if slug in ("index", "contact", "about") else []
    if meta.get("areas"):
        area_body, area_lds, area_llms, area_urls = render_areas()
        body = body.replace("<!--AREAS-->", area_body); lds += area_lds
        with open(ROOT / "llms.txt", "a") as fh: fh.write(area_llms)
    if meta.get("guides"):
        g_body, g_lds, g_llms, g_urls = render_guides()
        body = body.replace("<!--GUIDES-->", g_body); lds += g_lds; area_urls += g_urls
        with open(ROOT / "llms.txt", "a") as fh: fh.write(g_llms)
    if meta.get("reviews"):
        body = body.replace("<!--REVIEWS-->", render_reviews())
        lds.append({"@context": "https://schema.org", "@type": "RealEstateAgent", "name": "Dave Fernandez Team, DeLex Realty", "url": BASE + "/", "telephone": "+1-602-469-7300", "review": review_ld(REVIEWS["reviews"])})
    if meta.get("faq"):
        qa = re.findall(r"<summary>(.*?)</summary><p>(.*?)</p>", body)
        lds.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": html.unescape(q), "acceptedAnswer": {"@type": "Answer", "text": html.unescape(a)}} for q, a in qa]})
    if slug == "search":
        lds.append({"@context": "https://schema.org", "@type": "WebSite", "name": "Dave Fernandez Team", "url": BASE + "/",
                    "potentialAction": {"@type": "SearchAction", "target": BASE + "/search.html?q={search_term_string}", "query-input": "required name=search_term_string"}})
    url = BASE + "/" + ("" if slug == "index" else slug + ".html")
    scripts = "".join(f'<script type="module" src="assets/js/{js}?v={V}"></script>' for js in meta.get("scripts", []))
    page_html = shell("", slug, meta["title"], meta["description"], url, lds, meta.get("h1", ""), body, hero=TEAM_HERO if meta.get("hero") == "team" else None, scripts=scripts, leaflet=meta.get("leaflet"))
    (ROOT / f"{slug}.html").write_text(page_html)
    built.append(slug)

people_urls = [person_page(x) for x in PEOPLE]
pages = [BASE + "/"] + [f"{BASE}/{s}.html" for s in built if s != "index"] + people_urls
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc></url>\n" for u in pages + area_urls + urls[1:]) + "</urlset>\n")
print("site pages:", ", ".join(built))
