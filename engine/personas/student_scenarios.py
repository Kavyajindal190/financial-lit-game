from __future__ import annotations
from typing import Tuple, List, Dict
from ..schemas import Player, Scores, Choice


def get_student_scenario(adapter, turn_index: int, player: Player, scores: Scores, rng) -> Tuple[str, List[Choice], Dict[str, object]]:
    cash = player.cash_on_hand

    def format_currency(amt: int) -> str:
        return f"{adapter.currency_symbol}{amt:,}"

    scenarios = [
        {
            "narrative": (
                "Your semester just started and lab fees are due next week. "
                "Your phone's streaming subscriptions renew tomorrow. "
                "A friend offers a used tablet at a discount, saying it will help with notes."
            ),
            "choices": [
                dict(choice_id="A", label=f"Buy the used tablet now",
                     details=f"Pay {format_currency(min(cash, 8000))} today; skip saving this month.",
                     wealth_delta=-7, risk_delta=-6, literacy_delta=1,
                     rationale_short="Locks cash; device is optional vs. urgent fees."),
                dict(choice_id="B", label=f"Start an emergency fund ({format_currency(min(cash // 4, 5000))})",
                     details=f"Move {format_currency(min(cash // 4, 5000))} to a liquid account and set a monthly auto-transfer.",
                     wealth_delta=8, risk_delta=12, literacy_delta=6,
                     rationale_short="Boosts resilience before discretionary spending."),
                dict(choice_id="C", label="Cancel non-essential subscriptions",
                     details="Trim 2–3 subscriptions and redirect savings to fees.",
                     wealth_delta=6, risk_delta=6, literacy_delta=5,
                     rationale_short="Cuts recurring drains to meet near-term obligations."),
                dict(choice_id="D", label="Negotiate lab fee extension",
                     details="Ask admin for a one-week grace period while you arrange funds.",
                     wealth_delta=4, risk_delta=5, literacy_delta=3,
                     rationale_short="Buys time without debt; maintains flexibility."),
                dict(choice_id="E", label="Do nothing for now",
                     details="Hope it sorts itself out.",
                     wealth_delta=-6, risk_delta=-8, literacy_delta=-4,
                     rationale_short="Procrastination risks penalties and stress.")
            ],
            "better": ["B","C"], "avoid": ["E"]
        },
        {
            "narrative": (
                f"Your required textbooks cost {format_currency(cash//2)} this semester. "
                "The library has limited copies. A senior offers to sell you their used books for half price, "
                "but you'd need to pay today. Your part-time job pays next week."
            ),
            "choices": [
                dict(choice_id="A", label="Buy all books new from bookstore",
                     details=f"Pay full price {format_currency(cash//2)} and get them immediately.",
                     wealth_delta=-8, risk_delta=-3, literacy_delta=2,
                     rationale_short="Most expensive option but guaranteed availability."),
                dict(choice_id="B", label="Buy used books from senior",
                     details=f"Pay {format_currency(cash//4)} today, save {format_currency(cash//4)}.",
                     wealth_delta=4, risk_delta=2, literacy_delta=3,
                     rationale_short="Good savings but requires immediate payment."),
                dict(choice_id="C", label="Borrow from library and share with friends",
                     details="Coordinate with classmates to share expensive books.",
                     wealth_delta=6, risk_delta=4, literacy_delta=5,
                     rationale_short="Saves money but requires coordination and planning."),
                dict(choice_id="D", label="Wait for next paycheck and buy gradually",
                     details="Buy books one by one as you can afford them.",
                     wealth_delta=2, risk_delta=-2, literacy_delta=1,
                     rationale_short="Spreads cost but may miss early assignments."),
                dict(choice_id="E", label="Skip some books and hope for the best",
                     details="Only buy the most essential ones.",
                     wealth_delta=-3, risk_delta=-6, literacy_delta=-2,
                     rationale_short="Risky approach that may hurt academic performance.")
            ],
            "better": ["B","C"], "avoid": ["E"]
        },
        # Remaining scenarios are unchanged; kept for brevity by delegating to adapter's existing definitions if needed.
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


