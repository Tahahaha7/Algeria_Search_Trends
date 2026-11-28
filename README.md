# Google Search Trends in Algeria

![Google Doodle for Algeria National Day 2015](https://www.google.com/logos/doodles/2015/algeria-national-day-2015-5633522815467520.2-hp2x.jpg)

**Live site: <https://tahahaha7.github.io/Algeria_Search_Trends/>**

Every year, Google posts [Year in Search](https://trends.google.com/trends/yis/2019/US/), a recap of many countries' most searched topics. Unfortunately, the reports don't cover Algeria, so I decided to make a series of exciting searches that might challenge our prejudgments and maybe even inspire us.

This project started in 2020 as a page of embedded Google Trends charts with a fixed write-up. The embeds stopped loading in most browsers, and the write-up went out of date. The site now draws its own charts from data collected by a script, so each section shows what Algeria is searching for at the time of the latest refresh.

## What's on the page

| Section | Source | What it tracks |
| --- | --- | --- |
| Automobile Manufacturers | Web search | The most searched car brands |
| Algerian TV Channels | YouTube search | The most searched channels |
| Baklava vs. Zlabia | Web search | The two Ramadan sweets, plus the three other sweets searched the most |
| Football Players | YouTube search | The most searched players, local and global |
| Baccalauréat vs. Équipe nationale | Web search | Exam results against the national football team |
| Top Artists | YouTube search | The most searched artists |

Each section shows:

- **Most searched:** the top five over the past 12 months, with the most searched set to 100.
- **Where each one leads:** a map of Algeria's 48 provinces, each coloured by the name it searches for the most.
- **Five years, week by week:** a timeline of the same five names.
- **On the rise:** the names gaining the most over the last three months, and Google's own rising searches on the subject.

The Baccalauréat section is a fixed pair, so it shows the ranking and the timeline only.

## How it works

| File | What it does |
| --- | --- |
| `index.html` | The whole site in one file. It reads the two data files below and draws the rankings, maps, timelines and lists itself. |
| `update.py` | Collects the data from Google Trends and writes `data/trends.json`. |
| `data/trends.json` | The numbers behind every section. |
| `data/pool.json` | The names being tracked in each section, matched to Google's topics. |
| `make_map.py` | Builds `data/map.json`, the province outlines for the maps. Run once. |

Google does not hand out ready-made "top five" lists for a subject, so `update.py` works them out:

1. Each section starts from a pool of candidate names (the seed lists at the top of `update.py`).
2. Each name is matched to Google's topic for it, so searches in Arabic, French and Latin spellings are counted together.
3. The pool is ranked by search interest in Algeria over the past 12 months. Google compares at most five names at a time, so the script compares them in groups and puts the groups on one scale.
4. The top five get a five-year timeline and a breakdown by province.
5. When one of Google's rising searches turns out to be a new name of the right kind, it joins the pool and competes from the next refresh on.

## Refresh the data

Python 3 is all it needs; there is nothing to install.

```bash
python3 update.py              # every section
python3 update.py cars tv      # only some: cars, tv, sweets, football, bac, music
git add data && git commit -m "Update data from Google Trends" && git push
```

A section takes a few minutes, because the script makes one request every six seconds. If Google asks it to slow down, it waits two minutes and carries on; if Google refuses again, it stops and keeps what it has. Run the same command again later and it continues from where it stopped.

## Change what's tracked

The seed lists are at the top of `update.py`, one per section. Add or remove names freely:

- A plain name, such as `"Renault"`, is looked up on Google Trends. If Google has no matching topic, the script says so and skips it.
- A pair, such as `["beIN Sports", "bein sports"]`, is searched as those exact words instead. `"a + b"` counts either spelling.
- `"aliases"` gives a second spelling to try when the plain name is not found.
- `"keep"` lists names that always stay on the chart, whatever their rank.

## Run it locally

```bash
python3 -m http.server 8000
open http://localhost:8000/
```

The page loads its data with `fetch`, so it needs to be served like this rather than opened as a file.

## Limits worth knowing

- **The numbers are relative.** Google Trends reports interest on a scale of 0 to 100, not search counts.
- **A top five is the top five of its pool.** A name nobody has added, and that Google's rising searches have not surfaced, cannot appear.
- **Matching is imperfect.** Some names match a broader or narrower Google topic than intended; the script prints every match so they can be checked.
- **The data source is unofficial.** Google has no open API for Trends, so the script uses the addresses the Trends website itself calls. Google can slow it down or stop answering.
- **The site is as fresh as the last refresh.** The date under each section says when that was.

## Credits

- Search data: [Google Trends](https://trends.google.com/).
- Province outlines: [geoBoundaries](https://www.geoboundaries.org/), CC BY 4.0.
- Doodle: Google, for Algeria National Day 2015.
- Type: [Figtree](https://fonts.google.com/specimen/Figtree). The star lattice is drawn after Algerian zellige tilework.

## Contact & Feedback

Visit: <https://github.com/Tahahaha7>
