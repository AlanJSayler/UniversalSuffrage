# Children and voting — research package v0.3

Reproducible research accompanying an essay on independent, ageless voting
rights. This release uses the archived CIA World Factbook for voting ages.

## Contents

- scripts/01_collect_data.py: fetch or reuse upstream archives, verify their
  hashes against the reference manifest, and extract the 2023 fields.
- scripts/02_scatterplot.py: match countries, parse ages, compute percentages
  and regenerate the empirical scatterplot.
- scripts/03_epistemic_democracy.py, scripts/04_random_voting.py: two original
  configurable hypothetical models.
- data/: curated voting-age review decisions, country aliases and the reference
  source manifest. Source extracts, joined data, exclusions and model outputs
  are generated here by the scripts.
- figures/ (generated): three PNG charts (200 dpi).
- requirements.txt: Python dependencies.
- DATA_LICENSES.md and LICENSE_CODE.txt: source attribution and licensing terms.

## Reproduce the charts

The analysis was tested with Python 3.12. After cloning or downloading the
repository, open a terminal in its root directory.


```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/01_collect_data.py
.venv/bin/python scripts/02_scatterplot.py
.venv/bin/python scripts/03_epistemic_democracy.py
.venv/bin/python scripts/05_epistemic_diversity.py
```

Script 01 downloads about 85 MB of upstream archives into cache/, verifies
all three archives against the committed data/source_manifest.json, and
generates the source extracts in data/. The reference manifest records
the original source URLs, file sizes, SHA-256 hashes and Factbook snapshot.
A successful run writes its own provenance record to cache/source_manifest_run.json.
--refresh re-downloads and verifies the archives.
A hash or size mismatch stops collection before any new source extracts
are written. A changed Factbook archive commit or changed reviewed
suffrage text also fails closed rather than recycling an old interpretation.

After script 01 completes, scripts 02–05 can run.
They generate the analysis CSVs, summary JSON and three plots locally.

## Epistemic Democracy Simulator

```bash
#Vary child competence in the size-and-diversity model
.venv/bin/python scripts/05_epistemic_diversity.py --size-study-child-mean 0.5025

# Run only the size-and-diversity experiments
.venv/bin/python scripts/05_epistemic_diversity.py --size-study-only

# View all configurable parameters
.venv/bin/python scripts/05_epistemic_diversity.py --help
```

## Scatterplot methodology

- 2023 is the last historical year in UN WPP 2024; later years are projections.
  V-Dem v16 (released 2026) annual 2023 scores are paired with the Factbook
  December 30, 2023 snapshot. This is not a single-date voting-law census;
  archive profile update dates vary.
- V-Dem country_text_id joins UN ISO3_code. Factbook profile names match
  V-Dem names exactly or via the explicit factbook_country_aliases.csv table.
  Factbook country codes are not ISO codes. No fuzzy name matching.
- factbook_suffrage_2023_raw.csv has all 260 archived profiles, 234 containing
  suffrage information. The starting sample is 179 V-Dem 2023 observations.
- The **ordinary nominal national voting age** means the age at which voters
  ordinarily become eligible, including voluntary voting at 16 where
  applicable. Local-only voting ages are not used. Exceptions and corrections
  are in factbook_age_review.csv, with complete text, decisions and sources.
  China is excluded because the direct public elections described are local;
  Saudi Arabia has municipal voting only; UAE lacks a general reported age.
  Some countries with postponed or nonfunctioning elections are retained if
  a nominal national age is reported, e.g., Eritrea. They are not examples of
  actual exercised suffrage. Explicitly flagged nominal cases can be omitted
  in sensitivity analysis; this flag is not an exhaustive election-system audit.
- Three numeric corrections: Malta 18→16 (2018 national franchise reform),
  Solomon Islands 21→18 (2023 electoral commission notice), Sudan 17→18
  (last statutory threshold, no functioning election implied). In Bosnia and
  Herzegovina and Serbia the Factbook lists age 16 for employed voters, but
  official national election documents specify 18. Optional voting at 16 in
  Argentina, Brazil, and Ecuador is correctly counted.
- Underage marriage exceptions in Hungary, Indonesia and Dominican Republic, 
  the rule allowing Greek voters to turn 17 later in the election year, and other possible
  voting age exemptions are not modeled. Most unambiguous entries have not been independently
  checked against every national law. This is a descriptive proxy, not a
  definitive legal census.
- Sum UN PopTotal (thousands of residents) at ages below the ordinary voting
  age and divide by all 101 groups (0–100+). Convert to persons for absolute
  estimates. These are resident age estimates, not citizens or directly
  measured disenfranchised people; other restrictions are not captured.
- V-Dem v2x_polyarchy (0–1) is distinct from v2x_suffr; the latter explicitly
  ignores age restrictions (Codebook v16 §2.2.5, p. 50). 169 of 172 matched
  observations have v2x_suffr equal to 1.
- 172 included, 7 omitted. Pearson r = −0.5165 and Spearman rho = −0.5152.
  Each country or territory is equally weighted. Excluding three numeric
  corrections: r = −0.5126 (169 points); removing explicitly flagged nominal
  and early-age exception cases: r = −0.4521 (153 points). Using under-18 share
  for the same 172 observations regardless of voting age: r = −0.5080. The
  association is largely related to population age structure rather than
  variation in voting thresholds. None of this establishes causality.
- The plot and adapted dataset carry CC BY-SA 4.0; see DATA_LICENSES.md.