# 由 Panghu1102（Li Xinze）完成！
"""Measurement state machine and validated sensor-to-flow calculations."""

from dataclasses import dataclass
from enum import Enum
import math
import time

from Arduino import voltage_to_velocity
from calculator import FlowIntegrator, volume_flow
from config import (
    CHANNEL_AREA,
    MAX_SAMPLE_GAP_SECONDS,
    MAX_VOLTAGE,
    MIN_VOLTAGE,
)


class MeasurementState(Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"


@dataclass(frozen=True)
class MeasurementSnapshot:
    state: MeasurementState
    effective_seconds: float
    total_volume: float
    last_velocity: float | None
    last_flow: float | None
    channel_area: float


class Measurement:
    def __init__(
        self,
        channel_area: float = CHANNEL_AREA,
        max_sample_gap: float = MAX_SAMPLE_GAP_SECONDS,
    ) -> None:
        self.channel_area = channel_area
        volume_flow(0.0, channel_area)
        self._integrator = FlowIntegrator(channel_area, max_sample_gap)
        self.reset()

    def start(self) -> bool:
        if self.state is not MeasurementState.IDLE:
            return False
        self.state = MeasurementState.RUNNING
        return True

    def pause(self) -> bool:
        if self.state is not MeasurementState.RUNNING:
            return False
        self.state = MeasurementState.PAUSED
        self._integrator.reset()
        return True

    def stop(self) -> bool:
        if self.state in (MeasurementState.IDLE, MeasurementState.STOPPED):
            return False
        self.state = MeasurementState.STOPPED
        self._integrator.reset()
        return True

    def reset(self) -> None:
        self.state = MeasurementState.IDLE
        self.effective_seconds = 0.0
        self.total_volume = 0.0
        self.last_velocity: float | None = None
        self.last_flow: float | None = None
        self._integrator.reset()

    def process_voltage(
        self, voltage: float, timestamp: float | None = None
    ) -> MeasurementSnapshot:
        if self.state not in (MeasurementState.RUNNING, MeasurementState.PAUSED):
            return self.snapshot()
        if not math.isfinite(voltage) or not MIN_VOLTAGE <= voltage <= MAX_VOLTAGE:
            self.pause()
            raise ValueError(
                f"Voltage must be finite and between {MIN_VOLTAGE:g} and "
                f"{MAX_VOLTAGE:g} V"
            )

        velocity = voltage_to_velocity(voltage)
        if not math.isfinite(velocity) or velocity < 0:
            self.pause()
            raise ValueError("Calculated velocity is not finite and non-negative")
        flow = volume_flow(velocity, self.channel_area)
        sample_time = time.monotonic() if timestamp is None else timestamp
        if not math.isfinite(sample_time):
            self.pause()
            raise ValueError("Sample timestamp must be finite")

        # A valid sample restarts a pause but only establishes a baseline.
        if self.state is MeasurementState.PAUSED:
            self.state = MeasurementState.RUNNING

        try:
            result = self._integrator.add_sample(flow, sample_time)
        except ValueError:
            self.pause()
            raise

        total_volume = self.total_volume + result.added_volume
        effective_seconds = self.effective_seconds + result.elapsed_seconds
        if not math.isfinite(total_volume) or not math.isfinite(effective_seconds):
            self.pause()
            raise ValueError("Accumulated measurement is not finite")
        self.total_volume = total_volume
        self.effective_seconds = effective_seconds
        self.last_velocity = velocity
        self.last_flow = flow
        return self.snapshot()

    def snapshot(self) -> MeasurementSnapshot:
        return MeasurementSnapshot(
            state=self.state,
            effective_seconds=self.effective_seconds,
            total_volume=self.total_volume,
            last_velocity=self.last_velocity,
            last_flow=self.last_flow,
            channel_area=self.channel_area,
        )
