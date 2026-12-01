"""Application entry point."""

import tkinter as tk

from gui import MonitoringApp


def main() -> None:
    root = tk.Tk()
    MonitoringApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
