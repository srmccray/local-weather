"""Score rain chance the way forecasters are scored (TASK-0058). Pure.

For each forecast hour with a probability of precipitation, p is the PoP as a fraction and
o is 1 when the matched hour measured at least ``WET_MM`` (0.01 in), else 0. The Brier
score is the mean of (p - o)^2. Skill compares it with always forecasting the cell's own
base rate: ``1 - brier / climatology``, so a positive skill beats "the usual chance".
A cell needs ``MIN_PAIRS`` pairs and ``MIN_WET`` wet hours, else it is ``pending``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from analytics.verification import LEADS, MIN_PAIRS, ForecastPoint, Observed, hour_of
from forecasts.retention import lead_hours

WET_MM = 0.25
MIN_WET = 3


@dataclass(frozen=True)
class RainPair:
    source: str
    model: str
    lead_h: int
    valid_at: datetime
    p: float
    o: int


@dataclass(frozen=True)
class RainPairs:
    pairs: list[RainPair]
    #: Forecast hours whose observed hour had no precipitation report.
    skipped: int


@dataclass(frozen=True)
class RainCell:
    source: str
    model: str
    lead_h: int
    brier: float
    skill: float | None
    n: int
    wet: int
    rank: int | None

    @property
    def pending(self) -> bool:
        return self.n < MIN_PAIRS or self.wet < MIN_WET


def rain_pairs(
    forecasts: Iterable[ForecastPoint], observed: Mapping[datetime, Observed]
) -> RainPairs:
    """PoP hours at a scored lead whose ``valid_at`` hour was observed with a rain report."""
    out, skipped = [], 0
    for f in forecasts:
        lead = lead_hours(f.issued_at, f.valid_at)
        seen = observed.get(hour_of(f.valid_at))
        if lead not in LEADS or seen is None or f.precip_probability_pct is None:
            continue
        if seen.precip_mm is None:
            skipped += 1
            continue
        out.append(
            RainPair(
                f.source,
                f.model,
                lead,
                f.valid_at,
                min(max(f.precip_probability_pct / 100, 0.0), 1.0),
                1 if seen.precip_mm >= WET_MM else 0,
            )
        )
    return RainPairs(out, skipped)


def brier(pairs: Sequence[RainPair]) -> float:
    """Mean of (p - o)^2: 0 is perfect, 1 is certain and wrong every hour."""
    return sum((p.p - p.o) ** 2 for p in pairs) / len(pairs)


def climatology(outcomes: Sequence[int]) -> float:
    """The Brier score of always forecasting the base rate b: b(1 - b)."""
    base = sum(outcomes) / len(outcomes)
    return base * (1 - base)


def skill(score: float, reference: float) -> float | None:
    """``1 - score / reference``; ``None`` when the base rate is 0 or 1 (nothing to beat)."""
    return None if reference == 0 else 1 - score / reference


def score_rain(scored: Iterable[RainPair]) -> list[RainCell]:
    """Brier, skill, ``n`` and wet hours per source, model and lead, ranked by Brier."""
    groups: dict[tuple[str, str, int], list[RainPair]] = {}
    for p in scored:
        groups.setdefault((p.source, p.model, p.lead_h), []).append(p)
    cells = []
    for (source, model, lead), pairs in sorted(groups.items()):
        b = brier(pairs)
        s = skill(b, climatology([p.o for p in pairs]))
        cells.append(
            RainCell(
                source,
                model,
                lead,
                round(b, 4),
                None if s is None else round(s, 3),
                len(pairs),
                sum(p.o for p in pairs),
                None,
            )
        )
    return rank_rain(cells)


def rank_rain(cells: Sequence[RainCell]) -> list[RainCell]:
    """Rank 1 is the lowest Brier among each lead's cells that are not pending."""
    ranks: dict[tuple[str, str, int], int] = {}
    for lead in LEADS:
        ready = sorted(
            (c for c in cells if c.lead_h == lead and not c.pending),
            key=lambda c: (c.brier, c.source, c.model),
        )
        for i, c in enumerate(ready, start=1):
            ranks[(c.source, c.model, c.lead_h)] = i
    return [
        RainCell(
            c.source,
            c.model,
            c.lead_h,
            c.brier,
            c.skill,
            c.n,
            c.wet,
            ranks.get((c.source, c.model, c.lead_h)),
        )
        for c in cells
    ]


def not_scored(forecasts: Iterable[ForecastPoint]) -> list[tuple[str, str]]:
    """Sources and models that never carry a PoP, so rain cannot be scored for them."""
    seen: set[tuple[str, str]] = set()
    with_pop: set[tuple[str, str]] = set()
    for f in forecasts:
        seen.add((f.source, f.model))
        if f.precip_probability_pct is not None:
            with_pop.add((f.source, f.model))
    return sorted(seen - with_pop)


def rain_rows(cells: Sequence[RainCell]) -> list[dict[str, object]]:
    return [
        {
            "source": c.source,
            "model": c.model,
            "lead_h": c.lead_h,
            "brier": c.brier,
            "skill": c.skill,
            "n": c.n,
            "wet": c.wet,
            "rank": c.rank,
            "pending": c.pending,
        }
        for c in cells
    ]
