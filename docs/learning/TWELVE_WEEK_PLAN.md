# Twelve weeks to understand and rebuild RetainIQ

Schedule four sessions per week. Use one to read and trace code, two to calculate and implement, and one to review, debug and explain. Keep a notebook of measurements and assumptions with your answers. Use the [course index](course/README.md), [mathematics guide](MATHEMATICS.md), [file walkthrough](SOURCE_WALKTHROUGH.md) and [demo script](../career/DEMO_SCRIPT.md).

## Week 1 · Python and dataset foundations

- **Lecture order** 01–04. Understand the customer decision and practice Python environments, Pandas, NumPy and benchmark provenance.
- **Build and inspect** Write a loader for a tiny CSV with a nullable numeric column, then compare column types and outcomes in the governed dataset. Follow `read_rows` and document one row rejection.
- **SQL and math practice** Group a few rows by label with SQL or hand tables and check the mean and sample variance in NumPy. Reconcile the label denominator.
- **Reconstruct and review** Implement count/mean without Pandas, then compare. Mock interview question: why is a snapshot share different from churn per billing period? Answer using available dates and denominator.

## Week 2 · ETL and PostgreSQL

- **Lecture order** 05–07. Learn staging, transaction boundaries, composite keys, CTEs and basic RLS.
- **Build and inspect** Sketch the imports/customers/snapshots join and run the benchmark SQL in the prescribed scope. Build a disposable staging load and repeat it with the same source.
- **SQL and math practice** LEFT JOIN rows with unknown labels, use `NULLIF` for a zero denominator, then rank values with a window function. Predict row counts before queries.
- **Reconstruct and review** Implement a record fingerprint and idempotent insert using a toy table. Mock interview question: which tenant key belongs in the relationship? Answer from the composite foreign key and membership policy.

## Week 3 · Statistics and EDA

- **Lecture order** 08–10. Explain summary statistics, contingency tables, uncertainty and association.
- **Build and inspect** Plot monthly charges alongside missingness and compare observed label share across actual contracts. Follow the EDA code to reconcile values and record scope.
- **SQL and math practice** Write a grouped label report, compute an illustrative Wilson interval, then compare covariance and rank correlation with a tiny input.
- **Reconstruct and review** Calculate χ² and effect size by hand and document when you would use an exact test. Explain why a small p-value does not identify an intervention.

## Week 4 · Features and first supervised models

- **Lecture order** 11–13. Fit preprocessing inside folds, split datasets correctly and derive logistic regression.
- **Build and inspect** Recreate a small scikit-learn Pipeline and classify a simple feature inventory by “available at scoring” and “arrives later”. Compare with the repository allowlist.
- **SQL and math practice** Verify split customer keys are disjoint with a join. Work one sigmoid and cross-entropy gradient step without a library.
- **Reconstruct and review** Implement numerically stable logistic probabilities for an illustrative 2D array. Explain to a mock interviewer why fitting an imputer on held-out records leaks information.

## Week 5 · Model candidates and tuning

- **Lecture order** 14–16. Learn tree impurity, bagging, gradient boosting and fold-based comparison.
- **Build and inspect** Trace the bounded candidate search, then compare a dummy and two estimators on a disposable split without replacing artifacts.
- **SQL and math practice** Count both classes by fold. Calculate weighted Gini decrease and one illustrative boosting update.
- **Reconstruct and review** Implement one decision stump and explain how bagging and boosting address different error mechanisms. Document runtime and comparison settings you chose.

## Week 6 · Evaluation, calibration and SHAP

- **Lecture order** 17–19. Read metrics by decision threshold, estimate calibration, and explain an individual raw score.
- **Build and inspect** Use a tiny labeled score list to reconstruct the confusion matrix and calibration bins. Inspect one approved-model explanation and check additivity.
- **SQL and math practice** Use CASE expressions to aggregate TP, TN, FP and FN. Compute Brier and one two-feature Shapley example.
- **Reconstruct and review** Write threshold metrics with zero-denominator behavior. Explain the distinct roles of CV, calibration fit, validation policy and final test in a mock interview.

## Week 7 · Clustering and linear algebra

- **Lecture order** 20–21. Understand K-Means, hierarchical and density-based clustering, stability and PCA.
- **Build and inspect** Compare two segment solutions on illustrative values. Trace the frozen transformation and verify that the assigned labels come from the wider representation.
- **SQL and math practice** Join one predicted segment per customer and report size. Calculate a centroid, sample covariance and two-component explained variance.
- **Reconstruct and review** Implement a K-Means update and PCA projection from a 2×2 covariance matrix. Explain why a 2D view can hide separation.

## Week 8 · Retention analytics and analytics reports

- **Lecture order** 22–23. Separate observed charge, probability-weighted exposure and scenario assumptions.
- **Build and inspect** Reconcile an exposure total, use Retention Studio, and document which inputs are measured versus chosen. Generate one local report and inspect it for metadata.
- **SQL and math practice** Group the exposure proxy by segment. Compute scenario net value, ROI and a zero-spend case, then trace budget and capacity.
- **Reconstruct and review** Independently implement the equal-cost optimization and justify greedy selection. In a mock interview name evidence needed to estimate an intervention effect.

## Week 9 · FastAPI, database jobs and authentication

- **Lecture order** 24–26. Trace scope, JWT, membership, RLS, validation and asynchronous work.
- **Build and inspect** Run local platform tests. Draw the request lifecycle and trace one report from API route to durable job, store and download.
- **SQL and math practice** Use bound inputs to count rows for two local test roles. Estimate retry capacity for a bounded worker workload.
- **Reconstruct and review** Build a tiny FastAPI service with a typed request and organization-bound repository. Explain role checks versus row restrictions in a mock interview.

## Week 10 · Frontend and interactive graphics

- **Lecture order** 27–30. Connect route state to dashboards and learn rendering, responsive design and motion preferences.
- **Build and inspect** Rebuild a simple metrics view with server-side fetch, explicit error/empty states, accessible table and a client interaction. Compare 2D and 3D maps.
- **SQL and math practice** Reconcile dashboard aggregate and displayed denominator. Calculate GPU attribute bytes and explain pixel-density cost.
- **Reconstruct and review** Implement a point browser that supports reduced motion and keyboard access. Interview yourself on which logic must stay on the server.

## Week 11 · AI Copilot, Power BI and model operations

- **Lecture order** 31–33. Ground LLM evidence, model a BI star and inspect drift and model registry flows.
- **Build and inspect** Simulate provider failures using the contract tests. Reconcile the Power BI file kit and, with Windows Power BI Desktop, compare filtered DAX. Regenerate a reference in disposable storage.
- **SQL and math practice** Compare a filtered DAX count with the equivalent SQL. Compute PSI for two bins and explain missing/unseen bucket handling.
- **Reconstruct and review** Implement validation of bounded evidence indexes, then one small drift metric. In a mock interview distinguish input drift, score drift and concept change.

## Week 12 · Deployment, independent reconstruction and interview

- **Lecture order** 34, then revisit 03, 12, 17, 22 and 26. Read the final acceptance report and test claims aloud.
- **Build and inspect** Recreate a small local app from raw rows through validation, split, model score, a protected API and an accessible chart. Use the release readiness and local restore instructions.
- **SQL and math practice** Write a repeatable import-to-report aggregate and show its proof on paper. Estimate resource budget for one API worker, one frontend process and the database with headroom.
- **Reconstruct and review** Present the benchmark provenance, one verified security boundary and one remaining release check. Run a 20-minute mock technical interview using the [questions and answers](../career/TECHNICAL_INTERVIEW_QA.md). Review missed questions by reopening the source.

## Package preparation

The handbook, 34 lectures, diagram collection, mathematical guide, source walkthrough, SQL and Power BI guides, practice solutions and interview materials form the learning-kit content. These Markdown references work from the repository. For a later standalone document or archive, preserve paths or remap links to the included source excerpts and render the diagrams as accessibility-labeled figures. Final packaging and production screenshots are part of the separate release brief.
