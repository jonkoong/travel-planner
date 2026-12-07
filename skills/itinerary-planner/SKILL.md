---
name: itinerary-planner
description: Turn a marked shortlist, travel logistics and preferences into a day-by-day itinerary proposal with travel times, meals and Google Maps save lists. Use when the user wants to plan the days of a trip from their ranked places.
---
# Itinerary Planner - Process

Turn a shortlist, travel logistics, and preferences into a day-by-day plan. The first pass is a proposal the user edits. Tools: [external-tools](external-tools.md).

Ranking docs come from the reddit-sentiment-analysis skill; personal finds from personal-search. This is step 4 of the pipeline in README.

---

## 🔄 Flow

```
[1] Shortlist  <-- ranking docs + personal.md (offer personal-search if missing); user marks them, by hand or in chat
        |          --> shortlist.md --> Google Maps save lists (must, could)
        v
[2] Inputs     <-- profile + <city>/itinerary.md top sections
        |
        v
[3] Enrich     --> lat/long, opening hours, sunrise/sunset, booking lead times
        |
        v
[4] Propose    --> group by area, assign days, order within each day
        |
        v
[5] Review     <-- user edits; re-plan only what changed
        |
        v
[6] Export     --> Google Maps save list per day
```

- By default, propose the whole trip at once. If the user walks through it, plan a day or two at a time.
- Settle the plan in chat and markdown before writing to any outside service.
- Hand edits are authoritative. Read them first; never overwrite.

---

## 📥 Inputs

### 1 · Shortlist

Before marking, look in the city folder. If there is no `personal.md` and `preferences.md` has a `Want to` list, ask: "/personal-search skill has not been run yet to find activities based on preferences.md. Would you like to run /personal-search?" Run the personal-search skill only if the user says yes.

Marks live in the `Mark` column of the city's ranking docs (reddit-sentiment-analysis skill) and `personal.md` (personal-search), set by hand or through chat.

| Mark      | Meaning                             |
| --------- | ----------------------------------- |
| `must`  | Schedule it; say so if it can't fit |
| `could` | Schedule if it fits                 |
| `wont`  | Leave it out                        |

- Every row is assumed to be marked before planning. An empty cell, or `-`, counts as `wont`. The shorthand `m`, `c` and `w`, in any case, is taken as `must`, `could` and `wont`.
- Once marked, and before step 2, build `<city>/shortlist.md` and its Google Maps save lists (below). The user saves those lists before the itinerary is proposed.

**Shortlist and Google Maps lists**

Run after the user has marked the city's docs, from the trip folder:

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/itinerary-planner/scripts/maps_list.py <city>
```

It needs `GMAP_DEMO`, from the environment or from `.env` in the current folder (`.env.example` is in `${CLAUDE_PLUGIN_ROOT}`). It reads every doc in the city folder, including `personal.md`, and leaves them unchanged. It writes `<city>/shortlist.md`:

```
# <City> - Shortlist

## Must
Save-list links, one per line
Table: Place | Topic | Map

## Could
Save-list links, one per line
Table: Place | Topic | Map
```

- Rows marked `must` or `could` are kept, with every outlet link. A place in several docs gets one row, and `must` wins.
- Each map link gets its place ID as `query_place_id`. Doubtful matches are double-checked, and a failed one stays a plain search link.
- The save-list links sit above their table, 20 places per link, without repeats. A table with no place IDs has no link.
- `shortlist.md` is rebuilt on every run, so never hand-edit it. Change the marks and run again.

Last, create `<city>/itinerary.md` from `${CLAUDE_PLUGIN_ROOT}/skills/itinerary-planner/references/itinerary-template.md`, unless the file already exists.

In the chat reply, give the save-list links, every place the script left out of them with its reason, and any mark it could not read. Say that `itinerary.md` was created.

### 2 · Traveler profile (reused across trips)

The profile lives in `preferences.md`, one section per group below (`${CLAUDE_PLUGIN_ROOT}/preferences.md` ships as an example to overwrite). Ask in chat for any group that is missing.

| Group      | Fields                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------- |
| Interests  | want-to list, avoid list                                                                                 |
| Companions | traveler count, who is coming, whether one set of preferences covers everyone                            |
| Sleep      | hours of sleep, wind-down before bed, get-ready time after waking                                        |
| Rhythm     | early or late starter, preferred wake time, slow or packed mornings, tolerance for consecutive full days |
| Pace       | relaxed, moderate, or packed                                                                             |
| Mobility   | walking tolerance, stairs and hills, accessibility needs, heat and cold tolerance                        |
| Food       | how much meals matter, whether breakfast is part of the day                                              |

- **Sleep rule:** take the hours of sleep, wind-down before and get-ready time after from `preferences.md`. The wind-down starts back at the accommodation. Activity start times are flexible.
- Ask about mobility only when it matters for the trip.

### 3 · Trip logistics (new for each trip)

The user fills the top sections of `<city>/itinerary.md` (created from `${CLAUDE_PLUGIN_ROOT}/skills/itinerary-planner/references/itinerary-template.md`), pasting details in any form. Reorganise them without dropping facts, then build the day tables.

- Dates, cities, and areas
- Getting in and out: flight or train times, airports or stations, checked bags
- Accommodation: address, check-in and check-out times, and whether laundry is offered at each
- Bags between check-out and departure, when check-out comes first: where they wait and whether the user goes straight to the departure point. The accommodation may or may not hold bags. Ask if not given; it shapes the end of the day, including a delay or a detour
- Local transport: car, transit, rideshare, or a mix
- Anything already booked, with its fixed time
- Day trips out of town: open to a few

Budget level is not an input.

---

## 🔍 Enrich

Pick sources per [external-tools](external-tools.md). Rules from there that bind this step:

- Free sources only; no card on file.
- Place IDs are always saved in markdown. Coordinates, opening hours and transit times are saved only from sources that allow it (OpenStreetMap, official websites, Transitous, OSRM). Google hours and times are looked up, not saved.
- Opening hours: look them up on Google and plan from them. Write hours in the plan only when another source confirms them. If OpenStreetMap matches Google for the days planned, write the hours. If not, use the official website's hours. If neither works, write the window the plan needs the place open, never Google's own hours, and add `confirm` to the remark.
- When a laundromat is needed, search for the nearest one to the accommodation and check its hours by the opening-hours rule above.
- Compute sunrise and sunset locally, from the middle day of the trip.
- Group nearby places by straight-line distance first; call a routing service only for the legs in the draft plan.

---

## 📏 Planning rules

### Method

- Start with the most constrained day and work back from its fixed times.
- Pairing a fixed errand with a nearby `must` is a general guide for clustering, not a requirement.
- A block can stay free or TBD until the day.

### Pace

| Pace     | Anchors per day                                            | Shape                                                  |
| -------- | ---------------------------------------------------------- | ------------------------------------------------------ |
| Relaxed  | 2, or 1 plus neighborhood wandering and a meal destination | gentle start, long meals, large buffer                 |
| Moderate | 2-3, optional light 4th if close                           | one each in morning, afternoon, evening where it suits |
| Packed   | 3-4, only with efficient transit                           | earlier starts, tight routing, more bookings           |

An anchor is a stop the day is built around. It can be an activity or a food stop (a meal, dessert). A stop counts as an anchor when it takes about 30 minutes or more.

Pace also sets transit tolerance and buffer time. Packed never justifies an impossible day.

### Day types

| Day               | Rules                                                                          |
| ----------------- | ------------------------------------------------------------------------------ |
| Arrival           | keep light; allow for transfer, check-in, jet lag; no risky fixed reservations |
| Departure         | protect checkout and transfer time; stay close; everything cancellable         |
| Day trip          | *(rules not yet written)*                                                    |
| Weather-sensitive | name an indoor swap for outdoor items                                          |

### Balance

- Mix high-energy and recovery days.
- Put a sleep-in after long days.
- Leave room for spontaneity. Don't fill every block.
- Allow time to prepare for the next day.
- Suggest laundry every 2-3 days. When it is due and the accommodation has none, flag it, find a nearby laundromat and add it to the itinerary as one self-service block on a recovery day or a free evening.

### Durations

| Stop                                          | Time there    |
| --------------------------------------------- | ------------- |
| Takeout drink, such as matcha                 | 20 min        |
| Light eat-in, such as dessert or an acai bowl | 30 min        |
| Full meal                                     | about 1-1.5 h |
| Laundromat, self-service                      | about 1.5 h   |

### Travel

- When driving, add 5 min before and 5 min after each drive for walking to and from the car and parking.
- On top of that, add the greater of 5 min or 10% of the travel time to every leg except flights, for delays and traffic.
- For a rideshare, also add 5 min for the wait.
- Choose transport per leg; take a rideshare when transit costs too much time.

### Geography

- Group by neighborhood, district, or route corridor.
- Avoid backtracking without a strong reason.
- Allow travel time between stops. Explain any long move.
- Any branch of a shortlisted chain counts; pick the one that fits the cluster.

### Timing

- Respect opening hours and closed days. Stops need not be ordered by closing time; each visit has to fit.
- Place activities at their best time of day.
- Use the middle day's sunrise and sunset for the whole trip.
- Arrive at least 30 minutes before a planned sunrise or sunset.
- Where the trip crosses time zones, mark the zone on the times and note the clock change.
- Work back from the first activity to a wake time, and from bedtime to the last one.

### Outdoors

- Check for permits and parking tags, and how to buy them.
- Check trail or site conditions and road access, before the trip and on the morning.
- List the gear and preparation needed.
- Give a turnaround time.
- Offer a backup; the user may skip it.

### Long days

- For a late arrival, check desk or check-in hours.
- When a plan cuts into sleep, show the cost and let the user choose.
- Allow rest stops on long drives.

### Food

- Breakfast or brunch only if it fits the traveler.
- Lunch near the day's route; dinner matching the evening area and mood.
- Note booking need. Leave out cost; it is vetted during shortlisting.
- Balance meal heaviness across the day.
- Time dinner ahead of the crowds.

### Booking

- List what to book in advance, with a deadline computed from the trip dates.
- Flag sell-out risks and permits.
- Where a place takes reservations, note it in the itinerary and suggest booking.

### Evidence

- Check hours, prices, and booking rules against a source. Invent none.
- Include local favorites, not only tourist spots.
- Push back on a bad plan with a better one. If the user keeps it, note the tradeoff.

---

## 📐 Output

Write `<city>/itinerary.md`:

```
# <City> - Itinerary

<dates, pace>

> <how times were planned, including the travel buffers; what was checked, when, and which stops carry `confirm`>

## Getting in and out
Table: Leg | When | From | To | Notes

## Accommodation
Table: Name | Map | Check-in | Check-out | Laundry

## Transport
Short list: how to get around, passes, car

## Shortlist
Link to `shortlist.md`; list any `must` that did not fit

## Todo

### Book in advance
Table: What | Book by | Link

### Prep before the trip
Table: What | By | Link (only when needed)

## Sunrise Sunset
Sunrise: <time> · Sunset: <time>

🔴 must · 🟡 could

## Day 1 - <weekday>, <date>

[Save list: Day 1 (<n> places)](<link>)

Theme: <one phrase, or blank>
Energy: <Low / Medium / High>

| From | To | Place | Map pin | Remarks |
| --- | --- | --- | --- | --- |
| <time> | <time> | Wake up, get ready at hotel | <map> | |
| | | 🚗 Car | - | |
| <time> | <time> | 🔴 <place> | <map> | <remark> |
| | | 🚶 Walk | - | |
| <arrival> | <bedtime> | Hotel | <map> | Wind down from <time> |
| <bedtime> | <wake time> | Sleep | - | |

Backup: <named alternative, and what triggers it; only where one is needed>
```

### Todo tables

- If the check found nothing, write `None needed`. If the check was skipped, write `Not checked`.

### Day tables

- One table per day, with no morning, afternoon or evening split.
- The first row is the wake-up, running until departure. An arrival day with no set wake time starts at arrival.
- The last row is sleep. A day that ends by leaving the trip has none.
- Each transport leg is its own row with no times: the gap between the rows around it is the travel time. Use 🚗 car, 🚶 walk, 🚕 rideshare, ✈️ flight, and a fitting emoji for any other mode.
- Prefix places with their mark: 🔴 `must`, 🟡 `could`. Other rows get none.
- Remarks hold only what helps act or decide, such as what to order or buy, booking, payment or timing limits (see Enrich for hours that only Google has). Draw them from the discussion, the shortlist and the ranking docs. Leave out generic praise.
- Sunrise and sunset appear once, not per day.
- Where the trip crosses time zones, say under the heading which zone the times are in.

### Other rules

- One backup per day, plus one for each weather-dependent anchor, unless the user skips it. Backups cover weather, low energy, or a closure; no forecast.
- Say which `must` items did not fit, and why.
- `shortlist.md` is linked, not copied. Marks live only in the ranking docs and `personal.md`.

---

## 🔁 Review

- The user edits the itinerary by doc or by chat.
- Read hand edits first; never overwrite them.
- Re-plan only the affected days; leave the others alone.

---

## 📤 Export

One Google Maps save list per day, with a place to stay on its check-in day and no airports. Build from the trip folder:

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/itinerary-planner/scripts/maps_list.py <city> --days
```

The user opens each link to save the list.
