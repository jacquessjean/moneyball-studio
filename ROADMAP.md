# Moneyball Studio: Weaknesses & Roadmap

Personal reference: what to fix and what to add so the project holds up for both
computer engineering roles and football analyst roles.

---

## Strengths to lead with

- **Joining two sources with no shared ID.** Players are matched between FotMob and
  Transfermarkt by fuzzy name matching, with name variants, nicknames and fallbacks
  (`ingest/scrape.py`). This is the hardest piece of engineering in the project.
- **Analytical choices you can defend.** Percentiles are computed against players in
  the same role, and a player gets a separate ranking for each role he plays. There is
  a 900-minute threshold, missing rates are filled with the median for the role, and
  stats where lower is better are flipped.
- **The whole path, end to end.** Scraping → cleaning → feature engineering → PCA
  (17 dimensions) and UMAP → Postgres with a pgvector HNSW index → async FastAPI →
  React/TypeScript → Docker.

The UI, the CRUD API and the Docker setup are expected these days, not
differentiators. Don't lead with them.

---

## Weaknesses

### Analytical (an analyst interviewer will catch these)

- [ ] **No league strength adjustment.** About 40 leagues are compared on raw per-90
  numbers, so 0.5 npxG/90 in Belgium counts the same as 0.5 in the Premier League.
  Tried and removed: the factors can't be validated with one season. Revisit once there
  are past seasons.
- [ ] **Possession adjustment.** Tried and removed until it can be validated on past
  seasons. Measured on the data: only clearances (fully) and
  defcon (half strength) depend on possession enough to matter. Tackles, interceptions
  and the rest are left raw, and recoveries go *up* with possession.
- [ ] **The similarity search is never tested.** Nothing shows that the nearest
  neighbours are meaningful.
- [ ] **PCA runs on mixed volume and rate stats with equal feature weights.** This is
  defensible, but you need to be able to justify it, or try weighting the features by
  role.
- [ ] **One season only.** There are no trajectories, no age curves and no projection.
  Recruitment is about the future.
- [ ] **Transfermarkt values are crowd estimates**, not transfer fees. Say so wherever
  you use them.

### Engineering (a recruiter's 90-second repo scan)

- [ ] `__pycache__/` files, `backend_error.log` and large CSVs are committed to git.
- [ ] The README is stale: it says "top 5 leagues, 1,700 players, 10-dimension vector",
  but the project now covers about 40 leagues, about 5,800 player-seasons and a
  17-dimension PCA.
- [ ] Commented-out experiments (KMeans/GMM, the old price API) are left in the code.
- [ ] No tests and no CI.
- [ ] No live deployment or public URL.
- [ ] The pipeline runs by hand. There is no scheduled refresh.
- [ ] The role mapping is duplicated (a CASE statement in `similar.py`, plus
  `roles.py` and `PLAYER_ROLES` in `transformation.py`), so the copies can drift apart.
- [ ] FotMob scraping probably breaks their terms of service. Label the project
  "research/portfolio use" and don't sell it.

---

## What to add (in priority order)

### 1. Market value model (the actual "Moneyball" feature)
- [ ] Predict market value from stats, age, league, position and (if available)
  contract length. Use gradient boosting (LightGBM or XGBoost).
- [ ] Explain the predictions with SHAP.
- [ ] Add an "Undervalued" page: players whose predicted value is far above their
  actual value.
- [ ] Use `data/raw/transfermarkt/player_valuations.csv` for value history.
- [ ] Report the error (MAE or MAPE) on a held-out set.

### 2. Make the method defensible, and measure it
- [ ] **League strength adjustment.** On hold, needs past seasons: estimate the factors
  from players who changed leagues.
- [ ] **Possession-adjusted** defensive stats (clearances, defcon). On hold, needs past seasons.
- [ ] **Test the similarity search.** Once you have several seasons, check whether a
  player's closest match in season N is usually himself in season N-1. Report the
  top-1 and top-5 hit rates.
- [ ] **Measure the name matching.** Hand-label about 200 FotMob/Transfermarkt pairs
  and report precision and recall.

### 3. Several seasons and trajectories
- [ ] Ingest 3 or more seasons.
- [ ] Age curves for each role.
- [ ] Year-on-year changes on the player page.
- [ ] A simple projection for next season.

### 4. Search by profile, not just by player
- [ ] Let users define a role profile with a weight per metric, plus filters (age,
  price, foot, league), and search against it. Example: "ball-winning 6, high
  recoveries and progressive passing, under €15m, under 24".
- [ ] Save and share shortlists.
- [ ] Export a scouting report (PDF or one-page summary) for a player.

### 5. Engineering maturity
- [ ] Clean the repo: add `__pycache__/` and `*.log` to `.gitignore`, and move the raw
  data out of git (GitHub Releases, DVC, or a script that fetches it).
- [ ] Bring the README up to date with the real numbers and architecture, add
  screenshots or a GIF, and add a "Methodology" section.
- [ ] Unit tests for the name matching, percentile calculation and role mapping, plus
  API tests.
- [ ] GitHub Actions CI: lint, type-check, tests.
- [ ] Deploy publicly (Render or Fly for the app, Neon or Supabase for Postgres with
  pgvector).
- [ ] Run the ingestion pipeline on a schedule (a weekly GitHub Actions job, or
  Prefect/Dagster).
- [ ] Keep the role mapping in one place.

### 6. Public writing (matters most for analyst roles)
- [ ] Write 2–3 case studies that use the tool. Example: "Replacing [player] at [club]
  for under €20m: a data-led shortlist."
- [ ] A methodology post: why per-90, why compare within roles, why PCA, what the
  limits are.
- [ ] Post them on Medium, Substack or LinkedIn, and link them from the README.

### Optional
- [ ] Natural-language scouting search that turns the question into your real filters
  (an LLM converts it into a structured query). Only worth it if it's grounded in your
  data. Otherwise it's a gimmick.
- [ ] Use event data (StatsBomb open data) for progressive actions and pass maps.

---

## Resume bullets

**Now:**
> Built an end-to-end football scouting platform: scraped and joined data on about
> 5,800 player-seasons from FotMob (40 leagues) and Transfermarkt using fuzzy name
> matching across sources with no shared ID. Computed percentiles per position and a
> PCA-reduced player embedding, served similarity search through pgvector (HNSW)
> behind an async FastAPI backend and a React/TypeScript frontend, all in Docker.

**After steps 1 and 2:** fill in the real numbers.
> …and a market value model (MAE €X m) that flags undervalued players, with similarity
> search tested by season-to-season self-matching (Y% top-5 hit rate) and name
> matching at Z% precision on a hand-labelled set.

---

## If time is short

Do the **market value model**. It works on raw stats, with the league as a model input,
so it doesn't depend on the league or possession adjustments.
