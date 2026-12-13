---
name: personal-search
description: Find places and activities in a city that match the user's own want-to and avoid lists (no ranking). Use when the user asks for finds tailored to their interests, such as thrift stores, karting or plane spotting, in a city.
---

# Personal Preferences Search - Process

Find options for what the user wants in a city. This is discovery, with no ranking. For ranking Reddit threads, see the reddit-sentiment-analysis skill.
Run it once per city, any time after the areas and dates are set. It is optional, and itinerary-planner offers it when `personal.md` is missing.

---

## 📥 Inputs

- `preferences.md`: the `Want to` list (what to find) and the `Avoid` list (filter).
- The city, which names the folder (see the reddit-sentiment-analysis skill, Folder layout).
- The areas to search (e.g. Seattle, Tacoma, Gig Harbor, Bellevue). Locals and Reddit treat them as different places. Take them from `<city>/itinerary.md` if it exists. Otherwise propose areas and ask the user to confirm or change them before researching.
- The travel dates or time of year. Take them from `<city>/itinerary.md` if it exists. Otherwise ask the user before researching.
- Optional: the Reddit threads already fetched for the city by the reddit-sentiment-analysis skill, in `<city>/_archive/raw-<topic>.json`.

---

## 🔎 Process

1. Settle the areas and the travel dates or time of year, from `<city>/itinerary.md` if it has them. Otherwise propose areas, using the ones the city's ranking docs already cover (a `tacoma-food.md` means Tacoma) and nearby places visitors treat as separate, then ask the user to confirm or change them and to give the dates or time of year.
2. Read `preferences.md`. Each `Want to` line is one search target.
3. For each target, search each area separately: web search first, then own knowledge, then any fetched threads.
4. Keep every real option, with no ranking or cap. Invent no place, hours, price, or booking rule.
5. Treat `Avoid` as a filter: don't search for it, list it, or mention it in the doc.
6. Check each option against the travel dates. Keep seasonal, closed, and permit-gated options and note them in Remarks.
7. Write `<city>/personal.md` (template below).

---

## 📐 Output template

Follow this template exactly. The doc holds only what the template has a slot for. Anything else goes in the chat reply.

```
# <City> - Personal Finds

Table: Want | Place | Map | Mark | Source | Remarks
```

- One table, one row per place. A place that fits several wants gets one row per want.
- Group rows by Want, in the order of the preferences file.
- Want: the preferences line, verbatim.
- Place: name only. For a want that isn't a place (e.g. "experiencing life like a local"), the specific activity or neighborhood.
- Map: the same rule as the Map column in the reddit-sentiment-analysis skill, Column rules.
- Mark: the same rule as the Mark column in the reddit-sentiment-analysis skill, Column rules.
- Source: `[source](url)`, or `own knowledge`.
- Remarks: under 12 words, the most important fact about that place; `-` if none.
- A want with nothing found: one row with the Want and `-` in every other cell.
- Empty cell: `-`.

---

## ✅ Verification

- Every `Want to` line appears at least once in the Want column.
- No `Avoid` item appears anywhere in the doc.
- Every Source cell is a `[source](url)` link or `own knowledge`.
- Every Map cell is one to three `[map (<area>)](url)` links or `-`.
- Every Remarks cell is under 12 words or `-`.
- Every empty cell is `-`.

---

## 🩺 Chat reply

After generating, flag in the chat reply, as a short list:
- anything seasonal, closed, or permit-gated that doesn't fit in Remarks
- any deviation you needed, and any notable content the template made you drop
- judgment calls you made, each reversible, including anything the user has not ruled on
- that the next step is to mark each row `must`, `could` or `wont` in the Mark column, because the shortlist is built from those marks
