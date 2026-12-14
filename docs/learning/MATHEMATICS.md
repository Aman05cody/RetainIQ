# Mathematics from the RetainIQ workflows

All hand calculations below use illustrative numbers. Use the matching repository reference for measured benchmark values, exact library conventions and assumptions. Track units, denominators and train/validation/test roles in each exercise.

## Distribution, sampling and summary

For a sample of size n with values x₁,…,xₙ, the mean is Σxᵢ/n and sample variance is Σ(xᵢ−mean)²/(n−1). The standard deviation is its square root and shares the original units. With charges (20, 30, 40), the mean is 30; squared deviations are (100, 0, 100), sample variance is 100 and the standard deviation is 10. The median is 30. A high outlier changes mean and variance more than it changes the median. A quantile records where values lie under the specified interpolation convention and has the original units.

If 4 of 20 known outcomes are churned, the empirical P(churn) is 0.20. If 3 of those 4 churned records came from 6 monthly-contract records, P(churn | monthly) is 3/6, and P(monthly | churn) is 3/4. Swapping numerator/denominator answers a different question. Treat the benchmark probability as a count-based description of the labeled source population. Missing outcomes belong in neither observed label count.

A Bernoulli variable y has y∈{0,1}, mean p and variance p(1−p). Independent identical Bernoulli trials generate a Binomial count. Shared business conditions can violate this independence. A sample statistic is affected by underlying sampling, imbalance and coverage. See [EDA](../EDA_REPORT.md) and [statistics](../../backend/retainiq/analysis/statistics.py).

## Covariance, correlation and hypothesis tests

Sample covariance is Σ(xᵢ−x̄)(yᵢ−ȳ)/(n−1). Pearson r divides this covariance by the product of sample standard deviations. For x=(1,2,3) and y=(5,7,9), the products equal (2,0,2). Covariance is 2. The standard deviations are 1 and 2, so r=1. Pearson describes linear association. Spearman works on ranks and describes monotonic association. A common association can come from a third variable. See [statistical analysis](../STATISTICAL_ANALYSIS.md).

An illustrative 2×2 contingency table contains churned/retained counts (8,12) and (2,18) in two groups of 20. Independence predicts 5 churned and 15 retained in each row. Pearson's χ² statistic is Σ(O−E)²/E = 1.8+0.6+1.8+0.6 = 4.8 with one degree of freedom, giving an uncorrected p≈0.0285. Cramér's V here is √(4.8/40) ≈ 0.346. Small cells can require an exact method, and different corrections change p. With three sorted p-values 0.02, 0.04 and 0.20, Holm compares the first to 0.05/3≈0.0167 and stops at no rejections. It controls family-wise error for the predeclared family.

For x successes in n, use a Wilson interval to avoid some problems of the naive normal proportion interval. With p̂=x/n and z=1.96, center is (p̂+z²/(2n))/(1+z²/n) and half-width is z√(p̂(1−p̂)/n+z²/(4n²))/(1+z²/n). For x=20, n=100, center≈0.211 and half-width≈0.078, so interval≈[0.133,0.289]. In frequentist terms 95% refers to repeat-design coverage, given assumptions. A bootstrap resamples rows with replacement to approximate a statistic's distribution. Preserve groups or time dependencies if the rows are not exchangeable.

## Logistic regression, loss and optimization

Let x be a feature vector, w weights and b intercept. Score z=b+wᵀx, probability p=σ(z)=1/(1+e^(−z)). Odds p/(1−p)=e^z. For x=2, w=0.5 and b=−2, z=−1 and p≈0.26894. Multiply the odds by e^0.5 for a one-unit x change at fixed w. Probability differences also depend on the initial z.

Two-class cross-entropy for one row is −[y ln(p)+(1−y)ln(1−p)]. At y=1 and p=0.26894, loss≈1.3133. The derivative with respect to z is p−y and with respect to w is (p−y)x≈−1.4621. A learning rate 0.1 makes the illustrative weight update w←0.5−0.1(−1.4621)≈0.6462. Derivative sign can be verified with a small finite difference.

L1 adds λΣ|wⱼ| and can create sparse weights. L2 adds λΣwⱼ², with derivative 2λwⱼ. Elastic net mixes them; optimization conventions and the library parameter C determine scale. In RetainIQ the selected logistic configuration uses L2 mix through an elastic-net implementation. The solver need not follow this one-row gradient calculation literally. Scaling continuous features makes penalty strength and convergence easier to reason about. Fit scaling only inside training. See [candidate models](../../ml/models.py) and [feature pipeline](../../ml/preprocessing.py).

## Trees, forests and boosting

At a node with class shares pₖ, entropy is −Σpₖlog₂pₖ and Gini impurity is 1−Σpₖ². A 3:1 node has entropy≈0.811 and Gini=0.375. Splitting into a pure two-positive child and a mixed one-positive/one-negative child yields weighted Gini 0.5×0+0.5×0.5=0.25. Gain is 0.375−0.25=0.125. Deep trees can perfectly fit training noise; leaf size and depth constrain complexity.

A random forest builds trees on bootstrap samples and samples feature candidates for splits. Aggregating probabilities across three illustrative trees with scores 0.2, 0.4 and 0.6 gives 0.4. Diversity makes aggregation reduce variance when errors are imperfectly correlated. It does not guarantee that every tree or the forest is calibrated.

Gradient boosting adds new functions to a current score Fₜ. An illustrative Fₜ=−0.5 with leaf update h=0.8 and learning rate η=0.1 yields Fₜ₊₁=Fₜ+ηh=−0.42 and p≈0.397. Under logistic loss the first-order gradient is p−y and the Hessian is p(1−p). Boosted tree libraries use gradient information to choose splits and leaf values, with implementation-specific histogram and regularization choices. XGBoost and LightGBM were evaluated during training. Their presence in the comparison does not imply they were selected. See [training search](../../ml/train.py).

## Evaluation, calibration and decisions

For true positives TP, false positives FP, true negatives TN and false negatives FN, precision=TP/(TP+FP), recall=TP/(TP+FN), FPR=FP/(FP+TN) and F1=2TP/(2TP+FP+FN). With TP=18, FP=12, TN=62, FN=8, precision=0.60, recall≈0.692, FPR≈0.162 and F1≈0.643. A threshold trades missed alerts against review load. Class prevalence changes precision for the same sensitivity and specificity.

ROC AUC has a paired ranking interpretation, counting ties half. For positive scores 0.8,0.4 and negative 0.6,0.2, positives win three of four pairs, so AUC=0.75. Average precision (AP) sums each precision times the recall increase at distinct descending score thresholds. In the same four scores, recall increases by 0.5 at precision 1 and by 0.5 at precision 2/3, giving AP≈0.833. AP and trapezoidal area under precision-recall curves use different conventions.

Brier = Σ(pᵢ−yᵢ)²/n. For p=(0.8,0.3), y=(1,0), it is (0.04+0.09)/2=0.065. Calibration asks whether among comparable scores, observed label share matches mean predicted score. In a bin with 20 of 100 observations and mean predicted 0.6 but observed 0.5, the bin contributes 0.2×0.1=0.02 to weighted ECE. ECE depends on binning and sample size. Sigmoid scaling fits a constrained mapping; isotonic fits a nondecreasing flexible mapping. Compare both to the raw output on independent validation. Read [evaluation](../../ml/evaluation.py), [calibration](../../ml/calibration.py), [threshold policies](../../ml/thresholds.py) and [frozen results](../MODEL_EVALUATION.md).

## Shapley values and additivity

A Shapley value φⱼ averages v(S∪{j})−v(S) over all permutations of features. For n inputs the coalition weighting is |S|!(n−|S|−1)!/n!. Suppose v(∅)=0, v(A)=0.2, v(B)=0.1 and v(A,B)=0.5. A contributes (0.2+(0.5−0.1))/2=0.30. B contributes (0.1+(0.5−0.2))/2=0.20. The baseline plus contributions reconstructs 0.5.

Grouping adds the encoded feature values belonging to the same business feature. With logistic SHAP, add contributions on log-odds, then convert the overall score if appropriate. Adding probability deltas computed from each feature independently generally does not preserve additivity. Baseline and handling of correlated inputs affect interpretation. Read [implementation](../../ml/explain.py) and [scope](../EXPLAINABLE_AI.md).

## Clustering, vectors and PCA

K-Means minimizes Σᵢ||xᵢ−μzᵢ||², with assignment zᵢ and centroid μ. Points (0,2,8,10) with centers 1 and 9 yield squared distance 1 each and inertia 4. The next centroid update keeps 1 and 9. Arbitrary Euclidean units can overwhelm a mixed input representation; the implemented preprocessing scales and weights selected blocks.

For each point let a be mean same-cluster distance and b minimum mean distance to another cluster. Silhouette s=(b−a)/max(a,b). At x=2, a=2 and b=(6+8)/2=7, so s=5/7≈0.714. Values near one indicate strong separation in the selected representation. DBSCAN groups dense regions with an ε radius and minimum neighbors and may mark noise; its assessed cluster scores exclude noise while noise share is reported. Hierarchical clustering forms nested groups through linkage. Stability and usefulness matter alongside separation.

For centered rows in matrix Xc, sample covariance C=XcᵀXc/(n−1). A unit eigenvector v has Cv=λv, where λ is variance along v. With illustrative C=diag(4,1), vectors (1,0) and (0,1) have eigenvalues 4 and 1. The first component explains 4/(4+1)=80%. A centered row (2,3) projects to 2 on the first component, reconstructing (2,0) with squared error 9 if using just that axis. RetainIQ uses scikit-learn full SVD for stable numerical fitting and stores first-three coordinates. Eigenvector signs are arbitrary; consistent fit metadata lets later projections share orientation. Read [segmentation](../../analytics/bi/segmentation.py) and [PCA reference](../DIMENSIONALITY_REDUCTION.md).

## Financial proxy, optimization and ROI

Let p be label propensity and c recorded monthly charge. Exposure E=pc. For (p,c)=(0.40,50) and (0.60,20), exposure terms are 20 and 12, giving total 32. Use only rows with compatible units and known score and charge. Counts and missingness accompany the total. For t=1…T, define a scenario factor F=mΣs^(t−1)/(1+d)^t, using margin m, survival s and discount d. With T=2, m=0.5, s=0.8 and d=0.10, F≈0.78512. At assumed effectiveness e=0.25, first customer's scenario value is 20×F×0.25≈3.926. At cost 2, net≈1.926 and ROI≈96.3%.

For one common per-contact cost k, choose each xᵢ∈{0,1}, maximize Σ(valueᵢ−k)xᵢ with Σxᵢ≤capacity and kΣxᵢ≤budget. Any selected lower-value action can be replaced by an unselected higher-value action at the same cost, improving the objective. This proves why sorting positive-net candidates works here. If three candidates have value 7, 4 and 1, cost 2 and budget 4, choose the first two. Spend=4, total value=11, net=7 and ROI=1.75. Zero spend has unavailable ROI. This scenario cannot establish causal effectiveness or gains. Read [financial code](../../analytics/bi/business.py) and [assumptions](../RETENTION_OPTIMIZATION.md).

## Drift and uncertainty

For fixed bins with normalized reference weights pᵢ and incoming weights qᵢ, PSI=Σ(qᵢ−pᵢ)ln(qᵢ/pᵢ). For p=(0.8,0.2), q=(0.6,0.4), the terms are −0.2 ln(0.75)≈0.05754 and 0.2 ln(2)≈0.13863, totaling 0.19617. For categorical probabilities, Jensen–Shannon divergence is (KL₂(p‖m)+KL₂(q‖m))/2 with m=(p+q)/2. Using disjoint distributions yields 1 bit before smoothing. The implementation smooths buckets and reports missingness and, where appropriate, unseen rate. Its review cutoffs are heuristics with a minimum known sample size.

A two-sample KS statistic is the maximum separation between empirical CDFs. For illustrative values (1,2) and (3,4), D=1. Its p-value under a continuous independent null depends on sample sizes and the method. RetainIQ uses PSI for numeric drift and Jensen–Shannon for categorical drift. Many simultaneous feature monitors increase the opportunity for false alerts. Investigate magnitude, sample coverage and operability before promoting a change. Feature or score drift alone cannot show an accuracy decline. Read [monitoring math and policy](PHASE_09_MLOPS.md) and [drift implementation](../../ml/drift.py).
