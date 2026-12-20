"""Download official research inputs; preserve slim, auditable snapshots.

Source year: 2023, Factbook year-end snapshot (30 December). Full archives cached locally, not
redistributed. Run from anywhere. Use --refresh to re-fetch the source files
and recreate extracts; by default reuses cached downloads. All archives are
verified against the immutable data/source_manifest.json before extraction.
A separate run manifest is written to cache/source_manifest_run.json.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from html.parser import HTMLParser
import argparse, hashlib, json, zipfile, datetime, shutil, re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'cache'; DATA = ROOT / 'data'
YEAR = 2023
UN_URL = 'https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_PopulationBySingleAgeSex_Medium_1950-2023.csv.gz'
VDEM_URL = 'https://www.v-dem.net/media/datasets/V-Dem-CY-Core-v16_csv.zip'
FACTBOOK_URL = 'https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025/releases/download/raw-sources-v1/factbook-json-2023.zip'
FACTBOOK_COMMIT = 'e87ac6fc2f04fddeb061dd905ea40e47adb54824'
HEADERS = {'User-Agent': 'Mozilla/5.0 reproducible-suffrage-research'}

# Keep the published URLs and cache filenames fixed. The committed manifest
# supplies the expected file digests, not new URLs or filenames.
SOURCES = {
    'un_wpp': (UN_URL, 'un_population_1950_2023.csv.gz'),
    'vdem_v16': (VDEM_URL, 'V-Dem-CY-Core-v16_csv.zip'),
    'cia_world_factbook': (FACTBOOK_URL, 'factbook-json-2023.zip'),
}
REFERENCE_MANIFEST = DATA / 'source_manifest.json'
RUN_MANIFEST = CACHE / 'source_manifest_run.json'

def load_reference(path):
    """Read and validate the committed reference without modifying it."""
    if not path.is_file():
        raise FileNotFoundError(f'Reference manifest missing: {path}')
    reference = json.loads(path.read_text(encoding='utf-8'))
    if reference.get('year') != YEAR or reference.get('factbook_snapshot') != '2023-12-30':
        raise ValueError('Unexpected year or Factbook snapshot in the reference manifest')
    sources = reference.get('sources', {})
    if not isinstance(sources, dict) or set(sources) != set(SOURCES):
        raise ValueError('The reference manifest must contain the three expected sources')
    for name, (url, filename) in SOURCES.items():
        entry = sources[name]
        if not isinstance(entry, dict):
            raise ValueError(f'Invalid reference entry for {name}')
        if entry.get('url') != url or entry.get('cache_file') != filename:
            raise ValueError(f'Unexpected source URL or cache filename for {name}')
        digest = entry.get('sha256')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ValueError(f'Invalid reference SHA-256 for {name}')
        if type(entry.get('bytes')) is not int or entry['bytes'] <= 0:
            raise ValueError(f'Invalid reference file size for {name}')
    if sources['cia_world_factbook'].get('upstream_commit') != FACTBOOK_COMMIT:
        raise ValueError('Unexpected Factbook commit in the reference manifest')
    return sources

def record(path, url):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return dict(url=url, cache_file=path.name, bytes=path.stat().st_size, sha256=h.hexdigest())

def verify_archive(path, expected):
    observed = record(path, expected['url'])
    if observed['bytes'] != expected['bytes'] or observed['sha256'] != expected['sha256']:
        raise ValueError(
            f"{expected['cache_file']}: archive does not match reference manifest. "
            f"Expected {expected['bytes']} bytes, SHA-256 {expected['sha256']}; "
            f"observed {observed['bytes']} bytes, SHA-256 {observed['sha256']}. "
            "If the cached file is damaged, --refresh attempts a verified re-download."
        )
    return observed

def download(name, expected, refresh=False):
    """Verify cached files and verify new downloads before replacing cache entries."""
    url, filename = SOURCES[name]
    path = CACHE / filename
    if not refresh and path.exists():
        observed = verify_archive(path, expected)
    else:
        tmp = path.with_suffix(path.suffix + '.part')
        try:
            with urlopen(Request(url, headers=HEADERS), timeout=180) as r, tmp.open('wb') as out:
                shutil.copyfileobj(r, out, 1024*1024)
            observed = verify_archive(tmp, expected)
            # A mismatching or interrupted download never replaces an existing archive.
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    observed['cache_file'] = path.name
    return path, observed

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)
    def handle_starttag(self, tag, attrs):
        if tag in ('br', 'p', 'li'):
            self.parts.append(' ')

def plain_text(html):
    parser = TextExtractor()
    parser.feed(html)
    return ' '.join(''.join(parser.parts).split())

def collect_factbook(path):
    """Extract only the public-domain CIA's Suffrage field, not other fields."""
    rows = []
    with zipfile.ZipFile(path) as z:
        commit = z.comment.decode().strip()
        if commit != FACTBOOK_COMMIT:
            raise ValueError(f'Unexpected Factbook snapshot: {commit}')
        for member in sorted(z.namelist()):
            if not member.endswith('.json'):
                continue
            country = json.loads(z.read(member))
            gov = next((c for c in country['categories'] if c['id']=='government'), {})
            field = next((f for f in gov.get('fields', []) if f['name']=='Suffrage'), {})
            raw = field.get('value', field.get('content', ''))
            rows.append(dict(factbook_name=country['name'], factbook_code=country['code'],
                             suffrage_text=plain_text(raw), suffrage_html=raw,
                             profile_last_updated=country.get('updated',''),
                             archive_member=member))
    df = pd.DataFrame(rows).sort_values('factbook_name')
    assert df.factbook_name.is_unique and df.factbook_code.is_unique
    df.to_csv(DATA/'factbook_suffrage_2023_raw.csv', index=False)
    return dict(upstream_commit=commit,
                archive_snapshot='2023-12-30',
                archive_license='CC0 1.0; original CIA suffrage information public domain',
                profiles=len(df), nonempty_suffrage_fields=int(df.suffrage_text.ne('').sum()))

def collect_un(path):
    # The first data row provides schema; read just the necessary fields.
    cols = ['ISO3_code','ISO2_code','Location','Time','AgeGrpStart','PopTotal']
    parts = []
    for chunk in pd.read_csv(path,usecols=cols,chunksize=150_000,low_memory=False,keep_default_na=False):
        sub = chunk.loc[(chunk.Time==YEAR)&chunk.ISO3_code.ne(''),cols]
        if len(sub):
            parts.append(sub)
    ages = pd.concat(parts,ignore_index=True)
    ages.to_csv(DATA/'un_age_population_2023_raw.csv',index=False)
    return {}

def collect_vdem(path):
    cols = ['country_name','country_text_id','year','v2x_polyarchy','v2x_suffr']
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if n.endswith('.csv'))
        with z.open(member) as f:
            df = pd.read_csv(f,usecols=cols,low_memory=False)
    df.loc[df.year==YEAR].to_csv(DATA/'vdem_electoral_democracy_2023_raw.csv',index=False)
    return {}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--refresh',action='store_true')
    args=p.parse_args()
    expected = load_reference(REFERENCE_MANIFEST)
    CACHE.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
    collectors = {'un_wpp': collect_un, 'vdem_v16': collect_vdem,
                  'cia_world_factbook': collect_factbook}
    with ThreadPoolExecutor(max_workers=3) as pool:
        # Finish all integrity checks before writing any source extracts.
        downloads = {name: pool.submit(download, name, entry, args.refresh)
                     for name, entry in expected.items()}
        verified = {name: future.result() for name, future in downloads.items()}
        extracts = {name: pool.submit(collectors[name], path)
                    for name, (path, _) in verified.items()}
        provenance = {name: dict(**verified[name][1], **future.result())
                      for name, future in extracts.items()}
    # The reference manifest is immutable. Record this successful run separately.
    run = {'year': YEAR, 'factbook_snapshot': '2023-12-30',
           'extracted_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'sources': provenance}
    tmp = RUN_MANIFEST.with_suffix('.json.part')
    try:
        tmp.write_text(json.dumps(run, indent=2) + '\n', encoding='utf-8')
        tmp.replace(RUN_MANIFEST)
    finally:
        tmp.unlink(missing_ok=True)
    print('Source snapshots collected:', [p.name for p in DATA.iterdir()])
if __name__=='__main__': main()
