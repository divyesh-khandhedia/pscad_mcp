"""Typed, software-neutral simulation data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class Channel:
    """A sampled engineering signal with explicit units."""

    name: str
    unit: str
    time_s: tuple[float, ...]
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Channel name must not be empty.")
        if len(self.time_s) != len(self.values):
            raise ValueError(f"{self.name}: time and value lengths differ.")
        if len(self.time_s) < 2:
            raise ValueError(f"{self.name}: at least two samples are required.")
        if any(b <= a for a, b in zip(self.time_s, self.time_s[1:])):
            raise ValueError(f"{self.name}: time values must be strictly increasing.")
        if any(not _finite(x) for x in self.time_s + self.values):
            raise ValueError(f"{self.name}: NaN and infinity are not allowed.")


@dataclass(frozen=True)
class SimulationDataset:
    """Common data representation independent of simulation software."""

    channels: Mapping[str, Channel]
    software: str = "unknown"
    software_version: str | None = None
    case_name: str | None = None
    base_frequency_hz: float | None = None
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.channels:
            raise ValueError("Dataset must contain at least one channel.")
        for key, channel in self.channels.items():
            if key != channel.name:
                raise ValueError(
                    f"Channel mapping key {key!r} does not match "
                    f"channel name {channel.name!r}."
                )


def _finite(value: float) -> bool:
    return value == value and value not in (float("inf"), float("-inf"))
