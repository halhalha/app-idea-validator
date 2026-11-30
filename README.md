# App Idea Validator (GitHub Action)

Keep a list of app ideas in your repo and get them **ranked by keyword demand and App Store competition** — on every change to the list, or once a week.

For each idea (what people would type into a search box) you get, side by side:

- **Demand** (0–100) from free public signals: Google and YouTube autocomplete breadth, question searches, Wikipedia page views, Hacker News mentions
- **App Store competition** (0–100): how strong the first page is (ratings, apps named after the keyword, apps still updated)
- **Interest** (0–100): how many ratings the first page has in total
- **Gap** (0–100): high when people care but the first page is weak — the number to sort by

Scores come from public signals, **not** search volume; use them to compare ideas with each other.

Runs on [Apify](https://apify.com) with two Actors: [`halhalha/keyword-demand`](https://apify.com/halhalha/keyword-demand) and [`halhalha/app-keyword-competition`](https://apify.com/halhalha/app-keyword-competition).

## Usage

`ideas.txt` in your repo, one idea per line:

```
habit tracker
sourdough timer
plant watering reminder
```

```yaml
name: App ideas
on:
  push:
    paths: ["ideas.txt"]
  schedule:
    - cron: "0 6 * * 1"      # every Monday
  workflow_dispatch:

jobs:
  rank:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: ideas
        run: |
          {
            echo "list<<EOF"
            cat ideas.txt
            echo "EOF"
          } >> "$GITHUB_OUTPUT"
      - uses: halhalha/app-idea-validator@v1
        with:
          apify-token: ${{ secrets.APIFY_TOKEN }}
          ideas: ${{ steps.ideas.outputs.list }}
          country: us
      - uses: actions/upload-artifact@v4
        with:
          name: app-ideas
          path: app-ideas.csv
```

The ranked table appears in the run's summary; the CSV has every number.

## Inputs

| Input | Required | Default | What it does |
|---|---|---|---|
| `apify-token` | yes | | Your Apify API token. Add it as a repository secret. |
| `ideas` | yes | | One idea per line (up to 100) |
| `country` | no | `us` | App Store country, e.g. `us`, `gb`, `jp` |
| `language` | no | `en` | Language for the demand signals, e.g. `en`, `ja` |
| `quick` | no | `true` | `false` also measures the A–Z long tail (slower, about 30 s per idea) |
| `csv-path` | no | `app-ideas.csv` | Ranked CSV |
| `report-path` | no | `app-ideas.json` | Full JSON (both Actors' rows) |

## Outputs

`best` (the idea with the biggest App Store gap), `csv`, `report` (paths).

## Cost

Runs on your Apify account: **$0.01 per idea** for demand plus **$0.02 per idea** for the App Store check — $0.30 for 10 ideas. Failed checks are not charged. Apify's free plan includes monthly credit. Create a token at [Apify Console → Settings → Integrations](https://console.apify.com/settings/integrations).

## License

MIT
