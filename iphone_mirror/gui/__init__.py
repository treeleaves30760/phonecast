"""Graphical user interface for iPhone Mirror OBS."""


def launch_gui() -> None:
    from iphone_mirror.gui.app import MirrorApp

    app = MirrorApp()
    app.mainloop()
