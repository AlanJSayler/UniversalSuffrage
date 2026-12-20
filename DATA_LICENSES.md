## Scope of licenses

- The original Python scripts are MIT-licensed; see [LICENSE_CODE.txt](LICENSE_CODE.txt).
- The committed Factbook review and country-alias tables contain public-domain
  source information from the CIA/CC0 archive, factual mappings, and original
  research decisions and source references. They do not contain V-Dem or UN
  dataset extracts. The source manifest records download provenance.
- The generated V-Dem-derived combined dataset and empirical scatterplot are
  distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
  The underlying datasets and extracts retain their respective source licenses.
  The MIT code license does not apply to those datasets or derived outputs.

## External source attribution

### V-Dem Country-Year Dataset v16 — CC BY-SA 4.0

Coppedge, Michael, John Gerring, Carl Henrik Knutsen, Staffan I. Lindberg,
Jan Teorell, David Altman, Fabio Angiolillo, Michael Bernhard, Agnes Cornell,
M. Steven Fish, Linnea Fox, Lisa Gastaldi, Haakon Gjerløw, Adam Glynn,
Ana Good God, Allen Hicken, Katrin Kinzelbach, Joshua Krusell, Kyle L. Marquardt,
Kelly McMann, Valeriya Mechkova, Juraj Medzihorsky, Anja Neundorf, Pamela Paxton,
Daniel Pemstein, Josefine Pernes, Johannes von Römer, Brigitte Seim,
Rachel Sigman, Svend-Erik Skaaning, Jeffrey Staton, Aksel Sundström,
Marcus Tannenberg, Eitan Tzelgov, Yi-ting Wang, Tore Wig, Steven Wilson and
Daniel Ziblatt. 2026. *V-Dem Country-Year Dataset v16*. Varieties of Democracy
(V-Dem) Project. https://doi.org/10.23696/vdemds26.

Also cite: Pemstein, Daniel, Kyle L. Marquardt, Eitan Tzelgov, Yi-ting Wang,
Juraj Medzihorsky, Joshua Krusell, Farhad Miri, and Johannes von Römer.
2026. *The V-Dem Measurement Model: Latent Variable Analysis for Cross-National
and Cross-Temporal Expert-Coded Data*. V-Dem Working Paper No. 21, 11th edition.
University of Gothenburg: Varieties of Democracy Institute.

Codebook v16, §2.2.5 (p. 50); see dataset documentation.

- Dataset and license notice:
  https://www.v-dem.net/data/the-v-dem-dataset/
- License: https://creativecommons.org/licenses/by-sa/4.0/
- Modified: extracted 2023 records from the Country-Year Core ZIP, selected
  country names/IDs and the two indicators (v2x_polyarchy, v2x_suffr),
  joined matching territories to population and suffrage data; plotted and
  calculated statistics. Source democracy scores themselves are unchanged.
- Upstream license applies to the V-Dem extract; combined adapted output
  and chart distributed under CC BY-SA 4.0. Retain attribution and indicate
  modifications if redistributing.

### United Nations World Population Prospects 2024 — CC BY 3.0 IGO

United Nations, Department of Economic and Social Affairs, Population
Division (2024). *World Population Prospects 2024*, population by single
year of age and sex, historical estimates, 2023 (both sexes).
https://population.un.org/wpp/

- License: https://creativecommons.org/licenses/by/3.0/igo/
- Publication metadata: https://www.un.org/development/desa/pd/content/wpp2024-data-sources
- WPP dataset license information:
  https://www.axisinstitute.ca/data/sources/un-world-population-prospects
- Modified: selected 2023 and relevant country-level variables, then summed
  single-year age groups below the ordinary voting age, divided by all ages,
  and converted estimated thousands to persons for reported totals.
- UN attribution and its original data license remain applicable. No
  endorsement or approval by the UN is implied; no UN emblem is used.

### CIA World Factbook 2023 — public domain; archive CC0 1.0

Central Intelligence Agency, *The World Factbook*, Government / Suffrage
field, year-end snapshot dated December 30, 2023. CIA copyright FAQ
(2024 Library of Congress web archive):
https://webarchive-beta.loc.gov/playback-services/general/20240224010919mp_/https%3A/www.cia.gov/the-world-factbook/about/faqs/

Archived machine-readable dataset provided by the community repository
`factbook/cache.factbook.json` and preserved by Milkovich, M. (2026).
*CIA World Factbook Archive 1990–2025 — Raw Source Bundle*.
https://doi.org/10.5281/zenodo.18884612

- Release: https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025/releases/tag/raw-sources-v1
- Archive details: https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025/blob/main/raw-sources/README.md
- File: factbook-json-2023.zip; upstream commit:
  e87ac6fc2f04fddeb061dd905ea40e47adb54824 (ZIP comment).
- Archive and upstream repository license: https://creativecommons.org/publicdomain/zero/1.0/
  (CC0 1.0). Underlying CIA suffrage field is public-domain US government
  information. The release ZIP contains a CC0 license file.
- Extracted only the country profile name, code, update date and Suffrage
  field, and normalized HTML whitespace. We did NOT redistribute unrelated
  Factbook fields, media, logos or format/site design.
- Modified: parsed standard thresholds and manually interpreted ambiguous
  entries; corrected Malta (18→16), Solomon Islands (21→18), Sudan (17→18,
  nominal prior law), using separately cited public election authorities and
  documents. Sources and explanatory notes for each decision are in
  data/factbook_age_review.csv. We use numerical facts and our own summaries,
  not reproductions of the correcting documents. An archive profile's
  "updated" date is not necessarily the date a particular suffrage fact was
  verified.
