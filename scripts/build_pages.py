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
<link rel="stylesheet" href="../assets/css/site.css?v=5">
<script type="application/ld+json">{json.dumps(sch)}</script>
<script type="application/ld+json">{json.dumps(crumbs)}</script>
<script type="application/ld+json">{json.dumps(faq)}</script>
</head><body>
<header class="top"><div class="wrap bar"><a class="brand" href="../index.html"><svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="22" cy="11" r="5"/><path d="M2 28 11 14l5 7 4-5 10 12z"/></svg>Dave Fernandez</a>
<nav aria-label="Main"><a href="../index.html#search">Search</a><a href="../index.html#sell">Sell</a><a href="../index.html#contact" class="pill">Contact</a></nav></div></header>
<main class="wrap page">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> / <a href="../index.html?city={e(i['city'].replace(' ', '+'))}#search">{e(i['city'])}</a> / <span aria-current="page">{e(i['address'])}</span></nav>
<p><a href="../index.html#search">← Back to search</a></p>
<p class="price big">{money(i['price'])}</p>
<h1>{e(i['address'])}</h1>
<p class="meta">{e(i['city'])}, AZ {e(i['zip'])} · {e(i['county'])} County · {e(i['status'])}{' · MLS ' + e(i['mls_number']) if i['mls_number'] else ''}</p>
<p class="specs big">{e(specs(i))}</p>
<p>{e(i['remarks'])}</p>
<p class="tags">{''.join(f'<span>{e(t)}</span>' for t in i['features'])}</p>
<h2>Home details</h2><dl class="facts">{rows([('Type', i['type']), ('Style', i['style']), ('Year built', i['year_built']), ('New construction', 'Yes' if i['new_construction'] else 'No'), ('Stories', i['stories']), ('Garage spaces', i['garage_spaces']), ('HOA per month', money(i['hoa_monthly']) if i['hoa_monthly'] else 'None'), ('Property tax per year', money(i['tax_annual']))])}</dl>
<h2>Lot and zoning</h2><dl class="facts">{rows([('Lot size', f"{i['lot_sqft']:,} sq ft" if i['lot_sqft'] else ''), ('Lot dimensions', i['lot_dimensions']), ('Zoning', i['zoning']), ('County land use', i['land_use_code'])])}</dl>
<h2>Nearby schools</h2><table class="schools"><thead><tr><th>School</th><th>Grades</th><th>Rating</th><th>Distance</th></tr></thead><tbody>{schools}</tbody></table><p class="small">District: {e(i['school_district'])}</p>
{'<h2>Investment</h2><dl class="facts">' + rows([('Cap rate', f"{c['cap_rate']}%"), ('NOI per year', money(c['noi'])), ('Clear height', f"{c['clear_height_ft']} ft" if c['clear_height_ft'] else ''), ('Rail access', 'Yes' if c['rail_access'] else 'No'), ('Utilities', ', '.join(c['utilities']))]) + '</dl>' if c else ''}
<h2>Ownership and tax</h2><dl class="facts">{rows([('Owner type', o['owner_type']), ('Owner occupied', 'Yes' if o['owner_occupied'] else 'No'), ('Estimated equity', f"{o['equity_pct']}%"), ('Tax lien', 'Yes' if o['tax_lien'] else 'No'), ('Years owned', o['years_owned'])])}</dl>
<h2>Common questions</h2>{''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q, a in qa)}
<p class="d-actions"><a class="btn" href="../index.html#contact">Ask about this property</a> <a class="btn ghost-btn" href="tel:+16029103002">Call 602-910-3002</a></p>
<p class="small">Sample listing during development. Information deemed reliable but not guaranteed.</p>
</main>
<footer class="foot"><div class="wrap"><p><strong>Dave Fernandez</strong> · Arizona real estate · 602-910-3002</p></div></footer>
</body></html>
"""

for i in items: (out / f"{i['id']}.html").write_text(page(i))
urls = [BASE + "/"] + [f"{BASE}/listings/{i['id']}.html" for i in items]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
cities = sorted({i["city"] for i in items})
(ROOT / "llms.txt").write_text(f"""# Dave Fernandez | Arizona Real Estate

> {site['description']} Phone {site['phone']}.

Dave Fernandez helps clients buy and sell homes, land and commercial property across Arizona and manages rental property. Areas served: {', '.join(site['serviceAreas'])}.

## Search
- [Property search]({BASE}/#search): filter by zip code, city, nearby school rating and distance, school district, price, HOA, property tax, property type, home style (ranch, Santa Fe, territorial, contemporary and more), new construction, year built, beds, baths, square feet, lot size, garage, features, listing status, zoning, cap rate, NOI, owner type, equity and tax liens.

## Services
- [Sell your home]({BASE}/#sell): free valuation from comparable sales.
- [Rental management]({BASE}/#rentals)
- [Contact]({BASE}/#contact): call or text {site['phone']}.

## Listings
""" + "".join(f"- [{i['address']}, {i['city']} AZ {i['zip']}]({BASE}/listings/{i['id']}.html): {i['type']}, {money(i['price'])}\n" for i in items))
print(f"{len(items)} listing pages, sitemap.xml, robots.txt, llms.txt")
