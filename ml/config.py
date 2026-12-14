"""Explicit experiment and validation-only operating policy."""

from dataclasses import dataclass

SEED = 20261212
EXPERIMENT = "RetainIQ / IBM Telco propensity"
MODES = ("balanced", "recall", "precision", "capacity", "cost")


@dataclass(frozen=True)
class TrainingConfig:
    trials: int = 6
    folds: int = 5
    mode: str = "balanced"
    capacity: float = .20
    contact_cost: float = 1.
    missed_value: float = 10.
    effectiveness: float = .20

    def __post_init__(self):
        from math import isfinite

        if not 4 <= self.trials <= 30 or not 2 <= self.folds <= 5 or self.mode not in MODES:
            raise ValueError("Use 4–30 trials, 2–5 folds, and a supported threshold mode.")
        if not 0 <= self.capacity <= 1 or not 0 <= self.effectiveness <= 1:
            raise ValueError("Capacity and assumed effectiveness must be proportions.")
        if any(not isfinite(x) or x < 0 for x in (self.contact_cost, self.missed_value)):
            raise ValueError("The hypothetical cost inputs must be finite and nonnegative.")
