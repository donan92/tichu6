"""Isolated update-ratio experiments with paired development and behavior reports."""

import asyncio
import json
import subprocess
import time
from pathlib import Path

import torch

from train import Learner, argument_parser, atomic, digest, validate_args

COUNTERS = (
    "decisions",
    "partnerControl",
    "overcalledPartner",
    "finishAvailable",
    "missedFinish",
    "plays",
    "playedCards",
    "bombs",
    "highKicker",
    "phoenixBelowAce",
)


def behavior_summary(games):
    counts = {key: sum(g[key] for g in games) for key in COUNTERS}
    return {
        "counts": counts,
        "rates": {
            "overcallPartner": counts["overcalledPartner"]
            / max(1, counts["partnerControl"]),
            "missedFinish": counts["missedFinish"] / max(1, counts["finishAvailable"]),
            "firstOut": sum(g["firstOut"] for g in games) / len(games),
            "cardsPerPlay": counts["playedCards"] / max(1, counts["plays"]),
        },
    }


def record_development(path, report):
    """Reconcile a report written before its completion checkpoint was committed."""

    def unique_object(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError("Existing development evaluation contains duplicate keys")
        return value

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    if path.exists():
        existing = json.dumps(
            json.loads(path.read_text(), object_pairs_hook=unique_object),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        if existing != canonical:
            raise ValueError("Existing development evaluation differs")
        return
    atomic(path, report)


class RecoveryLearner(Learner):
    def __init__(self, args):
        args.extra_sources = [
            "research/torch/recovery.py",
            "research/torch/recovery_study.py",
        ]
        args.experiment_options = {
            "updatesPerRound": args.rl_updates,
            "updateEveryRounds": args.update_every,
            "modelSeed": args.model_seed,
            "developmentOnly": args.development_only,
            "validationRounds": args.validation_rounds,
        }
        args.runtime_extra = {
            "node": subprocess.check_output([args.node, "--version"], text=True).strip()
        }
        checkpoint = Path(args.out) / "checkpoint.json"
        if (
            checkpoint.exists()
            and json.loads(checkpoint.read_text())["state"]["status"] == "complete"
        ):
            raise ValueError("Completed recovery experiment cannot be resumed")
        super().__init__(args)

    def update_batches(self):
        if self.state["stage"] == "warm":
            return 4
        return (
            self.args.rl_updates
            if (self.state["trainingRounds"] + 1) % self.args.update_every == 0
            else 0
        )

    def task(self):
        if self.state["stage"] == "train" and self.args.validation_rounds:
            last_round = (
                self.state["validations"][-1]["rounds"]
                if self.state["validations"]
                else 0
            )
            if (
                self.state["trainingRounds"] + len(self.pending)
                >= last_round + self.args.validation_rounds
            ):
                self.state["nextValidation"] = 0
        task = super().task()
        if task.get("kind") == "evaluation":
            task["behaviorMetrics"] = True
        return task

    def result(self, message):
        task = self.pending[message["task"]]
        if task["kind"] == "evaluation":
            counters = message.get("behavior", {})
            if set(counters) != set(COUNTERS) or any(
                type(v) is not int or v < 0 for v in counters.values()
            ):
                raise ValueError("Invalid behavior counters")
            if type(message.get("firstOut")) is not bool:
                raise ValueError("Invalid first-out result")
            evaluation = self.state["evaluation"]
            games = evaluation.setdefault("behaviorGames", {}).setdefault(
                task["condition"],
                [None] * len(evaluation["results"][task["condition"]]),
            )
            if games[task["index"]] is not None:
                raise ValueError("Duplicate behavior result")
            games[task["index"]] = {**counters, "firstOut": message["firstOut"]}
        return super().result(message)

    def finish_evaluation(self):
        evaluation = self.state["evaluation"]
        behavior = {
            key: behavior_summary(games)
            for key, games in evaluation["behaviorGames"].items()
        }
        if not evaluation["final"]:
            number = len(self.state["validations"])
            path = self.out / f"development-{number}.json"
            record_development(
                path,
                {
                    "kind": "development",
                    "complete": True,
                    "rounds": self.state["trainingRounds"],
                    "results": evaluation["results"],
                    "behavior": behavior,
                    "behaviorGames": evaluation["behaviorGames"],
                    "scenarios": evaluation["scenarios"],
                },
            )
            self.state["lastDevelopmentEvaluation"] = {
                "path": str(path),
                "hash": digest(path),
            }
            self.state.setdefault("behaviorHistory", []).append(behavior)
        super().finish_evaluation()
        if evaluation["final"]:
            path = self.out / "final-report.json"
            report = json.loads(path.read_text())
            report["behavior"] = behavior
            atomic(path, report)

    def finish_training(self):
        if not self.args.development_only:
            return super().finish_training()
        weights = self.out / "development-latest.pt"
        torch.save({key: net.state_dict() for key, net in self.models.items()}, weights)
        atomic(
            self.out / "development-report.json",
            {
                "complete": True,
                "kind": "development-not-holdout",
                "rounds": self.state["trainingRounds"],
                "validations": self.state["validations"],
                "behaviorHistory": self.state["behaviorHistory"],
                "latestEvaluation": self.state["lastDevelopmentEvaluation"],
                "weights": str(weights),
                "weightsHash": digest(weights),
                "best": self.state["best"],
                "deadlineReached": time.time() >= self.args.deadline,
            },
        )
        self.state["status"] = "complete"
        self.stopping = True
        self.progress()


def parser_for_recovery():
    parser = argument_parser()
    parser.add_argument("--rl-updates", type=int, default=1)
    parser.add_argument("--update-every", type=int, default=1)
    parser.add_argument("--model-seed", type=int, default=84211)
    parser.add_argument("--validation-rounds", type=int, default=1024)
    parser.add_argument("--development-only", action="store_true")
    return parser


if __name__ == "__main__":
    parser = parser_for_recovery()
    args = parser.parse_args()
    validate_args(parser, args)
    if not 1 <= args.rl_updates <= 4 or not 1 <= args.update_every <= 16:
        parser.error("Invalid update ratio")
    if not 0 <= args.model_seed < 2**32 or not 0 <= args.validation_rounds <= 100000:
        parser.error("Invalid seed or round interval")
    asyncio.run(RecoveryLearner(args).run())
