"""Generate diagnostic PNGs from the recorded run and aligned SHAP outputs."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from retainiq.analysis.visuals import COLORS


def save(figure, folder, name):
    figure.savefig(Path(folder) / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close(figure)


def diagnostics(report, folder):
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for label, curve in report["curves"].items():
        axes[0].plot(curve["fpr"], curve["tpr"], label=label)
        axes[1].plot(curve["recall"], curve["precision"], label=label)
    axes[0].plot([0, 1], [0, 1], "--", color="gray", linewidth=1)
    axes[0].set(title="ROC", xlabel="False-positive rate", ylabel="True-positive rate")
    axes[1].axhline(report["prevalence"]["test"], linestyle="--", color="gray", linewidth=1)
    axes[1].set(title="Precision–recall", xlabel="Recall", ylabel="Precision")
    axes[1].legend()
    save(fig, folder, "roc_and_precision_recall")

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], "--", color="gray")
    for kind, reliability in report["calibration"]["validation_reliability"].items():
        ax.plot([p["mean"] for p in reliability], [p["observed"] for p in reliability], marker="o", label=kind)
    ax.set(xlim=(0,1), ylim=(0,1), title="Validation reliability · equal-width bins",
           xlabel="Mean benchmark propensity", ylabel="Observed label proportion")
    ax.legend()
    save(fig, folder, "calibration")

    fig, ax = plt.subplots()
    rows = report["threshold_grid"]
    for name in ["precision", "recall", "f1", "alert_share"]:
        ax.plot([row["threshold"] for row in rows], [row[name] for row in rows], label=name)
    ax.axvline(report["decision"]["threshold"], linestyle="--", color=COLORS["churn"])
    ax.set(title="Validation operating trade-offs", xlabel="Score threshold", ylim=(0, 1))
    ax.legend()
    save(fig, folder, "threshold_performance")

    fig, ax = plt.subplots()
    matrix = report["test"]["confusion"]
    values = np.array([[matrix["tn"], matrix["fp"]], [matrix["fn"], matrix["tp"]]])
    ax.imshow(values, cmap="BuGn")
    for index, val in np.ndenumerate(values):
        ax.text(index[1], index[0], f"{val:,}", ha="center", va="center",
                color="white" if val > values.max()*.6 else COLORS["ink"])
    ax.set(xticks=[0, 1], yticks=[0, 1], xlabel="Predicted label", ylabel="Observed label",
           title="Frozen model · held-out confusion matrix")
    save(fig, folder, "confusion_matrix")

    fig, ax = plt.subplots()
    names = list(report["candidates"])
    ax.barh(names, [report["candidates"][n]["validation"]["ap"] for n in names], color=COLORS["retained"])
    ax.set(xlim=(0, 1), xlabel="Average precision", title="Validation model comparison")
    save(fig, folder, "model_comparison")

    fig, ax = plt.subplots()
    learn = report["learning_curve"]
    ax.plot(learn["sizes"], learn["train_ap"], "o-", label="In-fold training")
    ax.plot(learn["sizes"], learn["cv_ap"], "o-", label="Fold validation")
    ax.set(title="Learning curve · Phase 3 training partition only", xlabel="In-fold samples", ylabel="Average precision")
    ax.legend()
    save(fig, folder, "learning_curve")


def shap_figures(explanations, scale, folder):
    import shap

    shap.plots.bar(explanations, max_display=12, show=False)
    plt.title(f"Mean absolute grouped SHAP · {scale.replace('_', ' ')}")
    save(plt.gcf(), folder, "shap_importance")
    shap.plots.beeswarm(explanations, max_display=12, show=False)
    plt.title("Grouped SHAP contribution distribution")
    save(plt.gcf(), folder, "shap_beeswarm")
    shap.plots.waterfall(explanations[0], max_display=12, show=False)
    plt.title(f"One validation record · {scale.replace('_', ' ')}")
    save(plt.gcf(), folder, "shap_waterfall")
    name = max(("tenure_months", "monthly_charges"),
               key=lambda field: np.abs(explanations[:, field].values).mean())
    item = explanations[:, name]
    fig, ax = plt.subplots()
    ax.scatter(np.asarray(item.data, dtype=float), item.values, alpha=.45, color=COLORS["retained"])
    ax.axhline(0, color="gray", linewidth=1)
    ax.set(title=f"Validation dependence · {name.replace('_', ' ')}",
           xlabel=name.replace("_", " "), ylabel=f"Grouped SHAP ({scale.replace('_', ' ')})")
    save(fig, folder, "shap_dependence")
