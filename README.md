# Children and voting — research package v0.3

Reproducible research accompanying an essay on independent, ageless voting
rights. This release uses the archived CIA World Factbook for voting ages;
the previous voting-age source has been removed. The manuscript remains a
working draft.

## Contents

- scripts/01_collect_data.py: fetch originals, extract 2023 fields, record hashes.
- scripts/02_scatterplot.py: match countries, parse ages, compute percentages
  and regenerate the empirical scatterplot.
- scripts/03_epistemic_democracy.py, scripts/04_random_voting.py: two original
  configurable hypothetical models.
- data/: source extracts, review decisions, country aliases, joined data,
  exclusions, source manifest, model outputs.
- figures/: three PNGs (200 dpi) for direct Substack upload.
- DATA_LICENSES.md and LICENSE_CODE.txt: source attribution and per-file terms.
- GITHUB_RELEASE.md: recommended staging/publishing workflow.
- Private author bundle: manuscript_original.md, manuscript_v02.md (latest),
  manuscript_v02_substack.html (paste-ready preview), SUBSTACK_EXPORT.md.
  The .gitignore excludes unpublished manuscripts and HTML from Git by default.

## Reproduce the charts

On Windows, extract the folder, open PowerShell inside it, and run:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts/02_scatterplot.py
.venv\Scripts\python scripts/03_epistemic_democracy.py
.venv\Scripts\python scripts/04_random_voting.py
```

On macOS/Linux, use python3 -m venv .venv and .venv/bin/python.
The three analysis scripts use the bundled snapshots and do not need
internet after dependencies are installed. To recreate source extracts:

```powershell
.venv\Scripts\python scripts/01_collect_data.py
.venv\Scripts\python scripts/02_scatterplot.py
```

Downloads are about 85 MB in total. The original upstream archives are not
bundled; they are cached locally in cache/. Use --refresh to redownload.
data/source_manifest.json records URLs, file hashes, sizes and Factbook
archive version. A changed Factbook archive commit or changed reviewed
suffrage text fails closed rather than recycling an old interpretation.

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
- Underage marriage exceptions in Hungary, Indonesia and Dominican Republic
  and the rule allowing Greek voters to turn 17 later in the election year
  are not modeled. Most unambiguous entries have not been independently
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

## Explore the simulations

```powershell
.venv\Scripts\python scripts/03_epistemic_democracy.py --adults 101 --adult-competence .55 --max-children 40 --child-competence .45 .5 .52 .55 .6
.venv\Scripts\python scripts/04_random_voting.py --adult-votes 1000000 --adult-turnout .60 --child-population-share .20 --child-turnouts .05 .25 .50 1
```

Use --help to see options. Both use exact binomial distributions with seeded
200,000-trial Monte Carlo checks. Competence, child share, and turnout are
illustrative, not measured. Model 1 assumes a hypothetically objectively
correct choice and conditional independence; added less-competent voters can
reduce accuracy. Model 2 holds the adult vote fixed and models independent
random child ballots. It is not an unconditional estimate of real election
reversals; a reversal is not necessarily harmful. Ties are settled randomly.

## Manuscript round trip (private author bundle)

Open manuscript_v02_substack.html locally and click Copy formatted article.
Paste into a new Substack test draft and upload the three PNGs in place of the
markers. Retain their captions and alt text. See SUBSTACK_EXPORT.md for
regeneration and clipboard limitations. The references are ordinary numbered
endnotes, not native Substack footnotes. Add your public GitHub repository URL
to the essay's data footnote after reviewing and sharing the research. No URL
has been invented. Keep Markdown as master.

This revision only changes the plot, source citation, licensing notices,
sample size, measure description and interpretation of the correlation.
The two simulations and other substantive sections are unchanged. The draft
has unfinished objection sections and Nwanevu book attributions to verify.

## Tests

```powershell
.venv\Scripts\python -m unittest discover -s scripts -p "test_*.py" -v
node scripts/test_clipboard_logic.js manuscript_v02_substack.html
```

Pandoc 3.x is required for regenerating the Substack HTML; Node is optional
for the clipboard logic test. The HTML is already generated and self-contained.
The earlier paste test confirmed links; this revision has not been pasted into
Substack during this pass.
