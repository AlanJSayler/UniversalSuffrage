"""Join 2023 UN WPP, V-Dem and archived CIA Factbook suffrage data.

X is a resident-population proxy using the ordinary nominal national voting
age, NOT a count of disenfranchised citizens. Voting-age exceptions (e.g.
marriage) and citizenship are not represented in population data. Formal
ages can exist without elections in practice. No inference of causation.

The Factbook uses its own country codes. Match exact profile names with an
explicit ISO3-to-name alias table; never mistake these codes for ISO codes.
Ambiguous text, corrections and exclusions are recorded in an auditable
review table. Unknown non-simple age descriptions fail closed.
"""
from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FIG = ROOT / 'figures'
# Standard expressions only, not "take the first number".
SIMPLE_AGE = re.compile(r'(\d+) years of age(?:[;,] universal(?: and compulsory(?: until the age of \d+)?)?)?')

def parse_standard_age(text):
    match = SIMPLE_AGE.fullmatch(text)
    return int(match.group(1)) if match else None

def read_csv(name):
    return pd.read_csv(DATA / name, keep_default_na=False)

def correlations(df):
    return dict(n=len(df), pearson_r=float(pearsonr(df.residents_below_age_pct, df.electoral_democracy_index).statistic),
                spearman_rho=float(spearmanr(df.residents_below_age_pct, df.electoral_democracy_index).statistic))

def build_dataset():
    u = read_csv('un_age_population_2023_raw.csv')
    v = read_csv('vdem_electoral_democracy_2023_raw.csv')
    f = read_csv('factbook_suffrage_2023_raw.csv').set_index('factbook_name', verify_integrity=True)
    aliases = read_csv('factbook_country_aliases.csv').set_index('iso3', verify_integrity=True)
    review = read_csv('factbook_age_review.csv').set_index('iso3', verify_integrity=True)
    assert v.country_text_id.is_unique and f.factbook_code.is_unique
    assert set(aliases.index) <= set(v.country_text_id)
    assert set(review.index) <= set(v.country_text_id)
    assert not u.duplicated(['ISO3_code','AgeGrpStart']).any()
    assert u.groupby('ISO3_code').size().eq(101).all()
    assert (u.PopTotal >= 0).all()
    rows, omitted = [], []
    for item in v.to_dict('records'):
        code, name = item['country_text_id'], item['country_name']
        fn = aliases.loc[code,'factbook_name'] if code in aliases.index else name
        pops = u.loc[u.ISO3_code == code]
        info = f.loc[fn] if fn in f.index else None
        txt = info.suffrage_text if info is not None else ''
        status, note, source, age, reason = 'standard', '', '', None, None
        if code in review.index:
            decision = review.loc[code]
            if decision.expected_suffrage_text != txt:
                raise ValueError(f'{code}: source text changed; re-check review table')
            status, note, source = decision.status, decision.note, decision.source_url
            if status == 'exclude':
                reason = note
            else:
                age = int(decision.ordinary_voting_age)
                assert decision.ordinary_voting_age != ''
        elif not txt:
            reason = 'No Factbook suffrage field' if info is not None else 'No Factbook profile match'
        else:
            age = parse_standard_age(txt)
            if age is None:
                raise ValueError(f'{code}: unreviewed nonstandard suffrage field: {txt}')
        if pops.empty:
            reason = 'No exact UN ISO3 match' + ('; ' + reason if reason else '')
        elif item['v2x_polyarchy'] == '':
            reason = 'No V-Dem electoral democracy score'
        if reason:
            omitted.append(dict(country=name,iso3=code,factbook_name=fn if info is not None else '',
                                suffrage_text=txt,reason=reason,source_url=source))
            continue
        assert age is not None and 0 <= age <= 100
        total = pops.PopTotal.sum() * 1000
        excluded = pops.loc[pops.AgeGrpStart < age, 'PopTotal'].sum() * 1000
        under18 = pops.loc[pops.AgeGrpStart < 18, 'PopTotal'].sum() * 1000
        rows.append(dict(country=name, iso3=code, iso2=pops.ISO2_code.iloc[0], year=item['year'],
                         factbook_name=fn, factbook_code=info.factbook_code, factbook_suffrage_text=txt,
                         factbook_profile_last_updated=info.profile_last_updated,
                         ordinary_voting_age=age, age_review_status=status,
                         age_review_note=note, age_review_source=source,
                         population_estimate=round(total), residents_below_age_estimate=round(excluded),
                         residents_below_age_pct=100*excluded/total,
                         residents_under18_pct=100*under18/total,
                         electoral_democracy_index=float(item['v2x_polyarchy']),
                         vdem_suffrage_indicator=item['v2x_suffr']))
    df = pd.DataFrame(rows).sort_values('country')
    omitted = pd.DataFrame(omitted).sort_values('country')
    assert df.iso3.is_unique and df.electoral_democracy_index.between(0,1).all()
    assert df.residents_below_age_pct.between(0,100).all()
    assert len(df)+len(omitted)==len(v)
    return df, omitted

def main():
    df, omitted = build_dataset()
    df.to_csv(DATA/'democracy_age_exclusion_2023.csv',index=False)
    omitted.to_csv(DATA/'omitted_countries.csv',index=False)
    x, y = df.residents_below_age_pct, df.electoral_democracy_index
    result = dict(year=2023, **correlations(df), omitted_n=len(omitted),
                  suffrage_max_n=int(pd.to_numeric(df.vdem_suffrage_indicator,errors='coerce').eq(1).sum()),
                  age_threshold_counts={str(int(age)):int(n) for age,n in df.ordinary_voting_age.value_counts().sort_index().items()},
                  without_numeric_corrections=correlations(df[~df.age_review_status.str.startswith('corrected')]),
                  without_nominal_or_early_exception_cases=correlations(df[~df.age_review_status.isin(['nominal','corrected_nominal','early_exception'])]),
                  all_under18_same_sample_pearson_r=float(pearsonr(df.residents_under18_pct,y).statistic))
    (DATA/'scatter_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    FIG.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(9.4,6))
    ax.scatter(x,y,s=36,alpha=.64,color='#327b83',edgecolor='white',linewidth=.5)
    line=np.polyfit(x,y,1)
    domain=np.array([x.min(),x.max()])
    ax.plot(domain,np.polyval(line,domain),color='#7c374f',lw=1.6,ls='--',label=f'Linear fit (r = {result["pearson_r"]:.2f})')
    highlights={'FIN':('Finland',(0,25)),'MDG':('Madagascar',(7,-13)),
                'USA':('United States',(18,13)),'AUT':('Austria',(-52,13)),
                'NER':('Niger',(6,-15)), 'VUT':('Vanuatu',(9,12))}
    for code,(label,offset) in highlights.items():
        sel=df[df.iso3==code]
        if len(sel):
            xx=sel.residents_below_age_pct.iloc[0]; yy=sel.electoral_democracy_index.iloc[0]
            ax.scatter([xx],[yy],s=60,color='#173f45',edgecolor='white',linewidth=.8,zorder=3)
            ax.annotate(label,(xx,yy),xytext=offset,textcoords='offset points',fontsize=9,
                        arrowprops=dict(arrowstyle='-',lw=.6,color='#44666b'))
    ax.set(title='Electoral democracy and voting-age exclusion, 2023',
           xlabel='Residents below the ordinary national voting age (%)',
           ylabel='V-Dem Electoral Democracy Index (0–1)')
    ax.set(xlim=(0,max(60,x.max()+3)),ylim=(0,1))
    ax.grid(alpha=.17)
    ax.legend(frameon=False,loc='lower left')
    fig.subplots_adjust(left=.11, right=.98, bottom=.21, top=.91)
    fig.text(.11,.027,
        f'{len(df)} country/territory observations, equally weighted. CIA World Factbook (2023); UN WPP 2024; V-Dem v16.\n'
        'Nominal threshold proxy for residents; not citizen or actual eligibility. Descriptive, not causal.\n'
        'Adapted data and chart: CC BY-SA 4.0; source-specific licenses and changes in DATA_LICENSES.md.',
        fontsize=8,color='#444444')
    fig.savefig(FIG/'democracy_age_exclusion.png',dpi=200)
    plt.close(fig)
    print(json.dumps(result,indent=2))
    print(df.loc[df.iso3.isin(highlights),['country','ordinary_voting_age','residents_below_age_pct','electoral_democracy_index']].to_string(index=False))
    print('Excluded:',omitted[['iso3','reason']].to_dict('records'))
if __name__=='__main__': main()
