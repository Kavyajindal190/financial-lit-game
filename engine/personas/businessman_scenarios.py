from __future__ import annotations
from typing import Tuple, List, Dict
from ..schemas import Player, Scores, Choice


def get_businessman_scenario(adapter, turn_index: int, player: Player, scores: Scores, rng) -> Tuple[str, List[Choice], Dict[str, object]]:
    cash = player.cash_on_hand

    def format_currency(amt: int) -> str:
        return f"{adapter.currency_symbol}{amt:,}"

    scenarios: List[Dict[str, object]] = [
        {
            "narrative": (
                "A major client's payment is delayed by 10 days. "
                "A supplier offers a 5% discount for upfront bulk purchase. "
                "Your personal expenses also draw from the same account."
            ),
            "choices": [
                dict(choice_id="A", label="Take the bulk deal now",
                     details="Lock working capital into extra inventory.",
                     wealth_delta=1, risk_delta=-8, literacy_delta=2,
                     rationale_short="May raise margins later but heightens liquidity risk."),
                dict(choice_id="B", label=f"Hold liquidity buffer ({format_currency(min(cash//3, 50000))})",
                     details=f"Reserve {format_currency(min(cash//3, 50000))} for expenses until receivable clears.",
                     wealth_delta=7, risk_delta=10, literacy_delta=5,
                     rationale_short="Preserves operations and avoids emergency borrowing."),
                dict(choice_id="C", label="Invoice factoring (small fee)",
                     details="Sell receivable at ~2% fee to cover near-term obligations.",
                     wealth_delta=5, risk_delta=8, literacy_delta=6,
                     rationale_short="Improves cash flow with modest cost."),
                dict(choice_id="D", label="Separate biz & personal cash",
                     details="Open dedicated accounts and pay yourself a fixed draw.",
                     wealth_delta=6, risk_delta=9, literacy_delta=7,
                     rationale_short="Improves discipline, planning, and auditability."),
                dict(choice_id="E", label="Do nothing",
                     details="Wait it out without adjustments.",
                     wealth_delta=-6, risk_delta=-9, literacy_delta=-3,
                     rationale_short="Increases liquidity stress.")
            ],
            "better": ["B","D","C"], "avoid": ["E"]
        },
        # Additional businessman scenarios extracted similarly...
    ]

    scenario = scenarios[turn_index % len(scenarios)]

    diff = adapter._difficulty(scores)  # noqa: SLF001
    choices = scenario["choices"].copy()
    if diff == "hard":
        for ch in choices:
            if ch["choice_id"] in scenario["better"]:
                ch["wealth_delta"] = max(-15, min(15, ch["wealth_delta"] - 1))
                ch["risk_delta"] = max(-15, min(15, ch["risk_delta"] - 1))
                ch["literacy_delta"] = max(-15, min(15, ch["literacy_delta"] - 1))
            if ch["choice_id"] in scenario["avoid"]:
                ch["wealth_delta"] = max(-15, min(15, ch["wealth_delta"] - 1))
    elif diff == "easy":
        for ch in choices:
            if ch["choice_id"] in scenario["better"]:
                ch["wealth_delta"] = max(-15, min(15, ch["wealth_delta"] + 1))
                ch["risk_delta"] = max(-15, min(15, ch["risk_delta"] + 1))
                ch["literacy_delta"] = max(-15, min(15, ch["literacy_delta"] + 1))

    engine_metadata = {
        "better_choices": scenario["better"],
        "avoid_choices": scenario["avoid"],
        "difficulty": diff,
    }
    ui_hints = {
        "progress_badge": f"Week {(turn_index // 2) + 1} • Day {(turn_index % 2) + 1}",
        "celebration_trigger_on_positive": True,
        "emojis": ["💡","📈","🛡️"],
    }

    choice_models = [Choice(**ch) for ch in choices]
    return scenario["narrative"], choice_models, {"engine_metadata": engine_metadata, "ui_hints": ui_hints}


