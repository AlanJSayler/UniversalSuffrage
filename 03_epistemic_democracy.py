"""Toy Condorcet model: exact probability majority chooses correct option.

Two options, one objectively correct; ALL votes independent conditional on
truth, homogeneous competence within each group; fair random tie-breaking.
Numbers are hypothetical, not measured children's competence. Uses binomial
PMFs and convolution rather than one simulated ballot at a time.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from scipy.stats import binom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

def majority_accuracy(n_adults, p_adult, n_children, p_child):
    adult = binom.pmf(np.arange(n_adults+1),n_adults,p_adult)
    child = binom.pmf(np.arange(n_children+1),n_children,p_child)
    combined = np.convolve(adult, child)
    n = n_adults+n_children
    return combined[n//2+1:].sum() + (0.5*combined[n//2] if n%2==0 else 0)

def monte_carlo(n_adults,p_adult,n_children,p_child,trials,seed):
    rng=np.random.default_rng(seed)
    correct=rng.binomial(n_adults,p_adult,trials)+rng.binomial(n_children,p_child,trials)
    n=n_adults+n_children
    return np.mean((correct>n/2)+0.5*(correct==n/2))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--adults',type=int,default=101)
    parser.add_argument('--adult-competence',type=float,default=.55)
    parser.add_argument('--max-children',type=int,default=100)
    parser.add_argument('--child-competence',type=float,nargs='+',default=[.45,.50,.52,.55,.60])
    parser.add_argument('--trials',type=int,default=200000)
    parser.add_argument('--seed',type=int,default=2026)
    args=parser.parse_args()
    if args.adults<1 or args.max_children<1 or not all(0<=p<=1 for p in [args.adult_competence,*args.child_competence]):
        parser.error('Counts must be positive and probabilities in [0,1].')
    baseline = majority_accuracy(args.adults,args.adult_competence,0,.5)
    rows=[]
    for p in args.child_competence:
        for n in range(args.max_children+1):
            exact=majority_accuracy(args.adults,args.adult_competence,n,p)
            rows.append(dict(adult_voters=args.adults,adult_competence=args.adult_competence,
                        child_voters=n,child_competence=p,probability_correct=exact,
                        baseline_probability_correct=baseline,change_percentage_points=100*(exact-baseline)))
    df=pd.DataFrame(rows)
    (ROOT/'data').mkdir(exist_ok=True); (ROOT/'figures').mkdir(exist_ok=True)
    df.to_csv(ROOT/'data/epistemic_simulation.csv',index=False)
    colors=['#ab4445','#777777','#b68135','#137f75','#294d85']
    fig,ax=plt.subplots(figsize=(9,5.2))
    for i,(p,sub) in enumerate(df.groupby('child_competence')):
        ax.plot(sub.child_voters,100*sub.probability_correct,lw=2.3,color=colors[i%len(colors)],
                label=f'Children: {p:.0%} correct')
    ax.axhline(100*baseline,color='#333333',lw=1,ls='--',label='Adults only')
    ax.set(title='Adding independent voters can improve collective accuracy',
           xlabel='Additional child voters',ylabel='Probability majority is correct (%)')
    ax.set_ylim(max(0, min(45, 100*df.probability_correct.min()-4)),100)
    ax.grid(axis='y',alpha=.18)
    ax.legend(frameon=False,loc='best',fontsize=9)
    fig.subplots_adjust(left=.11, right=.98, bottom=.19, top=.91)
    fig.text(.11,.025,f'Toy model: {args.adults} adults, {args.adult_competence:.0%} correct per adult, independent votes, fair ties. Not empirical.',fontsize=8,color='#444444')
    fig.savefig(ROOT/'figures/epistemic_democracy.png',dpi=200)
    plt.close(fig)
    endpoint=df.loc[df.child_voters==args.max_children].copy()
    endpoint['monte_carlo_check']=[monte_carlo(args.adults,args.adult_competence,args.max_children,p,args.trials,args.seed+i) for i,p in enumerate(endpoint.child_competence)]
    assert abs(endpoint.probability_correct-endpoint.monte_carlo_check).max()<.01
    endpoint.to_csv(ROOT/'data/epistemic_endpoints.csv',index=False)
    print(endpoint.to_string(index=False))
if __name__=='__main__': main()
