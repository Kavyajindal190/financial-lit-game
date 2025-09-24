from __future__ import annotations
from pydantic import BaseModel, Field, field_validator
from typing import List, Literal, Dict

Persona = Literal["student", "employee", "businessman"]

class Player(BaseModel):
    name: str = Field(..., min_length=1)
    persona: Persona
    cash_on_hand: int = Field(..., ge=0)

class Scores(BaseModel):
    wealth: int = Field(50, ge=0, le=100)
    risk: int = Field(50, ge=0, le=100)
    literacy: int = Field(50, ge=0, le=100)

class Choice(BaseModel):
    choice_id: Literal["A", "B", "C", "D", "E"]
    label: str
    details: str
    wealth_delta: int = Field(..., ge=-15, le=15)
    risk_delta: int = Field(..., ge=-15, le=15)
    literacy_delta: int = Field(..., ge=-15, le=15)
    rationale_short: str

    @field_validator("label", "details", "rationale_short")
    @classmethod
    def nonempty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Text fields must be non-empty")
        return v

class Scenario(BaseModel):
    scenario_id: str
    persona: Persona
    cash_on_hand: int
    narrative: str = Field(..., min_length=10, max_length=600)
    concept_tags: List[str]
    choices: List[Choice] = Field(..., min_length=5, max_length=5)
    engine_metadata: Dict[str, object]
    ui_hints: Dict[str, object]

class ScenarioResult(BaseModel):
    scenario_id: str
    choice_id: Literal["A", "B", "C", "D", "E"]
    applied_deltas: Dict[str, int]
    updated_scores: Scores
    feedback: Dict[str, str]
    next_scenario_seed: Dict[str, object]
    ui_hints: Dict[str, object]
