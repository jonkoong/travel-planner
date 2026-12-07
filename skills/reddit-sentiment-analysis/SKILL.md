---
name: reddit-sentiment-analysis
description: Turn pasted Reddit threads on any travel topic (food, desserts, drinks, activities) into a ranked, evidence-backed recommendation doc for a city. Use when the user pastes Reddit threads or asks to rank places or activities from them.
---

# Reddit Sentiment → Ranking — Process

How to turn pasted Reddit threads on any topic into a ranked, evidence-backed recommendation doc.
Worked examples: `${CLAUDE_PLUGIN_ROOT}/examples/tampa/food.md`, `${CLAUDE_PLUGIN_ROOT}/examples/tampa/desserts.md` (with age flags), `${CLAUDE_PLUGIN_ROOT}/examples/tampa/activities.md`.
For finding items matched to personal wants (no ranking), see the personal-search skill.

---

## 📁 Folder layout

One folder per city. Ranking docs sit at the top level. Source material goes in `_archive/`. When a folder covers more than one area, the extra areas prefix the topic: `tacoma-food.md`, `raw-tacoma-food.md`.

```
<city>/
├── _archive/
│   ├── raw-<topic>.md      raw pasted dump (moved here after parsing)
│   └── raw-<topic>.json    parsed output
├── food.md
├── activities.md
├── personal.md
└── <topic>.md
```

---

## 📥 Parse - dump → JSON

A pasted corpus is a text dump of the Reddit UI. Parse it once, then rank from the JSON.
The user pastes `raw-<topic>.md` into the city folder. Parse it from the trip folder, then move the dump into `_archive/`:

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/reddit-sentiment-analysis/scripts/parse_reddit_dump.py <city>/raw-<topic>.md <city>/_archive/raw-<topic>.json
mv <city>/raw-<topic>.md <city>/_archive/
```

The script prints each thread and the gate result, and exits 1 if any line is lost. Pass `--start <line>` (1-based) for each untitled post the rules miss (see Rules). Worked examples, all from the Nashville corpus (the raw dumps are not shipped in this repo): `raw-food.md` (4 threads, 237 comments), `raw-matcha.md` (4, 112), and `raw-dessert.md` (11, 268, run with `--start 1618`).

Block anatomy. A thread opens at a `Back[` line, or at a `---` line followed by `# <title>` or by a post-level `Go to comments` block.

| Dump line | Field |
| --- | --- |
| `[r/<sub>](…) • <age>` · `[u/<author>](…)` (after `Back[`) | post subreddit, age (the author is read past and never stored) |
| `# <title>` | title |
| `[` flair block ending `](…flair…)` | dropped |
| body lines before `Upvote <n> Downvote <n> … Go to comments` | post body |
| `Upvote <n> Downvote <n> Go to comments` | post score (first number); the second number is the declared comment count |
| `[<name>](…/user/…)` · `OP •` or `MOD •` · `• [<age>](…/r/<sub>/…)` | OP flag, age, subreddit (the author is read past and never stored) |
| body lines | comment body |
| `Upvote <n> Downvote …` (no `Go to comments`) | comment score; absent → `null` |

Rules
- Age regex: `^\d+(y|mo|w|d|h|m)s? ago$`, kept as `age_raw`.
- A `# ` line inside a comment body is body text. Only a `# ` line right after a `---` opens a thread.
- An untitled post (title line lost) becomes `t<nn>_untitled`. A `---` followed by a `Go to comments` block is caught automatically. Any other untitled post needs `--start <line>`.
- The declared comment count is informational only. It often disagrees with the parsed count, so don't drop anything because of it.
- Votes exist only where the dump rendered `Upvote <n> Downvote`. Store `null` where the vote is absent.
- The reply tree is flattened: keep document order, `parent_id: null`.
- Where the dump lacks URLs, post IDs or absolute dates, set them to `null`.
- Exact-duplicate pastes (same title, same comments): keep the first, drop the rest, and name them in the flag list.
- `![[Pasted image …]]` embeds stay as body text. Transcribe each image by hand (see Images).
- Older `Skip to main content` dumps (e.g. `_archive/raw-thrift.md`) are not supported by this script.

Images
- After the final parse, transcribe each embedded image into an `attachments` array on the post or comment that holds it. Each entry has `file`, `kind`, and `transcription`. Mark estimated values (plot coordinates) as estimates.
- The parser keeps `attachments` already in the output file (matched by thread and comment id), so re-parsing into the same path is safe. A first parse into a new path has none.

Top level = one thread, under a four-line header: `schema_version`, `source_file`, `extracted_at`, `totals`. Carry the ledger fields only: age, score, body, `is_op`, `deleted`. Never store usernames. Drop subreddit metadata, sort, flair, and line provenance.

```json
"t19_best-coffee-shop-in-tampa": {
  "title": "Best Coffee Shop in Tampa?", "subreddit": "tampa",
  "post": { "age_raw": "3y ago", "score": 70, "body": "…" },
  "comments": [ { "id": "…-c001", "is_op": false, "deleted": false,
                  "age_raw": "3y ago", "score": 47, "body": "…", "parent_id": null } ]
}
```

Gate: no text may vanish. Every non-blank line of a thread must land in exactly one bucket: title, meta, flair, body, comment header, vote line, or UI chrome. The parser checks this and prints any unassigned line. Fix the parser for each one; never drop it by hand.

Parse before asking. Answer the type, exclusion, and duplicate questions from the JSON.

---

## 🙋 Ask before writing

Ask the user before drafing.

1. Hard exclusions: anything to leave out entirely. Suggest the `Avoid` list from `preferences.md` and ask what to add or remove.
2. Column label: `<Pick>` (e.g. Dish to order, Drink to order, What to do).
3. Categories: list every category found and ask which to keep.
4. Age flags: flag evidence 5+ years old in the cells? Default no.

Read the city folder first, so nothing is duplicated across sibling docs.

---

## ⚖️ Rank - claims to order

1. Build the ledger from the parsed JSON, in a scratch file. One row per claim:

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
- Age flag (only if requested in Ask before writing): evidence 5+ years old is flagged in the cell as *(5y)*, *(7y)*, *(11y)*.

§1 Types
- Examples: 1–3 named items from the corpus; `-` if none.

§2 Type tables and single-entry table
- Map: one to three `[map (<area>)](url)` links separated by ` · `, each a Google Maps search link built from the place name and address: `https://www.google.com/maps/search/?api=1&query=<name>+<address>`. Find addresses by web search. For a multi-location brand, map up to 3 outlets: the ones the corpus favours first, then the best-sourced. Label each link with its area so the user can compare distance. If the brand has more than 3 outlets, say so in the chat reply. Report the picks as judgment calls. `-` if no address is found.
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
- Anything about another doc's categories goes to that doc.

---

## ✍️ Style rules

- Brief. Say each thing once.
- Tables for the rankings, with short headers and one idea per cell.
- Quote 6–12 words verbatim only when the quote is the evidence, in `*italics*`.
- No bold anywhere in the doc, including entity names, headers, and table cells.
- No vote counts in the doc.

---

## ✅ Verification checklist

Run before reporting done.

```bash
# structure: only the template headings
grep -n "^## \|^### " <file>

# rows: per-type <= 3, single-entry <= 10, notes = 3 bullets
python -I -c "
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
- Every empty cell is `-`, and the doc has no votes.
- Every Map cell is one to three `[map (<area>)](url)` links or `-`.
- Scratch files are deleted.

---

## 🩺 Chat reply

After generating, flag in the chat reply, as a short list:
- any deviation you needed, and any notable content the template made you drop
- judgment calls you made, each reversible, including anything the user has not ruled on
- that the next step is to mark each row `must`, `could` or `wont` in the Mark column, because the shortlist is built from those marks

If the corpus doesn't fit the template, produce the closest compliant doc and flag it.

---

## 🔁 Revising

- User hand-edited the doc: read it first and treat their edits as authoritative. Make targeted replacements only. Never rewrite a region containing their reformatted tables. If a full rewrite is unavoidable, preserve their lines byte-for-byte.
- Renumbering after a section insert: renumber bottom-up, then fix `§` cross-references in the same pass.

---

## 📌 Shortlist and Google Maps lists

Moved to the itinerary-planner skill, Inputs, Shortlist.
