# 由 Panghu1102（Li Xinze）完成！
"""Background serial reader; events are delivered through a thread-safe queue."""

from dataclasses import dataclass
import math
import queue
import threading
import time

import serial

from config import (
    BAUD_RATE,
    MAX_VOLTAGE,
    MIN_VOLTAGE,
    SERIAL_PORT,
    SERIAL_RETRY_SECONDS,
    SERIAL_TIMEOUT_SECONDS,
)


@dataclass(frozen=True)
class SerialEvent:
    kind: str
    timestamp: float
    voltage: float | None = None
    message: str = ""


class SerialReader:
    def __init__(
        self,
        events: queue.Queue[SerialEvent],
        port: str = SERIAL_PORT,
        baud_rate: int = BAUD_RATE,
        timeout: float = SERIAL_TIMEOUT_SECONDS,
        retry_delay: float = SERIAL_RETRY_SECONDS,
    ) -> None:
        self.events = events
        self.port = port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.retry_delay = retry_delay
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> bool:
        if self._thread is not None and self._thread.is_alive():
            return False
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._read_forever,
            name="serial-reader",
            daemon=True,
        )
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=max(1.0, self.timeout + 0.5))

    def _emit(
        self, kind: str, voltage: float | None = None, message: str = ""
    ) -> None:
        self.events.put(
            SerialEvent(kind, time.monotonic(), voltage=voltage, message=message)
        )

    def _read_forever(self) -> None:
        serial_exception = getattr(serial, "SerialException", None)
        if not callable(getattr(serial, "Serial", None)) or not (
            isinstance(serial_exception, type)
            and issubclass(serial_exception, BaseException)
        ):
            self._emit(
                "disconnected",
                message=(
                    "串口库错误：当前导入的 serial 不是 pyserial。"
                    "请运行：python -m pip uninstall serial，"
                    "然后运行：python -m pip install --upgrade pyserial"
                ),
            )
            return

        while not self._stop_event.is_set():
            self._emit("connecting", message=f"正在连接 {self.port}")
            try:
                with serial.Serial(
                    self.port, self.baud_rate, timeout=self.timeout
                ) as connection:
                    self._emit("connected", message=f"已连接 {self.port}")
                    while not self._stop_event.is_set():
                        raw = connection.readline()
                        if not raw:
                            self._emit("timeout", message="串口读取超时，累计已暂停")
                            continue
                        try:
                            text = raw.decode("ascii").strip()
                            voltage = float(text)
                            if (
                                not math.isfinite(voltage)
                                or not MIN_VOLTAGE <= voltage <= MAX_VOLTAGE
                            ):
                                raise ValueError("电压超出有效范围")
                        except (UnicodeDecodeError, ValueError):
                            self._emit(
                                "invalid",
                                message="收到无效电压数据，累计已暂停",
                            )
                            continue
                        self._emit("sample", voltage=voltage)
            except (serial.SerialException, OSError, ValueError) as exc:
                if not self._stop_event.is_set():
                    self._emit("disconnected", message=f"串口连接失败：{exc}")
                    self._stop_event.wait(self.retry_delay)
