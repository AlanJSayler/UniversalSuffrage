"""Download official research inputs; preserve slim, auditable snapshots.

Source year: 2023, Factbook year-end snapshot (30 December). Full archives cached locally, not
redistributed. Run from anywhere. Use --refresh to re-fetch the source files
and recreate extracts; by default reuses cached downloads.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from html.parser import HTMLParser
import argparse, hashlib, json, zipfile, datetime, shutil
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'cache'; DATA = ROOT / 'data'
YEAR = 2023
UN_URL = 'https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_PopulationBySingleAgeSex_Medium_1950-2023.csv.gz'
VDEM_URL = 'https://www.v-dem.net/media/datasets/V-Dem-CY-Core-v16_csv.zip'
FACTBOOK_URL = 'https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025/releases/download/raw-sources-v1/factbook-json-2023.zip'
FACTBOOK_COMMIT = 'e87ac6fc2f04fddeb061dd905ea40e47adb54824'
HEADERS = {'User-Agent': 'Mozilla/5.0 reproducible-suffrage-research'}

def download(url, path, refresh=False):
    if refresh or not path.exists():
        tmp = path.with_suffix(path.suffix + '.part')
        with urlopen(Request(url, headers=HEADERS), timeout=180) as r, tmp.open('wb') as out:
            shutil.copyfileobj(r, out, 1024*1024)
        tmp.replace(path)
    return path

def record(path, url):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return dict(url=url, cache_file=path.name, bytes=path.stat().st_size, sha256=h.hexdigest())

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

def collect_factbook(refresh):
    """Extract only the public-domain CIA's Suffrage field, not other fields."""
    path = download(FACTBOOK_URL, CACHE/'factbook-json-2023.zip', refresh)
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
    return dict(**record(path, FACTBOOK_URL), upstream_commit=commit,
                archive_snapshot='2023-12-30',
                archive_license='CC0 1.0; original CIA suffrage information public domain',
                profiles=len(df), nonempty_suffrage_fields=int(df.suffrage_text.ne('').sum()))

def collect_un(refresh):
    path = download(UN_URL, CACHE/'un_population_1950_2023.csv.gz',refresh)
    # The first data row provides schema; read just the necessary fields.
    cols = ['ISO3_code','ISO2_code','Location','Time','AgeGrpStart','PopTotal']
    parts = []
    for chunk in pd.read_csv(path,usecols=cols,chunksize=150_000,low_memory=False,keep_default_na=False):
        sub = chunk.loc[(chunk.Time==YEAR)&chunk.ISO3_code.ne(''),cols]
        if len(sub):
            parts.append(sub)
    ages = pd.concat(parts,ignore_index=True)
    ages.to_csv(DATA/'un_age_population_2023_raw.csv',index=False)
    return record(path,UN_URL)

def collect_vdem(refresh):
    path = download(VDEM_URL,CACHE/'V-Dem-CY-Core-v16_csv.zip',refresh)
    cols = ['country_name','country_text_id','year','v2x_polyarchy','v2x_suffr']
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if n.endswith('.csv'))
        with z.open(member) as f:
            df = pd.read_csv(f,usecols=cols,low_memory=False)
    df.loc[df.year==YEAR].to_csv(DATA/'vdem_electoral_democracy_2023_raw.csv',index=False)
    return record(path,VDEM_URL)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--refresh',action='store_true')
    args=p.parse_args()
    CACHE.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name:pool.submit(fn,args.refresh) for name,fn in
                   [('un_wpp',collect_un),('vdem_v16',collect_vdem),('cia_world_factbook',collect_factbook)]}
        provenance = {key:future.result() for key,future in futures.items()}
    (DATA/'source_manifest.json').write_text(json.dumps({'year':YEAR,'factbook_snapshot':'2023-12-30',
        'extracted_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'sources':provenance},indent=2)+'\n')
    print('Source snapshots collected:', [p.name for p in DATA.iterdir()])
if __name__=='__main__': main()
