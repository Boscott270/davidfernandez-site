"""Refreshes data/listings.json from licensed sources, then the site filters run against that cache.

  ARMLS RESO Web API -> active listings (status, price, beds/baths, remarks, style, year built, HOA, lot, photos)
  ATTOM              -> owner type, mortgage/equity, tax, liens, nearby schools
  Regrid             -> parcel zoning, county land-use code, lot geometry

Every raw API response is cached in cache/api.sqlite, keyed by URL, so re-running the build does not
re-spend API quota. Use --max-age-days to control how stale a cached response may be.

    pip install requests python-dotenv
    python3 scripts/fetch_data.py --limit 200 && python3 scripts/build_pages.py

NOTE: endpoint paths and field names below follow each provider's public docs as of 2026 but have
not been tested against live keys yet. Check them against your account's documentation on first run.
"""
import argparse, json, os, sqlite3, time, hashlib
from pathlib import Path
import requests
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"; CACHE.mkdir(exist_ok=True)
db = sqlite3.connect(CACHE / "api.sqlite")
db.execute("create table if not exists resp (k text primary key, url text, at real, body text)")

def cached_get(url, headers=None, params=None, max_age=7):
    key = hashlib.sha256(json.dumps([url, params], sort_keys=True).encode()).hexdigest()
    row = db.execute("select at, body from resp where k=?", (key,)).fetchone()
    if row and time.time() - row[0] < max_age * 86400:
        return json.loads(row[1])
    for attempt in range(4):  # back off politely on rate limits
        r = requests.get(url, headers=headers or {}, params=params, timeout=30)
        if r.status_code != 429: break
        time.sleep(2 ** attempt * 2)
    r.raise_for_status()
    db.execute("replace into resp values (?,?,?,?)", (key, url, time.time(), r.text)); db.commit()
    return r.json()

def armls_listings(limit, max_age):
    base, tok = os.environ.get("ARMLS_RESO_BASE_URL"), os.environ.get("ARMLS_RESO_TOKEN")
    if not (base and tok): raise SystemExit("Set ARMLS_RESO_BASE_URL and ARMLS_RESO_TOKEN in .env")
    # ARMLS IDX rules: never show Coming Soon, expired or cancelled listings.
    params = {"$filter": "StandardStatus eq 'Active' or StandardStatus eq 'Pending' or StandardStatus eq 'Active Under Contract'", "$top": limit,
              "$select": "ListingKey,ListingId,StandardStatus,ListPrice,UnparsedAddress,City,StateOrProvince,PostalCode,CountyOrParish,Latitude,Longitude,"
                         "PropertyType,PropertySubType,ArchitecturalStyle,NewConstructionYN,YearBuilt,StoriesTotal,BedroomsTotal,BathroomsTotalDecimal,"
                         "LivingArea,LotSizeSquareFeet,LotSizeDimensions,GarageSpaces,PoolPrivateYN,AssociationFee,AssociationFeeFrequency,TaxAnnualAmount,"
                         "DaysOnMarket,PublicRemarks,ListOfficeName,ElementarySchool,MiddleOrJuniorSchool,HighSchool,HighSchoolDistrict,Zoning,ParcelNumber,SubdivisionName"}
    return cached_get(base.rstrip("/") + "/Property", {"Authorization": f"Bearer {tok}"}, params, max_age).get("value", [])

def attom(address1, address2, max_age):
    key = os.environ.get("ATTOM_API_KEY")
    if not key: return {}
    h = {"apikey": key, "accept": "application/json"}
    base = "https://api.gateway.attomdata.com/propertyapi/v1.0.0"
    out = {}
    for name, path in (("detail", "/property/detailowner"), ("mortgage", "/property/detailmortgageowner"), ("assessment", "/assessment/detail")):
        try: out[name] = cached_get(base + path, h, {"address1": address1, "address2": address2}, max_age)
        except requests.HTTPError as e: out[name] = {"error": str(e)}
    return out

def regrid(lat, lng, max_age):
    tok = os.environ.get("REGRID_API_TOKEN")
    if not tok or lat is None: return {}
    try: return cached_get("https://app.regrid.com/api/v2/parcels/point", None, {"lat": lat, "lon": lng, "token": tok, "limit": 1}, max_age)
    except requests.HTTPError as e: return {"error": str(e)}

def to_record(p, a, g):
    """Map provider fields onto the schema in data/listings.json (see scripts/make_sample_data.py)."""
    first = lambda d, *path: next((x for x in [d] if x is not None), None)
    prop = ((a.get("detail") or {}).get("property") or [{}])[0]
    owner = prop.get("owner", {}); mort = (((a.get("mortgage") or {}).get("property") or [{}])[0]).get("mortgage", {})
    parcel = (((g.get("parcels") or {}).get("features") or [{}])[0]).get("properties", {}).get("fields", {})
    price = p.get("ListPrice") or 0
    mbal = (mort.get("FirstConcurrent") or {}).get("amount") or 0
    hoa = p.get("AssociationFee") or 0
    if p.get("AssociationFeeFrequency") in ("Annually", "Yearly"): hoa = round(hoa / 12)
    if p.get("AssociationFeeFrequency") == "Quarterly": hoa = round(hoa / 3)
    corp = (owner.get("corporateindicator") or "").upper() == "Y"
    return {
        "id": f"az-{p['ListingKey']}", "status": p.get("StandardStatus"), "mls_number": p.get("ListingId"),
        "address": p.get("UnparsedAddress"), "city": p.get("City"), "state": "AZ", "zip": p.get("PostalCode"), "county": p.get("CountyOrParish"),
        "area": p.get("SubdivisionName") or p.get("City"), "lat": p.get("Latitude"), "lng": p.get("Longitude"),
        "type": p.get("PropertySubType") or p.get("PropertyType"), "style": ", ".join(p.get("ArchitecturalStyle") or []) or None,
        "new_construction": bool(p.get("NewConstructionYN")), "year_built": p.get("YearBuilt"), "stories": p.get("StoriesTotal"),
        "beds": p.get("BedroomsTotal") or 0, "baths": p.get("BathroomsTotalDecimal") or 0, "sqft": p.get("LivingArea") or 0,
        "lot_sqft": p.get("LotSizeSquareFeet") or parcel.get("ll_gissqft") or 0, "lot_dimensions": p.get("LotSizeDimensions"),
        "garage_spaces": p.get("GarageSpaces") or 0, "pool": bool(p.get("PoolPrivateYN")),
        "price": price, "hoa_monthly": hoa, "tax_annual": p.get("TaxAnnualAmount"), "days_on_market": p.get("DaysOnMarket"),
        "features": [], "remarks": p.get("PublicRemarks") or "",
        "school_district": p.get("HighSchoolDistrict"),
        "schools": [{"name": n, "level": lvl, "grades": gr, "rating": None, "distance_mi": None}
                    for n, lvl, gr in ((p.get("ElementarySchool"), "elementary", "K-5"), (p.get("MiddleOrJuniorSchool"), "middle", "6-8"), (p.get("HighSchool"), "high", "9-12")) if n],
        "zoning": parcel.get("zoning") or p.get("Zoning"), "land_use_code": parcel.get("usedesc") or parcel.get("lbcs_activity_desc"),
        "commercial": None,
        "ownership": {"owner_type": "LLC / Corporate" if corp else "Individual", "owner_occupied": (owner.get("absenteeownerstatus") or "") == "O",
                      "equity_pct": round(100 * (1 - mbal / price)) if price else None, "mortgage_balance": mbal,
                      "tax_lien": False, "years_owned": None},
        "listing_office": p.get("ListOfficeName"), "photos": [], "source": "armls+attom+regrid",
    }

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--max-age-days", type=float, default=7)
    a = ap.parse_args()
    out = []
    for p in armls_listings(a.limit, a.max_age_days):
        addr2 = f"{p.get('City')}, AZ {p.get('PostalCode')}"
        out.append(to_record(p, attom(p.get("UnparsedAddress"), addr2, a.max_age_days), regrid(p.get("Latitude"), p.get("Longitude"), a.max_age_days)))
    (ROOT / "data/listings.json").write_text(json.dumps({"_comment": "Generated by scripts/fetch_data.py", "items": out}, indent=1))
    print(f"wrote {len(out)} listings")
