# davidfernandez-site

Customer site for davidfernandez.net. Plain HTML, CSS and JavaScript with no build step; all content and search filters come from JSON.

## Files

| File | What it controls |
| --- | --- |
| `data/site.json` | Site name, tagline, contact email, menu links |
| `data/items.json` | The catalog shown on the site (currently **sample data**) |
| `data/filters.json` | Which search filters appear, their order, sort options and page size |

## Custom search filters

Each entry in `data/filters.json` points at a field in `items.json`:

- `text`: free-text search across the listed `fields`
- `select`: dropdown built from every value of `field`
- `checkbox`: multi-select; `match` is `all` or `any`
- `range`: min/max number inputs

Add a new field to every item (for example `"brand": "Acme"`), then add `{ "id": "brand", "type": "select", "label": "Brand", "field": "brand" }` to `filters.json`. No code changes needed.

## Links

Every filter combination is saved in the URL (for example `search.html?category=Web&tags=SEO+ready&sort=price-asc`), so results can be bookmarked, shared or linked from other sites. Tags, categories and locations on cards and detail pages link to their filtered results, every page has breadcrumbs, and detail pages have a "Back to results" link that returns to the exact search the visitor came from.

## Run locally

```
python3 -m http.server 8000
```

Then open http://localhost:8000. (Opening the files directly with `file://` won't load the JSON.)
