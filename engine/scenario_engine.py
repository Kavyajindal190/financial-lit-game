from __future__ import annotations
from typing import Optional
from .schemas import Player, Scores, Scenario, ScenarioResult
from .llm_adapter import DeterministicScenarioAdapter, OpenAIAdapter

class ScenarioEngine:
    def __init__(self, adapter: str = "deterministic", currency_symbol: str = "₹"):
        self.currency_symbol = currency_symbol
        if adapter == "openai":
            self.adapter = OpenAIAdapter(currency_symbol=currency_symbol)
        else:
            self.adapter = DeterministicScenarioAdapter(currency_symbol=currency_symbol)

    def generate(self, player: Player, scores: Scores, turn_index: int = 0) -> Scenario:
        return self.adapter.generate_scenario(player, scores, turn_index)

    def apply(self, scenario: Scenario, choice_id: str, running_scores: Scores) -> ScenarioResult:
        return self.adapter.apply_choice(scenario, choice_id, running_scores)
