"""Conditional outcome reversal when independent child ballots are fair coins.

Assume two options, equal probability of each on each added ballot; adult
vote count and adult winner's margin fixed. A final tie goes to each outcome
with probability 1/2. No systematic child preference or parental correlation.
Exact binomial probabilities (also validated via seeded Monte Carlo).
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.stats import binom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]

def flip_probability(adult_votes, winner_votes, random_children):
    # Adult winner loses if winner_votes + X < half of all ballots.
    # Integer threshold avoids floating point issues with ties.
    if winner_votes <= adult_votes/2:
        raise ValueError('Adult winner must have strict majority')
    delta=adult_votes+random_children-2*winner_votes
    strict=(delta-1)//2
    prob=binom.cdf(strict,random_children,.5)
    if delta%2==0:
        prob+=.5*binom.pmf(delta//2,random_children,.5)
    return prob

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--adult-votes',type=int,default=100_000)
    parser.add_argument('--adult-turnout',type=float,default=.60)
    parser.add_argument('--child-population-share',type=float,default=.20)
    parser.add_argument('--child-turnouts',type=float,nargs='+',default=[.05,.10,.25,.50,1.0])
    parser.add_argument('--max-margin-pp',type=float,default=1.0)
    parser.add_argument('--seed',type=int,default=2026)
    args=parser.parse_args()
    n=args.adult_votes
    if n<2 or not 0<args.adult_turnout<=1 or not 0<args.child_population_share<1 or not all(0<=t<=1 for t in args.child_turnouts):
        parser.error('Invalid electorate assumptions.')
    adult_citizens=n/args.adult_turnout
    child_citizens=adult_citizens*args.child_population_share/(1-args.child_population_share)
    rows=[]
    # margin = vote-share difference, not percentage points above 50%.
    margins=np.linspace(.001,args.max_margin_pp,401)
    for t in args.child_turnouts:
        c=int(round(child_citizens*t))
        for m in margins:
            winner=max(n//2+1,int(round(n*(.5+m/200))))
            effective_margin=100*(2*winner-n)/n
            rows.append(dict(adult_votes=n,assumed_adult_turnout=args.adult_turnout,
                     assumed_child_share_of_citizens=args.child_population_share,
                     child_turnout=t,random_child_votes=c,adult_winner_votes=winner,
                     adult_margin_pp=effective_margin,
                     probability_reversal=flip_probability(n,winner,c)))
    df=pd.DataFrame(rows).drop_duplicates()
    data=ROOT/'data'; figures=ROOT/'figures'
    data.mkdir(exist_ok=True); figures.mkdir(exist_ok=True)
    df.to_csv(data/'random_voting_simulation.csv',index=False)
    fig,ax=plt.subplots(figsize=(9,5.1))
    colors=['#487fb3','#137f75','#b68135','#ab4445','#715a87']
    for i,(t,sub) in enumerate(df.groupby('child_turnout')):
        ax.plot(sub.adult_margin_pp,100*sub.probability_reversal,color=colors[i%len(colors)],lw=2.2,
                label=f'{t:.0%} turnout ({int(sub.random_child_votes.iloc[0]):,} votes)')
    ax.set(title='Random ballots rarely reverse a decisive adult result',
           xlabel='Adult winner’s lead over loser (percentage points)',
           ylabel='Probability of reversing adult winner (%)')
    ax.set_xlim(0,args.max_margin_pp)
    ax.set_ylim(0,50)
    ax.grid(axis='y',alpha=.18)
    ax.legend(frameon=False,title='Child turnout (assumed)',fontsize=9)
    fig.subplots_adjust(left=.11, right=.98, bottom=.19, top=.91)
    fig.text(.11,.025,f'{n:,} adult votes; {args.adult_turnout:.0%} adult turnout; {args.child_population_share:.0%} of citizens children. Independent 50/50 ballots; fair ties.',fontsize=8,color='#444444')
    fig.savefig(figures/'random_voting.png',dpi=200)
    plt.close(fig)
    checks=[]
    rng=np.random.default_rng(args.seed)
    for t in args.child_turnouts:
        c=int(round(child_citizens*t))
        for m in [.01,.05,.10,.25,.50,1.0]:
            winner=max(n//2+1,int(round(n*(.5+m/200))))
            exact=flip_probability(n,winner,c)
            x=rng.binomial(c,.5,200_000)
            total_margin=2*(winner+x)-(n+c)
            mc=np.mean((total_margin<0)+.5*(total_margin==0))
            checks.append(dict(adult_votes=n,child_turnout=t,random_child_votes=c,
                  adult_margin_pp=100*(2*winner-n)/n,probability_reversal=exact,monte_carlo_check=mc))
            assert abs(exact-mc)<.01
    pd.DataFrame(checks).to_csv(data/'random_voting_examples.csv',index=False)
    print(pd.DataFrame(checks).to_string(index=False))
if __name__=='__main__': main()
