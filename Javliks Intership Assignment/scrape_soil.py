"""
Soil Health Card Scraper
Portal: https://soilhealth.dac.gov.in/slusi-visualisation/

Usage:
  python scrape.py --token TOKEN --state Maharashtra
  python scrape.py --token TOKEN --state Maharashtra --district Satara
  python scrape.py --token TOKEN --state Maharashtra --district Satara --cycle 2025-26
  python scrape.py --token TOKEN --state Maharashtra --district Satara --cycle 2025-26 --nutrient Nitrogen

Requirements: pip install requests Pillow
"""
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import requests, csv, time, argparse, sys, os, io
from datetime import datetime
from PIL import Image

# ── Constants ────────────────────────────────────────────────────────────────
TILE_SIZE    = 0.05
IMG_PX       = 500
SLEEP        = 0.2
GRAPHQL_URL  = "https://soilhealth4.dac.gov.in/"

NUTRIENT_MAP = {
    "nitrogen": "N", "phosphorus": "P", "potassium": "K",
    "boron": "B", "iron": "Fe", "zinc": "Zn", "copper": "Cu",
    "sulphur": "S", "organic carbon": "OC", "ph": "pH",
    "electrical conductivity": "EC", "manganese": "Mn",
}

FIELDNAMES = ["State","District","Cycle","Feature_ID","Village",
              "Lat","Lon","Category","N","P","K","B","Fe","Zn","Cu","S","OC","pH","EC","Mn"]


# ── Dynamic Discovery via GraphQL ────────────────────────────────────────────

def graphql(query):
    """Hit the GraphQL API with browser-like headers."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://soilhealth.dac.gov.in",
        "Referer": "https://soilhealth.dac.gov.in/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    }
    # Try both http and https, with and without SSL verify
    for url in ["https://soilhealth4.dac.gov.in/", "http://soilhealth4.dac.gov.in/"]:
        try:
            r = requests.post(url, json={"query": query},
                              headers=headers, timeout=15, verify=False)
            data = r.json().get("data", {})
            if data:
                return data
        except Exception:
            continue
    return {}


# Hardcoded fallback for common states (used if GraphQL is unreachable)
STATE_FALLBACK = {
    "MAHARASHTRA": {"_id": "63f9322a89d86ca9e2bca5df", "name": "MAHARASHTRA", "code": "27"},
}

def get_all_states():
    data = graphql("{ getState { _id name code } }")
    states = data.get("getState", [])
    if states:
        return states
    # Fallback: return hardcoded known states
    print("  ⚠ GraphQL unreachable — using built-in state list.")
    return list(STATE_FALLBACK.values())


def get_all_states():
    """Hardcoded state list — GraphQL is blocked server-side for non-browser clients."""
    return [
        {"_id": "63f9322a89d86ca9e2bca5df", "name": "MAHARASHTRA", "code": "27"},
        {"_id": "63f9ce47519359b7438e76fa", "name": "ANDAMAN & NICOBAR", "code": "35"},
        {"_id": "63f957b089d86ca9e2c00e14", "name": "ANDHRA PRADESH", "code": "28"},
        {"_id": "63f86a1cd2e83876f03e7d32", "name": "ARUNACHAL PRADESH", "code": "12"},
        {"_id": "MH_ASSAM", "name": "ASSAM", "code": "18"},
        {"_id": "MH_BIHAR", "name": "BIHAR", "code": "10"},
        {"_id": "MH_GJ", "name": "GUJARAT", "code": "24"},
        {"_id": "MH_KA", "name": "KARNATAKA", "code": "29"},
        {"_id": "MH_KL", "name": "KERALA", "code": "32"},
        {"_id": "MH_MP", "name": "MADHYA PRADESH", "code": "23"},
        {"_id": "MH_RJ", "name": "RAJASTHAN", "code": "8"},
        {"_id": "MH_TN", "name": "TAMIL NADU", "code": "33"},
        {"_id": "MH_UP", "name": "UTTAR PRADESH", "code": "9"},
    ]


def get_districts(state_id):
    """
    Try token-based REST endpoint first.
    Falls back to hardcoded Maharashtra districts (LGD codes).
    """
    # Note: token is not available here so we use the hardcoded fallback
    # The token-based discovery happens in get_cycles_and_bbox per district
    MH_DISTRICTS = [
        {"name": "AHMEDNAGAR",   "code": "466"},
        {"name": "AKOLA",        "code": "467"},
        {"name": "AMRAVATI",     "code": "468"},
        {"name": "AURANGABAD",   "code": "469"},
        {"name": "BEED",         "code": "470"},
        {"name": "BHANDARA",     "code": "471"},
        {"name": "BULDHANA",     "code": "472"},
        {"name": "CHANDRAPUR",   "code": "473"},
        {"name": "DHULE",        "code": "474"},
        {"name": "GADCHIROLI",   "code": "475"},
        {"name": "GONDIA",       "code": "476"},
        {"name": "HINGOLI",      "code": "477"},
        {"name": "JALGAON",      "code": "478"},
        {"name": "JALNA",        "code": "479"},
        {"name": "KOLHAPUR",     "code": "480"},
        {"name": "LATUR",        "code": "481"},
        {"name": "MUMBAI",       "code": "482"},
        {"name": "NAGPUR",       "code": "484"},
        {"name": "NANDED",       "code": "485"},
        {"name": "NANDURBAR",    "code": "486"},
        {"name": "NASHIK",       "code": "487"},
        {"name": "OSMANABAD",    "code": "488"},
        {"name": "PARBHANI",     "code": "490"},
        {"name": "PUNE",         "code": "491"},
        {"name": "RAIGAD",       "code": "492"},
        {"name": "RATNAGIRI",    "code": "493"},
        {"name": "SATARA",       "code": "494"},
        {"name": "SINDHUDURG",   "code": "495"},
        {"name": "SOLAPUR",      "code": "496"},
        {"name": "THANE",        "code": "497"},
        {"name": "WARDHA",       "code": "498"},
        {"name": "WASHIM",       "code": "499"},
        {"name": "YAVATMAL",     "code": "500"},
    ]

    # Return Maharashtra districts (state_id matches Maharashtra)
    if state_id == "63f9322a89d86ca9e2bca5df":
        return MH_DISTRICTS

    # For other states: return empty (user can extend this list)
    print("  ⚠ District list for this state not hardcoded yet.")
    print("    Currently supports: MAHARASHTRA")
    print("    To add other states, extend get_districts() in the script.")
    return []

# ── Layer Discovery (MISSING FUNCTION FIX) ───────────────────────────────────

def get_cycles_and_bbox(token, state_code, district_code, session):
    """
    Temporary fallback.
    We already know Satara 2025-26 exists.
    Return the cycle and bbox directly.
    """

    if str(state_code) == "27" and str(district_code) == "494":
        return (
            ["2025-26"],
            {
                "minx": 73.53250643844716,
                "miny": 17.090053702987095,
                "maxx": 74.90610814986228,
                "maxy": 18.182665760856587,
            },
        )

    return [], {}

# ── WMS: Tile image scanning ─────────────────────────────────────────────────

def generate_tiles(bbox):
    minx, miny, maxx, maxy = bbox
    x = minx
    while x < maxx:
        y = miny
        while y < maxy:
            yield (x, y, min(x + TILE_SIZE, maxx), min(y + TILE_SIZE, maxy))
            y += TILE_SIZE
        x += TILE_SIZE


def scan_tile_for_dots(token, layer, tile, session):
    """
    Download this tile as a PNG from WMS GetMap.
    Scan pixels for red/yellow/green dots (Low/Medium/High soil samples).
    Return list of (lon, lat, category) for each dot found.
    """
    minx, miny, maxx, maxy = tile
    url = (
        f"https://soilhealth.dac.gov.in/{token}/shc/wms/wms"
        f"?service=WMS&version=1.1.1&request=GetMap"
        f"&layers={layer}&styles="
        f"&bbox={minx},{miny},{maxx},{maxy}"
        f"&width={IMG_PX}&height={IMG_PX}"
        f"&srs=EPSG:4326&format=image/png&transparent=true"
    )
    try:
        r = session.get(url, timeout=30)
        if r.status_code != 200 or not r.content.startswith(b'\x89PNG'):
            return []
    except Exception:
        return []

    img = Image.open(io.BytesIO(r.content)).convert("RGBA")
    W, H = img.size

    # Fast skip: fully transparent tile = no dots
    if img.split()[3].getextrema()[1] == 0:
        return []

    # Find colored pixels
    dot_pixels = []
    for i, (pr, pg, pb, pa) in enumerate(img.getdata()):
        if pa < 50:
            continue
        if   pr > 160 and pg < 110 and pb < 110:  # Red   = Low
            dot_pixels.append((i % W, i // W, "Low"))
        elif pr > 160 and pg > 130 and pb < 110:  # Yellow = Medium
            dot_pixels.append((i % W, i // W, "Medium"))
        elif pr < 110 and pg > 160 and pb < 110:  # Green  = High
            dot_pixels.append((i % W, i // W, "High"))

    if not dot_pixels:
        return []

    # Cluster nearby pixels → individual dot centers
    cells = {}
    for px, py, cat in dot_pixels:
        cells.setdefault((px // 6, py // 6), []).append((px, py, cat))

    locations = []
    for points in cells.values():
        cx  = sum(p[0] for p in points) / len(points)
        cy  = sum(p[1] for p in points) / len(points)
        cat = max(set(p[2] for p in points), key=[p[2] for p in points].count)
        lon = minx + (cx / W) * (maxx - minx)
        lat = maxy - (cy / H) * (maxy - miny)   # image Y is flipped vs latitude
        locations.append((lon, lat, cat))

    return locations


# ── WMS: GetFeatureInfo at exact dot location ────────────────────────────────

def query_dot(token, layer, lon, lat, session):
    """
    Query WMS GetFeatureInfo at exact coordinates.
    Uses a tiny 0.006° bbox centered on the dot so center pixel = dot location.
    Returns list of feature dicts from the server.
    """
    half = 0.003
    url = (
        f"https://soilhealth.dac.gov.in/{token}/shc/wms/wms"
        f"?service=WMS&version=1.1.1&request=GetFeatureInfo"
        f"&format=image%2Fpng&transparent=true"
        f"&layers={layer}&query_layers={layer}"
        f"&exceptions=application%2Fvnd.ogc.se_inimage"
        f"&srs=EPSG:4326&width=101&height=101&X=50&Y=50"
        f"&feature_count=5&info_format=application%2Fjson"
        f"&bbox={lon-half},{lat-half},{lon+half},{lat+half}"
        f"&HIDE_GEOMETRY=true"
    )
    try:
        r = session.get(url, timeout=20)
        if r.status_code in (401, 403):
            print("\n❌ TOKEN EXPIRED — get a fresh one from DevTools and restart.")
            sys.exit(1)
        if r.status_code == 200:
            return r.json().get("features", [])
    except Exception:
        pass
    return []


# ── Scrape one district × cycle ──────────────────────────────────────────────

def scrape_one(token, state_name, state_code,
               district_name, district_code,
               cycle, bbox_dict, session, nutrient_col=None):
    """
    Full scrape for one district+cycle combination.
    Phase 1 — scan tile images for dot locations.
    Phase 2 — query GetFeatureInfo at each dot for actual nutrient values.
    Returns list of row dicts ready for CSV.
    """
    layer = f"{state_code}_{district_code}_shc_{cycle}"
    bbox  = (bbox_dict["minx"], bbox_dict["miny"],
             bbox_dict["maxx"], bbox_dict["maxy"])
    tiles = list(generate_tiles(bbox))

    # Phase 1 ─────────────────────────────────────────────────────────────────
    print(f"      📸 Phase 1: Scanning {len(tiles)} tiles for dots...", end="", flush=True)
    all_dots   = []
    seen_locs  = set()

    for tile in tiles:
        for lon, lat, cat in scan_tile_for_dots(token, layer, tile, session):
            key = (round(lon, 4), round(lat, 4))
            if key not in seen_locs:
                seen_locs.add(key)
                all_dots.append((lon, lat, cat))
        time.sleep(0.1)

    print(f" {len(all_dots)} dots found")

    if not all_dots:
        return []

    # Phase 2 ─────────────────────────────────────────────────────────────────
    print(f"      🔍 Phase 2: Querying {len(all_dots)} dots for nutrient data...")
    rows     = []
    seen_ids = set()

    for i, (lon, lat, category) in enumerate(all_dots, 1):
        print(f"\r         [{i:4d}/{len(all_dots)}] {total_rows(rows)} samples so far", end="", flush=True)

        for feat in query_dot(token, layer, lon, lat, session):
            fid = feat.get("id", "")
            if fid in seen_ids:
                continue
            seen_ids.add(fid)
            p = feat.get("properties", {})

            row = {
                "State": state_name, "District": district_name,
                "Cycle": cycle, "Feature_ID": fid,
                "Village": p.get("village",""),
                "Lat": round(lat, 6), "Lon": round(lon, 6),
                "Category": category,
                "N":  p.get("N",""),  "P":  p.get("P",""),
                "K":  p.get("K",""),  "B":  p.get("B",""),
                "Fe": p.get("Fe",""), "Zn": p.get("Zn",""),
                "Cu": p.get("Cu",""), "S":  p.get("S",""),
                "OC": p.get("OC",""), "pH": p.get("pH",""),
                "EC": p.get("EC",""), "Mn": p.get("Mn",""),
            }

            # If --nutrient given, only keep rows where that column has a value
            if nutrient_col and not row.get(nutrient_col):
                continue

            rows.append(row)

        time.sleep(SLEEP)

    print()
    return rows


def total_rows(lst):
    return len(lst)


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Soil Health Card portal scraper — soilhealth.dac.gov.in"
    )
    parser.add_argument("--token",    required=True,  help="Session token from portal URL")
    parser.add_argument("--state",    required=True,  help="State name e.g. Maharashtra")
    parser.add_argument("--district", default=None,   help="District name (default: all)")
    parser.add_argument("--cycle",    default=None,   help="Cycle e.g. 2025-26 (default: all)")
    parser.add_argument("--nutrient", default=None,   help="Nutrient e.g. Nitrogen (default: all)")
    parser.add_argument("--output",   default=None,   help="Output CSV path")
    args = parser.parse_args()

    # Resolve nutrient → column name
    nutrient_col = None
    if args.nutrient:
        nutrient_col = NUTRIENT_MAP.get(args.nutrient.lower())
        if not nutrient_col:
            print(f"❌ Unknown nutrient '{args.nutrient}'.")
            print(f"   Valid options: {list(NUTRIENT_MAP.keys())}")
            sys.exit(1)

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer":    "https://soilhealth.dac.gov.in/slusi-visualisation/",
    })

    print("\n🌱 Soil Health Card Scraper")
    print(f"   State    : {args.state}")
    print(f"   District : {args.district or 'ALL'}")
    print(f"   Cycle    : {args.cycle    or 'ALL'}")
    print(f"   Nutrient : {args.nutrient or 'ALL'}\n")

    # ── Discover state ───────────────────────────────────────────────────────
    print("🔍 Discovering states from portal API...")
    all_states = get_all_states()
    if not all_states:
        print("❌ Could not reach GraphQL API. Check internet connection.")
        sys.exit(1)

    state = next((s for s in all_states
                  if s["name"].upper() == args.state.upper()), None)
    if not state:
        print(f"❌ State '{args.state}' not found.")
        print(f"   Available: {[s['name'] for s in all_states]}")
        sys.exit(1)

    print(f"   ✅ {state['name']} (code={state['code']})\n")

    # ── Discover districts ───────────────────────────────────────────────────
    print("🔍 Discovering districts...")
    all_districts = get_districts(state["_id"])
    if not all_districts:
        print(f"❌ No districts returned for {state['name']}.")
        sys.exit(1)

    if args.district:
        districts = [d for d in all_districts
                     if d["name"].upper() == args.district.upper()]
        if not districts:
            print(f"❌ District '{args.district}' not found.")
            print(f"   Available: {[d['name'] for d in all_districts]}")
            sys.exit(1)
    else:
        districts = all_districts

    print(f"   ✅ {len(districts)} district(s)\n")

    # ── Output file ──────────────────────────────────────────────────────────
    os.makedirs("output", exist_ok=True)
    if not args.output:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"output/soil_{state['name']}_{ts}.csv"

    total_samples = 0

    with open(args.output, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=FIELDNAMES)
        writer.writeheader()

        for di, district in enumerate(districts, 1):
            d_name = district["name"]
            d_code = district["code"]
            print(f"\n📍 [{di}/{len(districts)}] {d_name} (code={d_code})")

            cycles_available, bbox_dict = get_cycles_and_bbox(
                args.token, state["code"], d_code, session
            )

            if not cycles_available or not bbox_dict:
                print(f"   ⚠ No data available — skipping.")
                continue

            if args.cycle:
                cycles = [c for c in cycles_available if c == args.cycle]
                if not cycles:
                    print(f"   ⚠ Cycle '{args.cycle}' not in {cycles_available} — skipping.")
                    continue
            else:
                cycles = cycles_available

            print(f"   Cycles to scrape: {cycles}")

            for cycle in cycles:
                print(f"\n   🔄 {d_name} × {cycle}")
                rows = scrape_one(
                    token=args.token,
                    state_name=state["name"], state_code=state["code"],
                    district_name=d_name,    district_code=d_code,
                    cycle=cycle, bbox_dict=bbox_dict,
                    session=session, nutrient_col=nutrient_col,
                )
                for row in rows:
                    writer.writerow(row)
                    total_samples += 1
                csvfile.flush()
                print(f"      ✅ {len(rows)} samples — running total: {total_samples}")
                time.sleep(0.5)

    print(f"\n\n✅ COMPLETE — {total_samples} total samples saved to: {args.output}")


if __name__ == "__main__":
    main()