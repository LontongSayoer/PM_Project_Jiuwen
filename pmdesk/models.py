"""Typed records. Extra fields are rejected and instances are frozen, as in quant-mind."""

from datetime import date
from enum import StrEnum
from graphlib import CycleError, TopologicalSorter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Status(StrEnum):
    PROPOSED = "PROPOSED"
    RESEARCH_QUEUED = "RESEARCH_QUEUED"
    RESEARCHED = "RESEARCHED"
    EXECUTION_QUEUED = "EXECUTION_QUEUED"
    EXECUTION_REVIEWED = "EXECUTION_REVIEWED"
    APPROVED = "APPROVED"
    LIVE = "LIVE"
    REJECTED = "REJECTED"
    RETIRED = "RETIRED"


AssetClass = Literal["equity", "etf", "rates", "credit", "fx", "commodity", "volatility", "multi_asset"]
Family = Literal[
    "momentum", "mean_reversion", "carry", "value", "quality_growth", "seasonality", "volatility",
    "event", "macro_regime", "relative_value", "positioning_flow", "other",
]


class Fingerprint(Record):
    """What makes one idea the same as another."""

    asset_class: AssetClass
    signal_family: Family
    driver: str = Field(min_length=10, max_length=300, description="Economic reason the return exists")
    instruments: list[str] = Field(min_length=1, max_length=40)
    horizon: Literal["days", "weeks", "months", "quarters"]
    direction: Literal["long", "short", "long_short"]

    @field_validator("instruments")
    @classmethod
    def _upper(cls, v: list[str]) -> list[str]:
        return sorted({t.strip().upper() for t in v})


class Trigger(Record):
    """Condition on a macro series under which an assumption still HOLDS."""

    series: str = Field(description="id from config/macro_series.yaml")
    measure: Literal["level", "chg_1d", "chg_1w", "chg_1m"] = "level"
    op: Literal[">", "<"]
    value: float
    watch: float | None = Field(default=None, description="Warn once this nearer level is crossed")

    @model_validator(mode="after")
    def _check(self):
        from pmdesk.settings import macro_series

        if self.series not in macro_series():
            raise ValueError(f"unknown macro series '{self.series}'; see config/macro_series.yaml")
        if self.watch is not None and (self.watch < self.value if self.op == ">" else self.watch > self.value):
            raise ValueError("watch must sit on the safe side of value")
        return self


class Assumption(Record):
    text: str = Field(min_length=10)
    evidence: str = Field(min_length=5)
    trigger: Trigger | None = None


class Source(Record):
    title: str
    url: str
    available_at: date = Field(description="When the source was published")


class Box(Record):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,29}$")
    label: str = Field(min_length=3, max_length=60)
    kind: Literal["cause", "mechanism", "signal", "outcome", "confounder"]


class Arrow(Record):
    model_config = ConfigDict(serialize_by_alias=True)

    from_: str = Field(alias="from")
    to: str
    sign: Literal["+", "-"] = Field(description="'+' pushes the target up, '-' pushes it down")
    why: str = Field(min_length=10, max_length=240)


class CausalGraph(Record):
    """The analyst's claim about why the return exists. It is not evidence and is never scored."""

    boxes: list[Box] = Field(min_length=3, max_length=10)
    arrows: list[Arrow] = Field(min_length=2, max_length=20)

    @model_validator(mode="after")
    def _check(self):
        ids = [b.id for b in self.boxes]
        if len(set(ids)) != len(ids):
            raise ValueError("causal graph: box ids must be unique")
        pairs = [(a.from_, a.to) for a in self.arrows]
        if unknown := sorted({i for p in pairs for i in p} - set(ids)):
            raise ValueError(f"causal graph: arrows use unknown boxes: {', '.join(unknown)}")
        if len(set(pairs)) != len(pairs):
            raise ValueError("causal graph: only one arrow is allowed from one box to another")
        kinds = [b.kind for b in self.boxes]
        if kinds.count("outcome") != 1:
            raise ValueError("causal graph: exactly one box must be the outcome")
        for kind in ("cause", "confounder"):
            if kind not in kinds:
                raise ValueError(f"causal graph: at least one box must be a {kind}")
        targets = {i: {to for frm, to in pairs if frm == i} for i in ids}
        try:
            order = list(TopologicalSorter(targets).static_order())  # targets come before the boxes that point at them
        except CycleError as exc:
            raise ValueError("causal graph: arrows must not form a loop") from exc
        leads = {ids[kinds.index("outcome")]}
        for i in order:
            if targets[i] & leads:
                leads.add(i)
        if stray := sorted(set(ids) - leads):
            raise ValueError(f"causal graph: every box must lead to the outcome; these do not: {', '.join(stray)}")
        return self


class Proposal(Record):
    title: str = Field(min_length=8, max_length=120)
    thesis: str = Field(min_length=80)
    why_now: str = Field(min_length=40)
    signal_rules: str = Field(min_length=40, description="Plain-language entry, exit and sizing rules")
    causal_graph: CausalGraph
    fingerprint: Fingerprint
    risks: list[str] = Field(min_length=2)
    falsifier: str = Field(min_length=20, description="What would prove the idea wrong")
    difference_from_nearest: str = Field(min_length=20)
    assumptions: list[Assumption] = Field(min_length=1)
    sources: list[Source] = Field(min_length=1)

    @model_validator(mode="after")
    def _measurable(self):
        if not any(a.trigger for a in self.assumptions):
            raise ValueError("at least one assumption needs a measurable trigger")
        return self


class Spec(Record):
    """The frozen description of a backtest. Any change produces a new hash and a new trial."""

    strategy_id: int
    hypothesis: str = Field(min_length=30)
    instruments: list[str] = Field(min_length=1, max_length=60)
    macro: list[str] = []
    benchmark: str = "SPY"
    start: date
    end: date
    params: dict[str, float | int | str | bool] = {}
    neighbours: list[dict[str, float | int | str | bool]] = []
    rebalance: Literal["on_change", "weekly", "monthly"] = "on_change"
    uses_quantmind: bool = False
    quantmind_reason: str = Field(min_length=10)

    @model_validator(mode="after")
    def _check(self):
        if self.end <= self.start:
            raise ValueError("end must be after start")
        if self.end >= date.today():
            raise ValueError("end must be before today")
        for n in self.neighbours:
            if set(n) - set(self.params):
                raise ValueError(f"neighbour {n} uses a parameter that is not in params")
        return self
