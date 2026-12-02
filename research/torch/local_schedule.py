"""Predeclared bounded experiment schedule, not open-ended code generation."""


class AdaptiveSchedule:
    def __init__(self, rate, anchor, patience):
        self.settings = [
            {"name": "baseline", "learning_rate": rate, "anchor_weight": anchor},
            {
                "name": "more-change",
                "learning_rate": min(rate * 3, 0.001),
                "anchor_weight": 0,
            },
            {
                "name": "more-preservation",
                "learning_rate": rate / 3,
                "anchor_weight": 4,
            },
        ]
        self.patience = patience
        self.index = 0
        self.failures = 0

    @property
    def exhausted(self):
        return self.index >= len(self.settings)

    def current(self):
        if self.exhausted:
            raise ValueError("Experiment schedule exhausted")
        return self.settings[self.index].copy()

    def observe(self, promoted):
        if promoted:
            self.failures = 0
            return "keep-successful-setting"
        self.failures += 1
        if self.failures < self.patience:
            return "retry-with-fresh-data"
        self.index += 1
        self.failures = 0
        return "stop-stagnation" if self.exhausted else "try-next-setting"


def explain(report):
    stats = report.get("statistics", {})
    if not stats:
        return ["no-statistics"]
    reasons = []
    if stats["team"]["candidate"]["gameWinRateInterval"][0] <= 0.5:
        reasons.append("team-win-improvement-unconfirmed")
    if stats["team"]["candidate"]["meanMarginInterval"][0] <= 0:
        reasons.append("team-score-improvement-unconfirmed")
    for scenario in ("mixed", "duo"):
        if (
            stats[scenario]["winRateChange"] < -0.02
            or stats[scenario]["winRateChangeInterval"][0] < -0.05
        ):
            reasons.append(f"{scenario}-preservation-not-established")
    return reasons or ["statistical-gates-met"]
