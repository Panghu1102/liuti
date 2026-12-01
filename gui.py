# 由 Panghu1102（Li Xinze）完成！
"""Tkinter real-time monitoring interface."""
# 高大上不这名字

import queue
import tkinter as tk
from tkinter import ttk

from config import CHANNEL_AREA
from measurement import Measurement, MeasurementState
from serial_reader import SerialEvent, SerialReader


class MonitoringApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("河道流速与径流量实时监测")
        self.root.minsize(720, 540)
        self.measurement = Measurement()
        self.events: queue.Queue[SerialEvent] = queue.Queue()
        self.reader = SerialReader(self.events)
        self.serial_text = tk.StringVar(value="正在初始化串口...")
        self.state_text = tk.StringVar(value="空闲")
        self.velocity_text = tk.StringVar(value="—")
        self.flow_text = tk.StringVar(value="—")
        self.total_text = tk.StringVar(value="0.00")
        self.elapsed_text = tk.StringVar(value="00:00:00")
        self.final_text = tk.StringVar(value="停止测量后，此处显示最终结果")
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.reader.start()
        self.root.after(100, self._poll_events)
        self.root.after(250, self._refresh_clock)

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        container = ttk.Frame(self.root, padding=18)
        container.grid(row=0, column=0, sticky="nsew")
        for column in range(2):
            container.columnconfigure(column, weight=1)

        ttk.Label(
            container,
            text="河道实时监测",
            font=("TkDefaultFont", 20, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        ttk.Label(
            container, textvariable=self.total_text, font=("TkDefaultFont", 32, "bold")
        ).grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Label(container, text="累计径流量 (m³)").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )

        metrics = ttk.LabelFrame(container, text="实时数据", padding=12)
        metrics.grid(row=3, column=0, columnspan=2, sticky="ew")
        for column in range(2):
            metrics.columnconfigure(column, weight=1)
        self._metric(metrics, 0, 0, "当前河道流速", self.velocity_text, "m/s")
        self._metric(metrics, 0, 1, "当前体积流量", self.flow_text, "m³/s")
        self._metric(metrics, 1, 0, "河道横截面积", None, "m²", f"{CHANNEL_AREA:.2f}")
        self._metric(metrics, 1, 1, "有效测量时间", self.elapsed_text, "时:分:秒")

        status = ttk.Frame(container, padding=(0, 12, 0, 8))
        status.grid(row=4, column=0, columnspan=2, sticky="ew")
        status.columnconfigure(1, weight=1)
        ttk.Label(status, text="串口：").grid(row=0, column=0, sticky="w")
        self.serial_label = ttk.Label(status, textvariable=self.serial_text)
        self.serial_label.grid(row=0, column=1, sticky="w")
        ttk.Label(status, text="测量状态：").grid(row=1, column=0, sticky="w")
        self.state_label = ttk.Label(
            status, textvariable=self.state_text, font=("TkDefaultFont", 10, "bold")
        )
        self.state_label.grid(row=1, column=1, sticky="w")

        buttons = ttk.Frame(container)
        buttons.grid(row=5, column=0, columnspan=2, sticky="w", pady=(2, 12))
        ttk.Button(buttons, text="开始测量", command=self._start).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="停止测量", command=self._stop).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(buttons, text="重置", command=self._reset).pack(side="left")

        result = ttk.LabelFrame(container, text="最终结果", padding=12)
        result.grid(row=6, column=0, columnspan=2, sticky="ew")
        result.columnconfigure(0, weight=1)
        ttk.Label(
            result,
            textvariable=self.final_text,
            justify="left",
            wraplength=650,
            font=("TkDefaultFont", 11, "bold"),
        ).grid(row=0, column=0, sticky="w")

    @staticmethod
    def _metric(
        parent: ttk.LabelFrame,
        row: int,
        column: int,
        title: str,
        variable: tk.StringVar | None,
        unit: str,
        fixed_value: str | None = None,
    ) -> None:
        frame = ttk.Frame(parent, padding=8)
        frame.grid(row=row, column=column, sticky="ew")
        ttk.Label(frame, text=title).pack(anchor="w")
        if fixed_value is not None:
            ttk.Label(frame, text=fixed_value, font=("TkDefaultFont", 15, "bold")).pack(
                anchor="w"
            )
        else:
            ttk.Label(
                frame, textvariable=variable, font=("TkDefaultFont", 15, "bold")
            ).pack(anchor="w")
        ttk.Label(frame, text=unit).pack(anchor="w")

    def _start(self) -> None:
        if self.measurement.start():
            self.serial_text.set("等待有效串口数据...")
            self.serial_label.configure(foreground="#9a5a00")
            self._update_state_display()

    def _stop(self) -> None:
        if self.measurement.stop():
            snapshot = self.measurement.snapshot()
            self.velocity_text.set(self._format(snapshot.last_velocity, 4))
            self.flow_text.set(self._format(snapshot.last_flow, 2))
            self._show_final_result()
            self._update_state_display()

    def _reset(self) -> None:
        self.measurement.reset()
        self.velocity_text.set("—")
        self.flow_text.set("—")
        self.total_text.set("0.00")
        self.elapsed_text.set("00:00:00")
        self.final_text.set("停止测量后，此处显示最终结果")
        self.serial_text.set("等待串口数据...")
        self.serial_label.configure(foreground="#555555")
        self._update_state_display()

    def _poll_events(self) -> None:
        for _ in range(200):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            self._handle_event(event)
        self.root.after(100, self._poll_events)

    def _handle_event(self, event: SerialEvent) -> None:
        if event.kind == "connecting":
            self.serial_text.set(event.message)
            self.serial_label.configure(foreground="#9a5a00")
        elif event.kind == "connected":
            self.serial_text.set(event.message)
            self.serial_label.configure(foreground="#16803c")
        elif event.kind == "sample":
            if self.measurement.state not in (
                MeasurementState.RUNNING,
                MeasurementState.PAUSED,
            ):
                return
            try:
                snapshot = self.measurement.process_voltage(
                    event.voltage if event.voltage is not None else float("nan"),
                    event.timestamp,
                )
            except ValueError as exc:
                self.measurement.pause()
                self.serial_text.set(f"数据异常：{exc}")
                self.serial_label.configure(foreground="#b3261e")
                self._update_state_display()
                return
            self.velocity_text.set(self._format(snapshot.last_velocity, 4))
            self.flow_text.set(self._format(snapshot.last_flow, 2))
            self.total_text.set(f"{snapshot.total_volume:,.2f}")
            self._update_state_display()
        elif event.kind in ("timeout", "invalid", "disconnected"):
            self.serial_text.set(event.message)
            color = "#b3261e" if event.kind != "timeout" else "#9a5a00"
            self.serial_label.configure(foreground=color)
            if self.measurement.pause():
                self.velocity_text.set("—")
                self.flow_text.set("—")
            self._update_state_display()

    def _refresh_clock(self) -> None:
        seconds = int(self.measurement.effective_seconds)
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        self.elapsed_text.set(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        self.root.after(250, self._refresh_clock)

    def _update_state_display(self) -> None:
        state = self.measurement.state
        labels = {
            MeasurementState.IDLE: "空闲",
            MeasurementState.RUNNING: "运行中",
            MeasurementState.PAUSED: "暂停累计（等待有效数据）",
            MeasurementState.STOPPED: "已停止（结果已冻结）",
        }
        colors = {
            MeasurementState.IDLE: "#555555",
            MeasurementState.RUNNING: "#16803c",
            MeasurementState.PAUSED: "#b06000",
            MeasurementState.STOPPED: "#244a8f",
        }
        self.state_text.set(labels[state])
        self.state_label.configure(foreground=colors[state])

    def _show_final_result(self) -> None:
        snapshot = self.measurement.snapshot()
        self.final_text.set(
            f"最终累计径流量：{snapshot.total_volume:,.2f} m³\n"
            f"有效测量时间：{self._duration(snapshot.effective_seconds)}\n"
            f"最后有效流速：{self._format(snapshot.last_velocity, 4)} m/s\n"
            f"最后有效体积流量：{self._format(snapshot.last_flow, 2)} m³/s\n"
            f"河道横截面积：{snapshot.channel_area:,.2f} m²"
        )

    @staticmethod
    def _duration(value: float) -> str:
        seconds = int(value)
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    @staticmethod
    def _format(value: float | None, decimals: int) -> str:
        return "—" if value is None else f"{value:,.{decimals}f}"

    def _on_close(self) -> None:
        self.measurement.stop()
        self.reader.stop()
        self.root.destroy()
