"""Writes data/listings.json with SAMPLE Arizona listings so the UI can be built
before the licensed feeds (ARMLS, ATTOM, Regrid) are connected.
Every record follows the same schema that scripts/fetch_data.py produces."""
import json, random
from pathlib import Path

random.seed(7)
ZIPS = [  # zip, city, area, lat, lng, school district
    ("85251", "Scottsdale", "South Scottsdale", 33.494, -111.921, "Scottsdale Unified"),
    ("85255", "Scottsdale", "North Scottsdale", 33.697, -111.889, "Scottsdale Unified"),
    ("85054", "Phoenix", "North Phoenix & Desert Ridge", 33.676, -111.958, "Paradise Valley Unified"),
    ("85016", "Phoenix", "Arcadia - Biltmore", 33.507, -112.031, "Creighton Elementary"),
    ("85018", "Phoenix", "Arcadia - Biltmore", 33.497, -111.985, "Scottsdale Unified"),
    ("85331", "Cave Creek", "Cave Creek - Desert Hills", 33.833, -111.951, "Cave Creek Unified"),
    ("85296", "Gilbert", "Chandler - Gilbert", 33.335, -111.741, "Gilbert Public Schools"),
    ("85249", "Chandler", "Chandler - Gilbert", 33.241, -111.776, "Chandler Unified"),
    ("85281", "Tempe", "Tempe - Mesa", 33.426, -111.932, "Tempe Union"),
    ("85205", "Mesa", "Tempe - Mesa", 33.437, -111.716, "Mesa Public Schools"),
    ("85383", "Peoria", "Northwest Valley", 33.795, -112.249, "Peoria Unified"),
    ("85308", "Glendale", "Northwest Valley", 33.661, -112.184, "Deer Valley Unified"),
    ("85044", "Phoenix", "Ahwatukee", 33.334, -111.993, "Kyrene Elementary"),
    ("85142", "Queen Creek", "Queen Creek - San Tan", 33.205, -111.622, "Queen Creek Unified"),
    ("85338", "Goodyear", "West Valley", 33.420, -112.390, "Avondale Elementary"),
    ("86336", "Sedona", "Northern Arizona", 34.869, -111.761, "Sedona-Oak Creek"),
    ("85718", "Tucson", "Tucson Foothills", 32.312, -110.919, "Catalina Foothills"),
]
STREETS = ["Camelback", "Saguaro", "Mesquite", "Ocotillo", "Palo Verde", "Desert Cove", "Cactus", "Shea", "Jomax", "Pinnacle Peak",
           "Happy Valley", "Dynamite", "Thunderbird", "Bell", "Indian School", "McDowell", "Lone Mountain", "Ironwood", "Sonoran", "Granite Reef"]
SCHOOL_NAMES = ["Desert Willow", "Sonoran Trails", "Copper Ridge", "Mesquite", "Pinnacle Peak", "Arcadia", "Horizon", "Cactus Shadows",
                "Highland", "Basha", "Mountain Pointe", "Corona del Sol", "Chaparral", "Hamilton", "Perry", "Liberty"]
RES_STYLES = ["Ranch", "Contemporary", "Santa Fe / Pueblo", "Territorial", "Spanish / Mediterranean", "Modern Farmhouse", "Mid-Century Modern", "Craftsman"]
FEATURES = ["Pool", "Spa", "Mountain views", "RV gate", "Casita / guest house", "Solar owned", "Golf course lot", "Corner lot", "Cul-de-sac",
            "Horse property", "Single level", "Basement", "Gated community", "No HOA", "EV charger", "Smart home"]
ZONING_COM = ["C-2", "C-3", "CP/GCP", "A-1", "A-2", "PAD", "C-O"]
REMARKS = ["Remodeled kitchen with quartz counters", "split floor plan", "north/south exposure", "diving pool", "three-car garage",
           "walking distance to trails", "owned solar with low electric bills", "RV gate with side yard", "new roof 2024", "seller financing available",
           "views of Camelback Mountain", "wood-look tile throughout", "detached casita", "covered patio and built-in BBQ"]

def school(lat, lng):
    out = []
    for level, grades in (("Elementary", "K-5"), ("Middle", "6-8"), ("High", "9-12")):
        out.append({"name": f"{random.choice(SCHOOL_NAMES)} {level}", "level": level.lower(), "grades": grades,
                    "rating": random.randint(4, 10), "distance_mi": round(random.uniform(0.2, 3.8), 1)})
    return out

items, n = [], 0
for zp, city, area, lat, lng, district in ZIPS:
    for _ in range(random.randint(2, 4)):
        n += 1
        kind = random.choices(["Single Family", "Townhouse", "Condo", "Multi-Family", "Land", "Manufactured", "Commercial"],
                              [10, 2, 2, 1.5, 1.2, 0.8, 1.6])[0]
        lt, lg = lat + random.uniform(-.035, .035), lng + random.uniform(-.035, .035)
        year = random.choice([random.randint(1955, 2005), random.randint(2006, 2022), 2025, 2026]) if kind != "Land" else None
        new = bool(year and year >= 2025)
        beds = 0 if kind in ("Land", "Commercial") else (random.randint(1, 2) if kind == "Condo" else random.randint(2, 6))
        baths = 0 if beds == 0 else random.choice([1, 1.5, 2, 2, 2.5, 3, 3.5, 4]) if beds > 2 else random.choice([1, 1.5, 2])
        sqft = 0 if kind == "Land" else (random.randint(4000, 42000) if kind == "Commercial" else random.randint(700, 1500) if kind == "Condo" else random.randint(1200, 5200))
        lot_w, lot_d = random.choice([(60, 110), (70, 120), (80, 130), (100, 150), (150, 290), (210, 420)]) if kind not in ("Condo", "Townhouse") else ((0, 0) if kind == "Condo" else (30, 70))
        price = {"Single Family": sqft * random.randint(260, 520), "Townhouse": sqft * random.randint(240, 360), "Condo": sqft * random.randint(240, 420),
                 "Multi-Family": sqft * random.randint(220, 330) + 200000, "Land": random.randint(90, 900) * 1000,
                 "Manufactured": random.randint(110, 260) * 1000, "Commercial": sqft * random.randint(150, 330)}[kind]
        price = round(price, -3) * (1.8 if area in ("North Scottsdale", "Arcadia - Biltmore") else 1)
        price = int(round(price, -3))
        hoa = 0 if random.random() < .35 or kind in ("Land", "Commercial") else random.choice([45, 75, 95, 120, 180, 260, 340])
        feats = sorted(random.sample(FEATURES, random.randint(1, 4)))
        if hoa == 0 and "No HOA" not in feats and kind not in ("Land", "Commercial"): feats.append("No HOA")
        if hoa and "No HOA" in feats: feats.remove("No HOA")
        owner_type = random.choices(["Individual", "Trust", "LLC / Corporate", "Bank-owned (REO)"], [10, 3, 3, .6])[0]
        mortgage = 0 if random.random() < .25 else int(price * random.uniform(.15, .85))
        status = random.choices(["Active", "Pending", "Off-market"], [10, 2, 2.5])[0]
        st = f"{random.randint(1000, 39999)} {random.choice('NSEW')} {random.choice(STREETS)} {random.choice(['Rd', 'Dr', 'Ln', 'Way', 'Trl', 'Ave'])}"
        style = None if kind in ("Land", "Commercial") else ("Modern Farmhouse" if new and random.random() < .5 else random.choice(RES_STYLES))
        rec = {
            "id": f"az-{n:03d}", "status": status, "mls_number": f"S{6800000 + n * 137}" if status != "Off-market" else None,
            "address": st, "city": city, "state": "AZ", "zip": zp, "county": "Maricopa" if city not in ("Sedona", "Tucson", "Queen Creek") else {"Sedona": "Yavapai", "Tucson": "Pima", "Queen Creek": "Pinal"}[city],
            "area": area, "lat": round(lt, 5), "lng": round(lg, 5),
            "type": kind, "style": style, "new_construction": new, "year_built": year, "stories": None if kind in ("Land",) else random.choice([1, 1, 1, 2]),
            "beds": beds, "baths": baths, "sqft": sqft, "lot_sqft": lot_w * lot_d, "lot_dimensions": f"{lot_w} x {lot_d} ft" if lot_w else None,
            "garage_spaces": 0 if kind in ("Land", "Condo") else random.choice([0, 2, 2, 3, 4]), "pool": "Pool" in feats,
            "price": price, "hoa_monthly": hoa, "tax_annual": int(price * random.uniform(.0045, .0075)), "days_on_market": random.randint(0, 120) if status != "Off-market" else None,
            "features": feats, "remarks": "; ".join(random.sample(REMARKS, 3)).capitalize() + ".",
            "school_district": district, "schools": school(lt, lg),
            "zoning": random.choice(ZONING_COM) if kind in ("Commercial", "Land") else random.choice(["R1-6", "R1-8", "R1-10", "R1-35", "R-2", "R-3"]),
            "land_use_code": {"Commercial": "0150 Commercial", "Land": "0000 Vacant land", "Multi-Family": "0300 Multi-family"}.get(kind, "0131 Single family"),
            "commercial": None, "ownership": {
                "owner_type": owner_type, "owner_occupied": owner_type == "Individual" and random.random() < .7,
                "equity_pct": round(100 * (1 - mortgage / price)) if price else None, "mortgage_balance": mortgage,
                "tax_lien": random.random() < .06, "years_owned": random.randint(0, 30)},
            "listing_office": None if status == "Off-market" else "Sample Listing Brokerage", "photos": [], "source": "sample",
        }
        if kind in ("Commercial", "Multi-Family"):
            noi = int(price * random.uniform(.05, .085))
            rec["commercial"] = {"noi": noi, "cap_rate": round(100 * noi / price, 2), "clear_height_ft": random.choice([None, 18, 24, 28, 32]) if kind == "Commercial" else None,
                                 "rail_access": kind == "Commercial" and random.random() < .2, "utilities": random.sample(["3-phase power", "Water", "Sewer", "Natural gas", "Fiber"], 3)}
        items.append(rec)

Path("data/listings.json").write_text(json.dumps({"_comment": "SAMPLE DATA, not real properties. Generated by scripts/make_sample_data.py. Replace by running scripts/fetch_data.py.", "items": items}, indent=1))
print(len(items), "sample listings")
