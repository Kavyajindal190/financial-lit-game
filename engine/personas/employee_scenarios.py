from __future__ import annotations
from typing import Tuple, List, Dict
from ..schemas import Player, Scores, Choice


def get_employee_scenario(adapter, turn_index: int, player: Player, scores: Scores, rng) -> Tuple[str, List[Choice], Dict[str, object]]:
    cash = player.cash_on_hand

    def format_currency(amt: int) -> str:
        return f"{adapter.currency_symbol}{amt:,}"

    scenarios: List[Dict[str, object]] = [
        {
            "narrative": (
                "Salary just hit your account. Rent auto-debits in 4 days. "
                "A teammate pushes a 'no-cost EMI' phone upgrade today. "
                "You've been meaning to start an emergency fund."
            ),
            "choices": [
                dict(choice_id="A", label="Take the 'no-cost EMI'",
                     details="Buy the phone on a 6-month EMI plan.",
                     wealth_delta=-8, risk_delta=-5, literacy_delta=1,
                     rationale_short="Commits cash flow; effective cost often higher."),
                dict(choice_id="B", label=f"Kickstart EF ({format_currency(min(max(5000, cash//3), max(15000, cash//2)))})",
                     details=f"Park {format_currency(min(max(5000, cash//3), max(15000, cash//2)))} in liquid savings; auto-transfer monthly.",
                     wealth_delta=9, risk_delta=12, literacy_delta=6,
                     rationale_short="Liquidity first lowers fragility and builds habit."),
                dict(choice_id="C", label="Prepay rent & utilities",
                     details="Pay now to avoid late risk.",
                     wealth_delta=-2, risk_delta=3, literacy_delta=1,
                     rationale_short="Reduces late risk but reduces flexibility."),
                dict(choice_id="D", label="Create a 50/30/20 budget",
                     details="Allocate needs/wants/saving and schedule a SIP next payday.",
                     wealth_delta=7, risk_delta=6, literacy_delta=8,
                     rationale_short="Structure curbs overspending and nudges saving."),
                dict(choice_id="E", label="Defer decisions",
                     details="Wait and decide later.",
                     wealth_delta=-5, risk_delta=-6, literacy_delta=-4,
                     rationale_short="Missed window invites impulse buys.")
            ],
            "better": ["B","D"], "avoid": ["E"]
        },
        {
            "narrative": (
                f"A colleague recommends investing {format_currency(cash//3)} in a 'guaranteed' high-return scheme. "
                "It promises 20% monthly returns. You also have the option to start a SIP in mutual funds "
                "or put money in a fixed deposit at 7% annually."
            ),
            "choices": [
                dict(choice_id="A", label="Invest in the high-return scheme",
                     details=f"Put {format_currency(cash//3)} in the 'guaranteed' investment.",
                     wealth_delta=-8, risk_delta=-10, literacy_delta=-3,
                     rationale_short="Likely a scam; too good to be true returns."),
                dict(choice_id="B", label="Start a SIP in mutual funds",
                     details=f"Begin systematic investment of {format_currency(min(cash//4, 10000))}/month.",
                     wealth_delta=6, risk_delta=8, literacy_delta=7,
                     rationale_short="Good long-term wealth building strategy."),
                dict(choice_id="C", label="Put in fixed deposit",
                     details=f"Invest {format_currency(cash//3)} in FD for guaranteed 7% returns.",
                     wealth_delta=4, risk_delta=6, literacy_delta=5,
                     rationale_short="Safe but lower returns; good for risk-averse."),
                dict(choice_id="D", label="Research before investing",
                     details="Take time to study different investment options.",
                     wealth_delta=3, risk_delta=4, literacy_delta=6,
                     rationale_short="Smart approach; knowledge before action."),
                dict(choice_id="E", label="Keep money in savings account",
                     details="Don't invest and keep money liquid.",
                     wealth_delta=1, risk_delta=2, literacy_delta=2,
                     rationale_short="Safe but loses value to inflation.")
            ],
            "better": ["B","D"], "avoid": ["A"]
        },
        # Additional scenarios extracted similarly...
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


