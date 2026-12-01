# 由 Panghu1102（Li Xinze）完成！
"""Flow-rate calculation and time-aware runoff integration."""

from dataclasses import dataclass
import math

from config import CHANNEL_AREA, MAX_SAMPLE_GAP_SECONDS


def volume_flow(velocity: float, channel_area: float = CHANNEL_AREA) -> float:
    """Return Q = v × A in cubic metres per second."""
    if not math.isfinite(velocity) or velocity < 0:
        raise ValueError("Velocity must be a finite non-negative number")
    if not math.isfinite(channel_area) or channel_area <= 0:
        raise ValueError("Channel area must be a finite positive number")
    flow = velocity * channel_area
    if not math.isfinite(flow):
        raise ValueError("Calculated flow is not finite")
    return flow
# 我真tm无语，凭啥我一个完成！

@dataclass(frozen=True)
class IntegrationResult:
    added_volume: float
    elapsed_seconds: float
    gap_detected: bool = False


class FlowIntegrator:
    """Left-rectangle integration between consecutive valid samples."""

    def __init__(
        self,
        channel_area: float = CHANNEL_AREA,
        max_sample_gap: float = MAX_SAMPLE_GAP_SECONDS,
    ) -> None:
        if not math.isfinite(max_sample_gap) or max_sample_gap <= 0:
            raise ValueError("Maximum sample gap must be a finite positive number")
        volume_flow(0.0, channel_area)
        self.channel_area = channel_area
        self.max_sample_gap = max_sample_gap
        self.reset()

    def reset(self) -> None:
        self._previous_flow: float | None = None
        self._previous_timestamp: float | None = None

    def add_sample(self, flow: float, timestamp: float) -> IntegrationResult:
        if not math.isfinite(flow) or flow < 0:
            self.reset()
            raise ValueError("Flow must be a finite non-negative number")
        if not math.isfinite(timestamp):
            self.reset()
            raise ValueError("Timestamp must be finite")

        if self._previous_timestamp is None:
            self._set_baseline(flow, timestamp)
            return IntegrationResult(0.0, 0.0)

        elapsed = timestamp - self._previous_timestamp
        if elapsed <= 0:
            self.reset()
            raise ValueError("Sample timestamps must increase monotonically")
        if elapsed > self.max_sample_gap:
            self._set_baseline(flow, timestamp)
            return IntegrationResult(0.0, 0.0, gap_detected=True)

        if self._previous_flow is None:
            self.reset()
            self._set_baseline(flow, timestamp)
            return IntegrationResult(0.0, 0.0, gap_detected=True)
        added_volume = self._previous_flow * elapsed
        if not math.isfinite(added_volume):
            self.reset()
            raise ValueError("Calculated runoff increment is not finite")
        self._set_baseline(flow, timestamp)
        return IntegrationResult(added_volume, elapsed)

    def _set_baseline(self, flow: float, timestamp: float) -> None:
        self._previous_flow = flow
        self._previous_timestamp = timestamp
