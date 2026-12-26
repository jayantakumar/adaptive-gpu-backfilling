# Learning when to stop backfilling under a delay budget

Zeno Sama · 26 December 2026 · Fourth revision · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[Read online](https://jayantakumar.github.io/adaptive-gpu-backfilling/) · [PDF](paper.pdf) · [HTML for download](paper.html) · [LaTeX](paper.tex) · [Reproducibility](checks/README.md) · [Trace studies](trace-validation/README.md)

## Contents

- [Abstract](#abstract)
- [Introduction](#introduction)
- [Methods](#methods)
- [1  One protected start](#sec-model)
  - [1.1  Two opening times](#section-1-1)
  - [1.2  Interchangeable servers](#section-1-2)
  - [1.3  Work and harm on the same path](#section-1-3)
- [2  A stopping rule for known runtime laws](#section-2)
- [3  When does one-step pricing suffice?](#sec-local)
  - [3.1  A condition on the service laws](#section-3-1)
- [4  The cost of committing to a single price](#sec-gap)
- [5  Why the optimal launch set can split](#sec-example)
  - [5.1  Allocating risk](#section-5-1)
- [6  Which results follow from prior work?](#sec-prior)
  - [6.1  The single launch and the priced recursion](#section-6-1)
  - [6.2  An explicit finite-alphabet benchmark](#section-6-2)
  - [6.3  Learning with a shared input law](#section-6-3)
  - [6.4  Why counting value regions can fail](#section-6-4)
- [7  Learning from opening times and extra jobs](#sec-base)
  - [7.1  Algorithm 1. Estimate values, then certify a mixture](#section-7-1)
- [8  Uniform accuracy over elapsed time](#section-8)
  - [8.1  Controlling every shift, including a tie](#section-8-1)
- [9  Reusing the same observations at every stage](#section-9)
  - [9.1  The total variance along a stopped path](#section-9-1)
- [10  From a value estimate to a safe policy](#sec-validation)
  - [10.1  Finite tables with exact risk endpoints](#section-10-1)
  - [10.2  Why an error is paid only once](#section-10-2)
  - [10.3  Validation against the same budget](#section-10-3)
  - [10.4  An alternative that calibrates one ordered family](#sec-order)
- [11  Separating the two history costs](#sec-pairs)
  - [11.1  A uniform comparison over all policies](#section-11-1)
- [12  Two ways a rare event forces more data](#sec-lower)
- [13  Overlapping runtime distributions](#sec-known)
  - [13.1  Protocol](#section-13-1)
  - [13.2  Where planning matters](#section-13-2)
- [14  What a safety certificate costs in data](#sec-cal)
  - [14.1  Protocol and certificate](#section-14-1)
- [15  Planning and calibration on the same data](#section-15)
  - [15.1  A small-sample stress test of Algorithm 1](#section-15-1)
  - [15.2  Fresh comparisons at matched confidence](#section-15-2)
  - [15.3  Separate histories below the sufficient sizes](#section-15-3)
- [16  Application to GPU clusters](#sec-scope)
  - [16.1  Jobs that release several GPUs at once](#section-16-1)
  - [16.2  When the first two releases give the wrong answer](#section-16-2)
  - [16.3  What can be seen in Helios?](#section-16-3)
  - [16.4  Can we reconstruct repeated decisions?](#section-16-4)
  - [16.5  An independent check of placement](#section-16-5)
  - [16.6  What a field test would need](#section-16-6)
- [17  What the guarantee leaves open](#section-17)
  - [17.1  An idle timer changes the problem](#section-17-1)
  - [17.2  Conclusions](#section-17-2)
- [References](#references)

<a name="abstract"></a>

## Abstract

A parallel job is one server short. While it waits, the scheduler can give a free server to a sequence of smaller jobs. Each completion brings a fresh choice, but one probability limit $`\epsilon`$ governs the entire wait. How much history does the scheduler need to learn when to stop? We show that two random times describe the protected start, according to whether the free server is available or occupied. For bounded positive times and i.i.d. extra jobs independent of the openings, a polynomial-time learner meets the limit with high confidence while losing at most $`\eta`$ in normalized expected service against a scheduler that knows the laws. Up to logarithms, it needs $`1/(\epsilon\eta^2)`$ independent pairs of opening times and $`K/(\epsilon\eta^2)`$ independent durations of smaller jobs for a cap of $`K`$ launches. The first count is independent of $`K`$ even inside logarithms. Separate lower bounds match in a small-budget regime allowing short jobs. We illustrate the decision in GPU clusters and use historical records to test which assumptions can be checked.

<a name="introduction"></a>

## Introduction

A repair needs two technicians together. One is free. If she waits, the repair can begin when the first colleague returns. If she takes a short assignment, how much later might the repair start? Even a long assignment can be harmless. Two colleagues may return together and start the repair themselves.

A scheduler faces the same choice when a parallel job is one server short. It can recover otherwise idle time by running small jobs, a practice called *backfilling*. After each completion it must decide whether to run one more. We ask how to learn these decisions while limiting the probability of delaying a single protected start by more than $`\Delta`$. Even ten successive launches share one budget.

#### What to measure.

Record when the protected job could start with the spare server available, and when it could start without that server. Call these times $`A`$ and $`B`$. If a small job is running at $`A`$, delay exceeds $`\Delta`$ exactly when both its finish and $`B`$ lie beyond $`A+\Delta`$. For a job that needs two interchangeable servers these are the first two releases. A GPU job that needs two devices on one node can have quite different opening times.

#### What to learn.

Theorems 2–4 and Corollary 1 separate the data needed to learn the joint law of $`(A,B)`$ from the data needed to learn small-job durations. To see why this can work, fix a possible sequence of small jobs and imagine the protected job never becomes feasible. Each policy launches a prefix of that sequence. Extending the prefix can only increase service and the indicator of excessive delay. This order lets the learner use one sample of opening pairs for every launch decision.

#### What adaptation buys.

In the synthetic example of Figure 1, reacting to the first duration raises expected service from 59.44 to 84.34 seconds at a 1% limit on delays over a minute. The chance of *any* delay rises from 2.23% to 11.55%. A one-step rule also attains the optimum. We characterize when this works for every price and exhibit a family where changing the price once can beat any lottery over fixed prices and caps by a factor of order $`1/\epsilon`$.

<a name="figure-1"></a>

![The adaptive frontier rises more rapidly than the count frontier. The second launch is allowed at both short and long first durations.](figures/frontier.png)

**Figure 1.** An exact five-server example with two launches. Left, the optimal frontier and the best randomized count fixed in advance. At 1%, the one-step rule also attains the optimum. Right, the optimal second launch depends nonmonotonically on the first duration. Section [5](#sec-example) gives the calculation.

<a name="methods"></a>

## Methods

We use finite-horizon proofs, probability flow and paired simulations. A trace audit counts compatible configurations and tests whether repeated decisions can be reconstructed. Sections [13](#sec-known)–[16](#sec-scope) give protocols and checks.

#### Use of generative AI.

A human selected the application and research direction and requested adversarial reviews. AI agents formulated the model and results, developed the proofs, searched the literature, wrote and ran code, produced the figures and text, and simulated the reviews. Independent human verification and a production evaluation remain outstanding.

<a name="sec-model"></a>

## 1  One protected start

<a name="section-1-1"></a>

### 1.1  Two opening times

One server is available for optional work. Let $`A`$ be the first time the protected job could start if this server stayed free. Let $`B`$ be the first time it could start if this server were unavailable throughout. Assume $`a\le A\le B\le H`$ for constants $`0\lt a\lt H`$. At time $`t`$ the protected job is feasible exactly when $`t\ge A`$ if the spare is free and $`t\ge B`$ otherwise, regardless of its earlier use. Cleanup after an extra must leave no lingering constraint. The pair has joint law $`Q`$. The coordinates may be dependent and ties are allowed.

The scheduler may launch a small job, called an *extra*, at time zero and immediately upon each extra completion strictly before $`A`$. Declining ends the opportunity. At most $`K\ge1`$ extras can run, one at a time without interruption. Their durations $`U_i`$ are i.i.d. with law $`P`$ on $`[a,H]`$, independent of the opening pair. Each launch has a candidate available. Extras leave both opening times unchanged. The protected job starts as soon as feasible and wins ties.

Before $`A`$ the scheduler observes elapsed time, completed extra durations and the fact that $`A`$ has yet to occur. It may randomize independently. There are no other signals. The oracle knows the laws but observes the same history. A controller that observes partial releases or revisits a decision on a timer has a different information set.

<a name="section-1-2"></a>

### 1.2  Interchangeable servers

Let $`b=n-1\ge2`$ original jobs start at time zero on $`n`$ servers. Each occupies one server. A waiting job needs any two together. With the spare free, the first original completion suffices. With it occupied, two completions suffice. Thus $`A,B`$ are the first two order statistics, counting ties. In the *fresh-job model*, the original durations are i.i.d. with law $`F`$ on $`[a,H]`$, independent of the extras. Sampling one pair directly from this model costs $`b`$ original durations. We distinguish this cost from observing one pair in a running system.

<a name="figure-2"></a>

![Two timelines share the first release but differ in the second release.](figures/timing.png)

**Figure 2.** Two executions with $`A=100`$ and identical extra jobs. When $`B=115`$, the protected job starts after 15 seconds of additional waiting. When $`B=190`$, it waits 90 extra seconds. Both recover 100 seconds of service before $`A`$. Only the second breaches a 60-second allowance.

<a name="section-1-3"></a>

### 1.3  Work and harm on the same path

Write $`T`$ for the protected start, $`W`$ for time spent on extra jobs before $`A`$, and $`\Delta\ge0`$ for an allowed delay. Define

<a name="equation-1"></a>

```math
\begin{gathered} v(\pi)=\mathbb{E}_\pi W/H,\quad R(\pi)=\mathbb{P}\{T\gt A+\Delta\},\\ \mathrm{OPT}(c)=\sup_{\pi:R(\pi)\le c}v(\pi). \end{gathered}\tag{1}
```

Work includes partial service. Crediting service after $`A`$ could reward making the protected job wait. The risk in [(1)](#equation-1) averages over a fresh episode, including the policy's randomization. It is a single budget for the entire wait. It need not hold conditional on every history. It leaves delays of at most $`\Delta`$ unrestricted.

The known-law recursion and the learning upper bounds use the pair model. The hazard-rate example and the individual-runtime lower bounds use the fresh-job model. Section [16](#sec-scope) gives a placement example and a trace audit.

<a name="section-2"></a>

## 2  A stopping rule for known runtime laws

#### Virtual path.

Write $`S_j=\sum_{i=1}^j U_i`$ and $`S_0=0`$. Run the controller as if the opening had yet to occur. Its intended count $`N\le K`$ is a stopping time for the extras and its random seed. Fix a measurable action on every history, using the same extension across laws. Before $`A`$ the actual and virtual observations agree. Conversely, execute any such stopping time until $`A`$ and let any job already launched finish. Thus the virtual formulation covers every allowed policy.

The spare server works continuously up to $`\min(S_N,A)`$. If $`S_j\lt A\lt S_{j+1}`$ for $`j\lt N`$, then $`T=\min(S_{j+1},B)`$. Otherwise $`T=A`$. At most one interval contains $`A`$ strictly, so

<a name="equation-2"></a>

```math
\begin{aligned} W &=\min(S_N,A),\\ \mathbf{1}_{\{T\gt A+\Delta\}}&=\sum_{j\lt N}\mathbf{1}_{\{S_j\lt A,\ S_{j+1}\gt A+\Delta,\ B\gt A+\Delta\}} . \end{aligned}\tag{2}
```

Testing $`S_N\gt A+\Delta`$ alone would count virtual jobs that never ran. For a new extra $`U`$ of law $`P`$, set $`Pf(t+\cdot)=\mathbb{E} f(t+U)`$ and define

<a name="equation-3"></a>

```math
\begin{aligned} g(t)&=\mathbb{E}\min(t,A)/H,\\ p(t)&=\mathbb{P}\{t\lt A,\ t+U\gt A+\Delta,\ B\gt A+\Delta\}. \end{aligned}\tag{3}
```

Conditioning on the virtual past gives

```math
v=\mathbb{E} g(S_N),\qquad R=\mathbb{E}\sum_{j\lt N}p(S_j).
```

These quantities already account for survival. A second survival factor would bias both.

<a name="theorem-1"></a>

#### Theorem 1. Known laws.

At price $`\lambda\ge0`$ let $`V_0^\lambda=g`$ and

<a name="equation-4"></a>

```math
V_k^\lambda(t)=\max\{g(t),\ PV_{k-1}^\lambda(t+\cdot)-\lambda p(t)\}.\tag{4}
```

For $`0\lt c\le1`$ the optimum equals $`\min_{0\le\lambda\le1/c}\{V_K^\lambda(0)+\lambda c\}`$. At a minimizing price it suffices to mix two deterministic policies once at the start. Both maximize [(4)](#equation-4). One stops at every tie and the other continues at every tie before $`H`$.

#### Proof.

Induction gives $`V_K^\lambda(0)=\sup_\pi(v-\lambda R)`$. Stopping at $`t\ge H`$ is harmless. For any virtual starting state the expected charge before multiplying by price is at most one by [(2)](#equation-2). Thus each value is convex, nonincreasing and 1-Lipschitz in price. The dual objective upper-bounds $`\mathrm{OPT}(c)`$, has value at most one at zero and exceeds one beyond $`1/c`$.

At each state the right price derivative is minus the risk under the stop-at-ties policy. Its left derivative at positive prices is minus the risk under the continue-at-ties policy. Indeed both derivatives start at zero for $`k=0`$. Bounded difference quotients permit differentiation through $`P`$. On continuation the risk adds $`p(t)`$, while stopping costs zero. At equality the continuation value is nonincreasing in price, so the right derivative takes the stopping branch and the left takes continuation.

At a positive minimizer the two risks therefore bracket $`c`$. Randomize to attain $`c`$, or choose either policy if both attain it. At zero the right derivative gives a feasible strict rule. In both cases the policy attains the upper bound.

□

For $`c=0`$, permit continuation only where $`p(t)=0`$. Nonnegativity of each summand makes this restriction necessary almost surely and sufficient. Randomized constrained stopping is classical &#91;[1](#bib-b1)&#93;. Here the reduction identifies the charges and the two tie rules.

<a name="sec-local"></a>

## 3  When does one-step pricing suffice?

Use seconds here and in the next two sections. The unconditional work increment from one launch is

```math
r(t)=\mathbb{E}\min(U,(A-t)_+)=H(Pg(t+\cdot)-g(t)).
```

Let $`\lambda`$ now be a price in seconds per unit risk. A *local* rule accepts if $`r(t)-\lambda p(t)\gt 0`$. Its weak version accepts ties at live states. Write

```math
c(t)=\frac{p(t)}{r(t)}\quad\text{when }r(t)\gt 0,\qquad c(t)=+\infty\quad\text{otherwise}.
```

A zero-work state and all its successors are dead. Define the incremental optimal value $`D_k`$ relative to stopping now, in seconds. From [(4)](#equation-4) it satisfies

```math
D_0(t)=0,\qquad D_k(t)=[r(t)-\lambda p(t)+P D_{k-1}(t+\cdot)]_+.
```

The final term is the value of retaining an option to launch again. This is the quantity omitted by a local rule.

<a name="proposition-1"></a>

#### Proposition 1. A same-price characterization.

For $`K\ge2`$, the strict local rule optimizes every priced virtual subproblem, for all $`t\ge0`$, $`1\le k\le K`$ and $`\lambda\ge0`$, if and only if

<a name="equation-5"></a>

```math
\mathbb{P}\{c(t+U)\ge c(t)\}=1\qquad\text{for each fixed }t\ge0 .\tag{5}
```

Under this condition the two local tie rules suffice for every positive budget.

#### Proof.

If a live state has nonpositive immediate gain, [(5)](#equation-5) makes every later gain nonpositive almost surely. Iterate by conditioning on the current state and using independence of the next duration. Thus rejecting is optimal there. A positive immediate gain makes accepting strictly better. Equality leaves zero future value and permits either tie convention. This is the monotone one-stage stopping argument &#91;[13](#bib-b13)&#93; with the two tie rules of Theorem 1.

Conversely, a drop with positive probability at $`t`$ implies $`r(t),p(t)\gt 0`$. At $`\lambda_0=r(t)/p(t)`$ the current launch breaks even but

```math
\mathbb{E} [r(t+U)-\lambda_0 p(t+U)]_+\gt 0 .
```

Continuity in the price gives a slightly higher price with a strictly negative immediate gain and a strictly positive two-step gain. Local stops too early. This proves the equivalence. A drop at one state alone says little about retuning a price from time zero.

□

<a name="section-3-1"></a>

### 3.1  A condition on the service laws

In the fresh-job model at $`\Delta=0`$, let originals be absolutely continuous with increasing hazard $`h_F=f/\bar F`$ and let the extra survival $`\bar G`$ be log-concave. For live $`t`$, integrating the unique first release in [(3)](#equation-3) gives

```math
c(t)=b\,\mathbb{E}_{\mu_t} h_F(x),\qquad \mu_t(dx)\ \propto\ \mathbf{1}_{\{x\gt t\}}\bar F(x)^b\bar G(x-t)\,dx .
```

For $`s\gt t`$, $`\bar G(x-s)/\bar G(x-t)`$ increases weakly on the common support by log-concavity. Both support endpoints move weakly right. The two normalized densities therefore cross at most once from lower to higher, so the expectation of an increasing hazard rises. This proves [(5)](#equation-5). For positive allowances a bounded law can have $`p(t)=0`$ near its endpoint despite positive work. This sufficient condition is specific to zero allowance.

<a name="sec-gap"></a>

## 4  The cost of committing to a single price

A stronger baseline can pick an arbitrary price and a cap from zero to $`K`$ jointly at random before the episode. It uses the chosen local rule until stopping or reaching its cap. This includes all randomized counts via price zero. Denote its best feasible expected work in seconds by $`L(\epsilon)`$.

<a name="proposition-2"></a>

#### Proposition 2. Separation.

For $`0\lt \epsilon\le1`$,

$`H\mathrm{OPT}(\epsilon)\le L(\epsilon)/\epsilon`$.

There are absolutely continuous examples with $`b=2`$, $`K=m^2`$ and $`\epsilon=\Theta(1/m)`$ where $`H\mathrm{OPT}(\epsilon)/L(\epsilon)=\Theta(m)`$. A local rule that changes price once already attains this order of improvement.

#### Proof.

Filling to $`K`$ maximizes work pathwise. Doing so with probability $`\epsilon`$ and stopping otherwise gives the universal bound.

For integer $`m\ge3`$ take $`\Delta=.5`$, $`H=2K+.02`$ and $`U=1+.4D+Z`$, where $`D`$ is a Bernoulli mark with probability $`1/m`$ and $`Z`$ is independently uniform on $`[0,.01/K]`$. Each extra draws fresh variables. At the next decision the completed duration reveals its mark. Each original independently chooses a row below, then a uniform duration in the specified interval.

| Band | Interval (seconds) | Mass per interval |
| --- | --- | --- |
| Early | $`[.20,.22]`$ | $`a_0=1/(8m)`$ |
| Middle | $`[j+.20,j+.22]`$, $`m\le j\lt 2m`$ | $`q=1/(64m)`$ |
| Terminal | $`[2K,2K+.02]`$ | $`Q=1-a_0-mq\gt .94`$ |



The first launch costs $`p_0=2a_0(1-a_0)`$ in risk. Set $`\epsilon=p_0+2q`$. A later launch can threaten at most one middle band since its dangerous interval $`(t,t+U-\Delta)`$ has length below $`.98`$. The early band is past and no launch reaches the terminal band. Hence $`p(t)\le2q`$ and $`r(t)\ge Q^2`$ at every later reachable start, the latter by considering two terminal originals. Since $`2q/Q^2\lt p_0/1.41\le p_0/r(0)`$, any fixed price accepting the first launch accepts every later one up to the cap.

#### Upper bound on the baseline.

Every count of at least $`2m`$ incurs risk at least $`2mqQ/16`$. Indeed, with probability $`(1-1/m)^{2m}\ge1/16`$ there are no marks in the first $`2m`$ draws. With one middle and one terminal original this causes a violation, since $`S_j\le j+.01`$ and $`S_{j+1}\ge j+1`$. Feasibility bounds the weight on such counts by $`16\epsilon/(2mqQ)`$. Therefore $`L(\epsilon)\le1.41[2m+16\epsilon K/(2mqQ)]=O(m)`$.

#### One price change suffices.

Launch once unconditionally. Thereafter use the strict local rule with price $`\lambda=5m/(12q)`$ until the cap. Fix the virtual durations. Each elapsed time belongs to $`.2\mathbb Z+[0,.01]`$. Suppose an accepted step from $`t`$ to $`s`$ could threaten middle band $`j`$, so $`t\lt j+.22`$ and $`s\gt j+.70`$.

If $`s\ge j+1.20`$, then $`t\ge j-.21`$. The grid implies $`t\in[j-.20,j+.21]`$. At least half the band lies after $`t`$, and even the shortest possible extra finishes after $`j+.72`$. With the other original terminal this gives $`p(t)\ge qQ`$. But $`\lambda qQ\ge5\cdot3\cdot.94/12\gt 1.17`$ while $`r(t)\le\mathbb{E} U\lt 1.135`$, contradicting acceptance. Thus $`s`$ lies in $`[j+.80,j+.81]`$ or $`[j+1,j+1.01]`$. If $`j+1`$ is a middle band, the next start has $`p(s)\ge2qQ`$ and is rejected. Otherwise all middle bands are past. Only one accepted step after the first can threaten any band. Conditional on this virtual path its additional risk is at most $`2q`$, proving feasibility.

With probability $`(1-1/m)^{2m-1}\ge1/16`$ there is one mark in the first $`m`$ draws and none in the next $`m`$. Through draw $`m-1`$ virtual completions precede the middle bands. From draw $`m`$ through $`2m`$ they lie in $`[j+.40,j+.41]`$ at draw $`j`$. At each start after the first on this path, an unmarked next duration cannot violate. Only a mark can threaten a band, so $`p(t)\le2q/m`$ and $`\lambda p(t)\le5/6\lt Q^2\le r(t)`$. After $`2m`$ no middle band remains. The rule fills to $`K`$. Accounting for the probability of two terminal originals as well, the expected contribution is at least $`KQ^2/16`$.

□

The gap concerns the restriction to one fixed price. Both prices above can be set before any durations are observed. No continuation values are needed on this family. The diverging ratio requires a growing cap, narrowing bands and shrinking budget.

<a name="sec-example"></a>

## 5  Why the optimal launch set can split

Consider $`b=4`$, $`K=2`$ and $`\Delta=60`$ seconds. Draw independently and uniformly within each chosen band. Originals use $`[99,101]`$ with probability .10 and $`[189,191]`$ otherwise. Extras use $`[24,26]`$, $`[84,86]`$ and $`[169,171]`$ with probabilities $`w=.49`$, $`w=.49`$ and $`h=.02`$.

Let $`J`$ count early originals. Then $`J\sim\mathrm{Bin}(4,.1)`$, $`l=\mathbb{P}(J=0)=.6561`$, and $`c_1=\mathbb{P}(J=1)=.2916`$. A long delay requires $`J=1`$. The mean minimum of $`j`$ uniforms on $`[z,z+2]`$ is $`z+2/(j+1)`$, so

```math
\begin{aligned} e_0&=\mathbb{E}[A\mathbf{1}_{\{J\gt 0\}}]\\ &=\sum_{j=1}^4\mathbb{P}(J=j)\left(99+\frac{2}{j+1}\right)=34.37194,\\ \mathbb{E} A&=e_0+189.4l. \end{aligned}
```

Launching once earns $`110w+h(170l+e_0)=56.8181788`$ with risk $`P_0=c_1h=.005832`$. After virtual duration $`t`$ a second launch adds $`r(t)=\mathbb{E}\min(U,(A-t)_+)`$ and $`p(t)`$.

| Duration $`t`$ | Extra work $`r(t)`$ | Added risk $`p(t)`$ |
| --- | --- | --- |
| $`[24,26]`$ | $`55.0672972-.188511(t-24)`$ | $`.005832`$ |
| $`[84,86]`$ | $`42.2311888-.357022(t-84)`$ | $`.148716`$ |
| $`[169,171]`$ | $`.6561(189.4-t)`$ | $`0`$ |



The first row averages $`25`$, $`e_0-(1-l)t+85l`$ and $`\mathbb{E} A-t`$. For the middle row replace $`25`$ by $`e_0-(1-l)t+25l`$. For the longest row only $`J=0`$ reaches the decision. On $`J=1`$ only a longest second job violates after a short first. Either longer band violates after a middle first.

<a name="section-5-1"></a>

### 5.1  Allocating risk

Bundle launch one with the free longest continuation for $`B_0=56.8181788+hl(189.4-170)=57.0727456`$ at risk $`P_0`$. The potential draw $`U_1`$ is independent of launch one, so $`z(t)=\mathbb{P}(N\ge2\mid U_1=t)\le q`$, where $`q`$ is the first launch probability. Relax $`z\le q`$ to $`z\le1`$. Descending work per unit risk solves the relaxation by maximizing net gain at the cutoff price.

The base ratio $`B_0/P_0\approx9786.14`$ exceeds all short ratios (9377 to 9443), followed by middle ratios below 284. Ratios decrease within bands. Filling the base first respects $`z\le q`$. At 1% take all shorts and the leftmost fraction

```math
f=\frac{.01-.005832-.00285768}{.07287084}=.0179814\ldots
```

of the middle band. Integrating the affine rows gives $`B_0+w r(25)+wf r(84+f)=84.33539`$ seconds. A single elapsed cutoff misses the last band and sacrifices only .25457 seconds. A reached middle state selected for launch carries 14.8716% conditional violation risk despite the 1% episode budget.

The count frontier joins three points in risk and work,

```math
(0,0),\quad (.005832,56.81818),\quad (.08156052,104.48169),
```

yielding $`59.44152`$ seconds. The chance of any delay rises from 2.23% to 11.55%.

#### Local attains the optimum.

Launch one alone has ratio $`56.8181788/P_0\gt 9742`$. Price 9500 buys just the bundle. Mix with stop at smaller budgets, then lower the price to admit both bands in order. Retuning succeeds despite a ratio drop on the longest branch.

<a name="sec-prior"></a>

## 6  Which results follow from prior work?

Our focus is exact feasibility and separate sample costs without dependence on the number of distinct service times.

<a name="section-6-1"></a>

### 6.1  The single launch and the priced recursion

Nissimov and Feitelson &#91;[2](#bib-b2), p. 107&#93; estimate how likely a candidate is to postpone the first job. In their release-count criterion set $`c_q=1`$ and $`c=2`$. For positive runtimes at time zero the event is $`A\lt U,\ B\gt A`$, precisely [(3)](#equation-3) with $`\Delta=0`$. The issue here is how to spend one probability budget over an adaptive sequence of launches. Estimated walltime overruns &#91;[3](#bib-b3)&#93; can occur even when another server becomes free in time. The steady-state frontier of Wang and Grosof &#91;[4](#bib-b4)&#93; instead relates throughput and mean response under an ongoing stream of large jobs.

Once [(2)](#equation-2) is available, Theorem 1 is an application of randomized constrained stopping &#91;[1](#bib-b1)&#93;. Even the existence of a two-policy mixture follows from &#91;[5](#bib-b5), Theorem 2&#93;. Add the remaining horizon to the state, charge $`1-g`$ on termination and $`p`$ on continuation, and absorb on stopping. The former is continuous and the latter lower semicontinuous by Fatou's lemma for open-interval indicators. The transition is weakly continuous and the finite horizon bounds occupation mass. The direct proof specifies the two policies and handles atoms.

<a name="section-6-2"></a>

### 6.2  An explicit finite-alphabet benchmark

Suppose each class has at most $`s_X,s_U`$ possible durations, respectively. By &#91;[7](#bib-b7), Lemma 6&#93;, empirical marginal laws have squared Hellinger errors of order $`s_i/m_i`$ up to logarithms with high probability. For independent potential outcomes over a whole episode, tensorization yields

```math
d_{\rm Hel}^2(\mathcal P,\widehat{\mathcal P}) \ \le\ b\,d_{\rm Hel}^2(F,\widehat F)+K\,d_{\rm Hel}^2(G,\widehat G) \ =\ \widetilde O\!\left(\frac{bs_X}{m_X}+\frac{Ks_U}{m_U}\right).
```

Here $`F,G`$ are the original and extra laws. Include an identical independent policy seed in both measures. The reverse triangle inequality for square-root densities restricted to any event bounds the difference of square roots of its probabilities by a constant times $`d_{\rm Hel}`$. Thus distance at most a small constant times $`\eta\sqrt\epsilon`$ gives uniform risk errors $`O(\eta\epsilon)`$ near the budget. Bounded work is controlled by total variation. Tightening the empirical budget and mixing the comparator with stopping as in Section [11](#sec-pairs) gives the sample powers on fixed alphabets. These observations are a consequence of &#91;[7](#bib-b7)&#93;. With continuous laws the empirical measure is singular and this argument fails.

<a name="section-6-3"></a>

### 6.3  Learning with a shared input law

The continuation transition has known drift $`t`$ and an additive disturbance $`U`$. Alharbi et al. &#91;[17](#bib-b17)&#93; exploit precisely this type of shared disturbance for online Q-learning in finite episodic models. Their known-drift result bounds regret. Here the time state can be continuous and the output must satisfy a population constraint. Shared exogenous observations already appear in &#91;[14](#bib-b14), Theorem 5&#93;, whose online regret bound involves effective rank. Distinct service times can lead to distinct states after launch one. Pla et al. &#91;[15](#bib-b15), Theorem 1&#93; obtain context-count independent rates up to logs for discounted tabular control with contexts revealed before acting. The next runtime here is hidden until after launch. Vaswani et al. &#91;[16](#bib-b16)&#93; study strict feasibility in discounted constrained models. Here we use an uncountable time state and a rare binary charge. Its small mean saves one power of inverse risk in concentration.

Trajectory reuse &#91;[6](#bib-b6)&#93; and risk calibration &#91;[12](#bib-b12)&#93; motivate the finite menus in Section [14](#sec-cal). At $`K=2`$ an unrestricted policy can choose any measurable set of first durations for continuation.

<a name="section-6-4"></a>

### 6.4  Why counting value regions can fail

Harada et al. &#91;[8](#bib-b8), Assumption 3.1 and Theorem 3.2&#93; control regret using the smaller of support size and the number of intervals needed for superlevel sets of continuation values. Their scheduling example uses known deadlines. A disconnected action region alone says little about the value. The following example addresses the value directly.

Set $`H=1`$, $`b=K=2`$. Choose $`n\ge3`$ points $`x_i`$ in $`I=(.35,.35+1/(20n))`$. Each original equals 1 with probability $`1/2`$ and otherwise is uniform on the $`n`$ points. Let $`U`$ equal $`.50`$ with probability $`1/2`$ and otherwise be uniform on $`[.29,.41]`$. Take $`\Delta=.50-d`$ with $`0\lt d\lt .01`$ small enough that the intervals $`(x_i-d,x_i)`$ are disjoint with positive gaps inside $`I`$.

At first duration $`t\in I`$, the first launch has no violation. For a second launch write $`G(t)=\mathbb{E}\min(t+U,A)`$. Only two late originals give dependence on $`t`$, so $`G(t)=C+(t+\mathbb{E} U)/4`$ for a constant $`C`$. A violation requires precisely one early original and $`U=.50`$. At price one,

```math
V_1^1(t)=G(t)-\frac{1}{4n}\mathbf{1}_{\{t\in\bigcup_i(x_i-d,x_i)\}} .
```

Indeed $`G(t)-g(t)\ge\mathbb{E} U/4\gt .10\gt 1/(4n)`$, so continuation always wins. Since $`G`$ varies by at most $`1/(80n)`$ here, one superlevel set has at least $`n`$ components. This occurs even for singleton sets of candidate laws.

Consider also the decomposition in &#91;[8](#bib-b8), Theorem 3.7&#93; for the natural tree revealing extras first and the originals at termination. Normalize the leaf payoff to $`(W+1-\mathbf{1}_{\rm harm})/2`$, where harm means a violation. On the two-launch leaf with second duration $`.30`$ and originals $`(x_i,1)`$ the payoff is constant in $`t\in I`$. A nonincreasing residual forces the common immediate term for the first duration to be nondecreasing there. With second duration $`.50`$ and the same originals the payoff jumps up by $`1/2`$ at $`x_i`$, so that term must rise by at least $`1/2`$ across each of $`n`$ disjoint intervals. This contradicts its range $`[0,1]`$. The obstruction concerns this encoding. It leaves open other reductions. Harada et al. &#91;[8](#bib-b8), p. 34&#93; also discuss an earlier variation argument. Lemma 1 uses variation to cover shifts of the true values, then controls their empirical variances.

<a name="sec-base"></a>

## 7  Learning from opening times and extra jobs

Use the law $`Q`$ of the ordered openings $`a\le A\le B\le H`$, independent of the extra law $`P`$. A paired observation costs $`b`$ original durations in the fresh-job model. All historical observations are complete, independent across draws, and independent of deployment.

<a name="theorem-2"></a>

#### Theorem 2. Learning at a fixed risk budget.

Let $`0\lt \epsilon,\eta,\delta\lt 1`$. For any $`Q,P`$ as above, including atoms, the algorithm below returns a randomized policy $`\widehat\pi`$ satisfying

<a name="equation-6"></a>

```math
\mathbb{P}_{\rm data}\!\left\{ R(\widehat\pi)\le\epsilon,\quad v(\widehat\pi)\ge\mathrm{OPT}(\epsilon)-\eta\right\}\ge1-\delta.\tag{6}
```

It uses $`m+\ell`$ opening pairs and $`m+K\ell`$ extra observations, where sufficient choices satisfy

$`m=\widetilde O(K/(\epsilon\eta^2))`$ and $`\ell=\widetilde O(1/(\epsilon\eta^2))`$. Logarithms in $`K,1/\epsilon,1/\eta,1/\delta`$ are suppressed. The computation uses polynomially many real operations (including logs) and comparisons in the sample sizes, $`K`$ and the inverse tolerances.

The probability in [(6)](#equation-6) is over fitting and validation data and any independent learner randomness. Inside the braces, risk and reward are population quantities for an independent episode, averaged over the policy's randomization. The comparator has the same budget. Section [11](#sec-pairs) reduces the number of original samples by generating pairs from an estimated joint law.

<a name="section-7-1"></a>

### 7.1  Algorithm 1. Estimate values, then certify a mixture

Set $`\beta=\eta/16`$, $`L=4/\epsilon`$ and take $`M=1+\lceil8L/\eta\rceil`$ equally spaced prices in $`[0,L]`$, including both endpoints. Use $`m`$ independent tuples $`(A,B,U)`$, each formed from one ordered pair and one extra. Write $`\widehat g,\widehat p,\widehat{P}`$ for the corresponding empirical functions and extra law. Use the same tuples at every stage and price.

1. **Fit.** For each price, run [(4)](#equation-4) with empirical inputs. Store compressed step tables $`W_k`$ for the values and $`g_h`$ for the stopping reward as specified in Section [10](#sec-validation).

2. **Decide.** The candidate for a price continues exactly when $`k\gt 0`$, $`t\lt H`$ and $`W_k(t)-g_h(t)\gt 2\beta`$. Otherwise it stops. Include the never-launch policy.

3. **Validate.** Use a separate set of $`\ell`$ independent complete episodes. Evaluate each candidate on the same episodes via [(2)](#equation-2). Maximize empirical work over mixtures with empirical risk at most $`(1-\eta/8)\epsilon`$. Draw the selected component once per deployment episode.

#### Sufficient sizes.

Use natural logarithms and define

```math
D=3+K(1+2L),\quad z=\log\!\frac{100M(K+1)(3+2mD)}{\delta},\quad d=z/m .
```

Choose the first power of two $`m`$ satisfying the first inequality below, and round $`\ell`$ up.

<a name="equation-7"></a>

```math
KLd\le\beta^2/16384,\qquad \ell\ge \frac{4096}{\epsilon\eta^2}\log\!\frac{8(M+1)}{\delta}.\tag{7}
```

These conservative constants make the proof explicit. They are too large to serve as deployment recommendations. The logarithmic dependence on $`m`$ inside $`z`$ gives the rates above by doubling.

<a name="section-8"></a>

## 8  Uniform accuracy over elapsed time

A naive argument might estimate every policy or spend fresh samples at each launch. Instead, we control one-step averages of the *true* optimal values in [(4)](#equation-4) for all elapsed times. These functions are deterministic under the population laws. They can oscillate, but their total variation is bounded.

<a name="lemma-1"></a>

#### Lemma 1.

With probability at least $`1-\delta/2`$ the following inequalities hold simultaneously for every $`t\ge0`$, grid price and $`0\le k\le K`$. The empirical variance uses divisor $`m`$.

<a name="equation-8"></a>

```math
\begin{aligned} |\widehat g(t)-g(t)| &\le 3\sqrt d,\\ |\widehat p(t)-p(t)| &\le 5\sqrt{d\widehat p(t)}+20d,\\ |(\widehat{P}-P)V_k^\lambda(t+\cdot)| &\le 5\sqrt{d\,\operatorname{Var}_{\widehat{P}}(V_k^\lambda(t+U))}+20d . \end{aligned}\tag{8}
```

#### Proof.

For a fixed tuple function $`f\in[0,1]`$ let $`\sigma^2,\widehat\sigma^2`$ be its population and empirical variances and $`e_f`$ its absolute sample mean error. Bernstein's inequality applied to $`f`$ and to $`(f-\mathbb{E} f)^2`$ gives, except on an event of probability $`3e^{-z}`$,

```math
e_f\le\sqrt{2d\sigma^2}+d,\qquad \widehat\sigma^2+e_f^2\ge \sigma^2-\sqrt{2d\sigma^2}-d\ge\sigma^2/2-2d.
```

The squared variable has variance at most $`\sigma^2`$. Since $`d\le1/16`$ and $`e_f^2\le4d\sigma^2+2d^2`$, we get $`\sigma^2\le4\widehat\sigma^2+9d`$ and $`e_f\le3\sqrt{d\widehat\sigma^2}+6d`$.

<a name="section-8-1"></a>

### 8.1  Controlling every shift, including a tie

The sample indicator defining $`p(t)`$ is membership of $`t`$ in $`(A+\Delta-U,A)`$ when $`B\gt A+\Delta`$, with reversed intervals empty. Test zero directly when the left endpoint is negative. Let $`\mu_p`$ count its endpoints in expectation on the nonnegative axis. Its mass is at most two. Let $`\mu_g`$ be Lebesgue measure on $`[0,H]`$ divided by $`H`$. For fixed price define measures on the nonnegative axis by

```math
\mu_0=\mu_g,\qquad \mu_k(E)=\mu_g(E)+\lambda\mu_p(E)+\mathbb{E}_U\mu_{k-1}(E+U).
```

Their mass is at most $`1+k(1+2\lambda)\le D`$. By induction in [(4)](#equation-4),

$`|V_k^\lambda(x)-V_k^\lambda(y)|\le\mu_k([x,y])`$ for $`x\le y`$. This follows by bounding changes in each branch of the maximum. All values lie in $`[0,1]`$.

Partition $`[0,H]`$ by isolating as singleton cells the endpoints and every distinct lower quantile at positive multiples of $`1/m`$ up to the mass of $`\nu(E)=\mathbb{E}_U\mu_k(E+U)`$ on this interval. Each remaining open cell $`I`$ has mass at most $`1/m`$. There are at most $`3+2mD`$ cells. The oscillation of $`V_k^\lambda(t+U)`$ on $`I`$ is bounded by $`C=\min(1,\mu_k(I+U))`$. For the risk indicator do the same with $`\mu_p`$, taking $`C`$ to indicate an endpoint in $`I`$. On singletons take $`C=0`$.

In each case $`\mathbb{E} C\le1/m`$. Bernstein gives $`\widehat{\mathbb{E}}C\le4d`$ except with probability $`e^{-z}`$. Relative to a fixed representative in the cell, the mean error changes by at most $`5d`$ and the empirical standard deviation by at most $`2\sqrt d`$ by the centered norm inequality. The fixed-function bound gives [(8)](#equation-8), using $`\widehat\sigma^2\le\widehat p`$ for indicators. For $`g`$ use Hoeffding on $`m`$ equal subdivisions with oscillation at most $`1/m`$. Beyond $`H`$ the functions are constant. Union bounding the cells, stages and prices with the stated $`z`$ proves the lemma.

□

<a name="section-9"></a>

## 9  Reusing the same observations at every stage

<a name="lemma-2"></a>

#### Lemma 2.

On the event of Lemma 1, let $`\widehat V_k`$ solve the exact empirical recursion. Then $`|\widehat V_k(t)-V_k^\lambda(t)|\le\beta`$ for all grid prices, times and stages.

#### Proof.

Fix a price and a starting pair $`(t,k)`$. Suppress the price superscript. Analyze two controllers under the *empirical* transition law. One maximizes the empirical recursion, the other the true recursion. Both maximize pointwise even at unreachable states. At each virtual transition draw independently with replacement from $`\widehat{P}`$. Write $`s_j=t+S_j`$ and $`Z_j=V_{k-j}(s_j)`$ until stopping at $`N`$, then freeze $`Z`$. Conditional expectation $`\mathbb{E}_j`$ and variance $`\operatorname{Var}_j`$ use the empirical chain after deciding to continue. For $`j\lt N`$ set

```math
e_j=5\sqrt{d\,\operatorname{Var}_j Z_{j+1}}+20d+ \lambda(5\sqrt{d\widehat p(s_j)}+20d).
```

Use zero increments after stopping. Denote expectation under this chain by $`\widehat{\mathbb{E}}`$ and set

```math
e=3\sqrt d+\widehat{\mathbb{E}}\sum_{j\lt N}e_j,\qquad q=\lambda\widehat{\mathbb{E}}\sum_{j\lt N}\widehat p(s_j),\qquad F=\widehat{\mathbb{E}}\widehat g(s_N)-q.
```

The true Bellman inequality at each continuation and Lemma 1 give

$`\mathbb{E}_j Z_{j+1}-Z_j\le\lambda\widehat p(s_j)+e_j`$.

Summing, using $`V_{k-N}(s_N)\ge g(s_N)`$, gives $`F\le V_k(t)+e`$. For the true maximizer, equality in the true Bellman recursion at every chosen action, including stop, gives the reverse inequality with the same error. Consequently

- the empirical maximizer has $`F=\widehat V_k(t)\ge0`$ and $`q\le1`$,

- the true maximizer has $`F\ge V_k(t)-e\ge-e`$ and $`q\le1+e`$.

The quantities $`q,e`$ may differ between the two controllers. The paired estimate $`\widehat p`$ need not equal the charge under independent draws from the empirical pair and extra marginals. We bound $`q`$ by the return comparison above. Pathwise disjointness for those marginals would not justify the bound.

<a name="section-9-1"></a>

### 9.1  The total variance along a stopped path

The conditional upward drifts have expected positive sum at most $`q+e`$. Since $`Z`$ stays in $`[0,1]`$, telescoping the signed drifts bounds the expected sum of positive downward drifts by $`1+q+e`$. Using $`x^2-y^2\le2(x-y)_+`$ on this range gives

```math
\begin{aligned} \operatorname{Var}_j Z_{j+1}&\le \mathbb{E}_j Z_{j+1}^2-Z_j^2+2(Z_j-\mathbb{E}_j Z_{j+1})_+,\\ \widehat{\mathbb{E}}\sum_{j\lt N}\operatorname{Var}_j Z_{j+1}&\le3+2q+2e\le5+4e. \end{aligned}
```

Cauchy–Schwarz across the $`K`$ possible steps and their randomness, with $`u=KLd`$, now yields

```math
\begin{aligned} e &\le 3\sqrt d+5\sqrt{Kd(5+4e)}+5\sqrt{u(1+e)}+40u\\ &\le22\sqrt{u(1+e)}+40u . \end{aligned}
```

Condition [(7)](#equation-7) forces $`e\lt \beta`$. Otherwise division by $`\sqrt{1+e}`$ gives at least $`\beta/\sqrt{1+\beta}`$ on the left and at most $`22\beta/128+40\beta^2/16384`$ on the right.

Finally the empirical maximizer yields $`\widehat V_k(t)\le V_k(t)+\beta`$. The empirical optimum dominates the empirical return of the true maximizer, giving $`\widehat V_k(t)\ge V_k(t)-\beta`$. All starting states use the same event. This avoids any assumption of independence between the fitted tables and the data used to compute their transitions.

□

<a name="sec-validation"></a>

## 10  From a value estimate to a safe policy

<a name="section-10-1"></a>

### 10.1  Finite tables with exact risk endpoints

Set $`h=\beta/[2(K+1)]`$. Approximate $`\widehat g`$ on $`[0,H)`$ by its left endpoint values on intervals of length at most $`hH`$, using the coarsest equal partition that meets this condition. Write $`g_h`$ for this table, equal to $`\widehat g(H)`$ beyond the final interval. Its error is at most $`h`$ by Lipschitz continuity. Store $`\widehat p`$ exactly as the average of the open-interval indicators in Lemma 1. Keep singleton breakpoints to handle ties.

Start with $`W_0=g_h`$. Given the previous table, form

```math
F_k(t)=\max\{g_h(t),\ \widehat{P} W_{k-1}(t+\cdot)-\lambda\widehat p(t)\}.
```

Traverse its pieces on $`[0,H)`$, including singletons. Keep the first value and keep another only when it differs from the last retained value by more than $`h`$. Fill skipped pieces with the last retained value. Set $`W_k=\widehat g(H)`$ on $`[H,\infty)`$. This costs at most $`h`$ in uniform error and cannot increase total variation because the retained sequence is a subsequence, including the terminal value.

The empirical risk function has variation at most two. Translation, averaging and the maximum bound give $`\operatorname{TV}(W_k)\le1+k(1+2L)\le D`$. Hence there are at most $`3+D/h`$ retained runs. A raw update merges $`m`$ translations of the previous table and the two input tables, a polynomial number of pieces. Nonexpansivity of expectation and maximum yields

$`\|W_k-\widehat V_k\|_\infty\le(k+1)h\le\beta/2`$ by induction. This counts real operations. It makes no claim about numerical conditioning at nearly coincident times.

<a name="section-10-2"></a>

### 10.2  Why an error is paid only once

The estimated advantage $`W_k-g_h`$ differs from $`V_k^\lambda-g`$ by at most $`\beta+\beta/2+h+3\sqrt d\le2\beta`$. Every launch taken by Algorithm 1 is therefore a true maximizing action. If the policy stops, the scalar value forfeited is at most $`4\beta`$. There is only one stop. Backward induction gives a loss at most $`4\beta`$ for the whole path. With several continuation actions an erroneous choice could recur.

<a name="section-10-3"></a>

### 10.3  Validation against the same budget

Set $`c=(1-\eta/4)\epsilon`$. Mixing an optimizer at budget $`\epsilon`$ with never launching, with stop weight $`\eta/4`$, gives $`\mathrm{OPT}(c)\ge\mathrm{OPT}(\epsilon)-\eta/4`$. At price $`L`$ comparison to stopping gives $`R\le(1+4\beta)/L\lt \epsilon/2`$. If the zero-price candidate is feasible at $`c`$, use it as a witness. Otherwise two adjacent candidates straddle $`c`$. Mix them to risk $`c`$. At the lower price each loses at most $`4\beta+\eta/8`$ since risks differ by at most one. Comparing there to the $`c`$-optimal policy gives witness reward at least $`\mathrm{OPT}(c)-3\eta/8`$.

Conditionally on fitting, Hoeffding and Bernstein with [(7)](#equation-7) bound the reward error by $`\eta/32`$ and the risk error by $`(\eta/32)(\epsilon+R)`$ for every candidate with probability $`1-\delta/2`$. Indeed the latter error is at most $`\sqrt{2Rx}+x`$ for $`x=\log(8(M+1)/\delta)/\ell`$. Both bounds extend linearly to mixtures. The witness scores at most $`(1-3\eta/16)\epsilon`$. For $`R\gt \epsilon`$ the estimate exceeds $`(1-\eta/16)\epsilon`$. Thus the witness passes and unsafe mixtures fail. Enumerate vertices, each supported on at most two policies. Its additional reward loss is at most $`\eta/16`$. The total loss is at most $`11\eta/16`$. A union bound proves Theorem 2.

□

<a name="sec-order"></a>

### 10.4  An alternative that calibrates one ordered family

We can remove the price count $`M`$ from the validation bound by testing one ordered family. The mechanism is a classical order-statistic test &#91;[18](#bib-b18), Proposition 1&#93; related to nested risk control &#91;[12](#bib-b12), [19](#bib-b19)&#93;. Its use here relies on monotonicity of both risk and work along an interpolated family.

<a name="proposition-3"></a>

#### Proposition 3.

In Theorem 2 leave the fitting size unchanged. With the following modification it suffices to take

```math
\ell\ge\frac{128\log(4/\delta)}{\epsilon\eta^2}.
```

At each state replace $`W_k^\lambda-g_h`$ by the minimum of these estimates over grid prices $`\mu\le\lambda`$ before applying the $`2\beta`$ threshold. Use the rank test below with $`\alpha=\delta/4`$ in place of the validation linear program. Order the resulting policies by *decreasing* price after index zero, which always stops.

#### Proof.

The exact advantage is nonincreasing in price. The running minimum therefore preserves the $`2\beta`$ error bound, and forming it over a finite grid of step tables costs polynomially many comparisons. On every common path, a higher policy index can only extend the selected prefix. By [(2)](#equation-2) both work and harm are nondecreasing. For $`x\in[j-1,j]`$, choose policy $`j`$ with probability $`x-j+1`$ and $`j-1`$ otherwise. Its risk $`F(x)`$ is continuous and nondecreasing. The witness above uses adjacent policies or a single policy and therefore lies on this curve, with risk at most $`c`$.

For each fresh validation path let $`J`$ be the first violating index. Give it score $`S=J-1+Z`$ with $`Z`$ an independent uniform on $`[0,1]`$, or $`S=\infty`$ if none violates. Then $`\mathbb{P}(S\le x)=F(x)`$ on $`[0,M]`$. For desired error probability $`\alpha`$, take the largest $`r\in\{0,\ldots,\ell\}`$ satisfying

```math
\mathbb{P}\{\mathrm{Bin}(\ell,\epsilon)\lt r\}\le\alpha.
```

Return $`x=\min(M,S_{(r)})`$ for increasing order statistics, or $`x=0`$ if $`r=0`$. Whenever $`F(M)\gt \epsilon`$, the rightmost point with $`F(x)\le\epsilon`$ has risk exactly $`\epsilon`$. Passing it requires fewer than $`r`$ scores at or below it, which proves safety except with probability $`\alpha`$. Otherwise every point is safe. This certificate concerns the selected mixture.

Set $`\alpha=\delta/4`$ and $`u=(1-\eta/8)\epsilon`$. A binomial lower-tail bound gives $`\mathbb{P}\{\mathrm{Bin}(\ell,\epsilon)\le\ell u\}\le e^{-\ell\epsilon\eta^2/128}\le\alpha`$, so $`r\gt \ell u`$. Conditionally on fitting, the witness is fixed and its count has mean at most $`\ell c`$. Bernstein bounds its probability of reaching $`r`$ by the same exponential since $`u-c=\epsilon\eta/8`$ and $`c+(u-c)/3\le\epsilon`$. Otherwise the selected index is at least the witness index and earns at least its work. Including fitting failure gives total failure at most $`\delta`$.

□

Exact uncompressed tables already give nested policies. Independently compressed tables need the minimum operation or an explicit nesting check. At $`\epsilon=.01,\eta=.10,\delta=.05`$ the sufficient validation count here is $`5{,}608{,}995`$ after rounding up. The large fitting guarantee is unchanged.

<a name="sec-pairs"></a>

## 11  Separating the two history costs

Drawing $`b`$ original runtimes for every tuple in Theorem 2 multiplies $`b`$ by $`K`$. To avoid this product, learn the joint law of the two openings once. The key is that conditioned on all potential extra durations, even a data-dependent controller selects just one prefix.

<a name="theorem-3"></a>

#### Theorem 3. Separate histories.

For any ordered opening law $`Q`$, a polynomial algorithm satisfies [(6)](#equation-6) with simultaneous sample bounds

```math
m_Q=\widetilde O\!\left(\frac{1}{\epsilon\eta^2}\right),\qquad m_U=\widetilde O\!\left(\frac{K}{\epsilon\eta^2}\right).
```

Here $`m_Q`$ counts independent opening pairs and $`m_U`$ counts independent extra durations. The pair count has no dependence on $`K`$, even inside logarithms. In the fresh-job model $`m_X=b\,m_Q`$ individual original durations suffice.

#### Proof.

Let $`\tau=\epsilon\eta/64`$, $`J=1+\lfloor1/\tau\rfloor`$ and $`z=\log(16J/(\delta\tau))`$. Draw $`n_Q`$ independent opening pairs, rounding $`2048z/(\epsilon\eta^2)`$ up to the next power of two. Denote their empirical joint law by $`Q_{n_Q}`$. Primes replace $`Q`$ by $`Q_{n_Q}`$ while keeping the true extra law. Set $`x=z/n_Q`$.

<a name="section-11-1"></a>

### 11.1  A uniform comparison over all policies

Fix a full vector of potential extra durations and its partial sums $`s_j`$. For each $`0\le j\le K`$ define functions of the opening pair by

```math
w_j=\min(s_j,A)/H,\qquad d_j=\sum_{i\lt j}\mathbf{1}_{\{s_i\lt A,\ s_{i+1}\gt A+\Delta,\ B\gt A+\Delta\}} .
```

Both are pointwise nondecreasing in $`j`$ and lie in $`[0,1]`$ by disjointness. Separately for work and risk, bin their true means by $`\lfloor\text{mean}/\tau\rfloor`$. Retain the first and last indices of each occupied bin, at most $`2J`$ per sequence. These population bins are used only for the proof.

At the retained indices Hoeffding bounds work errors by $`\sqrt{x/2}`$ and Bernstein bounds risk errors by $`\sqrt{2(Qd_j)x}+x`$. Failure probability over pairs is at most $`8Je^{-z}=\delta\tau/2`$ for this fixed path. For any omitted prefix, empirical monotonicity brackets it by the retained endpoints. Add $`\tau`$ to both bounds and replace $`Qd_j`$ inside the root by $`Qd_j+\tau`$.

By Fubini and Markov, except with probability $`\delta/2`$ over the pairs, the bad paths have $`P^K`$ mass at most $`\tau`$. This measurable event involves no choice of policy. On every good path it covers whichever prefix the policy and its seed select. Use the same virtual rule on all histories in both models. Integrating over paths and seeds, charging one on bad paths and using Jensen, gives

```math
\begin{aligned} |v'-v|&\le\sqrt{x/2}+2\tau\le\eta/16,\\ |R'-R|&\le\sqrt{2(R+\tau)x}+x+2\tau\le\eta(\epsilon+R)/16. \end{aligned}
```

<a name="algorithm-2"></a>

#### Algorithm 2.

Conditional on the original pairs, run Algorithm 1 at $`((1-\eta/4)\epsilon,\eta/4,\delta/2)`$. Draw each fitting and validation pair independently with replacement from $`Q_{n_Q}`$. Use fresh extra observations. Resampling bits count as learner randomness. Mixing a true optimizer with stopping of weight $`\eta/2`$ gives proxy risk at most $`(1-3\eta/8)\epsilon`$. A truly unsafe rule has proxy risk above $`(1-\eta/8)\epsilon`$. Thus the result is safe and loses at most $`\eta/2+\eta/4+2\eta/16`$ work. Union bound the two failures. The cost is $`m_Q=n_Q`$ pairs (or $`bn_Q`$ originals) and the extra count of Theorem 2 at the adjusted tolerances.

□

<a name="sec-lower"></a>

## 12  Two ways a rare event forces more data

Normalize $`H=1`$. Write $`m_U`$ and $`m_X`$ for individual extra and original observations. Binary relative entropy with natural logs is denoted by $`\operatorname{kl}`$. The learner can be randomized.

<a name="theorem-4"></a>

#### Theorem 4. Necessity.

Suppose $`a\le .30/K`$, $`0\le\Delta\le .20`$, $`0\lt \epsilon\le .10`$, $`0\lt \eta\le .05`$ and $`0\lt \delta\lt 1/2`$. Even restricted to absolutely continuous laws, any learner satisfying [(6)](#equation-6) for every pair requires

```math
m_U\ \ge\ \frac{K}{252}\frac{\operatorname{kl}(1-\delta\,\|\,\delta)}{\epsilon\eta^2}, \qquad m_X\ \ge\ \frac{b}{108}\frac{\operatorname{kl}(1-\delta\,\|\,\delta)}{\epsilon\eta^2}.
```

Each bound holds with the other law known. The two hard instances may differ. For $`\delta\le1/4`$, $`\operatorname{kl}(1-\delta\|\delta)=(1-2\delta)\log((1-\delta)/\delta)`$ is of order $`\log(1/\delta)`$.

#### Proof.

First let $`\Delta\gt 0`$. In each pair of worlds the fill-whenever-possible policy has risks $`t_0=\epsilon`$ and $`t_1=\epsilon(1+6\eta)`$, respectively. Put $`s=t_1-t_0`$. Full service maximizes work pathwise. We show that every policy within $`\eta`$ of this value in world zero violates safety in world one. Thus the event that the output meets the world-zero value target has probabilities at least $`1-\delta`$ and at most $`\delta`$. Applying the log-sum inequality to this event and its complement gives

$`m\,\operatorname{kl}(p_0\|p_1)\ge\operatorname{kl}(1-\delta\|\delta)`$,

where $`p_i`$ is the varying mixture weight and $`m`$ counts its class samples. Indeed the components are identical across worlds with disjoint supports. Independent learner randomness adds no divergence. We use $`\operatorname{kl}(x\|y)\le(x-y)^2/[y(1-y)]`$.

Originals are uniform within early or late bands $`[.50,.50+w]`$ and $`[.90,.90+w]`$, with $`w=\min(\Delta/2,.05)`$. Only a unique early original permits a violation.

#### Rare long extras.

Let each original be early with probability $`1/b`$. Exactly one is early with probability $`q=(1-1/b)^{b-1}\ge1/\mathrm e`$. Extras are uniform on $`[.30/K,.40/K]`$ or, with probability $`p_i=1-(1-t_i/q)^{1/K}`$, on $`[.80,.85]`$. All shorts together finish by $`.40`$. A long extends beyond every early opening plus $`\Delta`$.

Couple the policy to its count $`N`$ on an all-short path, independently of $`K`$ long-job marks. Up to the first long, both paths agree. A violation occurs exactly on a unique early original and a long among the first $`N`$ marks. Concavity therefore gives

$`R_i=q\mathbb{E}[1-(1-p_i)^N]\ge t_i\mathbb{E} N/K`$.

On the event all $`K`$ marks are short, the expected work lost is $`.35(1-\mathbb{E} N/K)`$ since each omitted draw is independent of its omission decision. Thus $`\eta\ge(1-t_0/q)\,.35(1-\mathbb{E} N/K)\ge(1-\mathbb{E} N/K)/4`$. It follows that $`R_1\ge(1-4\eta)t_1\gt \epsilon`$.

Set $`z_1=1-t_1/q\ge1-.13\mathrm e`$. By differentiation, $`p_1-p_0\le s z_1^{1/K-1}/(qK)`$ and $`p_1\ge\epsilon/(qK)`$. Hence

```math
\operatorname{kl}(p_0\|p_1)\le \frac{s^2 z_1^{1/K-2}}{K\epsilon q}\lt \frac{7s^2}{K\epsilon}.
```

#### Rare early originals.

Extras are uniform on $`[.96,1]`$. Only one can launch. Choose early probabilities $`\theta_i\in[0,.20/b]`$ with $`f(\theta_i)=b\theta_i(1-\theta_i)^{b-1}=t_i`$. On this interval $`f'\ge.64b`$ and $`f(.20/b)\ge.16`$ by Bernoulli's inequality. Full work is at least $`.50`$, so the launch probability must exceed or equal $`1-2\eta`$, forcing $`R_1\gt \epsilon`$. Now $`\theta_1\ge\epsilon/b`$, $`1-\theta_1\ge.9`$ and $`\theta_1-\theta_0\le s/(.64b)`$. Thus $`\operatorname{kl}(\theta_0\|\theta_1)\lt 3s^2/(b\epsilon)`$. Substituting $`s=6\epsilon\eta`$ proves both bounds.

#### Zero allowance.

For the extra test take all originals uniform on $`[.50,.55]`$. The first release is unique almost surely. The same argument holds with $`q=1`$. For the original test set $`w=\eta/4`$. Use early and late bands $`[.50,.51]`$ and $`[.90,.90+w]`$, early probabilities $`\theta_i=1-(1-t_i)^{1/b}`$, and extras uniform on $`[.90-w,.90]`$. A single launch violates exactly when some original is early, up to null events. Its world-zero value $`v_*`$ is at least $`.50`$ and it is feasible. A policy launching with probability $`u`$ earns at most $`uv_*+2w`$ there, since later service adds at most $`2w`$. Thus $`u\ge1-3\eta`$ for a successful output, forcing world-one risk at least $`ut_1\gt \epsilon`$. Use the event of attaining $`v_*-\eta`$ in the testing argument. Since $`\theta_1\ge\epsilon/b`$, $`1-\theta_1\ge.87`$ and $`\theta_1-\theta_0\le s/(.87b)`$, the same KL bound holds.

□

<a name="corollary-1"></a>

#### Corollary 1. Cost of observing opening pairs.

Under the conditions of Theorem 4, a learner for all ordered opening laws requires at least

```math
m_Q \ \ge\ \frac{\operatorname{kl}(1-\delta\,\|\,\delta)}{108\,\epsilon\eta^2}
```

independent pairs in the worst case, even with $`P`$ known. The lower bound on $`m_U`$ in Theorem 4 also applies with $`Q`$ known.

#### Proof.

Use the fresh-job subclass with $`b=2`$. Split $`2m_Q`$ independent original durations into disjoint pairs and sort within each pair. Running the proposed pair learner on the resulting observations would solve the original problem with $`m_X=2m_Q`$. The second inequality of Theorem 4 gives the claim. For the extra bound the known original law already determines $`Q`$, so the first inequality applies.

□

For $`\delta\le1/4`$, Theorem 3 and Corollary 1 therefore match up to logarithms for both types of history. The lower bounds concern different hard instances. Some particular configurations, such as $`A=B`$ almost surely, require no learning to decide whether to fill.

<a name="sec-known"></a>

## 13  Overlapping runtime distributions

A precommitted count ignores everything the controller sees. To measure the value of looking ahead, we also compare to an adaptive rule that considers only the next launch. We use integer seconds so the known-law calculation is a finite dynamic program. This experiment tests the oracle and the baselines. It does not measure how fast the statistical bound is approached.

<a name="section-13-1"></a>

### 13.1  Protocol

Use $`b=4`$, $`H=240`$ and $`\Delta=30`$. For $`j=1,\ldots,240`$, let $`D(\mu,\sigma)`$ put mass proportional to $`\exp(-(j-\mu)^2/(2\sigma^2))`$ at $`j`$. Normalize each component before mixing. The original and extra laws are

```math
\begin{aligned} X&\sim .12D(60,16)+.88D(195,23),\\ U&\sim .75D(9,5)+.23D(38,14)+.02D(120,35). \end{aligned}
```

For survival functions $`\bar F(t)=\mathbb{P}(X\gt t)`$ and $`\bar G(t)=\mathbb{P}(U\gt t)`$, the expected additional work in seconds and violation probability for a launch at virtual time $`t`$ are

```math
\begin{aligned} r(t)&=\sum_{i=0}^{H-t-1}\bar F(t+i)^b\bar G(i),\\ p(t)&=b\sum_{x=t+1}^{H-\Delta}\mathbb{P}(X=x)\bar F(x+\Delta)^{b-1}\bar G(x+\Delta-t). \end{aligned}
```

The first expression sums expected occupied seconds. The second singles out the unique earliest original and requires every other original to survive the allowance. It respects simultaneous releases. Setting $`\Delta=0`$ evaluates any added delay.

#### Count.

Mix counts $`0,\ldots,K`$ chosen before seeing completions.

#### Local.

Launch while $`r(t)\gt \lambda p(t)`$ and the cap permits. Mix jointly over all price cutoffs and all caps up to $`K`$, including stopping.

#### Optimal.

Apply Theorem 1, pricing work in seconds. Bisect the price and mix the two bracketing policies. All three methods know both laws and receive the same risk budget.

<a name="table-1"></a>

| Cap | Expected service (s) · Count | Expected service (s) · Local | Expected service (s) · Optimal | Chance of any delay · Local | Chance of any delay · Optimal |
| --- | --- | --- | --- | --- | --- |
| 1 | 17.596 | 17.596 | 17.596 | 2.404% | 2.404% |
| 2 | 24.088 | 27.041 | 27.041 | 4.327% | 4.327% |
| 4 | 24.088 | 27.203 | 27.209 | 4.364% | 4.374% |
| 8 | 24.088 | 27.220 | 27.245 | 4.385% | 4.422% |
| 16 | 24.088 | 27.220 | 27.246 | 4.386% | 4.426% |

**Table 1.** A 1% cap on the probability of more than 30 seconds of added delay. With one launch the risk is 0.603%. At the other caps all three policies use the full budget. Results are expectations from probability flow, with no Monte Carlo noise.

<a name="section-13-2"></a>

### 13.2  Where planning matters

At $`K=16`$ and 1% risk, the optimum beats the local rule by only 0.026 seconds, about 0.096%. At 4% risk the gap grows to 1.711 seconds, about 2.51%. A simple adaptive comparison changes the practical conclusion. Across all five caps at 1%, independent flow linear programs agree with the optimal work values to within $`10^{-8}`$ seconds. For six budgets the full-cap local rule and its capped extension have the same frontier values to the precision reported here.

<a name="sec-cal"></a>

## 14  What a safety certificate costs in data

We repeat Section [13](#sec-known) at $`K=8`$ and $`\epsilon=.01`$ with unknown laws. This practical variant tests a finite menu and certifies risk only. Theorem 2 concerns the separate algorithm in Section [7](#sec-base).

<a name="section-14-1"></a>

### 14.1  Protocol and certificate

For each of 100 independent fits, estimate the two duration histograms from 4,000 draws per class. Use their product model to solve the scalar recursion, stopping at ties, at 30 prices in seconds per unit risk. Take zero and the 29 values from 800 to 3,600 in steps of 100. Replay all 30 rules on the same independent validation episodes. Use nested prefixes of the validation set for the four sample sizes. Always offer the known zero-risk stop policy.

Both selectors maximize validation work over mixtures. The *raw* selector constrains the observed risk. The *certified* selector replaces each observed rate $`x/N`$ with a one-sided Clopper–Pearson upper bound &#91;[10](#bib-b10)&#93;. For $`x\lt N`$ this is the $`1-.05/30`$ quantile of $`\mathrm{Beta}(x+1,N-x)`$, and for $`x=N`$ it is one. Conditional on fitting, a union bound gives at least 95% simultaneous coverage over candidates for a prespecified $`N`$. Therefore every mixture passing this test meets the budget on that event. This confidence does not apply jointly across all sizes and repetitions.

<a name="figure-3"></a>

![At larger validation sizes, certified work approaches the optimum from below, while the uncorrected policy often exceeds the risk limit.](figures/validation.png)

**Figure 3.** Mean population outcomes of the selected policies across 100 fits. We evaluate each mixture by exact probability flow under the generating laws. The dashed lines mark the feasible oracle's work and the risk limit.

<a name="table-2"></a>

| Episodes | Raw DP (SE) | DP | Local | Gap (SE) | Unsafe |
| --- | --- | --- | --- | --- | --- |
| 250 | 34.73 (1.11) | 9.221 | 8.986 | $`+.235\ (.075)`$ | 79 / 0 / 1 |
| 1,000 | 29.39 (.52) | 13.773 | 13.681 | $`+.092\ (.050)`$ | 70 / 0 / 0 |
| 4,000 | 27.89 (.28) | 18.561 | 18.578 | $`-.017\ (.027)`$ | 62 / 0 / 0 |
| 16,000 | 27.41 (.16) | 22.395 | 22.396 | $`-.001\ (.014)`$ | 56 / 0 / 0 |

**Table 2.** Mean work in seconds across the same 100 fits. DP and local use separate 95% certificates. The gap is DP minus local, with paired standard errors. The last column counts unsafe fits, in raw / DP / local order.

At 250 validation episodes even zero failures yield a 2.53% upper bound. Positive work requires mixing with stopping. At 16,000 episodes mean certified risk is 0.805% versus 1.017% for raw selection. Each fit then costs 68,000 original and 132,000 extra observations in total. Raw work can exceed the feasible optimum by breaking the budget.

<a name="section-15"></a>

## 15  Planning and calibration on the same data

Table 2 compares the dynamic program (DP) to a fitted local rule with the full cap $`K=8`$. Both use the same histories, validation paths and 30 prices, with separate certificates. At 16,000 episodes both fall about 4.85 seconds short of the oracle and their difference is smaller than its standard error. Selection, menu restriction and fitting all contribute to this gap. Picking the better family after validation would require additional correction.

<a name="section-15-1"></a>

### 15.1  A small-sample stress test of Algorithm 1

The preceding histograms use all products of the two marginals. Algorithm 1 uses empirical paired charges instead. To test its decision rule, use 1,000 independent tuples per fit, each containing four originals and one extra. We retain the first 1,000 of the 4,000 training extras to keep validation paths aligned. Fix $`\epsilon=.01,\eta=.10,\delta=.05`$ and 16,000 validation episodes. On the integer lattice we compute the empirical recursion exactly, avoiding table compression. We use all 32,001 prices prescribed by Algorithm 1 and launch only if the estimated advantage exceeds $`H\eta/8=3`$ seconds.

<a name="table-3"></a>

| Rule | Work (SE) | Risk | Initial stop | Unsafe |
| --- | --- | --- | --- | --- |
| Tightened cap | 27.040 (.156) | 1.010% | 0.0% | 52/100 |
| Binomial bound | 21.118 (.136) | 0.762% | 10.2% | 0/100 |

**Table 3.** Both rows use the same fitted rules. Row one uses the validation cap $`(1-\eta/8)\epsilon`$. Row two uses budget $`\epsilon`$ and a separate 95% certificate over the distinct active maps after fitting, averaging 473.6 maps per fit.

At these tolerances [(7)](#equation-7) gives a sufficient $`m=2^{47}`$ tuples and $`\ell=632{,}779{,}879`$ validation episodes. With the adjusted tolerances in Algorithm 2 the original formula requires $`2^{30}`$ release pairs and $`2^{51}`$ fitting extras. These are sufficient counts. The first row has no guarantee at this sample size. The second has a separate risk certificate but no guarantee on lost work.

<a name="section-15-2"></a>

### 15.2  Fresh comparisons at matched confidence

Exploratory checks on the initial seeds motivated a second experiment. We fixed the methods before generating 100 new fits (seed 20261227). We used the histogram protocol in Section [14](#sec-cal), with $`K=8`$. All comparisons within a fit use identical validation episodes. Each guarantee concerns one prespecified method, size and budget. Selecting among the rows after validation would require a new guarantee.

<a name="table-4"></a>

| Rule | 250 | 1,000 | 4,000 | 16,000 | Any delay | Unsafe |
| --- | --- | --- | --- | --- | --- | --- |
| Counts 1 and 2 | 9.60 | 15.05 | 19.00 | 21.52 | 3.70% | 1 |
| Two DP policies | 9.98 | 15.94 | 20.10 | 23.21 | 3.77% | 1 |
| 30 DP prices | 8.97 | 13.93 | 18.58 | 22.32 | 3.46% | 0 |
| 30 local prices | 8.82 | 13.82 | 18.57 | 22.32 | 3.45% | 0 |
| Ordered DP | 0 | 14.13 | 20.83 | 24.15 | 3.71% | 3 |

**Table 4.** Mean service in seconds on fresh fits at 1%. The final columns give the percentage of episodes with any delay and the number of unsafe fits at 16,000 episodes.

The two-policy DP menu takes the nonzero endpoints of an optimal mixture in the fitted model, before validation. Both small menus divide $`.05`$ by two and include free stopping. The count menu beats the full DP menu at each of the three smallest sizes. The fitted pair reverses that ordering. At 1,000 episodes the fitted pair beats counts by $`.884`$ seconds (paired SE $`.223`$).

The ordered row applies the rank test in Section [10.4](#sec-order) with $`\alpha=.05`$ to the same 30 exact fitted DP policies. The ranks are 0, 5, 30 and 140. At 250 episodes $`(1-.01)^{250}\gt .05`$, so this test stops. At 16,000 episodes the test adds 1.834 seconds over the simultaneous certificate (paired SE $`.048`$), with mean risk $`.863\%`$. Using true probabilities and rewards to select the best mixture of the fitted menu would yield 27.233 seconds on average, within .013 seconds of the unrestricted optimum. This last diagnostic uses unavailable information. Most lost service here is attributable to selection and calibration.

<a name="table-5"></a>

| Budget | DP | Local | Gap (SE) | Mean risk | Any delay |
| --- | --- | --- | --- | --- | --- |
| 1% | 22.320 | 22.324 | $`-.004\ (.019)`$ | .801 / .803 | 3.46 / 3.45 |
| 2% | 39.561 | 39.377 | $`+.184\ (.037)`$ | 1.689 / 1.690 | 8.79 / 8.60 |
| 4% | 63.104 | 61.473 | $`+1.631\ (.077)`$ | 3.562 / 3.555 | 23.97 / 22.90 |

**Table 5.** Budget sensitivity with 16,000 validation paths and 30 prices per method. The gap is DP minus local on paired fits. Risk and any delay are percentages in DP / local order.

The planning gain is small at 1% and measurable at 4%. At 4% the larger gain accompanies roughly one additional episode with some delay per hundred. Across the three budgets in increasing order, the numbers of unsafe fits were 0, 1, 0 for DP, 0, 1, 1 for local and 3, 8, 4 for ordered DP. The 95% guarantee holds separately per fit. It does not impose a deterministic limit on these counts.

<a name="section-15-3"></a>

### 15.3  Separate histories below the sufficient sizes

We vary independent release pairs $`n_Q`$ and fitting extras $`m`$ separately. Each of 100 fresh repetitions (seed 20261228) uses nested training samples, common resampling uniforms and 16,000 validation paths of eight fresh extras each (128,000 additional durations). Both methods resample validation pairs from the same $`n_Q`$ pairs. The resampled fit draws a pair with replacement for each fitting extra. The product fit instead estimates the marginal histograms from $`4n_Q`$ originals and $`m`$ extras. Both use the adjusted parameters of Algorithm 2 with $`\eta=.10`$ and $`\epsilon=.01`$, including compression on integer times, exact lattice stopping rewards, a $`.75`$-second launch threshold and empirical risk cap $`.975(1-.025/8)\%`$. We restrict both fits to the same 30 prices. This diagnostic changes the price grid and operates below the theorem's sample sizes.

<a name="table-6"></a>

| Pairs | Extras | Resampled fit · Work | Resampled fit · Risk | Resampled fit · Over | Product fit · Work | Product fit · Risk | Product fit · Over |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 250 | 500 | 25.46 (.35) | 1.007 | 48 | 27.20 (.30) | 1.014 | 49 |
| 250 | 8,000 | 27.23 (.30) | 1.018 | 51 | 27.27 (.30) | 1.014 | 51 |
| 4,000 | 500 | 25.22 (.31) | .995 | 41 | 27.10 (.18) | 1.005 | 49 |
| 4,000 | 8,000 | 27.14 (.18) | 1.005 | 54 | 27.17 (.18) | 1.006 | 51 |

**Table 6.** Mean service in seconds (SE), mean long-delay risk in percent and fits over the limit out of 100. Validation uses a resampled proxy for the release law.

More fitting extras reduce the work gap between these estimators. Neither controls the fraction of unsafe fits at these sizes. The average risk can look close to the target while many fitted policies exceed it. A binomial test on proxy paths alone would certify only proxy risk. Here $`\eta=.10`$ permits a 24-second loss against 27.245 seconds of oracle work. Even meeting that tolerance could have little operational value. Across 800 fits the largest lattice table had 205 retained runs and the median fit plus replay took about .061 seconds on the test machine.

#### Full price grid and independent validation.

In an exploratory check (seed 20261229), use Algorithm 2 with Proposition 3 at $`\delta=.05`$ on the exact integer lattice. Take 8,000 fitting extras, the same validation path count and two release sample sizes. With no compression the rules are nested. Bisection over all 131,284 prices finds the first index with at least 126 violations, the rank for adjusted budget $`.975\%`$ and $`\alpha=.05/8`$. Within that crossing use the ordered uniforms of newly violating paths. If the rank is never reached, choose the last policy.

With 250 and 4,000 release pairs, respectively, the resampled validation rule exceeded 1% population risk in 7 and 0 of 100 fits (mean work 22.40 and 22.16 seconds). Replacing the proxy validation pairs with 16,000 new independent pairs, at a cost of 64,000 additional original runtimes, gave 1 and 1 (22.12 and 22.18 seconds). The same replicate failed twice under shared paths. The fresh test directly certifies the adjusted population budget with failure probability at most $`.00625`$ per fit. At these sizes the resampled test only certifies the proxy budget. Neither provides a near-optimality guarantee here.

#### Compression check.

For a separate exact test we use five rational tuples, $`H=1`$, $`\Delta=.097`$, $`K=3`$, $`h=1/160`$ and prices $`0,.25,2.5,8`$. We enumerate input breakpoints, the stopping grid and all backward translations through each stage. The exact value is nondecreasing between consecutive breaks by induction, and the stored value is constant there. Thus the two one-sided limits and the singleton values suffice. Across 55,828 exact rational comparisons the largest error was $`.01405`$, below the final bound $`4h=.025`$. Each earlier stage also met its own bound.

<a name="sec-scope"></a>

## 16  Application to GPU clusters

A GPU scheduler can sometimes place a smaller job in a gap before a larger job starts. The reduction in Section [1](#sec-model) tells us which times to measure and which scheduling details can invalidate the calculation.

<a name="section-16-1"></a>

### 16.1  Jobs that release several GPUs at once

Suppose a protected job needs $`d\ge2`$ interchangeable GPUs. Initially $`d-1`$ are free. Reserve $`d-2`$ of them and allow extras on one. At least two units are busy. Define $`A,B`$ as the first two original *unit* releases, counting all units of a rigid job at the same completion time. When the first completion releases two units, $`A=B`$ and even an unfinished extra cannot delay the start.

Equation [(2)](#equation-2) and the upper bounds carry over using independent samples of the joint release pair. One may condition on a fixed configuration of ages and widths provided residuals satisfy the support bounds, extras are independent of this pair, the originals are unaffected by launches, and the controller gets no further signal before $`A`$. A pair is a matched observation of one configuration. It is generally invalid to assemble pairs from unrelated residuals. The individual-runtime lower bounds are worst-case statements for the single-unit model. Some mixed configurations admit full service at zero risk.

<a name="section-16-2"></a>

### 16.2  When the first two releases give the wrong answer

Suppose a job needs both GPUs of a single node. Exactly one GPU is free in a fixed pool of at least two compatible two-GPU nodes. No other allocations begin and incumbents release resources permanently. Let $`C`$ be the residual time on the spare's companion GPU. Let $`D`$ be the earliest time any other node empties, the minimum over those nodes of their last release times. Then

```math
A=\min(C,D),\qquad B=D .
```

Indeed, the spare's node becomes feasible at $`C`$ if the spare stays free. Without it only another empty node suffices. If an extra spans $`A`$ and finishes at $`e`$, either $`D=A`$ and the job starts immediately, or $`C=A`$ and the first feasible time is $`\min(e,D)`$.

For example, let the companion finish at 100 and the two GPUs on the only other node finish at 10 and 180. The first two releases occur at 10 and 100, yet the job needs the pair $`(100,180)`$. A backfill finishing at 90 causes zero delay. Using the first two releases would predict 80 seconds of delay.

This is a pathwise calculation. For the learning guarantee, $`A,B`$ must satisfy the support and independence assumptions, and both oracle and learner must observe only the history in Section [1](#sec-model). The release at 10 could itself reveal useful information if shown to the scheduler. A fixed compatible pool also excludes changes in eligibility and interference from other allocations.

<a name="section-16-3"></a>

### 16.3  What can be seen in Helios?

We grouped 2020 Helios GPU records &#91;[9](#bib-b9)&#93; by physical and virtual cluster, retaining all observed outcomes with positive demand and an actual start. Of 1,580,464 records, 439,539 requested at least two GPUs. For each target with a positive wait, we checked whether a single-GPU job submitted strictly later started strictly before the target.

<a name="table-7"></a>

| Wait condition | $`d\ge2`$ | $`d=2`$ | $`d=8`$ |
| --- | --- | --- | --- |
| Positive wait | 85,088 | 4,563 | 43,610 |
| Later single starts at two or more times | 12,619 | 587 | 6,710 |
| At least one matching shortfall | 3,314 | 465 | 1,539 |
| At least two matching shortfalls | 2,105 | 356 | 985 |
| Successive matching starts | 1,346 | 253 | 570 |
| Immediate handoff | 269 | 81 | 117 |
| All incumbents single at a match | 6 | 2 | 3 |

**Table 7.** Counts of waits by target width $`d`$. Rows need not be nested. The last row can overlap with any handoff category. One start can appear in several waits.

At a match the single is the only GPU job starting in that virtual cluster at its timestamp. From the reported virtual capacity on the start day subtract GPUs held by jobs that started strictly earlier and finish strictly later. Require at least two busy units and exactly $`d-1`$ free. Successive matches are consecutive GPU starts on one day with only the first new job ending between them, including the second timestamp. An immediate handoff also requires its end and the next start to coincide.

Counting distinct matching single starts within clusters gives 20,376, of which 4,958 have $`B-A\gt 30`$ seconds using incumbent end times and counting units. Among 1,250 distinct first starts of immediate handoffs, 593 pass this test. At the wait level, 1,629 of 3,314 matching waits and 108 of 269 waits with immediate handoffs have at least one such qualifying start. Under frozen incumbent completions this gap is necessary for a 30-second breach. Several starts can occur in one wait and one start can serve several waits.

<a name="section-16-4"></a>

### 16.4  Can we reconstruct repeated decisions?

Join consecutive immediate handoffs into maximal sequences, keeping a common waiting target and unchanged incumbent opening times. Include singletons. Of 19,126 sequences, 456 contain at least two launches. For each sequence take the earliest submitted common target, resolving ties by input order. The 456 sequences select only 123 distinct target records. Ten account for 254 sequences. Of the 456, 272 admit multiple targets.

We checked two sources of ambiguity. First, did all extras arrive strictly before their respective launches? Second, did the modeled start stay on the head's date with no competing GPU starts strictly between the head and that start?

For the second check, freeze incumbent releases. If $`E`$ is the end of the last extra, the modeled start in absolute time is

```math
T^*=A+\max\{0,\min(E,B)-A\}.
```

Of the 456 sequences, 11 pass the first check, 79 the second and none both. Same-second submissions may be valid. These conservative checks measure sensitivity to the logs' resolution and competing starts. They use later events and cannot define a prospective enrollment rule.

A separate check compares $`T^*`$ to the logged start of the selected target. Of all 19,126 sequences, 2,325 agree exactly. Even this agreement cannot establish that the scheduler protected that target. The discrepancy can reflect placement, competing jobs, priority or dispatch latency. Neither the 456 sequences nor the 123 selected targets form an independent sample for a safety claim.

<a name="section-16-5"></a>

### 16.5  An independent check of placement

MIT Supercloud &#91;[20](#bib-b20)&#93; records eligibility, start and node assignment. We used the 395,914 rows in its 202201 accounting CSV. The release description lists 460,497 jobs. The discrepancy is unresolved. We required matching requested and allocated Volta GPU counts, one node requested and allocated, ordered timestamps, positive service and no suspension. Of 16,150 requests for two Voltas, 16,066 passed and 12,378 started strictly after eligibility.

For each such wait count one-Volta requests submitted later than the target in the same partition, starting strictly between its eligibility and start. Require at least two distinct start seconds. Table [8](#table-8) measures sensitivity to eventual placement and to the raw scheduler flag. The latter is a diagnostic filter. We have no verified mapping from a flag to a specific protected job.

<a name="table-8"></a>

| Location of smaller jobs | All flags | Flag $`=8`$ |
| --- | --- | --- |
| Same partition | 5,908 | 4,408 |
| Also on target's eventual node | 533 | 205 |

**Table 8.** MIT Supercloud. Waits with at least two distinct smaller-job start times under four filters. The denominator is 12,378 throughout.

In 184 of the 205 waits at lower right, one such interval ends strictly before another begins. Even then, the two jobs may have used different GPUs. The eventual node need not have been eligible earlier. We also found 47 records with more Voltas allocated than twice the node count. A two-GPU node model therefore needs independent verification. These counts measure overlaps in eligible waits. The Helios sequences impose the stronger requirement of immediate handoffs.

<a name="section-16-6"></a>

### 16.6  What a field test would need

Enroll at the first eligible decision for each protected job, including decisions to leave the spare idle. Log available placements, reservations, the candidate set, dispatch order and both openings. First check that protected jobs in an isolated idle arm start at $`A`$. Then test for interference. Delay relative to an idle start on the same path requires evidence that launches leave the opening unchanged. Randomizing policies estimates mean differences, but separate start-time distributions do not determine the chance of a 30-second loss for the same request. Without an identified idle start, a prespecified reservation deadline gives a different, observable endpoint.

<a name="section-17"></a>

## 17  What the guarantee leaves open

<a name="section-17-1"></a>

### 17.1  An idle timer changes the problem

Our controller can launch immediately or release its claim on the spare server for the rest of the episode. This represents a dispatch interface in which rejecting a backfill closes that opportunity. A scheduler able to reserve an idle server and revisit the decision on a timer can do substantially better.

For example, take $`K=1`$, $`b=2`$, $`\Delta=.25`$. Each original is equally likely to be uniform on $`[1,1.1]`$ or $`[5,5.1]`$. Extras are uniform on $`[2,2.1]`$. An immediate launch violates exactly when one original is early, an event of probability $`1/2`$. Any feasible immediate policy launches with probability at most $`2\epsilon`$, so its expected work is at most $`4.2\epsilon`$ seconds.

Instead wait until $`1.1`$ and launch only if no original has finished. This happens with probability $`1/4`$, and the extra then completes before the opening. The timer earns at least $`.5`$ seconds with zero risk. This difference is entirely due to information obtained by waiting. The lower bounds and the comparison with the oracle in this paper apply to the immediate-decision class.

<a name="section-17-2"></a>

### 17.2  Conclusions

A protected start can depend on two times, the opening with a server available and the opening without it. This description covers interchangeable workers and some fixed placement constraints. Every immediate policy takes a prefix of a common sequence of potential extras. This separates the two history costs. For Theorem 4's regime and $`\delta\le1/4`$, both costs match their lower bounds up to logarithms. At fixed $`a/H\gt 0`$ the effective cap is at most $`\lceil H/a\rceil`$.

Compare simple and planned policies under the same calibration procedure and measure both short and long delays. The scheduler itself affects the value of prediction &#91;[11](#bib-b11)&#93;. One price change suffices on our separation family, and a richer menu can hurt when validation data are scarce. A queue-wide analysis would need to track arrivals and the resources held after the opening. Pre-opening service alone cannot establish a throughput gain.

<a name="references"></a>

## References

<a name="bib-b1"></a>

**&#91;1&#93;** M. Pontier and J. Szpirglas. [Arrêt optimal avec contrainte.](https://doi.org/10.2307/1427325) *Advances in Applied Probability* 15(4), 798–812, 1983.

<a name="bib-b2"></a>

**&#91;2&#93;** A. Nissimov and D. G. Feitelson. [Probabilistic Backfilling.](https://doi.org/10.1007/978-3-540-78699-3_6) *Job Scheduling Strategies for Parallel Processing*, LNCS 4942, 2008. See pp. 107–109.

<a name="bib-b3"></a>

**&#91;3&#93;** Z. Zhang, Z. Hou, T. Ji, S. Zhao, M. Chen and Y. Liu. [CENTILE: A Generative Telemetry Foundation Model for Quantile-Driven Resource Management.](https://arxiv.org/abs/2608.01725v2) arXiv:2608.01725v2, 2026. Proposition 1.

<a name="bib-b4"></a>

**&#91;4&#93;** Z. Wang and I. Grosof. [Pareto-Optimal Scheduling in the Half-batch Multiserver-job Model.](https://arxiv.org/pdf/2607.08999v2) arXiv:2607.08999v2, 2026. Theorem 4.1 and Section 5.3.

<a name="bib-b5"></a>

**&#91;5&#93;** A. Piunovskiy and Y. Zhang. [Extreme occupation measures in Markov decision processes with a cemetery.](https://arxiv.org/abs/2307.03158) arXiv:2307.03158, 2023. Theorem 2.

<a name="bib-b6"></a>

**&#91;6&#93;** K. Goel, C. Dann and E. Brunskill. [Sample Efficient Policy Search for Optimal Stopping Domains.](https://www.ijcai.org/proceedings/2017/237) *IJCAI*, 2017.

<a name="bib-b7"></a>

**&#91;7&#93;** C. Guo, Z. Huang, Z. G. Tang and X. Zhang. [Generalizing Complex Hypotheses on Product Distributions: Auctions, Prophet Inequalities, and Pandora's Problem.](https://proceedings.mlr.press/v134/guo21a.html) COLT, PMLR 134, 2021. Theorem 5 and Lemma 6.

<a name="bib-b8"></a>

**&#91;8&#93;** T. Harada, Y. Kawase and H. Sumita. [Beyond Monotonicity: Stochastic Online Optimization under Semi-Bandit Feedback.](https://arxiv.org/abs/2611.02739) arXiv:2611.02739, 2026. Section 4.4.

<a name="bib-b9"></a>

**&#91;9&#93;** Q. Hu, P. Sun, S. Yan, Y. Wen and T. Zhang. [Characterization and Prediction of Deep Learning Workloads in Large-Scale GPU Datacenters.](https://doi.org/10.1145/3458817.3476223) *SC*, 2021. [Helios data and schema.](https://github.com/S-Lab-System-Group/HeliosData)

<a name="bib-b10"></a>

**&#91;10&#93;** C. J. Clopper and E. S. Pearson. [The use of confidence or fiducial limits illustrated in the case of the binomial.](https://doi.org/10.1093/biomet/26.4.404) *Biometrika* 26(4), 404–413, 1934.

<a name="bib-b11"></a>

**&#91;11&#93;** D. Leone, A. Borghesi, Z. Kiziltan, F. Antici and A. Acquaviva. [Scheduler-Aware Evaluation of Job Duration Prediction in HPC Scheduling.](https://arxiv.org/abs/2612.27045) arXiv:2612.27045, 2026. Tables 7–8.

<a name="bib-b12"></a>

**&#91;12&#93;** A. N. Angelopoulos, S. Bates, E. J. Candès, M. I. Jordan and L. Lei. [Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control.](https://arxiv.org/abs/2110.01052v5) arXiv:2110.01052v5, 2022. Theorem 1.

<a name="bib-b13"></a>

**&#91;13&#93;** T. S. Ferguson. [Optimal Stopping and Applications.](https://math.ucla.edu/~tom/Stopping/sr5.pdf) Chapter 5, Theorem 1. Online lecture notes.

<a name="bib-b14"></a>

**&#91;14&#93;** J. Wan, S. R. Sinclair, D. Shah and M. J. Wainwright. [Exploiting Exogenous Structure for Sample-Efficient Reinforcement Learning.](https://arxiv.org/abs/2409.14557v5) arXiv:2409.14557v5, 2026. Section 6.2, Theorem 5.

<a name="bib-b15"></a>

**&#91;15&#93;** C. Pla, H. Richard, M. Abeille and V. Perchet. [Minimax PAC Bounds for Learning in Exogenous Contextual MDPs.](https://arxiv.org/abs/2606.25170v3) arXiv:2606.25170v3, 2026. Theorem 1.

<a name="bib-b16"></a>

**&#91;16&#93;** S. Vaswani, L. F. Yang and C. Szepesvári. [Near-Optimal Sample Complexity Bounds for Constrained MDPs.](https://papers.nips.cc/paper_files/paper/2022/file/14a5ebc9cd2e507cd811df78c15bf5d7-Paper-Conference.pdf) NeurIPS, 2022. Section 5.

<a name="bib-b17"></a>

**&#91;17&#93;** M. Alharbi, M. Roozbehani and M. Dahleh. [Sample Efficient Reinforcement Learning with Partial Dynamics Knowledge.](https://arxiv.org/abs/2312.12558) AAAI, 2024.

<a name="bib-b18"></a>

**&#91;18&#93;** X. Tong, Y. Feng and J. J. Li. [Neyman-Pearson classification algorithms and NP receiver operating characteristics.](https://doi.org/10.1126/sciadv.aao1659) *Science Advances* 4(2), eaao1659, 2018.

<a name="bib-b19"></a>

**&#91;19&#93;** S. Bates, A. Angelopoulos, L. Lei, J. Malik and M. I. Jordan. [Distribution-Free, Risk-Controlling Prediction Sets.](https://arxiv.org/abs/2101.02703) 2021.

<a name="bib-b20"></a>

**&#91;20&#93;** S. Samsi, M. Weiss, D. Bestor et al. [The MIT Supercloud Dataset.](https://doi.org/10.1109/HPEC49654.2021.9622850) *HPEC*, 2021. [202201 release](https://registry.opendata.aws/dcc/), accessed 26 December 2026.
