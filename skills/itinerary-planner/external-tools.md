# Itinerary Planner - External Tools

The outside sources the planner uses, and the rules for using them.

## Rules

- Free only: no card on file. Creating an account is fine.
- Place IDs are always saved in markdown.
- Coordinates, opening hours and transit times are saved only from sources that allow it: OpenStreetMap, official websites, Transitous, OSRM.
- Google hours and times are looked up, not saved.

## Tools

| Need | First choice | Fallback |
|---|---|---|
| Maps links | local script | Google |
| Finding places | Google | Nominatim |
| Opening hours | Google, looked up and not saved; written down only where OpenStreetMap matches or the official website has them | - |
| Walking | OSRM | Google |
| Driving | Google | OSRM |
| Transit | Transitous, where the local agency is listed | Google Routes API, looked up and not saved |
| Export | Google save-list link, built from place IDs by `scripts/maps_list.py` | - |

Computed locally: grouping by straight-line distance, sunrise and sunset, wake times and buffers, booking deadlines.

## Google Maps Demo Key

- Free, no credit card, a personal Google account. Prototyping only. A daily limit applies per API.
- Works: Places API (New) text search, Routes API `computeRoutes` (walk, bike, drive, transit), the agent tools MCP.
- Fails: legacy `maps/api/geocode` (billing required), Routes API distance matrix (permission denied).
- Terms: place IDs may be stored indefinitely; lat/lng for 30 days; no permission found for hours or travel times. Agent tools content must not be cached or stored by the LLM.
- Transit routes are available up to 100 days ahead.

## Open sources

| Source | Use | Limits |
|---|---|---|
| [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) | Place search, OSM opening hours | 1 request/s; identifying User-Agent; caching required; ODbL attribution |
| [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html) | Walk, drive, bike | 1 request/s; attribution; no heavy use |
| [Transitous](https://transitous.org/api/) | Transit legs | Non-commercial only; User-Agent with contact (each user supplies their own through an environment variable); link to sources; ask first above 720 plan requests/day |

## Gotchas

- **`resolve_names` can match the wrong place without reporting a failure.** "Monorail Espresso, Seattle" matched the city, and a made-up place still got an ID. Give it the street address, check the match, and build export links from checked place IDs.
- **Chains:** pick the match nearest the link's pin, not the top result.
- **OSM hours:** coverage varies by city (restaurants with hours: 76% in Seattle, 38% in Tampa, 26% in Port Angeles). Fall back to the venue's website.
- **OSM booking, price and fee tags:** rarely present.
- **Transitous:** check the local agency is in its feed list before relying on it; Tampa has none. Read the departure time as well as the duration, since waiting time is separate.
- **Save lists:** a link takes at most 20 place IDs and needs no key. Google recommends refreshing place IDs older than 12 months.
- **OSRM and Google:** walking times agree within about 12% on most legs; drive times can differ by up to 40% on short city legs.
