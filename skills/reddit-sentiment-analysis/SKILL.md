---
name: reddit-sentiment-analysis
description: Find Reddit threads on any travel topic and turn them into a ranked, evidence-backed recommendation markdown for an area.
disable-model-invocation: true
---

# Reddit Sentiment → Ranking - Process

How to turn Reddit threads on any topic into a ranked, evidence-backed recommendation markdown.

1. Check 1: agree on the search with the user.
2. Fetch the threads of every topic.
3. Check 2: agree on the categories with the user.
4. Rank, write the markdowns, and report.

Outside the two checks, do not stop to ask, except where Fetch says so.

Worked examples: `${CLAUDE_PLUGIN_ROOT}/examples/nashville/food.md`, `${CLAUDE_PLUGIN_ROOT}/examples/nashville/dessert.md`, `${CLAUDE_PLUGIN_ROOT}/examples/nashville/matcha.md`.
For finding items matched to personal wants (no ranking), see the personal-search skill.

---

## 📁 Folder layout

One folder per city. Ranking markdowns sit at the top level. Source material goes in `_archive/`. When a folder covers more than one area, the extra areas prefix the topic: `tacoma-food.md`, `raw-tacoma-food.json`.

```
<city>/
├── _archive/
│   ├── search-<topic>.json search results and progress, so a stopped run can continue
│   └── raw-<topic>.json    fetched threads
├── food.md
├── activities.md
├── personal.md
└── <topic>.md
```

---

## 🔎 Check 1 - refine the search

1. City or area, and topics: take them from the user's message. If either is missing, ask for it before the next step, and offer the default topics: food, activities, desserts, and drinks. If drinks is chosen without detail, ask which: coffee, tea, matcha, or all.
2. Search the web freely for subreddits and keywords:
   - Subreddits: the ones for the city or area, and for its food or visitors if they exist.
   - Keywords: 4 to 5 per topic, from the terms people use for that topic and area, so that the list includes phrases such as "hole in the wall" and "hidden gem", and not only "food".
3. Present the subreddits and keywords in one message. Once the user approves them, continue to Fetch.

Apply any extra exclusion the user mentions, such as "no seafood", but do not ask for one.

---

## 🌐 Fetch - threads → JSON

The script reads Reddit threads from the Arctic Shift archive. Run it in the background, one topic at a time.

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/reddit-sentiment-analysis/scripts/fetch_reddit.py search <city>/_archive/search-<topic>.json --subreddits <sub> <sub> --keywords "<main keyword>" "<keyword>"
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/reddit-sentiment-analysis/scripts/fetch_reddit.py fetch <city>/_archive/search-<topic>.json <city>/_archive/raw-<topic>.json --threads <id> <id>
```

1. `search` lists the matching threads, with the most recent first. Put the main keyword first, such as "matcha" for a matcha ranking.
2. Drop the off-topic titles (e.g. "Best Matcha Powder" for a matcha café ranking), and pass up to 20 thread IDs to `fetch`, recent ones first.
3. `fetch` writes one entry per thread, without usernames. `parent_id` is the comment that a reply answers, or `null` for a top-level comment:

```json
"t19_best-coffee-shop-in-tampa": {
  "title": "Best Coffee Shop in Tampa?", "subreddit": "tampa",
  "post": { "date": "2025-03-14", "score": 70, "body": "…" },
  "comments": [ { "id": "…-c002", "is_op": false, "deleted": false,
                  "date": "2025-03-15", "score": 47, "body": "…", "parent_id": "…-c001" } ]
}
```

### Minimum evidence

The script applies these criteria to any topic before it is ranked:

| # | Rule                                                                                      | Applied after |
| - | ----------------------------------------------------------------------------------------- | ------------- |
| 1 | At least 80% of the searches worked, including the main keyword in every subreddit. A search that finds nothing still counts as worked | `search` |
| 2 | At least 80% of the chosen threads were fetched                                           | `fetch`     |
| 3 | At least 4 threads were fetched                                                           | `fetch`     |
| 4 | The fetched threads hold at least 100 comments in total, without bot and deleted comments | `fetch`     |

1. The script tries every search at least once, and retries the failed ones until rule 1 is met. It retries every chosen thread until it is fetched.
2. It stops after 1 hour per topic. If rule 1 or 2 is still not met, it saves its progress and stops. Tell the user what failed. The same command continues from there.
3. If rule 3 or 4 is not met and nothing is left to retry, the topic is too small. Ask the user whether to add keywords, add subreddits, or rank anyway.
4. If all four are met, continue to Check 2 - refine the ranking.

The script also sets the pace and the thread limits. Do not work around them.

---

## 🙋 Check 2 - refine the ranking

Read the city folder first, so nothing is duplicated across sibling markdowns. Build the ledger (Rank, step 1) for every topic, then ask once for all of them, with the suggestions filled in:

| # | Topic  | Category      | Places | Suggestion      |
| - | ------ | ------------- | ------ | --------------- |
| 1 | Food   | Hot chicken   | 6      | ✅ Own table    |
| 2 | Food   | Ethiopian     | 1      | 🔹 Single-entry |
| 3 | Matcha | Matcha cafés | 5      | ✅ Own table    |

Reply "ok", or list your changes, such as "drop 2, merge 1 and 3".

- Suggest Own table for 2 or more places, and Single-entry for 1 place. Never suggest dropping a category.
- Number the rows across all topics, so that the user can reply with numbers only.

Decide these without asking:

- Exclusions: remove a place before the list is made if its main purpose is on the `Avoid` list in `preferences.md`. For example, if the `Avoid` list has `Alcohol`, then a cocktail bar goes, and a brewery known for its pizza stays.
- Column label: choose `<Pick>` to suit the topic (e.g. Dish to order, Drink to order, What to do).
- Age flags: off.

---

## ⚖️ Rank - claims to order

1. Build the ledger from the fetched JSON, in a scratch file. One row per claim:

| Field    | Captures                                         |
| -------- | ------------------------------------------------ |
| Entity   | Place, location, or dish. Keep them separate     |
| Claim    | Praise, complaint, or classification             |
| Votes    | The number on that comment, where it has one     |
| Date     | 3 days ago beats 2 years ago                     |
| Replies  | Corroboration or attack directly under the claim |
| Category | The type the claimant thinks they're discussing  |

Log only what the comments state. Leave out promotional sources (YouTubers, critics plugging a Substack, brand-adjacent accounts), since they aren't crowd evidence.

2. Score each entity on four signals, strongest first, then subtract for decline flags:

   1. Mindshare: upvotes on claims about it, and how many threads name it.
   2. Specificity: sensory, detailed praise outweighs "it's good". A well-argued minority pick beats a vague popular one.
   3. Corroboration: replies that agree unprompted or add detail ("used to walk there from home"). Count attacks too, since two entities can tie on votes and differ on dissent.
   4. Scarcity: "you can't get this outside X" is a real signal.

   A lone mention scores low. Subtract a decline flag when a second comment corroborates the complaint. A lone, uncorroborated allegation subtracts nothing and stays out of Avoid.
3. The scores give an overall order across all types. The top 10, fewer if fewer qualify, get an overall rank, shown in their Why cell.
4. Break ties in this order:

   - recent over old
   - named dish over named restaurant
   - local over visitor
5. Resolve conflicts:

   - Quality conflict - commenters disagree about the same place: split on the merits and name the axis in the flag list.
   - Location conflict (same brand, different outcomes): rank the location.
   - Category conflict - the argument is about what the place is: log which category each claimant means, then rank the entity in the correct one.

---

## 📐 Output template

Follow this template exactly. Anything else goes in the chat reply.

```
# <Topic> - Reddit Sentiment Synthesis

## 1. The types
Table: Type | Examples

## 2. Per-type rankings
### <Type>
Table: # | Place | Map | Mark | <Pick> | Why
Under the table, only if non-empty:
- Avoid: places or items to skip

### Thin & single-entry categories
Table: Category | Place | Map | Mark | <Pick> | Why     (one row per place)

## 3. Interesting notes worth knowing
Exactly 3 bullets, 1 short sentence each.
```

### Column rules

All tables

- Empty cell: `-`.
- Place: name only, with no suburb flag or alias. When the ranking applies to one location of a multi-location brand, add it in parentheses: Taco Chain (Capitol Hill).
- Age flag (only if the user asks for it): evidence 5+ years old is flagged in the cell as *(5y)*, *(7y)*, *(11y)*.

§1 Types

- Examples: 1–3 named items from the corpus; `-` if none.

§2 Type tables and single-entry table

- Map: one to three `[map (<area>)](url)` links separated by `·` with a space on each side, each a Google Maps search link built from the place name and address: `https://www.google.com/maps/search/?api=1&query=<name>+<address>`. Find addresses by web search. For a multi-location brand, map up to 3 outlets: the ones the corpus favours first, then the best-sourced. Label each link with its area so the user can compare distance. If the brand has more than 3 outlets, say so in the chat reply. Report the picks as judgment calls. `-` if no address is found.
- Mark: the user fills it in with `must`, `could`, or `wont` (or `M`, `C`, `W`). Write `-` in new rows.
- `<Pick>`: the specific item(s) people pick; `-` if the corpus names none.
- Why: 1–2 short clauses or quotes about the pick (taste, experience). Leave out votes, recency, and generic praise ("a must every time we go"). `-` if nothing specific.
- Why, for a place with an overall rank: `#<n> overall. <why>. <caveat>`. The caveat is a short practical warning or fact (hours, queues, location). Leave out either part if there is none or it repeats the other. A place with rows in several tables carries the rank on each.

§2 Under each type table

- Avoid: places or items the corpus calls bad that don't appear in a ranking. Give no reasons or quotes. Omit the obvious (closed places) and claims you can't attribute. Omit the line when empty.

§3 Notes

- Only what matters for the trip. Exclude bot and UI noise, ledger mechanics, general city commentary, and itinerary.

### Hard rules

Size limits

- Top 3 per type. Show fewer if the data supports fewer.
- Overall ranks up to 10 places, fewer if fewer qualify.
- Single-entry table up to 10 rows. After the rows required for overall-ranked places, the remaining slots go to the strongest single-entry categories.

Consistency between sections

- Every overall-ranked place has a row in §2. If the user dropped its category, it keeps a row in the single-entry table.
- A place listed in an Avoid bullet gets no overall rank. An item listed there (e.g. "dinner at X") leaves X where it is.

Scope

- Hard exclusions are removed completely: table row, section, overall rank, and every stray reference.
- Anything about another markdown's categories goes to that markdown.

---

## ✍️ Style rules

- Brief. Say each thing once.
- Tables for the rankings, with short headers and one idea per cell.
- Quote 6–12 words verbatim only when the quote is the evidence, in `*italics*`.
- No bold anywhere in the markdown, including entity names, headers, and table cells.
- No vote counts in the markdown.

---

## ✅ Verification checklist

Run before reporting done.

```bash
# structure: only the template headings
grep -n "^## \|^### " <file>

# rows: per-type <= 3, single-entry <= 10, notes = 3 bullets
python3 -I -c "
import io,re
t=io.open('<file>',encoding='utf-8').read().split('\n')
cur=None;c=0
for l in t:
    if l.startswith('#'):
        if cur and c: print(cur+': '+str(c))
        cur=l.strip();c=0
    if re.match(r'^\| \d+ \|',l) or (cur and cur.startswith('## 3. ') and l.startswith('- ')) or (cur and 'single-entry' in cur and l.startswith('|') and not re.match(r'^\| (Category|-)',l)): c+=1
if cur and c: print(cur+': '+str(c))
"

# overall ranks: 1..n without gaps, n <= 10
grep -o "#[0-9]* overall" <file> | sort -u -t'#' -k2 -n

# leftovers: must print nothing
grep -n -i "no dish named\|cut below\|watchlist\|slots\|if i had to pick\|\*\*\|<Pick>\|<name>\|<address>" <file>

# deleted categories and excluded terms leave no trace
grep -n -i "<deleted category / excluded term>" <file>
```

Then check by reading:

- No place in an Avoid bullet has an overall rank.
- Overall ranks start at #1 with no gaps, and each rank belongs to one place.
- Every empty cell is `-`, and the markdown has no votes.
- Every Map cell is one to three `[map (<area>)](url)` links or `-`.
- Scratch files are deleted.

---

## 🩺 Chat reply

After generating, flag in the chat reply, as a short list:

- any deviation you needed, and any notable content the template made you drop
- the threads used, and the searches and threads that failed
- judgment calls you made, each reversible, including the places you excluded and anything the user has not ruled on
- that the next step is to mark each row `must`, `could` or `wont` in the Mark column, because the shortlist is built from those marks

If the corpus doesn't fit the template, produce the closest compliant markdown and flag it.

---

## 🔁 Revising

- User hand-edited the markdown: read it first and treat their edits as authoritative. Make targeted replacements only. Never rewrite a region containing their reformatted tables. If a full rewrite is unavoidable, preserve their lines byte-for-byte.
- Renumbering after a section insert: renumber bottom-up, then fix `§` cross-references in the same pass.

---

## 📌 Shortlist and Google Maps lists

Moved to the itinerary-planner skill, Inputs, Shortlist.
