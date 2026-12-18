# davidfernandez-site

Real estate site for The Dave Fernandez Team (Delex Realty, Phoenix & Scottsdale), replacing davefernandez.net. Plain HTML, CSS and JavaScript with no build step; all content and search filters come from JSON.

## Files

| File | What it controls |
| --- | --- |
| `data/site.json` | Team name, tagline, phone/email, featured areas, menu links |
| `data/items.json` | Property listings (currently **sample listings, not real properties**; replace with an MLS/IDX export) |
| `data/filters.json` | Which search filters appear, their order, sort options and page size |

## Custom search filters

Each entry in `data/filters.json` points at a field in `items.json`:

- `text`: free-text search across the listed `fields`
- `select`: dropdown built from every value of `field`
- `checkbox`: multi-select; `match` is `all` or `any`
- `min`: pick a minimum from `options`, shown as 3+, 4+ (beds, baths)
- `range`: min/max number inputs

Add a new field to every item (for example `"garage": 3`), then add `{ "id": "garage", "type": "min", "label": "Garage spaces", "field": "garage", "options": [1, 2, 3] }` to `filters.json`. No code changes needed.

## Links

Every filter combination is saved in the URL (for example `search.html?area=North+Scottsdale&beds=3&features=Pool&sort=price-asc`), so results can be bookmarked, shared or linked from other sites. Areas, property types and features on cards and detail pages link to their filtered results, every page has breadcrumbs, and detail pages have a "Back to results" link that returns to the exact search the visitor came from.

## Run locally

```
python3 -m http.server 8000
```

Then open http://localhost:8000. (Opening the files directly with `file://` won't load the JSON.)
