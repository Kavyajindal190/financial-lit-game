from __future__ import annotations
import os, random, uuid
from typing import Dict, Any, List, Tuple, Optional
from .schemas import Player, Scores, Scenario, Choice, ScenarioResult
from .personas.student_scenarios import get_student_scenario
from .personas.employee_scenarios import get_employee_scenario
from .personas.businessman_scenarios import get_businessman_scenario
from .utils import apply_deltas

class DeterministicScenarioAdapter:
    """
    Generates sensible scenarios and choices without any external API.
    Reproducible by seeding with (name, persona, cash_on_hand, turns_count).
    """

    PERSONA_CONCEPTS = {
        "student": [
            "budgeting","emergency_fund","credit_utilization","subscription_traps",
            "impulse_spend","side_gig","textbooks_fees"
        ],
        "employee": [
            "budgeting","emergency_fund","debt","credit_utilization","insurance",
            "retirement","taxes","opportunity_cost"
        ],
        "businessman": [
            "cash_flow","receivables","inventory","insurance","taxes","diversification",
            "opportunity_cost","separation_biz_personal"
        ]
    }

    def __init__(self, currency_symbol: str = "₹"):
        self.currency_symbol = currency_symbol

    def _rng(self, player: Player, turn_index: int) -> random.Random:
        seed = hash((player.name.lower(), player.persona, int(player.cash_on_hand), int(turn_index)))
        return random.Random(seed)

    def _difficulty(self, scores: Scores) -> str:
        lit = scores.literacy
        if lit < 45:
            return "easy"
        if lit < 70:
            return "medium"
        return "hard"

    def _pick_concepts(self, player: Player, scores: Scores, rng: random.Random) -> List[str]:
        pool = self.PERSONA_CONCEPTS[player.persona]
        # Heavier focus for low wealth
        if scores.wealth < 45 and "emergency_fund" in pool:
            return ["budgeting","emergency_fund"]
        # Mid-game variety
        return rng.sample(pool, k=min(3, len(pool)))

    def _narrative_and_choices(self, player: Player, scores: Scores, rng: random.Random) -> Tuple[str, List[Choice], Dict[str, Any]]:
        cash = player.cash_on_hand
        persona = player.persona

        def format_currency(amt: int) -> str:
            return f"{self.currency_symbol}{amt:,}"

        # Get scenario based on turn index (cycles through available scenarios)
        scenario_data = self._get_scenario_by_turn(player, scores, rng)
        return scenario_data

    def _get_scenario_by_turn(self, player: Player, scores: Scores, rng: random.Random) -> Tuple[str, List[Choice], Dict[str, Any]]:
        """Get scenario based on turn index, cycling through available scenarios per persona."""
        turn_index = getattr(self, '_current_turn', 0) % 10  # Cycle through 10 scenarios
        
        if player.persona == "student":
            return get_student_scenario(self, turn_index, player, scores, rng)
        elif player.persona == "employee":
            return get_employee_scenario(self, turn_index, player, scores, rng)
        else:  # businessman
            return get_businessman_scenario(self, turn_index, player, scores, rng)

    def _get_student_scenario(self, turn_index: int, player: Player, scores: Scores, rng: random.Random) -> Tuple[str, List[Choice], Dict[str, Any]]:
        """Get student scenario based on turn index."""
        cash = player.cash_on_hand
        
        def format_currency(amt: int) -> str:
            return f"{self.currency_symbol}{amt:,}"

        scenarios = [
            # Scenario 0: Lab fees and tablet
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
            # Scenario 1: Textbook crisis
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
            # Scenario 2: Credit card offer
            {
                "narrative": (
                    "A bank representative visits campus offering student credit cards with 0% APR for 6 months. "
                    "You're tempted to use it for a laptop upgrade and some new clothes. "
                    "Your current laptop works but is getting slow."
                ),
                "choices": [
                    dict(choice_id="A", label=f"Apply for the credit card and buy laptop",
                         details=f"Get the card and purchase a {format_currency(25000)} laptop on credit.",
                         wealth_delta=-5, risk_delta=-8, literacy_delta=1,
                         rationale_short="Creates debt and potential interest charges after promo period."),
                    dict(choice_id="B", label="Save up for laptop instead",
                         details=f"Set aside {format_currency(min(cash//3, 5000))} monthly for laptop fund.",
                         wealth_delta=7, risk_delta=8, literacy_delta=6,
                         rationale_short="Builds good saving habits and avoids debt."),
                    dict(choice_id="C", label=f"Get card but only for emergencies",
                         details="Apply but keep it for true emergencies only.",
                         wealth_delta=3, risk_delta=5, literacy_delta=4,
                         rationale_short="Good safety net if used responsibly."),
                    dict(choice_id="D", label=f"Research better laptop deals first",
                         details="Compare prices, refurbished options, and student discounts.",
                         wealth_delta=4, risk_delta=3, literacy_delta=5,
                         rationale_short="Smart shopping approach saves money."),
                    dict(choice_id="E", label=f"Stick with current laptop",
                         details="Make do with what you have for now.",
                         wealth_delta=5, risk_delta=6, literacy_delta=3,
                         rationale_short="Practical approach that saves money.")
                ],
                "better": ["B","D","E"], "avoid": ["A"]
            },
            # Scenario 3: Study abroad opportunity
            {
                "narrative": (
                    f"Your university offers a semester abroad program for {format_currency(50000)}. "
                    "It's a great opportunity but would require taking a student loan. "
                    "You could also work extra hours to save up, but that might affect your grades."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the student loan and go",
                         details="Borrow the full amount and commit to the program.",
                         wealth_delta=-3, risk_delta=-5, literacy_delta=4,
                         rationale_short="Good experience but creates long-term debt."),
                    dict(choice_id="B", label="Work extra to save up first",
                         details=f"Take on more hours and save {format_currency(min(cash//2, 10000))} monthly.",
                         wealth_delta=6, risk_delta=7, literacy_delta=5,
                         rationale_short="Builds discipline and avoids debt."),
                    dict(choice_id="C", label="Apply for scholarships and grants",
                         details="Research funding opportunities before committing.",
                         wealth_delta=4, risk_delta=4, literacy_delta=6,
                         rationale_short="Smart approach to reduce financial burden."),
                    dict(choice_id="D", label="Choose a cheaper alternative",
                         details="Look for local exchange programs or shorter trips.",
                         wealth_delta=3, risk_delta=5, literacy_delta=4,
                         rationale_short="Balances experience with financial responsibility."),
                    dict(choice_id="E", label="Skip it and focus on studies",
                         details="Stay local and focus on academics and local opportunities.",
                         wealth_delta=5, risk_delta=6, literacy_delta=3,
                         rationale_short="Conservative approach that saves money.")
                ],
                "better": ["B","C"], "avoid": ["A"]
            },
            # Scenario 4: Part-time job decision
            {
                "narrative": (
                    f"You have two job offers: a campus job paying {format_currency(8000)}/month with flexible hours, "
                    f"or an off-campus internship paying {format_currency(15000)}/month but requiring 20 hours/week. "
                    "The internship is in your field of study."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the high-paying internship",
                         details="Accept the internship despite the time commitment.",
                         wealth_delta=8, risk_delta=2, literacy_delta=7,
                         rationale_short="Better pay and relevant experience."),
                    dict(choice_id="B", label="Take the campus job",
                         details="Choose flexibility and lower stress.",
                         wealth_delta=3, risk_delta=4, literacy_delta=3,
                         rationale_short="Better work-life balance but lower pay."),
                    dict(choice_id="C", label="Negotiate with internship for fewer hours",
                         details=f"Ask for 15 hours/week at {format_currency(12000)}/month.",
                         wealth_delta=6, risk_delta=5, literacy_delta=6,
                         rationale_short="Balances pay and time commitment."),
                    dict(choice_id="D", label="Take both jobs part-time",
                         details="Work 10 hours each to maximize income.",
                         wealth_delta=9, risk_delta=-2, literacy_delta=4,
                         rationale_short="Maximum income but may affect studies."),
                    dict(choice_id="E", label="Focus on studies and take no job",
                         details="Use the time for academics and personal projects.",
                         wealth_delta=-2, risk_delta=3, literacy_delta=5,
                         rationale_short="Focuses on education but reduces income.")
                ],
                "better": ["A","C"], "avoid": ["D","E"]
            },
            # Scenario 5: Housing decision
            {
                "narrative": (
                    f"Your current dorm costs {format_currency(12000)}/month. Friends invite you to share an apartment "
                    f"for {format_currency(8000)}/month each, but you'd need to pay first month + deposit now. "
                    "The apartment is farther from campus."
                ),
                "choices": [
                    dict(choice_id="A", label="Move to the apartment",
                         details=f"Pay {format_currency(16000)} upfront and save {format_currency(4000)}/month.",
                         wealth_delta=5, risk_delta=3, literacy_delta=4,
                         rationale_short="Saves money long-term but requires upfront payment."),
                    dict(choice_id="B", label="Stay in dorm for convenience",
                         details="Keep current arrangement despite higher cost.",
                         wealth_delta=-2, risk_delta=2, literacy_delta=2,
                         rationale_short="Convenient but more expensive."),
                    dict(choice_id="C", label="Look for cheaper dorm options",
                         details="Research other on-campus housing options.",
                         wealth_delta=3, risk_delta=4, literacy_delta=3,
                         rationale_short="Balances cost and convenience."),
                    dict(choice_id="D", label="Negotiate with apartment group",
                         details="Ask to pay deposit in installments.",
                         wealth_delta=4, risk_delta=4, literacy_delta=5,
                         rationale_short="Good compromise that reduces upfront cost."),
                    dict(choice_id="E", label="Wait and decide later",
                         details="Keep looking for better options.",
                         wealth_delta=0, risk_delta=-1, literacy_delta=1,
                         rationale_short="Delays decision but may miss opportunities.")
                ],
                "better": ["A","D"], "avoid": ["E"]
            },
            # Scenario 6: Transportation choice
            {
                "narrative": (
                    f"You need reliable transportation to campus. Options: buy a used bike for {format_currency(5000)}, "
                    f"a used scooter for {format_currency(25000)}, or use ride-sharing at {format_currency(2000)}/week. "
                    "The scooter would need insurance and maintenance."
                ),
                "choices": [
                    dict(choice_id="A", label="Buy the scooter",
                         details=f"Pay {format_currency(25000)} plus insurance and maintenance costs.",
                         wealth_delta=-4, risk_delta=-3, literacy_delta=2,
                         rationale_short="Convenient but expensive and requires ongoing costs."),
                    dict(choice_id="B", label="Buy the bike",
                         details=f"One-time payment of {format_currency(5000)} with minimal ongoing costs.",
                         wealth_delta=6, risk_delta=7, literacy_delta=5,
                         rationale_short="Cheapest option and good for health."),
                    dict(choice_id="C", label="Use ride-sharing",
                         details=f"Pay {format_currency(2000)} weekly for convenience.",
                         wealth_delta=2, risk_delta=3, literacy_delta=3,
                         rationale_short="Flexible but expensive long-term."),
                    dict(choice_id="D", label="Combine bike and ride-sharing",
                         details="Buy bike for regular use, ride-share when needed.",
                         wealth_delta=4, risk_delta=5, literacy_delta=4,
                         rationale_short="Balances cost and convenience."),
                    dict(choice_id="E", label="Walk or use public transport",
                         details="Use free/low-cost options only.",
                         wealth_delta=7, risk_delta=6, literacy_delta=4,
                         rationale_short="Cheapest but may be time-consuming.")
                ],
                "better": ["B","D","E"], "avoid": ["A"]
            },
            # Scenario 7: Food budget crisis
            {
                "narrative": (
                    f"Your meal plan ran out mid-semester. You have {format_currency(cash)} left and need to feed yourself "
                    "for the next 6 weeks. Options: buy groceries and cook, eat out daily, or get a part-time job at a restaurant."
                ),
                "choices": [
                    dict(choice_id="A", label="Eat out daily",
                         details=f"Spend {format_currency(min(cash//6, 3000))}/week on restaurants.",
                         wealth_delta=-6, risk_delta=-4, literacy_delta=1,
                         rationale_short="Convenient but very expensive."),
                    dict(choice_id="B", label="Buy groceries and cook",
                         details=f"Spend {format_currency(min(cash//6, 1500))}/week on groceries.",
                         wealth_delta=5, risk_delta=6, literacy_delta=4,
                         rationale_short="Cheapest and healthiest option."),
                    dict(choice_id="C", label="Get restaurant job for free meals",
                         details="Work 10 hours/week for free food plus small wage.",
                         wealth_delta=4, risk_delta=3, literacy_delta=3,
                         rationale_short="Earns money while solving food problem."),
                    dict(choice_id="D", label="Mix of cooking and occasional eating out",
                         details="Cook most meals, eat out 2-3 times per week.",
                         wealth_delta=2, risk_delta=4, literacy_delta=3,
                         rationale_short="Balances cost and convenience."),
                    dict(choice_id="E", label="Ask family for help",
                         details="Request financial assistance for food.",
                         wealth_delta=1, risk_delta=2, literacy_delta=1,
                         rationale_short="Gets help but doesn't build independence.")
                ],
                "better": ["B","C"], "avoid": ["A"]
            },
            # Scenario 8: Technology upgrade dilemma
            {
                "narrative": (
                    f"Your laptop is 4 years old and struggling with new software. A new one costs {format_currency(40000)}. "
                    f"You could also upgrade RAM for {format_currency(5000)} or buy a refurbished one for {format_currency(20000)}. "
                    "Your current laptop still works for basic tasks."
                ),
                "choices": [
                    dict(choice_id="A", label="Buy the new laptop",
                         details="Pay full price for the latest model.",
                         wealth_delta=-6, risk_delta=-4, literacy_delta=2,
                         rationale_short="Most expensive but guaranteed to work well."),
                    dict(choice_id="B", label="Upgrade RAM only",
                         details=f"Spend {format_currency(5000)} to improve current laptop.",
                         wealth_delta=4, risk_delta=5, literacy_delta=4,
                         rationale_short="Cheapest option that might solve the problem."),
                    dict(choice_id="C", label="Buy refurbished laptop",
                         details=f"Get a 2-year-old model for {format_currency(20000)}.",
                         wealth_delta=2, risk_delta=3, literacy_delta=3,
                         rationale_short="Good balance of cost and performance."),
                    dict(choice_id="D", label="Use university computer labs",
                         details="Rely on campus computers for heavy tasks.",
                         wealth_delta=6, risk_delta=4, literacy_delta=3,
                         rationale_short="Free but less convenient."),
                    dict(choice_id="E", label="Wait and save more money",
                         details="Continue using current laptop and save for better option.",
                         wealth_delta=3, risk_delta=5, literacy_delta=4,
                         rationale_short="Delays purchase but builds savings.")
                ],
                "better": ["B","C","E"], "avoid": ["A"]
            },
            # Scenario 9: Summer internship vs job
            {
                "narrative": (
                    f"Summer break approaches. You can take an unpaid internship in your field, "
                    f"or work a retail job paying {format_currency(12000)}/month. "
                    "The internship would look great on your resume but provides no income."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the unpaid internship",
                         details="Focus on career development despite no income.",
                         wealth_delta=-2, risk_delta=2, literacy_delta=6,
                         rationale_short="Good for career but reduces summer earnings."),
                    dict(choice_id="B", label="Take the retail job",
                         details=f"Earn {format_currency(12000)}/month for 3 months.",
                         wealth_delta=8, risk_delta=4, literacy_delta=2,
                         rationale_short="Earns money but less relevant experience."),
                    dict(choice_id="C", label="Do both - part-time each",
                         details="Work 20 hours retail, 20 hours internship.",
                         wealth_delta=3, risk_delta=3, literacy_delta=5,
                         rationale_short="Balances income and experience."),
                    dict(choice_id="D", label="Look for paid internship",
                         details="Search for internships that offer stipend or pay.",
                         wealth_delta=4, risk_delta=4, literacy_delta=5,
                         rationale_short="Best of both worlds if available."),
                    dict(choice_id="E", label="Take summer classes instead",
                         details="Use summer to get ahead academically.",
                         wealth_delta=1, risk_delta=3, literacy_delta=4,
                         rationale_short="Academic focus but no income or experience.")
                ],
                "better": ["C","D"], "avoid": ["E"]
            }
        ]
        
        # Get the scenario for this turn (cycle through available scenarios)
        scenario = scenarios[turn_index % len(scenarios)]
        
        # Adjust difficulty-driven small tweaks
        diff = self._difficulty(scores)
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

        # Build metadata and ui_hints
        engine_metadata = {
            "better_choices": scenario["better"],
            "avoid_choices": scenario["avoid"],
            "difficulty": diff
        }
        ui_hints = {
            "progress_badge": f"Week {(turn_index // 2) + 1} • Day {(turn_index % 2) + 1}",
            "celebration_trigger_on_positive": True,
            "emojis": ["💡","📈","🛡️"]
        }

        # Convert choices to Choice models
        choice_models = [Choice(**ch) for ch in choices]
        return scenario["narrative"], choice_models, {"engine_metadata": engine_metadata, "ui_hints": ui_hints}

    def _get_employee_scenario(self, turn_index: int, player: Player, scores: Scores, rng: random.Random) -> Tuple[str, List[Choice], Dict[str, Any]]:
        """Get employee scenario based on turn index."""
        cash = player.cash_on_hand
        
        def format_currency(amt: int) -> str:
            return f"{self.currency_symbol}{amt:,}"

        scenarios = [
            # Scenario 0: Salary and phone upgrade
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
            # Scenario 1: Investment opportunity
            {
                "narrative": (
                    f"A colleague recommends investing {format_currency(cash//3)} in a 'guaranteed' high-return scheme. "
                    "It promises 20% monthly returns. You also have the option to start a SIP in mutual funds "
                    "or put money in a fixed deposit at 7% annually."
                ),
                "choices": [
                    dict(choice_id="A", label="Invest in the high-return scheme",
                         details="Put {format_currency(cash//3)} in the 'guaranteed' investment.",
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
            # Scenario 2: Job change decision
            {
                "narrative": (
                    f"You're offered a new job with {format_currency(15000)} more salary but requires relocation. "
                    "Current job is stable but growth is limited. The new role has better growth prospects "
                    "but you'd need to break your current lease and move cities."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the new job immediately",
                         details="Accept offer and plan relocation within 2 weeks.",
                         wealth_delta=5, risk_delta=3, literacy_delta=4,
                         rationale_short="Higher pay but significant upfront costs."),
                    dict(choice_id="B", label="Negotiate remote work option",
                         details="Ask if you can work remotely for first 6 months.",
                         wealth_delta=7, risk_delta=6, literacy_delta=6,
                         rationale_short="Best of both worlds if possible."),
                    dict(choice_id="C", label="Stay and ask for raise",
                         details="Request salary increase at current job.",
                         wealth_delta=3, risk_delta=4, literacy_delta=3,
                         rationale_short="Lower risk but may not get desired increase."),
                    dict(choice_id="D", label="Plan gradual transition",
                         details="Accept but negotiate 3-month notice period.",
                         wealth_delta=4, risk_delta=5, literacy_delta=5,
                         rationale_short="Reduces risk while securing opportunity."),
                    dict(choice_id="E", label="Stay in current job",
                         details="Decline offer and continue with current role.",
                         wealth_delta=0, risk_delta=2, literacy_delta=2,
                         rationale_short="Safe but may miss growth opportunity.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            },
            # Scenario 3: Health insurance decision
            {
                "narrative": (
                    f"Your company offers health insurance but it costs {format_currency(2000)}/month from your salary. "
                    "You're young and healthy, but your parents suggest getting comprehensive coverage. "
                    f"You could also get basic coverage for {format_currency(800)}/month or skip it entirely."
                ),
                "choices": [
                    dict(choice_id="A", label="Take comprehensive company insurance",
                         details=f"Pay {format_currency(2000)}/month for full coverage.",
                         wealth_delta=-3, risk_delta=8, literacy_delta=5,
                         rationale_short="Expensive but provides complete protection."),
                    dict(choice_id="B", label="Get basic insurance",
                         details=f"Choose {format_currency(800)}/month basic plan.",
                         wealth_delta=2, risk_delta=6, literacy_delta=4,
                         rationale_short="Balances cost and protection."),
                    dict(choice_id="C", label="Buy individual health insurance",
                         details=f"Research and buy personal policy for {format_currency(1200)}/month.",
                         wealth_delta=1, risk_delta=7, literacy_delta=6,
                         rationale_short="More control over coverage and cost."),
                    dict(choice_id="D", label="Wait and research more",
                         details="Take time to compare different insurance options.",
                         wealth_delta=1, risk_delta=3, literacy_delta=5,
                         rationale_short="Good approach but delays protection."),
                    dict(choice_id="E", label="Skip insurance for now",
                         details="Don't get any health insurance.",
                         wealth_delta=3, risk_delta=-5, literacy_delta=1,
                         rationale_short="Saves money but leaves you vulnerable.")
                ],
                "better": ["B","C"], "avoid": ["E"]
            },
            # Scenario 4: Car purchase decision
            {
                "narrative": (
                    f"Your current car needs expensive repairs. You can fix it for {format_currency(50000)}, "
                    f"buy a used car for {format_currency(300000)}, or get a new car on EMI for {format_currency(15000)}/month. "
                    "Public transport is available but less convenient for your commute."
                ),
                "choices": [
                    dict(choice_id="A", label="Fix the current car",
                         details=f"Spend {format_currency(50000)} on repairs.",
                         wealth_delta=2, risk_delta=4, literacy_delta=3,
                         rationale_short="Cheapest option but may need more repairs."),
                    dict(choice_id="B", label="Buy used car with cash",
                         details=f"Pay {format_currency(300000)} upfront for used car.",
                         wealth_delta=-4, risk_delta=5, literacy_delta=4,
                         rationale_short="One-time cost but uses significant savings."),
                    dict(choice_id="C", label="Buy new car on EMI",
                         details=f"Pay {format_currency(15000)}/month for 5 years.",
                         wealth_delta=-6, risk_delta=-2, literacy_delta=2,
                         rationale_short="Expensive long-term but reliable."),
                    dict(choice_id="D", label="Use public transport",
                         details="Sell current car and use buses/trains.",
                         wealth_delta=4, risk_delta=6, literacy_delta=5,
                         rationale_short="Cheapest option but less convenient."),
                    dict(choice_id="E", label="Buy used car on EMI",
                         details=f"Get {format_currency(200000)} loan for used car.",
                         wealth_delta=-2, risk_delta=3, literacy_delta=3,
                         rationale_short="Balances cost and convenience.")
                ],
                "better": ["A","D"], "avoid": ["C"]
            },
            # Scenario 5: Emergency fund vs investment
            {
                "narrative": (
                    f"You have {format_currency(cash)} saved up. A friend suggests investing it all in stocks "
                    "for better returns. Your emergency fund is currently only {format_currency(10000)}. "
                    "You could also increase your emergency fund or split between both."
                ),
                "choices": [
                    dict(choice_id="A", label="Invest all in stocks",
                         details=f"Put entire {format_currency(cash)} in stock market.",
                         wealth_delta=3, risk_delta=-8, literacy_delta=4,
                         rationale_short="Higher potential returns but very risky."),
                    dict(choice_id="B", label="Build emergency fund first",
                         details=f"Keep {format_currency(min(cash, 100000))} in liquid savings.",
                         wealth_delta=6, risk_delta=8, literacy_delta=6,
                         rationale_short="Prudent approach; safety before growth."),
                    dict(choice_id="C", label="Split 50-50",
                         details="Put half in emergency fund, half in investments.",
                         wealth_delta=5, risk_delta=4, literacy_delta=5,
                         rationale_short="Balances safety and growth potential."),
                    dict(choice_id="D", label="Invest in mutual funds",
                         details="Put money in diversified mutual funds.",
                         wealth_delta=4, risk_delta=5, literacy_delta=6,
                         rationale_short="Professional management with diversification."),
                    dict(choice_id="E", label="Keep in savings account",
                         details="Don't invest and keep money safe.",
                         wealth_delta=2, risk_delta=3, literacy_delta=2,
                         rationale_short="Very safe but loses value to inflation.")
                ],
                "better": ["B","C"], "avoid": ["A"]
            },
            # Scenario 6: Tax planning
            {
                "narrative": (
                    f"Tax season is approaching. You can invest in tax-saving instruments to reduce your tax liability. "
                    f"Options: ELSS mutual funds ({format_currency(150000)}), PPF ({format_currency(150000)}), "
                    f"or NPS ({format_currency(50000)}). You need to decide before March 31st."
                ),
                "choices": [
                    dict(choice_id="A", label="Invest in ELSS funds",
                         details=f"Put {format_currency(150000)} in equity-linked savings scheme.",
                         wealth_delta=5, risk_delta=4, literacy_delta=6,
                         rationale_short="Good returns potential with tax benefits."),
                    dict(choice_id="B", label="Open PPF account",
                         details=f"Invest {format_currency(150000)} in Public Provident Fund.",
                         wealth_delta=4, risk_delta=6, literacy_delta=5,
                         rationale_short="Safe and guaranteed returns with tax benefits."),
                    dict(choice_id="C", label="Invest in NPS",
                         details=f"Put {format_currency(50000)} in National Pension System.",
                         wealth_delta=3, risk_delta=5, literacy_delta=5,
                         rationale_short="Good for retirement planning with tax benefits."),
                    dict(choice_id="D", label="Mix of all three",
                         details="Diversify across ELSS, PPF, and NPS.",
                         wealth_delta=4, risk_delta=5, literacy_delta=6,
                         rationale_short="Balanced approach with diversification."),
                    dict(choice_id="E", label="Don't invest in tax-saving",
                         details="Pay full tax and keep money liquid.",
                         wealth_delta=-2, risk_delta=2, literacy_delta=1,
                         rationale_short="Loses tax benefits and money to inflation.")
                ],
                "better": ["A","D"], "avoid": ["E"]
            },
            # Scenario 7: Home loan decision
            {
                "narrative": (
                    f"You're considering buying a house. You can get a home loan for {format_currency(5000000)} "
                    f"at 8.5% interest for 20 years. Your current rent is {format_currency(25000)}/month. "
                    f"You have {format_currency(cash)} for down payment and other costs."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the home loan",
                         details=f"Buy house with {format_currency(500000)} down payment.",
                         wealth_delta=2, risk_delta=3, literacy_delta=4,
                         rationale_short="Builds equity but high monthly commitment."),
                    dict(choice_id="B", label="Continue renting",
                         details="Keep renting and invest the difference.",
                         wealth_delta=4, risk_delta=5, literacy_delta=5,
                         rationale_short="More flexible and potentially better returns."),
                    dict(choice_id="C", label="Save more for larger down payment",
                         details="Wait 2 years and save more money first.",
                         wealth_delta=5, risk_delta=6, literacy_delta=6,
                         rationale_short="Reduces loan amount and monthly payments."),
                    dict(choice_id="D", label="Buy smaller/cheaper house",
                         details=f"Look for house in {format_currency(3000000)} range.",
                         wealth_delta=3, risk_delta=4, literacy_delta=4,
                         rationale_short="More affordable but may not meet all needs."),
                    dict(choice_id="E", label="Wait for interest rates to drop",
                         details="Delay purchase hoping for better rates.",
                         wealth_delta=2, risk_delta=3, literacy_delta=3,
                         rationale_short="Uncertain timing; rates may not drop.")
                ],
                "better": ["B","C"], "avoid": ["E"]
            },
            # Scenario 8: Side hustle opportunity
            {
                "narrative": (
                    f"A friend offers you a freelance project that pays {format_currency(50000)} but requires "
                    "20 hours/week for 2 months. You're already working 45 hours/week at your job. "
                    "You could also start your own side business or focus on upskilling."
                ),
                "choices": [
                    dict(choice_id="A", label="Take the freelance project",
                         details="Work extra 20 hours/week for 2 months.",
                         wealth_delta=6, risk_delta=-3, literacy_delta=3,
                         rationale_short="Good money but may affect work-life balance."),
                    dict(choice_id="B", label="Start your own side business",
                         details=f"Use {format_currency(cash//4)} to start small business.",
                         wealth_delta=4, risk_delta=2, literacy_delta=6,
                         rationale_short="Higher potential but more risk and time."),
                    dict(choice_id="C", label="Focus on upskilling",
                         details="Use time to learn new skills for career growth.",
                         wealth_delta=2, risk_delta=4, literacy_delta=7,
                         rationale_short="Long-term career investment."),
                    dict(choice_id="D", label="Negotiate part-time freelance",
                         details="Ask for 10 hours/week for 4 months.",
                         wealth_delta=4, risk_delta=1, literacy_delta=4,
                         rationale_short="Balances income and time commitment."),
                    dict(choice_id="E", label="Focus on main job only",
                         details="Don't take on extra work and rest more.",
                         wealth_delta=1, risk_delta=3, literacy_delta=2,
                         rationale_short="Good for health but misses income opportunity.")
                ],
                "better": ["C","D"], "avoid": ["A"]
            },
            # Scenario 9: Retirement planning
            {
                "narrative": (
                    f"Your company offers to match your retirement contributions up to {format_currency(5000)}/month. "
                    "You're currently not contributing anything. You could also start your own retirement fund "
                    "or invest in other long-term instruments."
                ),
                "choices": [
                    dict(choice_id="A", label="Max out company match",
                         details=f"Contribute {format_currency(5000)}/month to get full match.",
                         wealth_delta=8, risk_delta=7, literacy_delta=7,
                         rationale_short="Free money from employer; excellent return."),
                    dict(choice_id="B", label="Start with smaller contribution",
                         details=f"Contribute {format_currency(2500)}/month to retirement fund.",
                         wealth_delta=5, risk_delta=5, literacy_delta=5,
                         rationale_short="Good start but misses some employer match."),
                    dict(choice_id="C", label="Invest in personal retirement fund",
                         details=f"Start SIP of {format_currency(3000)}/month in mutual funds.",
                         wealth_delta=4, risk_delta=4, literacy_delta=6,
                         rationale_short="More control but no employer match."),
                    dict(choice_id="D", label="Wait and research more",
                         details="Take time to understand retirement options.",
                         wealth_delta=1, risk_delta=2, literacy_delta=4,
                         rationale_short="Good approach but delays benefits."),
                    dict(choice_id="E", label="Don't start retirement planning yet",
                         details="Focus on current needs and start later.",
                         wealth_delta=-1, risk_delta=1, literacy_delta=1,
                         rationale_short="Misses compound interest benefits.")
                ],
                "better": ["A","B"], "avoid": ["E"]
            }
        ]
        
        # Get the scenario for this turn (cycle through available scenarios)
        scenario = scenarios[turn_index % len(scenarios)]
        
        # Adjust difficulty-driven small tweaks
        diff = self._difficulty(scores)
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

        # Build metadata and ui_hints
        engine_metadata = {
            "better_choices": scenario["better"],
            "avoid_choices": scenario["avoid"],
            "difficulty": diff
        }
        ui_hints = {
            "progress_badge": f"Week {(turn_index // 2) + 1} • Day {(turn_index % 2) + 1}",
            "celebration_trigger_on_positive": True,
            "emojis": ["💡","📈","🛡️"]
        }

        # Convert choices to Choice models
        choice_models = [Choice(**ch) for ch in choices]
        return scenario["narrative"], choice_models, {"engine_metadata": engine_metadata, "ui_hints": ui_hints}

    def _get_businessman_scenario(self, turn_index: int, player: Player, scores: Scores, rng: random.Random) -> Tuple[str, List[Choice], Dict[str, Any]]:
        """Get businessman scenario based on turn index."""
        cash = player.cash_on_hand
        
        def format_currency(amt: int) -> str:
            return f"{self.currency_symbol}{amt:,}"

        scenarios = [
            # Scenario 0: Client payment delay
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
            # Scenario 1: Business expansion decision
            {
                "narrative": (
                    f"You have an opportunity to expand to a new city. It requires {format_currency(cash//2)} investment "
                    f"and hiring 3 employees at {format_currency(25000)}/month each. The expansion could increase "
                    "revenue by 40% but also increases fixed costs significantly."
                ),
                "choices": [
                    dict(choice_id="A", label="Expand immediately",
                         details=f"Invest {format_currency(cash//2)} and start operations in new city.",
                         wealth_delta=2, risk_delta=-5, literacy_delta=3,
                         rationale_short="High growth potential but significant risk."),
                    dict(choice_id="B", label="Start with pilot project",
                         details=f"Invest {format_currency(cash//4)} for smaller test expansion.",
                         wealth_delta=4, risk_delta=2, literacy_delta=5,
                         rationale_short="Lower risk approach to test the market."),
                    dict(choice_id="C", label="Find a local partner",
                         details="Partner with local business to share costs and risks.",
                         wealth_delta=5, risk_delta=4, literacy_delta=6,
                         rationale_short="Reduces risk and leverages local knowledge."),
                    dict(choice_id="D", label="Wait and save more",
                         details="Delay expansion and build more capital first.",
                         wealth_delta=3, risk_delta=5, literacy_delta=4,
                         rationale_short="Conservative approach but may miss opportunity."),
                    dict(choice_id="E", label="Focus on current operations",
                         details="Improve existing business instead of expanding.",
                         wealth_delta=2, risk_delta=4, literacy_delta=3,
                         rationale_short="Safe but limits growth potential.")
                ],
                "better": ["B","C"], "avoid": ["A"]
            },
            # Scenario 2: Equipment upgrade decision
            {
                "narrative": (
                    f"Your current equipment is outdated and affecting productivity. New equipment costs {format_currency(800000)} "
                    f"but would increase efficiency by 30%. You can buy it outright, lease it for {format_currency(25000)}/month, "
                    "or buy used equipment for {format_currency(400000)}."
                ),
                "choices": [
                    dict(choice_id="A", label="Buy new equipment outright",
                         details=f"Pay {format_currency(800000)} upfront for new equipment.",
                         wealth_delta=-2, risk_delta=3, literacy_delta=4,
                         rationale_short="High upfront cost but owns the asset."),
                    dict(choice_id="B", label="Lease the equipment",
                         details=f"Pay {format_currency(25000)}/month for 3 years.",
                         wealth_delta=3, risk_delta=5, literacy_delta=5,
                         rationale_short="Lower upfront cost but ongoing payments."),
                    dict(choice_id="C", label="Buy used equipment",
                         details=f"Purchase {format_currency(400000)} used equipment.",
                         wealth_delta=4, risk_delta=4, literacy_delta=4,
                         rationale_short="Good balance of cost and functionality."),
                    dict(choice_id="D", label="Upgrade gradually",
                         details="Replace equipment piece by piece over 2 years.",
                         wealth_delta=3, risk_delta=5, literacy_delta=5,
                         rationale_short="Spreads cost but delays full benefits."),
                    dict(choice_id="E", label="Keep current equipment",
                         details="Make do with existing equipment for now.",
                         wealth_delta=1, risk_delta=-2, literacy_delta=2,
                         rationale_short="Saves money but limits productivity.")
                ],
                "better": ["B","C"], "avoid": ["E"]
            },
            # Scenario 3: Cash flow crisis
            {
                "narrative": (
                    f"Three major clients are delaying payments totaling {format_currency(cash*2)}. You need to pay "
                    f"suppliers {format_currency(cash//2)} next week. You can take a business loan, "
                    "negotiate payment terms, or use personal savings."
                ),
                "choices": [
                    dict(choice_id="A", label="Take business loan",
                         details=f"Borrow {format_currency(cash)} at 12% interest for 6 months.",
                         wealth_delta=-1, risk_delta=-3, literacy_delta=3,
                         rationale_short="Solves immediate problem but adds debt."),
                    dict(choice_id="B", label="Negotiate with suppliers",
                         details="Ask for 30-day payment extension.",
                         wealth_delta=3, risk_delta=4, literacy_delta=5,
                         rationale_short="Good relationship management approach."),
                    dict(choice_id="C", label="Use personal savings",
                         details=f"Transfer {format_currency(cash//2)} from personal to business account.",
                         wealth_delta=2, risk_delta=2, literacy_delta=2,
                         rationale_short="Quick solution but mixes personal and business finances."),
                    dict(choice_id="D", label="Invoice factoring",
                         details="Sell receivables at 3% discount to get immediate cash.",
                         wealth_delta=4, risk_delta=5, literacy_delta=6,
                         rationale_short="Professional solution with small cost."),
                    dict(choice_id="E", label="Delay all payments",
                         details="Ask all parties for payment extensions.",
                         wealth_delta=1, risk_delta=-2, literacy_delta=1,
                         rationale_short="Risky approach that may damage relationships.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            },
            # Scenario 4: Employee compensation decision
            {
                "narrative": (
                    f"Your top employee is asking for a {format_currency(10000)}/month raise or they'll leave. "
                    f"Replacing them would cost {format_currency(50000)} in recruitment and training. "
                    "You could also offer profit-sharing or other benefits instead."
                ),
                "choices": [
                    dict(choice_id="A", label="Give the raise",
                         details=f"Increase salary by {format_currency(10000)}/month.",
                         wealth_delta=-2, risk_delta=3, literacy_delta=3,
                         rationale_short="Keeps employee but increases fixed costs."),
                    dict(choice_id="B", label="Offer profit-sharing",
                         details="Give 5% of monthly profits instead of fixed raise.",
                         wealth_delta=2, risk_delta=5, literacy_delta=5,
                         rationale_short="Aligns employee interests with business success."),
                    dict(choice_id="C", label="Let them leave and hire replacement",
                         details="Accept resignation and find new employee.",
                         wealth_delta=-1, risk_delta=-2, literacy_delta=2,
                         rationale_short="Saves on salary but loses experience."),
                    dict(choice_id="D", label="Negotiate compromise",
                         details=f"Offer {format_currency(5000)} raise plus performance bonus.",
                         wealth_delta=1, risk_delta=4, literacy_delta=4,
                         rationale_short="Balances cost and employee satisfaction."),
                    dict(choice_id="E", label="Offer other benefits",
                         details="Provide flexible hours, work from home, or equity.",
                         wealth_delta=3, risk_delta=4, literacy_delta=5,
                         rationale_short="Creative solution that may retain employee.")
                ],
                "better": ["B","E"], "avoid": ["C"]
            },
            # Scenario 5: Marketing investment decision
            {
                "narrative": (
                    f"You can invest {format_currency(cash//3)} in digital marketing to increase sales by 25%. "
                    "Options: social media ads, Google ads, or hiring a marketing agency. "
                    "You could also focus on word-of-mouth and referrals instead."
                ),
                "choices": [
                    dict(choice_id="A", label="Invest in Google ads",
                         details=f"Spend {format_currency(cash//3)} on Google advertising.",
                         wealth_delta=3, risk_delta=2, literacy_delta=4,
                         rationale_short="Targeted approach with measurable results."),
                    dict(choice_id="B", label="Hire marketing agency",
                         details=f"Pay {format_currency(cash//3)} to professional agency.",
                         wealth_delta=4, risk_delta=3, literacy_delta=5,
                         rationale_short="Professional expertise but ongoing cost."),
                    dict(choice_id="C", label="Focus on social media",
                         details="Invest in social media marketing and content creation.",
                         wealth_delta=2, risk_delta=4, literacy_delta=4,
                         rationale_short="Lower cost but requires time and effort."),
                    dict(choice_id="D", label="Build referral program",
                         details="Create incentives for customer referrals.",
                         wealth_delta=5, risk_delta=6, literacy_delta=6,
                         rationale_short="Cost-effective and builds customer loyalty."),
                    dict(choice_id="E", label="Don't invest in marketing",
                         details="Focus on improving product/service quality.",
                         wealth_delta=1, risk_delta=3, literacy_delta=3,
                         rationale_short="Saves money but limits growth potential.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            },
            # Scenario 6: Technology upgrade
            {
                "narrative": (
                    f"Your business needs better technology systems. Options: CRM software ({format_currency(50000)}), "
                    f"accounting software ({format_currency(30000)}), or custom development ({format_currency(200000)}). "
                    "You could also stick with manual processes for now."
                ),
                "choices": [
                    dict(choice_id="A", label="Buy CRM software",
                         details=f"Invest {format_currency(50000)} in customer relationship management.",
                         wealth_delta=3, risk_delta=4, literacy_delta=5,
                         rationale_short="Improves customer management and sales."),
                    dict(choice_id="B", label="Get accounting software",
                         details=f"Purchase {format_currency(30000)} accounting system.",
                         wealth_delta=4, risk_delta=5, literacy_delta=6,
                         rationale_short="Essential for financial management and compliance."),
                    dict(choice_id="C", label="Custom development",
                         details=f"Invest {format_currency(200000)} in tailored solution.",
                         wealth_delta=1, risk_delta=2, literacy_delta=4,
                         rationale_short="Perfect fit but expensive and time-consuming."),
                    dict(choice_id="D", label="Start with free/cheap tools",
                         details="Use free software and upgrade gradually.",
                         wealth_delta=5, risk_delta=4, literacy_delta=4,
                         rationale_short="Cost-effective but may have limitations."),
                    dict(choice_id="E", label="Keep manual processes",
                         details="Continue with current manual systems.",
                         wealth_delta=2, risk_delta=1, literacy_delta=2,
                         rationale_short="Saves money but limits efficiency.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            },
            # Scenario 7: Partnership opportunity
            {
                "narrative": (
                    f"A competitor offers to merge operations. They bring {format_currency(1000000)} in assets "
                    f"and {format_currency(50000)}/month revenue. You'd share profits 60-40 in their favor. "
                    "You could also consider a joint venture or stay independent."
                ),
                "choices": [
                    dict(choice_id="A", label="Accept the merger",
                         details="Merge operations with 60-40 profit sharing.",
                         wealth_delta=4, risk_delta=2, literacy_delta=4,
                         rationale_short="Increases scale but reduces control."),
                    dict(choice_id="B", label="Propose joint venture",
                         details="Suggest 50-50 partnership for specific projects.",
                         wealth_delta=5, risk_delta=4, literacy_delta=5,
                         rationale_short="Balances benefits and maintains independence."),
                    dict(choice_id="C", label="Stay independent",
                         details="Continue operating alone and compete.",
                         wealth_delta=2, risk_delta=3, literacy_delta=3,
                         rationale_short="Maintains control but may limit growth."),
                    dict(choice_id="D", label="Negotiate better terms",
                         details="Ask for 50-50 profit sharing or other benefits.",
                         wealth_delta=4, risk_delta=3, literacy_delta=5,
                         rationale_short="Good negotiation approach."),
                    dict(choice_id="E", label="Acquire their business",
                         details="Try to buy them out instead of merging.",
                         wealth_delta=1, risk_delta=-2, literacy_delta=3,
                         rationale_short="High risk but full control if successful.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            },
            # Scenario 8: Inventory management
            {
                "narrative": (
                    f"You have excess inventory worth {format_currency(cash//2)} that's not selling. "
                    f"You can discount it by 30%, hold it longer, or liquidate it at 50% discount. "
                    "Storage costs are {format_currency(5000)}/month."
                ),
                "choices": [
                    dict(choice_id="A", label="Discount by 30%",
                         details="Sell inventory at 30% discount to clear it.",
                         wealth_delta=3, risk_delta=4, literacy_delta=4,
                         rationale_short="Reasonable discount that may attract buyers."),
                    dict(choice_id="B", label="Hold inventory longer",
                         details="Keep inventory and wait for better market conditions.",
                         wealth_delta=1, risk_delta=-2, literacy_delta=2,
                         rationale_short="Risky; may never sell and incurs storage costs."),
                    dict(choice_id="C", label="Liquidate at 50% discount",
                         details="Sell everything at half price to clear quickly.",
                         wealth_delta=2, risk_delta=3, literacy_delta=3,
                         rationale_short="Quick clearance but significant loss."),
                    dict(choice_id="D", label="Bundle with other products",
                         details="Package with popular items to increase value.",
                         wealth_delta=4, risk_delta=5, literacy_delta=5,
                         rationale_short="Creative approach to maximize value."),
                    dict(choice_id="E", label="Donate for tax benefits",
                         details="Donate to charity and claim tax deduction.",
                         wealth_delta=3, risk_delta=4, literacy_delta=4,
                         rationale_short="Good for taxes and community relations.")
                ],
                "better": ["A","D"], "avoid": ["B"]
            },
            # Scenario 9: Business insurance decision
            {
                "narrative": (
                    f"Your business needs insurance coverage. Options: general liability ({format_currency(5000)}/year), "
                    f"professional liability ({format_currency(8000)}/year), or comprehensive coverage ({format_currency(15000)}/year). "
                    "You could also self-insure or get basic coverage only."
                ),
                "choices": [
                    dict(choice_id="A", label="Get comprehensive coverage",
                         details=f"Pay {format_currency(15000)}/year for full protection.",
                         wealth_delta=-1, risk_delta=8, literacy_delta=5,
                         rationale_short="Complete protection but expensive."),
                    dict(choice_id="B", label="Get general liability only",
                         details=f"Pay {format_currency(5000)}/year for basic coverage.",
                         wealth_delta=2, risk_delta=5, literacy_delta=4,
                         rationale_short="Essential coverage at reasonable cost."),
                    dict(choice_id="C", label="Self-insure",
                         details=f"Set aside {format_currency(50000)} as emergency fund instead.",
                         wealth_delta=3, risk_delta=2, literacy_delta=4,
                         rationale_short="Saves on premiums but higher risk."),
                    dict(choice_id="D", label="Get professional liability",
                         details=f"Pay {format_currency(8000)}/year for professional coverage.",
                         wealth_delta=1, risk_delta=6, literacy_delta=5,
                         rationale_short="Good for service-based businesses."),
                    dict(choice_id="E", label="Skip insurance for now",
                         details="Don't get any business insurance.",
                         wealth_delta=4, risk_delta=-5, literacy_delta=1,
                         rationale_short="Saves money but leaves business vulnerable.")
                ],
                "better": ["B","D"], "avoid": ["E"]
            }
        ]
        
        # Get the scenario for this turn (cycle through available scenarios)
        scenario = scenarios[turn_index % len(scenarios)]
        
        # Adjust difficulty-driven small tweaks
        diff = self._difficulty(scores)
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

        # Build metadata and ui_hints
        engine_metadata = {
            "better_choices": scenario["better"],
            "avoid_choices": scenario["avoid"],
            "difficulty": diff
        }
        ui_hints = {
            "progress_badge": f"Week {(turn_index // 2) + 1} • Day {(turn_index % 2) + 1}",
            "celebration_trigger_on_positive": True,
            "emojis": ["💡","📈","🛡️"]
        }

        # Convert choices to Choice models
        choice_models = [Choice(**ch) for ch in choices]
        return scenario["narrative"], choice_models, {"engine_metadata": engine_metadata, "ui_hints": ui_hints}

    def generate_scenario(self, player: Player, scores: Scores, turn_index: int = 0) -> Scenario:
        rng = self._rng(player, turn_index)
        concepts = self._pick_concepts(player, scores, rng)
        # Store turn_index for scenario selection
        self._current_turn = turn_index
        narrative, choices, meta = self._narrative_and_choices(player, scores, rng)
        scenario = Scenario(
            scenario_id=f"scn_{uuid.uuid4().hex[:8]}",
            persona=player.persona,
            cash_on_hand=player.cash_on_hand,
            narrative=narrative,
            concept_tags=concepts,
            choices=choices,
            engine_metadata=meta["engine_metadata"],
            ui_hints=meta["ui_hints"]
        )
        return scenario

    def apply_choice(self, scenario: Scenario, choice_id: str, running_scores: Scores) -> ScenarioResult:
        match = None
        for ch in scenario.choices:
            if ch.choice_id == choice_id:
                match = ch
                break
        if not match:
            raise ValueError("Invalid choice_id")

        deltas = {
            "wealth": match.wealth_delta,
            "risk": match.risk_delta,
            "literacy": match.literacy_delta,
        }
        updated_dict = apply_deltas(running_scores.model_dump(), deltas)

        # Enhanced feedback with detailed explanations
        better = scenario.engine_metadata.get("better_choices", [])
        avoid = scenario.engine_metadata.get("avoid_choices", [])
        suboptimal = (match.choice_id in avoid) or (match.choice_id not in better)

        # Generate detailed score explanations
        score_explanations = self._generate_score_explanations(deltas, match, suboptimal)
        
        # Generate comprehensive feedback
        feedback = self._generate_detailed_feedback(match, suboptimal, better, avoid, score_explanations)

        result = ScenarioResult(
            scenario_id=scenario.scenario_id,
            choice_id=match.choice_id,
            applied_deltas=deltas,
            updated_scores=Scores(**updated_dict),
            feedback=feedback,
            next_scenario_seed={
                "carry_over_cash_on_hand": max(0, scenario.cash_on_hand + min(0, match.wealth_delta)*1000),
                "concepts_to_focus_next": scenario.concept_tags[:2]
            },
            ui_hints={
                "toast": "Nice move! 📈" if not suboptimal else "Lesson noted 💡",
                "confetti": not suboptimal
            }
        )
        return result

    def _generate_score_explanations(self, deltas: Dict[str, int], choice: Choice, suboptimal: bool) -> Dict[str, str]:
        """Generate detailed explanations of how the choice affects each score."""
        explanations = {}
        
        # Wealth explanation
        wealth_delta = deltas["wealth"]
        if wealth_delta > 0:
            explanations["wealth"] = f"💰 **Wealth +{wealth_delta}**: This choice improves your financial position by building savings, reducing expenses, or increasing income potential. You're making your money work better for you!"
        elif wealth_delta < 0:
            explanations["wealth"] = f"💸 **Wealth {wealth_delta}**: This choice reduces your wealth by spending money, taking on debt, or missing income opportunities. Consider if this expense is truly necessary."
        else:
            explanations["wealth"] = "💰 **Wealth 0**: This choice has a neutral impact on your wealth - neither helping nor hurting your financial position."
        
        # Risk explanation
        risk_delta = deltas["risk"]
        if risk_delta > 0:
            explanations["risk"] = f"🛡️ **Risk +{risk_delta}**: This choice reduces your financial risk by building emergency funds, getting insurance, or diversifying investments. You're making yourself more financially secure!"
        elif risk_delta < 0:
            explanations["risk"] = f"⚠️ **Risk {risk_delta}**: This choice increases your financial risk by taking on debt, making risky investments, or reducing your safety net. This makes you more vulnerable to financial shocks."
        else:
            explanations["risk"] = "🛡️ **Risk 0**: This choice has a neutral impact on your financial risk level."
        
        # Literacy explanation
        literacy_delta = deltas["literacy"]
        if literacy_delta > 0:
            explanations["literacy"] = f"📚 **Literacy +{literacy_delta}**: This choice improves your financial knowledge by teaching you about budgeting, investing, or financial planning. You're becoming more financially savvy!"
        elif literacy_delta < 0:
            explanations["literacy"] = f"📉 **Literacy {literacy_delta}**: This choice doesn't help you learn about better financial practices. Consider seeking financial education to make more informed decisions."
        else:
            explanations["literacy"] = "📚 **Literacy 0**: This choice has a neutral impact on your financial knowledge."
        
        return explanations

    def _generate_detailed_feedback(self, choice: Choice, suboptimal: bool, better_choices: List[str], avoid_choices: List[str], score_explanations: Dict[str, str]) -> Dict[str, str]:
        """Generate comprehensive feedback about the choice made."""
        
        # Overall assessment
        if suboptimal:
            if choice.choice_id in avoid_choices:
                summary = f"❌ **Poor Choice**: {choice.label} is generally considered a bad financial decision."
                why_bad = self._explain_why_bad(choice, avoid_choices)
            else:
                summary = f"⚠️ **Suboptimal Choice**: {choice.label} isn't the worst option, but there are better alternatives."
                why_bad = self._explain_why_suboptimal(choice, better_choices)
            
            hint = self._suggest_better_alternatives(better_choices, choice)
        else:
            summary = f"✅ **Great Choice**: {choice.label} demonstrates good financial decision-making!"
            why_bad = self._explain_why_good(choice, better_choices)
            hint = "Keep up the excellent financial habits! Consider sharing these strategies with others."
        
        # Combine all feedback
        feedback = {
            "summary": summary,
            "why_good_or_bad": why_bad,
            "better_alternative_hint": hint,
            "wealth_impact": score_explanations["wealth"],
            "risk_impact": score_explanations["risk"],
            "literacy_impact": score_explanations["literacy"],
            "choice_rationale": f"**Your reasoning**: {choice.rationale_short}"
        }
        
        return feedback

    def _explain_why_bad(self, choice: Choice, avoid_choices: List[str]) -> str:
        """Explain why a choice is considered bad."""
        bad_reasons = {
            "A": "This choice often involves impulse spending, taking on unnecessary debt, or making decisions without proper research.",
            "B": "This choice might seem good but has hidden costs, risks, or opportunity costs that make it suboptimal.",
            "C": "This choice represents a middle-ground approach that's better than the worst options but not as good as the best ones.",
            "D": "This choice shows some financial awareness but could be improved with better planning or different timing.",
            "E": "This choice represents inaction or procrastination, which often leads to missed opportunities or worse outcomes."
        }
        
        base_reason = bad_reasons.get(choice.choice_id, "This choice has significant drawbacks that outweigh its benefits.")
        
        if "debt" in choice.label.lower() or "loan" in choice.label.lower():
            base_reason += " Taking on debt without a clear repayment plan or for non-essential items can lead to financial stress."
        elif "emergency" in choice.label.lower() or "fund" in choice.label.lower():
            base_reason += " Building emergency funds is crucial for financial stability and should be a priority."
        elif "invest" in choice.label.lower() or "save" in choice.label.lower():
            base_reason += " While saving and investing are generally good, the timing, amount, or method might not be optimal."
        
        return base_reason

    def _explain_why_suboptimal(self, choice: Choice, better_choices: List[str]) -> str:
        """Explain why a choice is suboptimal but not terrible."""
        return f"This choice isn't necessarily bad, but there are better alternatives (like options {', '.join(better_choices)}) that would provide better financial outcomes with similar or lower risk."

    def _explain_why_good(self, choice: Choice, better_choices: List[str]) -> str:
        """Explain why a choice is good."""
        good_reasons = {
            "A": "This choice demonstrates excellent financial planning and decision-making skills.",
            "B": "This choice shows strong understanding of financial principles and risk management.",
            "C": "This choice represents a balanced approach that considers both short-term needs and long-term goals.",
            "D": "This choice shows creativity and flexibility in financial problem-solving.",
            "E": "This choice demonstrates patience and careful consideration of financial options."
        }
        
        base_reason = good_reasons.get(choice.choice_id, "This choice demonstrates good financial judgment and planning.")
        
        if "emergency" in choice.label.lower() or "fund" in choice.label.lower():
            base_reason += " Building emergency funds is one of the most important financial habits you can develop."
        elif "invest" in choice.label.lower() or "save" in choice.label.lower():
            base_reason += " Regular saving and investing are key to building long-term wealth."
        elif "budget" in choice.label.lower() or "plan" in choice.label.lower():
            base_reason += " Proper budgeting and planning are fundamental to financial success."
        
        return base_reason

    def _suggest_better_alternatives(self, better_choices: List[str], choice: Choice) -> str:
        """Suggest better alternatives based on the scenario."""
        suggestions = {
            "A": "Consider building an emergency fund first, then focus on high-return investments or essential purchases.",
            "B": "Look for ways to reduce expenses, increase income, or find more cost-effective alternatives.",
            "C": "Research thoroughly before making financial decisions and consider all available options.",
            "D": "Focus on building financial literacy and understanding the long-term implications of your choices.",
            "E": "Take action! Procrastination often leads to missed opportunities and worse financial outcomes."
        }
        
        base_suggestion = suggestions.get(choice.choice_id, "Consider the other options carefully - they might offer better financial outcomes.")
        
        if better_choices:
            better_options = ", ".join(better_choices)
            base_suggestion += f" Options {better_options} are generally considered better financial decisions."
        
        return base_suggestion


class OpenAIAdapter:
    """
    Optional LLM-powered adapter. Requires `openai` package and OPENAI_API_KEY.
    Falls back to DeterministicScenarioAdapter if not configured.
    """
    def __init__(self, model: str = "gpt-4o-mini", currency_symbol: str = "₹"):
        self.model = model
        self.currency_symbol = currency_symbol
        try:
            from openai import OpenAI  # type: ignore
            self._client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        except Exception:
            self._client = None

        self._fallback = DeterministicScenarioAdapter(currency_symbol=currency_symbol)

    def generate_scenario(self, player: Player, scores: Scores, turn_index: int = 0) -> Scenario:
        if self._client is None:
            return self._fallback.generate_scenario(player, scores, turn_index)

        sys_prompt = (
            "You are the Scenario Engine & Scoring Brain for a playful, educational AI-powered "
            "Financial Literacy game. Output exactly one JSON object per turn, matching the schema. "
            "No prose outside JSON."
        )
        # Construct a concise instruction describing the schema we expect
        schema_hint = {
            "scenario_id": "string-uuid-like",
            "persona": player.persona,
            "cash_on_hand": player.cash_on_hand,
            "narrative": "2-5 sentences; realistic; budget-aware",
            "concept_tags": ["budgeting","debt","credit_utilization","emergency_fund","investing","insurance","taxes","retirement","diversification","opportunity_cost"],
            "choices": "Exactly 5 (A..E) with deltas -15..+15 and rationale_short",
            "engine_metadata": {"better_choices": ["B","D"], "avoid_choices": ["A"], "difficulty": "easy|medium|hard"},
            "ui_hints": {"progress_badge": "Week 1 • Day 1", "celebration_trigger_on_positive": True, "emojis": ["💡","📈","🛡️"]}
        }

        content = {
            "intent": "generate_scenario",
            "player": player.model_dump(),
            "running_scores": scores.model_dump(),
            "schema": schema_hint
        }
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": json.dumps(content)}
                ],
                temperature=0.7,
            )
            text = resp.choices[0].message.content
            data = json.loads(text)
            return Scenario(**data)
        except Exception:
            # Fallback to deterministic if parsing fails
            return self._fallback.generate_scenario(player, scores, turn_index)

    def apply_choice(self, scenario: Scenario, choice_id: str, running_scores: Scores) -> ScenarioResult:
        if self._client is None:
            return self._fallback.apply_choice(scenario, choice_id, running_scores)

        content = {
            "intent": "apply_choice",
            "scenario_id": scenario.scenario_id,
            "choice_id": choice_id,
            "running_scores": running_scores.model_dump()
        }
        sys_prompt = (
            "Return ONLY the result JSON for the selected choice, matching the schema. No prose."
        )
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": json.dumps(content)}
                ],
                temperature=0.2,
            )
            text = resp.choices[0].message.content
            data = json.loads(text)
            return ScenarioResult(**data)
        except Exception:
            return self._fallback.apply_choice(scenario, choice_id, running_scores)
