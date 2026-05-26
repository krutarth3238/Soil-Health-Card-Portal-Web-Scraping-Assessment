# Soil Health Card Portal Scraper

Python-based scraper for extracting soil nutrient data from the Soil Health Card Visualisation Portal maintained by the Ministry of Agriculture & Farmers Welfare, Government of India.

Portal:
https://soilhealth.dac.gov.in/slusi-visualisation/

---

## Overview

The Soil Health Card portal does not expose nutrient observations through a conventional HTML table. Soil sample information is rendered through a geospatial mapping interface.

This scraper uses a two-stage workflow:

1. Download WMS map tiles for the selected district and cycle.
2. Detect visible soil sample markers on the map.
3. Convert marker locations into geographic coordinates.
4. Query the underlying feature information.
5. Export results to CSV.

The output includes:

- State
- District
- Cycle
- Village
- Latitude
- Longitude
- Category
- N
- P
- K
- B
- Fe
- Zn
- Cu
- S
- OC
- pH
- EC
- Mn

---

## Requirements

Python 3.9+

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Project Architecture

The scraper follows a geospatial extraction pipeline.

```text
┌─────────────────────────────┐
│ User Input                  │
│ State / District / Cycle    │
│ / Nutrient                  │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ State Discovery             │
│ Resolve State Metadata      │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ District Discovery          │
│ Resolve District Codes      │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Layer & Bounding Box        │
│ Resolution                  │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Tile Generation             │
│ Split District into Tiles   │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ WMS GetMap Requests         │
│ Download Map Tile Images    │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Dot Detection               │
│ Detect Soil Sample Markers  │
│ (Low / Medium / High)       │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Coordinate Conversion       │
│ Pixel → Latitude/Longitude  │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ GetFeatureInfo Requests     │
│ Query Exact Sample Point    │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Data Extraction             │
│ Nutrient & Village Data     │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ CSV Export                  │
│ Structured Output Dataset   │
└─────────────────────────────┘

## Obtaining a Portal Token

The scraper requires a valid portal token.

1. Open:

https://soilhealth.dac.gov.in/slusi-visualisation/

2. Open Developer Tools (F12)

3. Navigate through the portal and inspect requests.

4. Copy the session token visible in the request path.

5. Pass the token using the `--token` argument.

Example:

```bash
python scrape.py --token YOUR_TOKEN --state Maharashtra
```

---

## Usage

### Scrape all configured districts for a state

```bash
python scrape.py --token YOUR_TOKEN --state Maharashtra
```

### Scrape a specific district

```bash
python scrape.py --token YOUR_TOKEN --state Maharashtra --district Satara
```

### Scrape a specific district and cycle

```bash
python scrape.py --token YOUR_TOKEN --state Maharashtra --district Satara --cycle 2025-26
```

### Scrape a specific district, cycle and nutrient

```bash
python scrape.py --token YOUR_TOKEN --state Maharashtra --district Satara --cycle 2025-26 --nutrient Nitrogen
```

---

## Output

CSV files are automatically generated inside:

```text
output/
```

Example:

```text
output/soil_MAHARASHTRA_20260526_155211.csv
```

---

## Project Structure

```text
scrape.py
requirements.txt
README.md
output/
```

---

## Error Handling

The scraper includes handling for:

- Invalid state names
- Invalid district names
- Invalid nutrient names
- Expired portal tokens
- Empty feature responses
- Network failures and request timeouts

---

## Validation

The workflow was validated using the assignment reference configuration:

State: Maharashtra

District: Satara

Cycle: 2025-26

Nutrient: Nitrogen

The scraper successfully extracted real nutrient observations including village names, coordinates, and soil parameter values.

---

## Limitations

- Portal behavior may change if backend endpoints or map layers are modified.
- Data availability varies by district and cycle.
- A valid portal token is required.
- The current implementation was validated primarily using Maharashtra district data.

---

## Author

Krutarth Ashar

KJ Somaiya School of Engineering

Internship Selection Assignment Submission