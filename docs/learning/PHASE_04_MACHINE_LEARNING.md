# Phase 4 learning guide

Use the [Windows commands](../MODEL_TRAINING.md) to train the benchmark configuration, then execute notebooks 09–15 against its frozen registry ID. Use [actual metrics](../MODEL_EVALUATION.md) to check the examples.

## From data to supervised learning

A supervised learner receives predictors X and a label y. This problem is binary because y is 1 for Yes and 0 for No. A score estimates the probability of the benchmark label under its sample distribution. The original split is stratified to preserve that distribution. Repeated accounts would require grouping, and a production forward target would require chronological windows and a gap matching the label horizon.

Read `ml/dataset.py` first. Its split SHA and source hashes reject tampering or a revision mismatch. The one-to-one join verifies customer membership. In `ml/train.py`, follow `training, fit_calibration, validation`, then locate the frozen bundle write before `xy(data["test"])`. The first three partitions have work to do. The last partition measures the already-fixed choice.

## Features, preprocessing and models

Read `pipeline_for` in `ml/preprocessing.py`. First, stateless rules calculate named features without learning. Next, a column transformer fits numeric medians and one-hot columns. One-hot represents a category as a vector such as (0, 1, 0). Linear models also fit standardization z = (x − μ)/σ; trees can split on original order and usually need no scaling. Finally, the estimator sees the transformed rows. During CV, sklearn clones and refits the whole pipeline for each fit fold. Training medians or categories must never use validation or test observations.

Logistic regression calculates z = β₀ + Σβⱼxⱼ. The log-odds equal z, and sigmoid σ(z) = 1/(1 + e^(−z)) maps the margin to a propensity. Binary cross-entropy is −[y log p + (1−y) log(1−p)]. Elastic-net penalties trade shrinkage and selective zeroing of coefficients. A large penalty can increase bias and underfit. A high-variance flexible model can overfit idiosyncratic rows. Read the training and CV learning curves side by side.

Decision trees greedily split to improve class purity. Random forests bootstrap examples and sample features before splitting, then average predictions. This is bagging: averaging partly independent errors reduces variance. Boosting adds weak trees sequentially to improve the loss. XGBoost uses regularized gradient/Hessian gain and CPU histograms. LightGBM grows the best leaf first within configured bounds. Their knobs and compute trade-offs are in [training](../MODEL_TRAINING.md).

Class imbalance means the training loss can favor the majority. Inspect dummy accuracy and AP. Weights change loss contributions and can shift rankings and scores. SMOTE creates minority examples by interpolation. A numeric interpolation in one-hot space can describe impossible service configurations, and resampling before splitting leaks transformed observations. This benchmark compares weights and avoids resampling. See notebook 11 for the controlled feature and weighting comparisons before additional parameter draws.

## Read evaluation and calibration correctly

A confusion matrix counts TP, FP, TN and FN. Precision is TP/(TP+FP), recall is TP/(TP+FN), and F1 is twice their product divided by their sum. Specificity is TN/(TN+FP). Accuracy averages correct decisions across classes; balanced accuracy averages recall and specificity. ROC shows true-positive rate against false-positive rate, while precision–recall emphasizes the positive class. ROC-AUC is the probability a random positive outranks a random negative, with half credit for ties. Average precision weights precision by recall increments. Trapezoidal PR AUC interpolates the same axes and yields a different statistic.

Calibration evaluates score reliability rather than a binary decision. Brier measures mean squared probability error. In notebook 13 compare raw, sigmoid and isotonic reliability, and check how ECE depends on bin counts. In notebook 14 observe how flagging more customers changes false positives, recall, and operational capacity. A validation F1 optimum is useful for a balanced example. Change costs only in a newly configured development run and use an untouched final cohort to evaluate new choices.

## Interpret and operate responsibly

A feature importance summarizes a property of the fitted model. An individual Shapley allocation distributes the difference between a model output and a reference over features. In notebook 15, add the baseline and signed contributions, compare to the raw output, then inspect the displayed calibrated score separately. Correlated features may share or trade attribution. An explainable dependency does not establish a causal effect.

Serialization snapshots a fitted pipeline so the same transforms are used at inference. Joblib bundles are trusted local files only. The registry digest ties data, configuration, dependencies and code together; run IDs link experiment records and metrics in MLflow. Before operational use, verify date semantics, use population-appropriate data, assess demographic performance and calibration, and define human review, rollback and drift monitoring.

## Exercises and interview questions

| Question | Answer or exercise |
| --- | --- |
| What happens if scaling is fit before CV? | Fold validation rows affect means and standard deviations. Move it into the pipeline and compare folds. |
| Why train a dummy? | It sets the prevalence baseline. A useful ranking must improve AP without relying on majority accuracy. |
| How do bagging and boosting differ? | Bagging averages bootstrapped models. Boosting adds models sequentially to reduce the current loss. |
| How do you diagnose overfit? | Examine the learning curve and train–CV gap. Change complexity on training/validation. |
| Why might weighting need calibration? | It changes the effective loss prior. Compare Brier and calibration on unweighted validation. |
| Why can ROC and AP disagree? | ROC scales by negatives, and precision depends on false positives and prevalence. Work through the held-out confusion matrix. |
| How does capacity change the threshold? | Sweep the frozen validation score grid and find the point that flags the most true outcomes within the budget. |
| Why exceed 0.5, or use a lower threshold? | A threshold is a decision rule shaped by error costs and capacity. It is separate from probability meaning. |
| Why can't a raw SHAP sum equal a calibrated probability? | A downstream nonlinear transformation changes the output space. Reconstruct the raw margin first. |
| Could the bundle be used to claim 30-day churn? | The benchmark lacks dated cutoffs and verified horizons. Develop the time-defined target with new authorized data. |
