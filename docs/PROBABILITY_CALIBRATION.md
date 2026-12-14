# Probability calibration

A high ranking score or accuracy can coexist with misleading probabilities. In a calibrated benchmark group with mean score 0.30, the expected label frequency is about 0.30. Reweighting, boosted margins, feature mix and small groups may shift the relationship.

Fit two maps on 704 reserved calibration customers. Sigmoid fits a regularized logistic map of the base logit, so the calibrated score is σ(a logit(p) + b). Isotonic fits a monotonic step function that minimizes squared errors, so it can overfit sparse score regions and introduce ties. The raw probabilities are the third candidate. Scores are clipped to [0.000001, 0.999999] for finite loss and a valid no-contact threshold. Compare methods by Brier then log loss on the 705 decision-validation records. The exact chosen method is persisted and returned by inference.

Brier is mean (p − y)². Log loss averages −[y log p + (1−y) log(1−p)]. For ECE, bin [0,1] into ten equal-width bins and sum the frequency-weighted absolute gap between group mean score and observed label rate. Empty bins contribute zero, and ECE depends on sample size and binning. The reliability chart displays populated-bin means and observed rates. Check the [measured evaluation](MODEL_EVALUATION.md) for the winning method and actual comparison values.
