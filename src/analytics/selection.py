"""Choose the forecast source the site shows, per variable (TASK-0118, ADR-0035). Pure.

The nightly verification scores choose it:
- Candidates are every scored source and model except Open-Meteo ``best_match``, which only
  resolves to another model.
- A candidate is eligible when its 24 h cell is ranked, the window has ``MIN_DAYS`` days
  with pairs, and its newest vintage is fresh and covers the next 48 hours.
- A challenger replaces an eligible incumbent only when it beats it by ``MARGIN``, so the
  choice does not flip from night to night.
- With nothing eligible, the site shows ``FALLBACK`` and says why.

A temperature choice carries a bias shift: the cell's 24 h bias when it is at least
``BIAS_MIN`` in size, capped at ``BIAS_CAP``. Rain chance is never shifted.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from forecasts.selection import FALLBACK, RAIN_CHANCE, TEMPERATURE, Pick

LEAD_H = 24
MIN_DAYS = 14
#: How much better (lower MAE °C, or lower Brier) a challenger must be to replace the incumbent.
MARGIN = {TEMPERATURE: 0.2, RAIN_CHANCE: 0.01}
BIAS_MIN = 0.3
BIAS_CAP = 2.0
FRESH = timedelta(hours=12)
COVERS = timedelta(hours=48)
EXCLUDED = frozenset({("open-meteo", "best_match")})
BEST = "best over the last 90 days"
NOTHING_FRESH = "no better source has a fresh forecast"
NOTHING_RANKED = "no source has enough scored hours yet"


@dataclass(frozen=True)
class Score:
    """One source's 24 h cell for one variable: MAE (°C) or Brier, lower is better."""

    source: str
    model: str
    value: float
    ranked: bool
    bias_c: float = 0.0


@dataclass(frozen=True)
class Newest:
    """A source's newest vintage: when it was issued and the last hour it covers."""

    issued_at: datetime
    last_valid: datetime


@dataclass(frozen=True)
class Choice:
    variable: str
    source: str
    model: str
    bias_c: float
    reason: str

    @property
    def key(self) -> tuple[str, str]:
        return (self.source, self.model)

    @property
    def fallback(self) -> bool:
        return self.key == FALLBACK and self.reason != BEST

    def pick(self) -> Pick:
        return Pick(self.variable, self.source, self.model, self.bias_c, self.reason, self.fallback)


def shift(variable: str, bias_c: float) -> float:
    """The bias to subtract: temperature only, 0 below ``BIAS_MIN``, capped at ``BIAS_CAP``."""
    if variable != TEMPERATURE or abs(bias_c) < BIAS_MIN:
        return 0.0
    return round(max(-BIAS_CAP, min(BIAS_CAP, bias_c)), 2)


def fresh(newest: Newest | None, now: datetime) -> bool:
    return (
        newest is not None and now - newest.issued_at <= FRESH and newest.last_valid >= now + COVERS
    )


def eligible(
    scores: Iterable[Score], newest: Mapping[tuple[str, str], Newest], now: datetime
) -> list[Score]:
    """Ranked, fresh candidates, best first (ties by name, so the order is stable)."""
    ok = [
        s
        for s in scores
        if s.ranked
        and (s.source, s.model) not in EXCLUDED
        and fresh(newest.get((s.source, s.model)), now)
    ]
    return sorted(ok, key=lambda s: (s.value, s.source, s.model))


def _fallback(variable: str, reason: str) -> Choice:
    return Choice(variable, *FALLBACK, 0.0, reason)


def _chosen(variable: str, s: Score) -> Choice:
    return Choice(variable, s.source, s.model, shift(variable, s.bias_c), BEST)


def select(
    variable: str,
    scores: Sequence[Score],
    days_with_pairs: int,
    newest: Mapping[tuple[str, str], Newest],
    incumbent: tuple[str, str] | None,
    now: datetime,
) -> Choice:
    """Tonight's choice for ``variable``, given last night's ``incumbent``."""
    if days_with_pairs < MIN_DAYS:
        return _fallback(variable, f"{days_with_pairs} of {MIN_DAYS} days scored")
    ready = eligible(scores, newest, now)
    if not ready:
        ranked = any(s.ranked for s in scores)
        return _fallback(variable, NOTHING_FRESH if ranked else NOTHING_RANKED)
    best = ready[0]
    held = next((s for s in ready if (s.source, s.model) == incumbent), None)
    # Scores are stored to two decimals; round so 1.0 - 0.8 is 0.2, not 0.1999...
    if held is not None and round(held.value - best.value, 6) < MARGIN[variable]:
        return _chosen(variable, held)
    return _chosen(variable, best)


def scores_from(doc: Mapping[str, object]) -> dict[str, list[Score]]:
    """Each variable's 24 h scores from a stored ``verification.json`` document."""
    temperature = doc.get("temperature") or []
    rain = doc.get("rain") or []
    assert isinstance(temperature, list) and isinstance(rain, list)
    return {
        TEMPERATURE: [
            Score(c["source"], c["model"], c["mae_c"], c["rank"] is not None, c["bias_c"])
            for c in temperature
            if c["lead_h"] == LEAD_H
        ],
        RAIN_CHANCE: [
            Score(c["source"], c["model"], c["brier"], c["rank"] is not None)
            for c in rain
            if c["lead_h"] == LEAD_H
        ],
    }
