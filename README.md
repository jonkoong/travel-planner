<h1 align="center">Travel Planner</h1>

<p align="center">
  Three Claude Code skills to 1) rank what locals recommend, 2) find what <i>you</i> like, and 3) generate a day-by-day itinerary<br>
  Integrated with Google Maps
</p>

<p align="center">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-147b55?style=flat-square">
  <img alt="Python 3, standard library only" src="https://img.shields.io/badge/Python%203-stdlib%20only-3894c2?style=flat-square">
  <img alt="No credit card" src="https://img.shields.io/badge/Maps%20key-no%20credit%20card-8ed462?style=flat-square">
</p>

<br>

<table>
  <tr>
    <td align="center" width="30%" valign="bottom"><img src="docs/assets/hero-reddit.png" alt="A Reddit thread, ranked" width="100%"><br><b>1. Reddit, ranked</b><br><sub>Pasted threads become an evidence-backed shortlist</sub></td>
    <td align="center" width="38%" valign="bottom"><img src="docs/assets/hero-maps.png" alt="A Google Maps save list" width="100%"><br><b>2. Google Maps lists</b><br><sub>Save shortlisted places to Google Maps</sub></td>
    <td align="center" width="32%" valign="bottom"><img src="docs/assets/hero-itinerary.png" alt="A day-by-day itinerary" width="100%"><br><b>3. Day-by-day plan</b><br><sub>Generate an itinerary according to your travel preferences</sub></td>
  </tr>
</table>

---

## 🚀 Install

In Claude Code:

```
/plugin marketplace add jonkoong/travel-planner
/plugin install travel-planner@travel-planner
```

| Skill                                         | What it does                                                                                            |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `/travel-planner:reddit-sentiment-analysis` | Parses Reddit threads you paste and writes a ranked doc per topic (food, desserts, drinks, activities). |
| `/travel-planner:personal-search`           | Finds places that match your own want-to and avoid lists. No ranking.                                   |
| `/travel-planner:itinerary-planner`         | Turns the places you marked `must` or `could` into a day-by-day plan, with Google Maps save lists.  |

---

## 🧭 Plan a trip from start to finish

<p align="center">
  <img src="docs/assets/flow.svg" alt="Flow: 1 Preferences, 2 Maps key, then 3a Reddit threads and optional 3b Personal search, then 4 Mark, then 5 Itinerary" width="100%">
</p>

### 1️⃣ Fill in `preferences.md`

Open `preferences.md` and overwrite it with your own preferences on how you like to travel.

- **Want to** and **Avoid** determine what gets searched or not.
- The other sections shape how full each day is. Add or remove any section

### 2️⃣ Get a Google Maps API key

Required for integration with Google Maps - searching for place IDs, finding opening hours, generating the saved lists, determining travel times, and many more.

1. Open **[Maps Demo Key](https://mapsplatform.google.com/maps-demo-key/)** and click on **Try for free**.
2. Sign in with a Google account. **No credit card or billing account is required.**
3. Copy the key into a `.env` file in your trip folder:

```
GMAP_DEMO=your-google-maps-api-key
```

> ⚠️ The demo key is meant for prototyping and has a **daily limit**. If you hit it, you will have to wait till the next day to continue.

### 3️⃣a Rank what locals recommend

Google one search per area and interest, and open the best threads:

> `best food in Nashville reddit` · `best cafes in Nashville reddit` · `things to do in Nashville reddit`

For each thread, copy it **wholesale** into a markdown file at `<city>/raw-<topic>.md`, e.g. `nashville/raw-food.md`.

<details>
<summary><b>How to copy a thread so nothing is lost</b></summary>

Click at the top of the post, shift-click after the last comment, then copy. `Cmd+A` drops the vote counts, so select by shift-click instead. Paste several threads of the same topic into the same file.

</details>

Your folder should looks like this:

```
my-trip/
├── preferences.md
├── .env
└── nashville/
    ├── raw-food.md
    └── raw-cafes.md
```

Then rank them by calling the ``reddit-sentiment-analysis`` skill:

```
/travel-planner:reddit-sentiment-analysis
```

It parses the dump, asks a few questions (exclusions, categories), then writes `nashville/food.md`. See [`examples/`](examples/) for finished docs.

### 3️⃣b Find things you like (optional)

Find places that match your `Want to` list and skip your `Avoid` list.

```
/travel-planner:personal-search
```

It asks for the areas and dates, then writes `nashville/personal.md`.

### 4️⃣ Review and mark your shortlist

Open each doc and fill the **Mark** column:

| Mark      | Meaning                                                       |
| --------- | ------------------------------------------------------------- |
| `must`  | Schedule it, and flag to the user if it cannot fit            |
| `could` | Schedule it if it fits                                        |
| `wont`  | Leave it out (a blank cell or `-` also counts as `wont`) |

### 5️⃣ Generate the itinerary

```
/travel-planner:itinerary-planner
```

It builds `shortlist.md` with **Google Maps save-list links** (save them in your Maps app), and creates `nashville/itinerary.md`. 

Fill in the top sections (dates, flights, where you're staying, transport, anything booked) and it proposes the day-by-day plan. 

---

## 📚 Examples

[`examples/nashville/`](examples/nashville/) follows one trip through the pipeline, from ranked threads to a day-by-day plan. The flights, hotel and bookings are made up.

| Step | File |
| --- | --- |
| Rank what locals recommend | [`food.md`](examples/nashville/food.md) · [`dessert.md`](examples/nashville/dessert.md) · [`matcha.md`](examples/nashville/matcha.md) · [`thrift.md`](examples/nashville/thrift.md) |
| Shortlist and Maps save lists | [`shortlist.md`](examples/nashville/shortlist.md) |
| Day-by-day itinerary | [`itinerary.md`](examples/nashville/itinerary.md): a 5-day trip with a Huntsville day trip |

[`examples/`](examples/) also has finished ranking docs for Seattle, Chicago, Portland and Tampa. Raw Reddit dumps and parsed JSON are not shipped.

<p align="center">
  <img src="docs/assets/otter-sitting-cutout.png" alt="A sitting otter" height="120">
</p>
