"""Deterministic metrics for sampled power-system simulation signals.

All times are seconds. Values retain the units declared by the input channel.
Acceptance limits are intentionally not embedded in this module.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Channel


@dataclass(frozen=True)
class SignalMetrics:
    channel: str
    unit: str
    sample_count: int
    start_time_s: float
    end_time_s: float
    minimum: float
    minimum_time_s: float
    maximum: float
    maximum_time_s: float
    initial_mean: float
    final_mean: float
    final_minus_initial: float
    peak_absolute_slope_per_s: float
    settling_time_s: float | None
    settling_band: float | None


def _window_values(
    channel: Channel, start_s: float | None, end_s: float | None
) -> list[float]:
    start = channel.time_s[0] if start_s is None else start_s
    end = channel.time_s[-1] if end_s is None else end_s
    if end < start:
        raise ValueError("Window end must be greater than or equal to start.")
    selected = [
        value for time, value in zip(channel.time_s, channel.values)
        if start <= time <= end
    ]
    if not selected:
        raise ValueError("Selected time window contains no samples.")
    return selected


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def analyse_signal(
    channel: Channel,
    *,
    initial_window_s: tuple[float, float] | None = None,
    final_window_s: tuple[float, float] | None = None,
    settling_tolerance: float = 0.02,
    settling_reference: float | None = None,
) -> SignalMetrics:
    """Calculate extrema, window means, peak slope and settling time.

    The settling band is an absolute tolerance around the final-window mean
    unless settling_reference is supplied. The result is the first sampled
    time after which all remaining samples stay inside that band.
    """
    if settling_tolerance < 0:
        raise ValueError("settling_tolerance must be non-negative.")

    initial_window = initial_window_s or (
        channel.time_s[0],
        channel.time_s[0] + 0.1 * (channel.time_s[-1] - channel.time_s[0]),
    )
    final_window = final_window_s or (
        channel.time_s[-1] - 0.1 * (channel.time_s[-1] - channel.time_s[0]),
        channel.time_s[-1],
    )
    initial_mean = _mean(_window_values(channel, *initial_window))
    final_mean = _mean(_window_values(channel, *final_window))

    min_index = min(range(len(channel.values)), key=channel.values.__getitem__)
    max_index = max(range(len(channel.values)), key=channel.values.__getitem__)

    slopes = [
        abs((channel.values[i + 1] - channel.values[i]) /
            (channel.time_s[i + 1] - channel.time_s[i]))
        for i in range(len(channel.values) - 1)
    ]

    reference = final_mean if settling_reference is None else settling_reference
    band = settling_tolerance
    settling_time = None
    for index, (time, value) in enumerate(zip(channel.time_s, channel.values)):
        if all(abs(v - reference) <= band for v in channel.values[index:]):
            settling_time = time
            break

    return SignalMetrics(
        channel=channel.name,
        unit=channel.unit,
        sample_count=len(channel.values),
        start_time_s=channel.time_s[0],
        end_time_s=channel.time_s[-1],
        minimum=channel.values[min_index],
        minimum_time_s=channel.time_s[min_index],
        maximum=channel.values[max_index],
        maximum_time_s=channel.time_s[max_index],
        initial_mean=initial_mean,
        final_mean=final_mean,
        final_minus_initial=final_mean - initial_mean,
        peak_absolute_slope_per_s=max(slopes),
        settling_time_s=settling_time,
        settling_band=band,
    )


def voltage_metrics(
    channel: Channel,
    *,
    initial_window_s: tuple[float, float],
    final_window_s: tuple[float, float],
    settling_tolerance_pu: float = 0.01,
) -> SignalMetrics:
    """Convenience wrapper for a per-unit voltage channel."""
    if channel.unit.lower() not in {"pu", "p.u.", "per-unit", "per unit"}:
        raise ValueError("voltage_metrics expects a per-unit voltage channel.")
    return analyse_signal(
        channel,
        initial_window_s=initial_window_s,
        final_window_s=final_window_s,
        settling_tolerance=settling_tolerance_pu,
    )


def frequency_metrics(
    channel: Channel,
    *,
    nominal_frequency_hz: float,
    initial_window_s: tuple[float, float],
    final_window_s: tuple[float, float],
) -> dict[str, float]:
    """Return frequency nadir/zenith and peak absolute sample-to-sample RoCoF."""
    if channel.unit.lower() not in {"hz", "hertz"}:
        raise ValueError("frequency_metrics expects a Hz channel.")
    if nominal_frequency_hz <= 0:
        raise ValueError("nominal_frequency_hz must be positive.")

    initial_mean = _mean(_window_values(channel, *initial_window_s))
    final_mean = _mean(_window_values(channel, *final_window_s))
    nadir_index = min(range(len(channel.values)), key=channel.values.__getitem__)
    zenith_index = max(range(len(channel.values)), key=channel.values.__getitem__)
    rocof = [
        (channel.values[i + 1] - channel.values[i]) /
        (channel.time_s[i + 1] - channel.time_s[i])
        for i in range(len(channel.values) - 1)
    ]
    return {
        "nominal_frequency_hz": nominal_frequency_hz,
        "initial_mean_hz": initial_mean,
        "final_mean_hz": final_mean,
        "nadir_hz": channel.values[nadir_index],
        "nadir_time_s": channel.time_s[nadir_index],
        "zenith_hz": channel.values[zenith_index],
        "zenith_time_s": channel.time_s[zenith_index],
        "peak_positive_rocof_hz_per_s": max(rocof),
        "peak_negative_rocof_hz_per_s": min(rocof),
        "peak_absolute_rocof_hz_per_s": max(abs(x) for x in rocof),
        "final_deviation_from_nominal_hz": final_mean - nominal_frequency_hz,
    }
