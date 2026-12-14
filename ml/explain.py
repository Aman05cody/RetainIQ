"""Exact per-model SHAP on uncalibrated output with business feature grouping."""

import numpy as np

from ml.preprocessing import business_columns


class ExplanationEngine:
    def __init__(self, pipeline, kind, background):
        import shap

        self.pipeline = pipeline
        self.model = pipeline.named_steps["model"]
        self.features = business_columns(pipeline)
        self.scale = "raw_positive_probability" if kind == "forest" else "raw_log_odds"
        if kind == "logistic":
            self.explainer = shap.LinearExplainer(self.model, background)
        else:
            self.explainer = shap.TreeExplainer(self.model, feature_perturbation="tree_path_dependent",
                                               model_output="raw")

    def grouped(self, frame):
        import shap

        transformed = self.pipeline[:-1].transform(frame)
        explanation = self.explainer(transformed)
        values = np.asarray(explanation.values, dtype=float)
        base = np.asarray(explanation.base_values, dtype=float)
        if values.ndim == 3:
            values = values[:, :, 1]
            base = base[:, 1]
        base = np.broadcast_to(base.reshape(-1), (len(frame),))
        names = list(dict.fromkeys(self.features))
        grouped = np.column_stack([values[:, np.asarray(self.features) == name].sum(axis=1) for name in names])
        restored = base + grouped.sum(axis=1)
        if self.scale == "raw_positive_probability":
            raw = self.model.predict_proba(transformed)[:, 1]
        else:
            # Compare on the margin scale before probability clipping or calibration.
            if hasattr(self.model, "decision_function"):
                raw = self.model.decision_function(transformed)
            elif hasattr(self.model, "get_booster"):
                raw = self.model.predict(transformed, output_margin=True)
            else:
                raw = self.model.predict(transformed, raw_score=True)
        if not np.allclose(restored, raw, atol=2e-4, rtol=1e-5):
            raise ValueError("Grouped SHAP values do not reconstruct the model output.")
        data = self.pipeline.named_steps["derive"].transform(frame)[names]
        return shap.Explanation(values=grouped, base_values=base, data=data.to_numpy(),
                                feature_names=names), float(np.max(np.abs(restored-raw)))

    def summarize(self, frame, top=4):
        values, residual = self.grouped(frame)
        result = []
        for i, row in enumerate(values.values):
            contributions = sorted(zip(values.feature_names, row), key=lambda pair: -abs(pair[1]))
            up = [{"feature": name, "value": float(value)} for name, value in contributions if value > 0][:top]
            down = [{"feature": name, "value": float(value)} for name, value in contributions if value < 0][:top]
            result.append({
                "scale": self.scale, "baseline": float(values.base_values[i]),
                "raw_output": float(values.base_values[i] + row.sum()),
                "positive": up, "negative": down,
                "all_contributions": {name: float(value) for name, value in contributions},
                "max_batch_additivity_residual": residual,
                "summary": "Largest upward contribution: " + (up[0]["feature"] if up else "none")
                + ". Largest downward contribution: " + (down[0]["feature"] if down else "none") + ".",
            })
        return result
