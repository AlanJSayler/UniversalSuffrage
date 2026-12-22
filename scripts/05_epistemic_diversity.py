"""Illustrative epistemic-diversity simulation, not empirical voter estimates.

For each independently sampled binary question, one answer is objectively
correct. Adult and child voters share group-specific accuracy probabilities:
    p_A = clip(mu_A + sigma * Z_A, 0, 1)
    p_C = clip(mu_C + sigma * (rho * Z_A + sqrt(1-rho**2) * Z_C), 0, 1)
where Z_A and Z_C are independent standard normals. If rho=0, the groups'
question-specific strengths and weaknesses are independent. If rho=1, their
bias shocks coincide even when their average accuracy differs.

Ballots are independent conditional on these probabilities, NOT independent
within a group on a randomly drawn question: e.g. two adults’ correctness
covariance is Var(p_A) after marginalizing over question-specific p_A. Draw binomial counts instead of allocating every ballot.
Ties use fair random coins. Questions are i.i.d.; the 100-question example
is the first batch, not selected for favorable results. The reported estimates
pool all repeated batches. Confidence intervals quantify Monte Carlo noise
only, not uncertainty about real children's or adults' abilities.

The equal-sized comparison replaces some adult ballots with child ballots
to isolate diversity from electorate size. This is a modeling comparison,
not a proposal to disenfranchise adults. The separate expanded comparison
keeps every adult and adds children at the same target share.

A second, factorial study compares size alone, diversity alone, and both
together at equal individual competence. It defaults to a small mean edge
and a small question-level shock so sampling noise and shared bias are
both relevant. Two sensitivity cases test no shared shocks and the earlier
study's parameters, with average competence equalized. A third study holds
electorate size and shared-bias parameters fixed but reduces children's
average competence, and includes a half-adult-edge sensitivity case.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import json

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def probabilities(mu, sigma, shocks):
    return np.clip(mu + sigma * shocks, 0.0, 1.0)


def majority(rng, n_adults, n_children, p_adults, p_children):
    """Return correct vote counts, correct outcomes, and tie indicators."""
    a = rng.binomial(n_adults, p_adults)
    c = rng.binomial(n_children, p_children)
    votes = a + c
    n = n_adults + n_children
    ties = 2 * votes == n
    correct = (2 * votes > n) | (ties & (rng.random(votes.shape) < 0.5))
    return a, c, correct, ties


def se_from_batches(values):
    batch_means = values.mean(axis=1)
    return float(batch_means.std(ddof=1) / np.sqrt(len(batch_means)))


def summarize(label, n_adults, n_children, p_adults, p_children,
              results, baseline, rho, child_mean, kind):
    a, c, correct, ties = results
    probability = float(correct.mean())
    change = correct.astype(np.int8) - baseline.astype(np.int8)
    se = se_from_batches(correct)
    change_se = se_from_batches(change)
    active_child = n_children > 0
    return {
        "scenario": label, "comparison_type": kind,
        "adult_voters": n_adults, "child_voters": n_children,
        "total_voters": n_adults + n_children,
        "child_share": n_children / (n_adults + n_children),
        "adult_mean_accuracy": float(p_adults.mean()),
        "child_target_mean_accuracy": child_mean if active_child else None,
        "child_realized_mean_accuracy": float(p_children.mean()) if active_child else None,
        "group_bias_shock_correlation": rho if active_child else None,
        "realized_group_probability_correlation": (
            float(np.corrcoef(p_adults.ravel(), p_children.ravel())[0, 1])
            if active_child and np.ptp(p_adults) > 0 and np.ptp(p_children) > 0 else None),
        "probability_correct": probability,
        "mc_se": se,
        "mc_95_low": max(0.0, probability - 1.96 * se),
        "mc_95_high": min(1.0, probability + 1.96 * se),
        "change_percentage_points": 100 * float(change.mean()),
        "change_mc_95_low_pp": 100 * (float(change.mean()) - 1.96 * change_se),
        "change_mc_95_high_pp": 100 * (float(change.mean()) + 1.96 * change_se),
        "first_batch_correct": int(correct[0].sum()),
        "first_batch_ties": int(ties[0].sum()),
    }


def plot_results(args, p_adults, p_children, df, comparisons):
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.2, 5.9), gridspec_kw={"width_ratios": [1, 1.45]}
    )
    fig.suptitle("Epistemic diversity can improve collective decisions",
                 x=.08, y=.96, ha="left", fontsize=16, fontweight="semibold")
    fig.text(.08, .905,
             f"Illustration with {args.adults:,} voters in each electorate; only its composition changes.",
             fontsize=10, color="#444444")
    a, c = p_adults[0] * 100, p_children[0] * 100
    disagree = (a > 50) != (c > 50)
    left.scatter(a[~disagree], c[~disagree], s=33, color="#71838a", alpha=.72,
                 edgecolors="white", linewidths=.4, label="Same side of 50%")
    left.scatter(a[disagree], c[disagree], s=36, color="#137f75", alpha=.8,
                 edgecolors="white", linewidths=.4, label="Opposite sides of 50%")
    left.axvline(50, ls="--", color="#777777", lw=1)
    left.axhline(50, ls="--", color="#777777", lw=1)
    low = min(a.min(), c.min(), 50) - .6
    high = max(a.max(), c.max(), 50) + .6
    left.set(xlim=(low, high), ylim=(low, high), aspect="equal",
             xlabel="Adult chance of a correct vote (%)",
             ylabel="Child chance of a correct vote (%)")
    left.set_title(f"Question-specific accuracy\nFirst {args.questions} simulated questions",
                   loc="left", fontsize=11, pad=10)
    left.legend(loc="upper right", fontsize=8, frameon=False)

    styles = {
        "independent_equal": ("#294d85", "-", f"Independent biases: children avg. {args.adult_competence:.1%}"),
        "independent_child": ("#137f75", "-", f"Independent biases: children avg. {args.child_competence:.1%}"),
        "shared_child": ("#ab4445", "--", f"Shared biases: children avg. {args.child_competence:.1%}"),
        "independent_guess": ("#777777", ":", "Independent biases: children avg. 50.0%"),
    }
    for key, (color, line, label) in styles.items():
        sub = df[df.scenario == key].sort_values("child_share")
        right.plot(sub.child_share * 100, 100 * sub.probability_correct,
                   color=color, ls=line, lw=2.2, label=label)
    baseline = float(comparisons.iloc[0].probability_correct) * 100
    right.axhline(baseline, color="#333333", lw=1, ls=":", alpha=.85,
                  label=f"All adults: {baseline:.1f}%")
    target = comparisons[comparisons.scenario == "independent_child"].iloc[0]
    x, y = 100 * target.child_share, 100 * target.probability_correct
    right.scatter([x], [y], s=62, c="#137f75", edgecolors="white", linewidths=1, zorder=5)
    # Put the callout away from the adjacent scenario lines.
    right.annotate(f"{y:.1f}% at {x:.0f}% children",
                   xy=(x,y), xytext=(x+2 if x < 30 else x-2,y-1.8),
                   ha="left" if x < 30 else "right",
                   color="#0e6058", fontsize=9, fontweight="semibold",
                   bbox=dict(facecolor="white",edgecolor="none",pad=1.5,alpha=.96),
                   arrowprops=dict(arrowstyle="-", lw=.9, color="#137f75"))
    right.set_title("Majority accuracy at fixed electorate size", loc="left", fontsize=11, pad=10)
    right.set(xlim=(0, max(df.child_share) * 100),
              xlabel="Children as share of all voters (%)",
              ylabel="Correct majority decisions (%)")
    lo = min(100*df.probability_correct.min(), baseline)
    hi = max(100*df.probability_correct.max(), baseline)
    right.set_ylim(max(0, lo - 6), min(100, hi + 4))
    right.grid(axis="y", alpha=.19)
    right.legend(loc="lower left", fontsize=8.5, frameon=False)
    for ax in (left, right):
        ax.spines[["top","right"]].set_visible(False)
    fig.subplots_adjust(left=.08, right=.98, bottom=.23, top=.81, wspace=.32)
    fig.text(.08,.088,
             f"Adults average {args.adult_competence:.1%} accuracy; shared question shocks have SD {args.bias_sd*100:.1f} percentage points. "
             f"{args.replications:,} batches of {args.questions} questions.",
             fontsize=8.8, color="#444444")
    fig.text(.08,.052,
             "Votes share a group-level accuracy probability for each question; the independent-bias case draws those probabilities separately.",
             fontsize=8.8, color="#444444")
    fig.text(.08,.016,
             "Hypothetical binary decisions with a correct answer; not measured voting competence or a prediction of real elections.",
             fontsize=8.8, color="#444444")
    fig.savefig(ROOT / "figures" / "epistemic_diversity.png", dpi=200)
    plt.close(fig)


def size_diversity_experiment(n_adult, n_added, mean, sigma, shape, seed, case,
                              child_mean=None, include_fixed_shared=False):
    """Paired experiment: size and diversity, with optional lower child competence.

    Keep the child fraction approximately constant between the two mixed
    electorates (round to the nearest whole voter). Draw common question
    shocks and overlapping ballot cohorts in all four counterfactuals.
    """
    seed_sequence = seed if isinstance(seed,np.random.SeedSequence) else np.random.SeedSequence(seed)
    shocks_rng, ballot_rng = map(np.random.default_rng, seed_sequence.spawn(2))
    za, zc = shocks_rng.standard_normal(shape), shocks_rng.standard_normal(shape)
    child_mean = mean if child_mean is None else child_mean
    pa, pc = probabilities(mean, sigma, za), probabilities(child_mean, sigma, zc)
    p_shared = probabilities(child_mean, sigma, za)
    n_large = n_adult + n_added
    fixed_children = round(n_adult * n_added / n_large)
    if not 0 < fixed_children < n_adult:
        raise ValueError("Fixed-size mixed electorate must contain both groups.")

    # Share the same baseline adult ballots across counterfactuals.
    a_keep = ballot_rng.binomial(n_adult-fixed_children, pa)
    a_replaced = ballot_rng.binomial(fixed_children, pa)
    adult_total = a_keep+a_replaced
    # Preserve the original equal-competence tie coins across studies.
    # Otherwise binomial draws at different probabilities consume different
    # numbers of random variates, changing the baseline's tie breaking.
    equal_coin = None
    if child_mean != mean:
        tie_rng = deepcopy(ballot_rng)
        equal_pc = probabilities(mean, sigma, zc)
        tie_rng.binomial(fixed_children, equal_pc)
        tie_rng.binomial(n_added-fixed_children, equal_pc)
        tie_rng.binomial(n_added, pa)
        equal_coin = tie_rng.random(shape)
    # Share the first child cohort between fixed-size and expanded cases.
    diverse_first = ballot_rng.binomial(fixed_children, pc)
    diverse_remaining = ballot_rng.binomial(n_added-fixed_children, pc)
    diverse_total = diverse_first+diverse_remaining
    homogeneous_added = ballot_rng.binomial(n_added, p_shared)
    # Common fair coin for tied counterfactuals, to reduce Monte Carlo noise.
    coin = ballot_rng.random(shape)
    if equal_coin is not None:
        coin = equal_coin
    def outcome(votes, total):
        tied = 2*votes == total
        return (2*votes > total) | (tied & (coin < .5)), tied

    specifications = [
        ("baseline",n_adult,0,adult_total,0,None),
        ("size_only",n_adult,n_added,adult_total,homogeneous_added,1.0),
        ("diversity_only",n_adult-fixed_children,fixed_children,a_keep,diverse_first,0.0),
        ("size_and_diversity",n_adult,n_added,adult_total,diverse_total,0.0),
    ]
    if include_fixed_shared:
        # Select a subset of the added, shared-bias children. This makes the
        # equal-size, shared-bias control a nested counterpart of size_only.
        shared_first=ballot_rng.hypergeometric(homogeneous_added,
                                               n_added-homogeneous_added,fixed_children)
        specifications.append(("fixed_shared_children",n_adult-fixed_children,
                               fixed_children,a_keep,shared_first,1.0))
    baseline, _ = outcome(adult_total,n_adult)
    rows, outcomes = [], {}
    sample = pd.DataFrame({"question":np.arange(1,shape[1]+1),
                           "p_adult":pa[0],"p_independent_child":pc[0]})
    if include_fixed_shared:
        sample["p_shared_child"]=p_shared[0]
    for label,na,nc,ac,cc,rho in specifications:
        correct,ties = outcome(ac+cc,na+nc)
        outcomes[label]=correct
        group_probs=p_shared if rho==1.0 else pc
        row=summarize(label,na,nc,pa,group_probs,(ac,cc,correct,ties),
                      baseline,rho,child_mean,case)
        row.update({"target_individual_accuracy":mean,"question_bias_sd":sigma,
                    "simulated_questions":int(np.prod(shape))})
        rows.append(row)
        sample[label+"_adult_correct_ballots"]=ac[0]
        sample[label+"_child_correct_ballots"]=cc[0] if nc else 0
        sample[label+"_majority_correct"]=correct[0].astype(int)
    # Compare the effects in both orders rather than assume additivity.
    contrast_specs=[
        ("size_without_diversity","size_only","baseline"),
        ("diversity_at_fixed_size","diversity_only","baseline"),
        ("size_with_diversity","size_and_diversity","diversity_only"),
        ("diversity_in_large_electorate","size_and_diversity","size_only"),
        ("combined_vs_baseline","size_and_diversity","baseline"),
    ]
    if include_fixed_shared:
        contrast_specs.extend([
            ("lower_competence_without_diversity","fixed_shared_children","baseline"),
            ("size_at_constant_mixed_share_shared_bias","size_only","fixed_shared_children"),
            ("diversity_at_constant_mixed_share","diversity_only","fixed_shared_children"),
        ])
    contrasts=[]
    for label, after, before in contrast_specs:
        delta=outcomes[after].astype(np.int8)-outcomes[before].astype(np.int8)
        effect=100*float(delta.mean())
        se=100*se_from_batches(delta)
        contrasts.append({"comparison_type":case,"contrast":label,"change_pp":effect,
                          "mc_95_low_pp":effect-1.96*se,"mc_95_high_pp":effect+1.96*se})
    result_df=pd.DataFrame(rows)
    # Keep undefined probability correlations numeric (NaN) when bias is zero.
    result_df["realized_group_probability_correlation"]=result_df["realized_group_probability_correlation"].astype(float)
    return result_df,pd.DataFrame(contrasts),sample


def plot_size_diversity(df, args):
    """Two-by-two plot: slopes show the size effect; gaps show diversity."""
    fig, ax=plt.subplots(figsize=(9.4,5.9))
    fig.suptitle("Electorate size and epistemic diversity",
                 x=.12,y=.96,ha="left",fontsize=16,fontweight="semibold")
    fig.text(.12,.905,"Both groups have the same average individual competence.",
             color="#444444",fontsize=10)
    labels=[("baseline","size_only","#566b83","One epistemic profile"),
            ("diversity_only","size_and_diversity","#137f75","Independent group biases")]
    lookup=df.set_index("scenario")
    for small,large,color,label in labels:
        sub=lookup.loc[[small,large]]
        xs=sub.total_voters.to_numpy()
        ys=100*sub.probability_correct.to_numpy()
        err=np.array([ys-100*sub.mc_95_low.to_numpy(),
                      100*sub.mc_95_high.to_numpy()-ys])
        ax.errorbar(xs,ys,yerr=err,marker="o",markersize=7.5,capsize=3,
                    color=color,lw=2.4,label=label,zorder=3)
        for xx,yy in zip(xs,ys):
            dy=10 if small=="diversity_only" else -15
            ax.annotate(f"{yy:.2f}%",(xx,yy),xytext=(0,dy),
                        textcoords="offset points",ha="center",va="center",
                        color=color,weight="semibold",fontsize=10)
    fixed=lookup.loc["diversity_only"]
    expanded=lookup.loc["size_and_diversity"]
    n1,n2=int(fixed.total_voters),int(expanded.total_voters)
    width=n2-n1
    ax.set_xticks([n1,n2],[f"{n1:,} voters",f"{n2:,} voters"])
    ax.set_xlim(n1-.23*width,n2+.23*width)
    values=100*df.probability_correct
    ax.set_ylim(max(0,values.min()-1.5),min(100,values.max()+1.5))
    ax.set_ylabel("Correct majority decisions (%)")
    ax.grid(axis="y",alpha=.19)
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(loc="upper left",frameon=False,fontsize=9)
    fig.subplots_adjust(left=.12,right=.96,bottom=.24,top=.82)
    fig.text(.12,.135,
             f"Mixed at {n1:,}: {int(fixed.adult_voters):,} adults + {int(fixed.child_voters):,} children. "
             f"Both at {n2:,}: {int(expanded.adult_voters):,} adults + {int(expanded.child_voters):,} children.",
             fontsize=8.8,color="#444444")
    fig.text(.12,.091,
             f"Mean accuracy: {args.size_study_mean:.1%}; question-specific bias SD: {args.size_study_bias_sd*100:.1f} percentage points. "
             f"{args.size_study_replications:,} batches of {args.questions} questions.",
             fontsize=8.8,color="#444444")
    fig.text(.12,.047,"Error bars: Monte Carlo 95% intervals. Hypothetical model, not an estimate of real voters’ abilities.",
             fontsize=8.8,color="#444444")
    fig.savefig(ROOT/"figures"/"epistemic_size_diversity.png",dpi=200)
    plt.close(fig)


def run_size_study(args):
    shape=(args.size_study_replications,args.questions)
    n_added=args.size_study_children
    n_adult=args.size_study_adults
    # Independent stream avoids changing the existing diversity results.
    seeds=np.random.SeedSequence([args.seed, 501]).spawn(3)
    main, contrasts, sample=size_diversity_experiment(
        n_adult,n_added,args.size_study_mean,args.size_study_bias_sd,shape,seeds[0],"main")
    # Two transparent checks: no group shocks (diversity has no effect) and
    # the earlier diversity model's adult mean and shock size, with competence
    # equalized to isolate size and diversity.
    no_bias,no_bias_delta,_=size_diversity_experiment(
        n_adult,n_added,args.size_study_mean,0.0,shape,seeds[1],"no_group_bias")
    earlier,earlier_delta,_=size_diversity_experiment(
        n_adult,n_added,args.adult_competence,args.bias_sd,shape,seeds[2],"earlier_bias_parameters")
    pd.concat([main,no_bias,earlier],ignore_index=True).to_csv(
        ROOT/"data"/"epistemic_size_diversity_comparisons.csv",index=False)
    pd.concat([contrasts,no_bias_delta,earlier_delta],ignore_index=True).to_csv(
        ROOT/"data"/"epistemic_size_diversity_contrasts.csv",index=False)
    sample.to_csv(ROOT/"data"/"epistemic_size_diversity_example_questions.csv",index=False)
    summary={"parameters":{"adult_baseline":n_adult,"additional_children":n_added,
                           "equal_average_accuracy":args.size_study_mean,
                           "question_bias_sd":args.size_study_bias_sd,
                           "questions_per_batch":args.questions,
                           "replications":args.size_study_replications,
                           "seed":args.seed},
             "total_questions":int(np.prod(shape)),
             "comparisons":json.loads(main.to_json(orient="records")),
             "contrasts":json.loads(contrasts.to_json(orient="records"))}
    (ROOT/"data"/"epistemic_size_diversity_summary.json").write_text(
        json.dumps(summary,indent=2,allow_nan=False)+"\n")
    plot_size_diversity(main,args)
    print("\nSize and diversity study:")
    print(pd.concat([main,no_bias,earlier],ignore_index=True)[
        ["comparison_type","scenario","adult_voters","child_voters",
         "probability_correct","change_percentage_points"]].to_string(index=False))


def plot_lower_competence(df, args):
    """Four scenarios against the same all-adult benchmark."""
    lookup=df.set_index("scenario")
    labels=["baseline","size_only","diversity_only","size_and_diversity"]
    sub=lookup.loc[labels]
    values=100*sub.probability_correct.to_numpy()
    lo=100*sub.mc_95_low.to_numpy()
    hi=100*sub.mc_95_high.to_numpy()
    names=["Adult-only baseline","Size alone","Diversity alone","Size + diversity"]
    descriptions=[f"{int(row.adult_voters):,} adults" +
                  (f" + {int(row.child_voters):,} children" if row.child_voters else "")
                  for row in sub.itertuples()]
    colors=["#687680","#566b83","#137f75","#0b5e58"]
    fig, ax=plt.subplots(figsize=(9.4,5.6))
    fig.suptitle("Less competent children can improve collective accuracy",
                 x=.05,y=.96,ha="left",fontsize=14.3,fontweight="semibold")
    fig.text(.05,.90,
             f"Adults average {args.size_study_mean:.1%} correct; children average {args.size_study_child_mean:.1%} correct.",
             fontsize=10,color="#444444")
    positions=np.arange(len(labels))[::-1]
    base=values[0]
    ax.axvline(base,color="#999999",lw=1.1,ls="--",zorder=1)
    axis_left=min(lo)-1.0
    axis_right=max(hi)+1.15
    ax.set_xlim(max(0,axis_left),min(100,axis_right))
    for i,y in enumerate(positions):
        ax.hlines(y,min(base,values[i]),max(base,values[i]),color=colors[i],lw=3,alpha=.8)
        ax.errorbar(values[i],y,xerr=[[values[i]-lo[i]],[hi[i]-values[i]]],fmt="o",
                    color=colors[i],markersize=7,capsize=3,zorder=3)
        ax.annotate(f"{values[i]:.2f}%",(values[i],y),xytext=(9,0),
                    textcoords="offset points",va="center",ha="left",
                    fontsize=10,weight="semibold",color=colors[i])
    ax.set_yticks(positions,[f"{name}\n{description}" for name,description in zip(names,descriptions)])
    ax.tick_params(axis="y",length=0,pad=10)
    ax.set_ylim(-.55,3.55)
    ax.set_xlabel("Correct majority decisions (%)")
    ax.grid(axis="x",alpha=.18)
    ax.spines[["top","right","left"]].set_visible(False)
    fig.subplots_adjust(left=.33,right=.97,top=.80,bottom=.245)
    fig.text(.05,.153,
             "Size alone: identical question-specific bias shocks. Diversity: independent group shocks.",
             fontsize=8.7,color="#444444")
    fig.text(.05,.108,
             f"Question-specific bias SD: {args.size_study_bias_sd*100:.1f} pp; "
             f"{args.size_study_replications:,} batches of {args.questions} questions.",
             fontsize=8.7,color="#444444")
    fig.text(.05,.063,"Error bars quantify Monte Carlo uncertainty only. Hypothetical accuracy, not empirical voter estimates.",
             fontsize=8.7,color="#444444")
    fig.savefig(ROOT/"figures"/"epistemic_lower_competence.png",dpi=200)
    plt.close(fig)


def run_lower_competence_study(args):
    shape=(args.size_study_replications,args.questions)
    n_adult,n_added=args.size_study_adults,args.size_study_children
    # Reconstruct the equal-competence run's latent shocks and adult ballots.
    # This gives the two experiments the exact same adult-only baseline.
    seed=np.random.SeedSequence([args.seed,501]).spawn(3)[0]
    main,contrasts,sample=size_diversity_experiment(
        n_adult,n_added,args.size_study_mean,args.size_study_bias_sd,shape,seed,
        "lower_competence",child_mean=args.size_study_child_mean,include_fixed_shared=True)
    # Sensitivity: children have half the adult edge over 50%, using the same
    # question shocks and adult ballot draws again. No claims about actual
    # voter competence are made by either choice of hypothetical probabilities.
    half_mean=.5+(args.size_study_mean-.5)/2
    seed_half=np.random.SeedSequence([args.seed,501]).spawn(3)[0]
    half,half_contrasts,_=size_diversity_experiment(
        n_adult,n_added,args.size_study_mean,args.size_study_bias_sd,shape,seed_half,
        "half_adult_edge",child_mean=half_mean,include_fixed_shared=True)
    pd.concat([main,half],ignore_index=True).to_csv(
        ROOT/"data"/"epistemic_lower_competence_comparisons.csv",index=False)
    pd.concat([contrasts,half_contrasts],ignore_index=True).to_csv(
        ROOT/"data"/"epistemic_lower_competence_contrasts.csv",index=False)
    sample.to_csv(ROOT/"data"/"epistemic_lower_competence_example_questions.csv",index=False)
    summary={"parameters":{"adult_baseline":n_adult,"additional_children":n_added,
                           "adult_mean_accuracy":args.size_study_mean,
                           "child_mean_accuracy":args.size_study_child_mean,
                           "half_adult_edge_child_mean_accuracy":half_mean,
                           "question_bias_sd":args.size_study_bias_sd,
                           "questions_per_batch":args.questions,
                           "replications":args.size_study_replications,"seed":args.seed},
             "total_questions":int(np.prod(shape)),
             "comparisons":json.loads(main.to_json(orient="records")),
             "contrasts":json.loads(contrasts.to_json(orient="records")),
             "half_adult_edge":json.loads(half.to_json(orient="records"))}
    (ROOT/"data"/"epistemic_lower_competence_summary.json").write_text(
        json.dumps(summary,indent=2,allow_nan=False)+"\n")
    plot_lower_competence(main,args)
    print("\nLower-competence study:")
    print(pd.concat([main,half],ignore_index=True)[
        ["comparison_type","scenario","adult_voters","child_voters",
         "child_target_mean_accuracy","probability_correct",
         "change_percentage_points"]].to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adults", type=int, default=10_000, help="Adult-only and fixed total electorate size.")
    parser.add_argument("--adult-competence", type=float, default=.52)
    parser.add_argument("--child-competence", type=float, default=.515)
    parser.add_argument("--bias-sd", type=float, default=.025, help="Question-level standard deviation of group probabilities before clipping.")
    parser.add_argument("--questions", type=int, default=100, help="Questions per example or replicated batch.")
    parser.add_argument("--replications", type=int, default=2_000, help="Number of independent batches.")
    parser.add_argument("--child-share", type=float, default=.2, help="Share used in the primary fixed and expanded comparisons.")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--size-study-adults",type=int,default=10000)
    parser.add_argument("--size-study-children",type=int,default=2000)
    parser.add_argument("--size-study-mean",type=float,default=.505)
    parser.add_argument("--size-study-child-mean",type=float,default=.504,
                        help="Lower-competence case: children's average individual accuracy.")
    parser.add_argument("--size-study-bias-sd",type=float,default=.005)
    parser.add_argument("--size-study-replications",type=int,default=10000)
    parser.add_argument("--size-study-only",action="store_true",
                        help="Run just the equal- and lower-competence size-and-diversity studies.")
    args = parser.parse_args()
    if args.adults < 2 or args.questions < 1 or args.replications < 2:
        parser.error("Use at least 2 adult voters, 1 question and 2 batches.")
    if not all(0 <= v <= 1 for v in (args.adult_competence,args.child_competence)) or not 0 <= args.bias_sd <= .25:
        parser.error("Competence must be in [0,1]; bias SD must be in [0,.25].")
    if not 0 < args.child_share <= .5 or not 1 <= round(args.adults * args.child_share) < args.adults:
        parser.error("Target child share must be in (0,.5] and give at least one child and adult.")
    if args.size_study_adults < 2 or args.size_study_children < 1 or args.size_study_replications < 2:
        parser.error("Size study requires positive voter counts and at least two batches.")
    if not 0 <= args.size_study_child_mean <= args.size_study_mean <= 1 or not 0 <= args.size_study_bias_sd <= .25:
        parser.error("Size-study means must be in [0,1] (child <= adult) and bias SD in [0,.25].")
    if not 0 < round(args.size_study_adults * args.size_study_children / (args.size_study_adults+args.size_study_children)) < args.size_study_adults:
        parser.error("Size-study fixed-size comparison must have both adults and children.")
    (ROOT/"data").mkdir(exist_ok=True)
    (ROOT/"figures").mkdir(exist_ok=True)
    if args.size_study_only:
        run_size_study(args)
        run_lower_competence_study(args)
        return
    # Separate random stream for latent question shocks from ballot simulation.
    shocks_rng, vote_rng = map(np.random.default_rng, np.random.SeedSequence(args.seed).spawn(2))
    shape = (args.replications,args.questions)
    z_adult, z_child = shocks_rng.standard_normal(shape), shocks_rng.standard_normal(shape)
    p_adult = probabilities(args.adult_competence,args.bias_sd,z_adult)
    p_child = probabilities(args.child_competence,args.bias_sd,z_child)
    p_shared = probabilities(args.child_competence,args.bias_sd,z_adult)
    p_equal = probabilities(args.adult_competence,args.bias_sd,z_child)
    p_guess = probabilities(.5,args.bias_sd,z_child)

    n = args.adults
    baseline_result = majority(vote_rng,n,0,p_adult,p_child)
    baseline = baseline_result[2]
    base_row = summarize("adults_only",n,0,p_adult,p_child,baseline_result,baseline,None,None,"baseline")
    target_count = round(n * args.child_share)
    # Always include the exact target, as rounded to an integer number of voters.
    child_counts = sorted({0,target_count,*(round(n*x) for x in np.arange(.05,.51,.05))})
    cases = [
        ("independent_equal",p_equal,args.adult_competence,0.0),
        ("independent_child",p_child,args.child_competence,0.0),
        ("shared_child",p_shared,args.child_competence,1.0),
        ("independent_guess",p_guess,.5,0.0),
    ]
    rows, selected = [], {}
    question_data = pd.DataFrame({
        "question": np.arange(1,args.questions+1),
        "p_adult": p_adult[0],
        "p_child_independent": p_child[0],
        "p_child_shared": p_shared[0],
        "adults_only_correct_ballots": baseline_result[0][0],
        "adults_only_majority_correct": baseline[0].astype(int),
    })
    for label, p, mean, rho in cases:
        for children in child_counts:
            if children == 0:
                rows.append(dict(base_row,scenario=label,comparison_type="fixed_size"))
                continue
            result = majority(vote_rng,n-children,children,p_adult,p)
            row = summarize(label,n-children,children,p_adult,p,result,baseline,rho,mean,"fixed_size")
            rows.append(row)
            if children==target_count:
                selected[label] = row
                question_data[label+"_adult_correct_ballots"]=result[0][0]
                question_data[label+"_child_correct_ballots"]=result[1][0]
                question_data[label+"_majority_correct"]=result[2][0].astype(int)

    added = round(n * args.child_share / (1-args.child_share))
    expanded = majority(vote_rng,n,added,p_adult,p_child)
    expanded_row = summarize("expanded_independent_child",n,added,p_adult,p_child,expanded,baseline,0.0,args.child_competence,"expanded")
    question_data["expanded_adult_correct_ballots"]=expanded[0][0]
    question_data["expanded_child_correct_ballots"]=expanded[1][0]
    question_data["expanded_majority_correct"]=expanded[2][0].astype(int)
    comparisons = pd.DataFrame([base_row,selected["independent_child"],selected["shared_child"],
                                selected["independent_equal"],selected["independent_guess"],expanded_row])
    df = pd.DataFrame(rows)
    # Intermediate correlations show how the diversity advantage attenuates
    # when adult and child bias shocks are increasingly alike. Endpoints
    # reuse the primary comparisons rather than reseeding or resimulating.
    correlation_rows = []
    for rho in (0.0,.25,.5,.75,1.0):
        if rho == 0:
            row = selected["independent_child"]
        elif rho == 1:
            row = selected["shared_child"]
        else:
            p = probabilities(args.child_competence,args.bias_sd,
                              rho*z_adult + np.sqrt(1-rho**2)*z_child)
            result = majority(vote_rng,n-target_count,target_count,p_adult,p)
            row = summarize("correlation_sensitivity",n-target_count,target_count,p_adult,p,
                            result,baseline,rho,args.child_competence,"fixed_size")
        correlation_rows.append(row)
    (ROOT/"data").mkdir(exist_ok=True)
    (ROOT/"figures").mkdir(exist_ok=True)
    df.to_csv(ROOT/"data"/"epistemic_diversity_simulation.csv",index=False)
    pd.DataFrame(correlation_rows).to_csv(ROOT/"data"/"epistemic_diversity_correlation_sensitivity.csv",index=False)
    comparisons.to_csv(ROOT/"data"/"epistemic_diversity_comparisons.csv",index=False)
    question_data.to_csv(ROOT/"data"/"epistemic_diversity_example_questions.csv",index=False)
    summary = {
        "parameters": vars(args),
        "total_questions": int(np.prod(shape)),
        "first_batch_independent_probability_correlation": (
            float(np.corrcoef(p_adult[0],p_child[0])[0,1])
            if args.questions>1 and np.std(p_adult[0])>0 and np.std(p_child[0])>0 else None),
        "pooled_independent_probability_correlation": (
            float(np.corrcoef(p_adult.ravel(),p_child.ravel())[0,1])
            if args.bias_sd>0 else None),
        "adult_questions_below_guessing": float((p_adult < .5).mean()),
        "child_questions_below_guessing": float((p_child < .5).mean()),
        "questions_on_opposite_sides_of_guessing": float(((p_adult>.5)!=(p_child>.5)).mean()),
        "adult_within_group_marginal_correctness_correlation": (
            float(p_adult.var()/(p_adult.mean()*(1-p_adult.mean())))
            if 0 < p_adult.mean() < 1 else None),
        "child_within_group_marginal_correctness_correlation": (
            float(p_child.var()/(p_child.mean()*(1-p_child.mean())))
            if 0 < p_child.mean() < 1 else None),
        "comparisons": json.loads(comparisons.to_json(orient="records")),
    }
    (ROOT/"data"/"epistemic_diversity_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    plot_results(args,p_adult,p_child,df,comparisons)
    print(comparisons[["scenario","adult_voters","child_voters","probability_correct",
                      "change_percentage_points","change_mc_95_low_pp","change_mc_95_high_pp","first_batch_correct"]].to_string(index=False))
    run_size_study(args)
    run_lower_competence_study(args)


if __name__ == "__main__":
    main()
