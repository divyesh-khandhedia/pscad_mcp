"""Importers for portable simulation result formats."""

from __future__ import annotations

import csv
from pathlib import Path

from .models import Channel, SimulationDataset


def load_csv(
    path: str | Path,
    *,
    time_column: str = "time",
    units: dict[str, str] | None = None,
    software: str = "unknown",
    case_name: str | None = None,
) -> SimulationDataset:
    """Load a wide CSV: one time column and one column per signal.

    Units are supplied explicitly because CSV headers alone are not a
    reliable source of engineering-unit metadata.
    """
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)

    with source.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV is empty or has no header.")
        headers = [name.strip() for name in reader.fieldnames if name]
        if time_column not in headers:
            raise ValueError(f"Time column {time_column!r} not found.")
        signal_names = [name for name in headers if name != time_column]
        if not signal_names:
            raise ValueError("CSV must contain at least one signal column.")

        times: list[float] = []
        values: dict[str, list[float]] = {name: [] for name in signal_names}
        for line_number, row in enumerate(reader, start=2):
            try:
                times.append(float(row[time_column]))
                for name in signal_names:
                    values[name].append(float(row[name]))
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(
                    f"Invalid numeric data at CSV line {line_number}: {exc}"
                ) from exc

    channel_units = units or {}
    channels = {
        name: Channel(
            name=name,
            unit=channel_units.get(name, "unspecified"),
            time_s=tuple(times),
            values=tuple(series),
        )
        for name, series in values.items()
    }
    return SimulationDataset(
        channels=channels,
        software=software,
        case_name=case_name or source.stem,
    )
