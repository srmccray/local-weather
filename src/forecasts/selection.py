"""The forecast source in use per variable (TASK-0118, ADR-0035), as stored. Pure.

``analytics.selection`` chooses it each night; ``forecasts.blend`` and the read models use
it. It lives here so both may depend on it (ADR-0014).
"""

from __future__ import annotations

from dataclasses import dataclass

TEMPERATURE = "temperature"
RAIN_CHANCE = "rain_chance"
VARIABLES = (TEMPERATURE, RAIN_CHANCE)
#: The forecast-hour field each selectable variable replaces.
FIELDS = {TEMPERATURE: "temperature_c", RAIN_CHANCE: "precip_probability_pct"}
FALLBACK = ("nws", "gridpoint")


@dataclass(frozen=True)
class Pick:
    variable: str
    source: str
    model: str
    #: Subtracted from the source's values; 0 for rain chance.
    bias_c: float
    reason: str
    #: ``True`` when ``FALLBACK`` is used because nothing could be chosen.
    fallback: bool

    @property
    def key(self) -> tuple[str, str]:
        return (self.source, self.model)


def selection_doc(picks: dict[str, Pick]) -> list[dict[str, object]]:
    """The ``selection`` entries, in ``VARIABLES`` order."""
    return [vars(p).copy() for v in VARIABLES if (p := picks.get(v)) is not None]
