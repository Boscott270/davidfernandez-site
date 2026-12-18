# Dave Fernandez | Arizona Real Estate

Custom real estate site for Dave Fernandez (davefernandez.net). Plain HTML, CSS and JavaScript, no framework, hosted on GitHub Pages.

## What's here

| Path | What it is |
| --- | --- |
| `index.html` | Home page: hero, the property search (filters, map, results), sell, rentals, FAQ, contact |
| `assets/js/app.js` | Search engine: builds filters from JSON, filters the local listing cache, map, detail panel |
| `data/filters.json` | **Every search filter**, grouped (Location, Schools, Budget, Home, Status, Commercial & land, Ownership & tax). Edit this to add or remove filters, no code changes |
| `data/listings.json` | Local cache of listings the site searches. **Currently sample data** from `scripts/make_sample_data.py` |
| `data/site.json` | Name, phone, service areas, canonical URL |
| `scripts/fetch_data.py` | Pulls real data from ARMLS (RESO Web API), ATTOM and Regrid into `data/listings.json`, caching raw API responses in `cache/api.sqlite` |
| `scripts/build_pages.py` | Builds a static page per listing (`listings/*.html`) with schema.org data, plus `sitemap.xml`, `robots.txt`, `llms.txt` |
| `.github/workflows/` | Pages deploy, Lighthouse + broken-link checks, daily data refresh |

## Filters

Filter types in `data/filters.json`: `text`, `select`, `multi` (chips), `min` (3+, 4+), `range` (min/max), `bool` (toggle), `school` (level, minimum rating, max distance). `field` can be a dotted path, e.g. `ownership.equity_pct`.

Current filters: keyword, zip, city, area, county, nearby school (level/rating/distance), school district, price, HOA, property tax, property type, style (ranch, Santa Fe, territorial...), new construction, year built, beds, baths, living area, lot size, stories, garage, features, listing status, days on market, zoning, county land use, cap rate, NOI, clear height, rail access, utilities, owner type, equity, years owned, tax lien, absentee owner.

Every search is saved in the URL (`?zip=85255&style=Ranch&school-rating=8`), so results can be shared and linked.

## SEO, AEO and GEO

- Static, crawlable page per listing with `RealEstateListing`, `BreadcrumbList` and `FAQPage` JSON-LD and a plain-language Q&A block
- `RealEstateAgent`, `WebSite` (with SearchAction) and `FAQPage` JSON-LD on the home page
- `geo.*` meta tags, canonical URLs, Open Graph, `sitemap.xml`, `robots.txt`
- `llms.txt` summarizing the business and listing index for AI assistants

## Data sources

Realtor.com, Crexi and PropStream were used as references for which fields to offer. Data comes from licensed APIs, not scraping (their terms prohibit it):

- **ARMLS RESO Web API**: live listings (needs a broker-approved data license)
- **ATTOM**: owner, mortgage/equity, tax, assessment
- **Regrid**: parcel zoning, land use, lot size

Local: copy `.env.example` to `.env`, fill in keys, then `pip install requests python-dotenv && python3 scripts/fetch_data.py && python3 scripts/build_pages.py`. In GitHub, add the same names as repository secrets; the daily **Refresh listing data** workflow then runs on its own. The endpoint mappings in `fetch_data.py` still need checking against live keys.

## Run locally

```
python3 scripts/build_pages.py
python3 -m http.server 8000
```
Open http://localhost:8000.
