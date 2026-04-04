"""Scrolling log text area widget."""

import tkinter as tk
from tkinter import ttk

from iphone_mirror.gui.constants import LOG_MAX_LINES


class LogViewer(ttk.LabelFrame):
    """Read-only scrolling text area for log output."""

    def __init__(self, parent: tk.Widget, **kwargs: object) -> None:
        super().__init__(parent, text="Log", **kwargs)

        self._text = tk.Text(
            self,
            height=12,
            wrap="word",
            state="disabled",
            bg="#1e1e1e",
            fg="#d4d4d4",
            font=("Menlo", 11),
            relief="flat",
            borderwidth=0,
            padx=6,
            pady=4,
        )
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._text.yview)
        self._text.configure(yscrollcommand=scrollbar.set)

        self._text.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        scrollbar.pack(side="right", fill="y", pady=4, padx=(0, 4))

    def append(self, text: str) -> None:
        """Append text to the log. Thread-safe only via root.after()."""
        self._text.configure(state="normal")
        self._text.insert("end", text if text.endswith("\n") else text + "\n")

        # Trim old lines
        line_count = int(self._text.index("end-1c").split(".")[0])
        if line_count > LOG_MAX_LINES:
            self._text.delete("1.0", f"{line_count - LOG_MAX_LINES}.0")

        self._text.see("end")
        self._text.configure(state="disabled")

    def clear(self) -> None:
        self._text.configure(state="normal")
        self._text.delete("1.0", "end")
        self._text.configure(state="disabled")
