#!/usr/bin/env python3
"""Build Google Maps save-list links for a city folder.

Usage: python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/itinerary-planner/scripts/maps_list.py <city-folder> [--days]

Without --days: write <city>/shortlist.md from the rows marked must (M) or could
(C) in every top-level doc. The ranking docs are not changed.

With --days: put one save-list link under each day heading of
<city>/itinerary.md and add place IDs to its map pins. A short maps.app.goo.gl
pin is replaced by a search link carrying the ID. A place to stay is listed only
on the first day whose table has it. Airports are left out.

Reads GMAP_DEMO from the environment, else from the .env file in the current
directory. Links that already carry a
place ID are not looked up again.
"""
import json
import math
import os
import pathlib
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ENV_FILE = pathlib.Path(".env")
MCP_URL = "https://mapstools.googleapis.com/mcp"
DETAILS_URL = "https://places.googleapis.com/v1/places/"
LIST_URL = "https://www.google.com/maps/@?api=1&map_action=shortlist&place_ids="
SEARCH_LINK = re.compile(r"https://www\.google\.com/maps/search/\?api=1&query=[^)\s]+")
PLACE_ID = re.compile(r"&query_place_id=([\w-]+)")
OUTPUT = "shortlist.md"
ITINERARY = "itinerary.md"
TEXT_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
MAP_PIN = re.compile(r"\[map\]\((https://[^)\s]+)\)")
SHORT_LINK = "https://maps.app.goo.gl/"
PIN_RADIUS = 100  # metres between a short link's pin and an accepted match
MARKS = {"must": "Must", "m": "Must", "could": "Could", "c": "Could"}
SKIPPED = {"wont", "won't", "w", "-", ""}
BATCH = 20  # limit of both resolve_names and a shortlist link


def read_key():
    if os.environ.get("GMAP_DEMO"):
        return os.environ["GMAP_DEMO"]
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            name, _, value = line.strip().removeprefix("export ").partition("=")
            if name.strip() == "GMAP_DEMO" and value.strip():
                return value.strip().strip("\"'")
    sys.exit(f"GMAP_DEMO not found in the environment or in {ENV_FILE.resolve()}")


def request(url, key, body=None, headers=None):
    all_headers = {"User-Agent": "travel-planner", "X-Goog-Api-Key": key, **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        all_headers["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=all_headers), timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace").replace(key, "<key>")[:300]
        sys.exit(f"Google returned HTTP {error.code}; nothing was written.\n{detail}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach Google; nothing was written. {error.reason}")


def resolve(queries, key):
    """Return one (place_id, confidence) per query, or None where Google failed."""
    reply = request(
        MCP_URL,
        key,
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": "resolve_names", "arguments": {"queries": [{"text": q} for q in queries]}}},
        {"Accept": "application/json, text/event-stream"},
    )
    result = reply.get("result")
    if not result or result.get("isError"):
        sys.exit("resolve_names failed; nothing was written.\n" + json.dumps(reply)[:300])
    data = result.get("structuredContent") or json.loads(result["content"][0]["text"])
    failed = {int(index) for index in data.get("failedRequests") or {}}
    results = data.get("results", [])
    if len(results) == len(queries):
        found = results
    elif len(results) == len(queries) - len(failed):
        remaining = iter(results)
        found = [None if i in failed else next(remaining) for i in range(len(queries))]
    else:
        sys.exit("resolve_names returned an unexpected number of results; nothing was written.")
    matches = []
    for index, item in enumerate(found):
        place = (item or {}).get("entity", {}).get("place", "")
        matches.append(None if index in failed or not place else (place.removeprefix("places/"), item.get("confidence")))
    return matches


def words(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", plain.replace("'", ""))


def check(query, place_id, key):
    """Accept a doubtful match only if street number and business name both agree."""
    place = request(DETAILS_URL + place_id, key, headers={"X-Goog-FieldMask": "displayName,formattedAddress"})
    name = place.get("displayName", {}).get("text", "")
    address = place.get("formattedAddress", "")
    number = re.match(r"\d+", address)
    name_words = set(words(name))
    is_business = not name_words <= set(words(address))
    ok = bool(number) and number.group() in words(query) and is_business and bool(name_words & set(words(query)))
    return ok, f"{name} | {address}"


def marked_rows(doc):
    """Yield (mark, place, map cell) for every table row that has a Mark column."""
    header = None
    for line in doc.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif {"Place", "Map", "Mark"} <= set(header):
            row = dict(zip(header, cells))
            yield row.get("Mark", ""), row.get("Place", ""), row.get("Map", "") or "-"


def gather(city):
    """Merge rows by place across docs. Must wins over could."""
    places, unknown = {}, []
    for doc in sorted(city.glob("*.md")):
        if doc.name == OUTPUT:
            continue
        for value, name, cell in marked_rows(doc):
            if set(value) <= set("-: "):
                continue
            mark = MARKS.get(value.lower())
            if mark is None:
                if value.lower() not in SKIPPED:
                    unknown.append(f"{doc.name}: {name} marked '{value}'")
                continue
            entry = places.setdefault(name, {"mark": mark, "topics": [], "links": []})
            if mark == "Must":
                entry["mark"] = mark
            if doc.stem not in entry["topics"]:
                entry["topics"].append(doc.stem)
            if cell != "-":
                entry["links"] += [link for link in cell.split(" · ") if link not in entry["links"]]
    return places, unknown


def add_ids(urls, known):
    """Return ({url: place_id}, [(query, reason)]) for search links without an ID."""
    ids = {url: known[url] for url in urls if url in known}
    pending = [url for url in urls if url not in ids]
    unresolved, checked = [], 0
    if pending:
        key = read_key()
        queries = [urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)["query"][0] for u in pending]
        matches = []
        for start in range(0, len(queries), BATCH):
            matches += resolve(queries[start:start + BATCH], key)
        for url, query, match in zip(pending, queries, matches):
            if match is None:
                unresolved.append((query, "no match"))
                continue
            place_id, confidence = match
            if confidence != "HIGH":
                checked += 1
                ok, found = check(query, place_id, key)
                if not ok:
                    unresolved.append((query, f"doubtful match: {found}"))
                    continue
            ids[url] = place_id
    print(f"looked up {len(pending)}, checked {checked} doubtful")
    return ids, unresolved


def save_links(ids):
    chunks = [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]
    return [f"[List {n} of {len(chunks)} ({len(chunk)} places)]({LIST_URL + ','.join(chunk)})"
            for n, chunk in enumerate(chunks, 1)]


def render(title, places):
    out, seen = [f"# {title} - Shortlist", ""], set()
    for mark in ("Must", "Could"):
        entries = [(name, e) for name, e in places.items() if e["mark"] == mark]
        ids = [i for _, e in entries for link in e["links"] for i in PLACE_ID.findall(link)]
        ids = [i for i in dict.fromkeys(ids) if i not in seen]
        seen.update(ids)
        out += [f"## {mark}", ""]
        for link in save_links(ids):
            out += [link, ""]
        out += ["| Place | Topic | Map |", "| --- | --- | --- |"]
        out += [f"| {name} | {', '.join(e['topics'])} | {' · '.join(e['links']) or '-'} |"
                for name, e in entries]
        out.append("")
    return "\n".join(out)


def known_ids(city):
    """Place IDs already saved in any doc of the city, keyed by the plain search link."""
    known = {}
    for doc in sorted(city.glob("*.md")):
        for url in SEARCH_LINK.findall(doc.read_text(encoding="utf-8")):
            found = PLACE_ID.search(url)
            if found:
                known[PLACE_ID.sub("", url)] = found[1]
    return known


def sections(text):
    """Split a doc into the text before the first ## heading and one part per heading."""
    return re.split(r"(?m)^(?=## )", text)


def day_pins(text):
    """Return (heading, [map URL]) for each day, in table order."""
    stays = {PLACE_ID.sub("", url)
             for part in sections(text) if part.startswith("## Accommodation")
             for url in MAP_PIN.findall(part)}
    listed, days = set(), []
    for part in sections(text):
        if not part.startswith("## Day "):
            continue
        urls = []
        for line in part.splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            pin = MAP_PIN.search(line) if line.startswith("|") and len(cells) == 5 else None
            if not pin:
                continue
            plain = PLACE_ID.sub("", pin[1])
            if plain in stays:
                if plain in listed:
                    continue
                listed.add(plain)
            elif "airport" in cells[2].lower():
                continue
            urls.append(pin[1])
        days.append((part.splitlines()[0], urls))
    return days


def from_short_link(url):
    """Return (search link with place ID, None), or (None, reason)."""
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            target = response.geturl()
    except urllib.error.URLError as error:
        return None, f"could not open: {error.reason}"
    name = re.search(r"/place/([^/]+)/", target)
    pin = re.search(r"!3d(-?[\d.]+)!4d(-?[\d.]+)", target)
    if not (name and pin):
        return None, "no name and pin behind the link"
    query = urllib.parse.unquote_plus(name[1])
    lat, lng = float(pin[1]), float(pin[2])
    reply = request(
        TEXT_SEARCH_URL,
        read_key(),
        {"textQuery": query,
         "locationBias": {"circle": {"center": {"latitude": lat, "longitude": lng}, "radius": 500}}},
        {"X-Goog-FieldMask": "places.id,places.location"},
    )

    def metres(place):
        point = place["location"]
        return math.hypot((point["latitude"] - lat) * 111000,
                          (point["longitude"] - lng) * 111000 * math.cos(math.radians(lat)))

    best = min(reply.get("places", []), key=metres, default=None)
    if best is None or metres(best) > PIN_RADIUS:
        return None, f"no match near the pin for {query}"
    search = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote_plus(query)
    return f"{search}&query_place_id={best['id']}", None


def build_days(city):
    doc = city / ITINERARY
    if not doc.exists():
        sys.exit(f"{doc} not found; nothing was written.")
    text = doc.read_text(encoding="utf-8")
    urls = list(dict.fromkeys(url for _, pins in day_pins(text) for url in pins))
    if not urls:
        sys.exit("No day tables with map pins; nothing was written.")
    searches = [u for u in urls if SEARCH_LINK.fullmatch(u) and not PLACE_ID.search(u)]
    ids, unresolved = add_ids(searches, known_ids(city))
    new_links = {url: f"{url}&query_place_id={place_id}" for url, place_id in ids.items()}
    for url in urls:
        if url.startswith(SHORT_LINK):
            link, reason = from_short_link(url)
            if link:
                new_links[url] = link
            else:
                unresolved.append((url, reason))
    text = MAP_PIN.sub(lambda m: f"[map]({new_links.get(m[1], m[1])})", text)

    parts = sections(text)
    lists = {}
    for heading, pins in day_pins(text):
        found = [i for url in pins for i in PLACE_ID.findall(url)]
        lists[heading] = list(dict.fromkeys(found))
    for index, part in enumerate(parts):
        heading = part.split("\n", 1)[0]
        if heading not in lists:
            continue
        body = re.sub(r"\n\[Save list[^\n]*\n", "", part[len(heading):]).lstrip("\n")
        day = heading.removeprefix("## ").split(" - ")[0]
        links = [link.replace("[List ", f"[Save list: {day}, ", 1) if len(lists[heading]) > BATCH
                 else re.sub(r"\[List 1 of 1", f"[Save list: {day}", link)
                 for link in save_links(lists[heading])]
        block = "".join(f"{link}\n\n" for link in links)
        parts[index] = f"{heading}\n\n{block}{body}"
        for link in links:
            print(link.split("](")[0] + "]")
    doc.write_text("".join(parts), encoding="utf-8")
    left_out = [f"{what}: {reason}" for what, reason in unresolved]
    if left_out:
        print("Left out of the lists:")
        print("\n".join(f"- {line}" for line in left_out))


def main():
    args = [a for a in sys.argv[1:] if a != "--days"]
    if len(args) != 1 or not pathlib.Path(args[0]).is_dir():
        sys.exit(__doc__)
    city = pathlib.Path(args[0]).resolve()
    if "--days" in sys.argv:
        build_days(city)
        return
    places, unknown = gather(city)
    if not places:
        sys.exit("No rows marked must or could; nothing was written.")
    urls = list(dict.fromkeys(
        u for e in places.values() for link in e["links"]
        for u in SEARCH_LINK.findall(link) if not PLACE_ID.search(u)))
    ids, unresolved = add_ids(urls, known_ids(city))
    for entry in places.values():
        entry["links"] = [SEARCH_LINK.sub(
            lambda m: f"{m[0]}&query_place_id={ids[m[0]]}" if m[0] in ids else m[0], link)
            for link in entry["links"]]
    text = render(city.name.title(), places)
    (city / OUTPUT).write_text(text, encoding="utf-8")
    print("\n".join(line for line in text.splitlines() if line.startswith(("## ", "[List "))))
    left_out = [f"{name}: no map link" for name, e in places.items() if not e["links"]]
    left_out += [f"{name}: not a search link, {link}" for name, e in places.items()
                 for link in e["links"] if not SEARCH_LINK.search(link)]
    left_out += [f"{query}: {reason}" for query, reason in unresolved]
    for heading, lines in (("Left out of the lists:", left_out), ("Unreadable marks:", unknown)):
        if lines:
            print(heading)
            print("\n".join(f"- {line}" for line in lines))


if __name__ == "__main__":
    main()
