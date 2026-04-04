"""Graphical user interface for iPhone Mirror OBS."""

import os
import sys


def _ensure_tcl_tk() -> None:
    """Ensure Tcl/Tk runtime can be found by standalone Python builds.

    uv-managed Python bundles _tkinter and the Tcl/Tk scripts, but the
    search path may not include them. This sets TCL_LIBRARY to the
    bundled location (which has matching versions).
    """
    if os.environ.get("TCL_LIBRARY"):
        return

    # First: check if Tcl scripts are bundled alongside the Python interpreter
    # (uv-managed Python stores them in <python_root>/lib/tcl8.6/)
    try:
        import _tkinter

        tkinter_so = _tkinter.__file__
        # _tkinter.so is at <root>/lib/python3.x/lib-dynload/_tkinter.so
        # Tcl scripts are at <root>/lib/tcl8.6/
        py_lib_dir = os.path.dirname(os.path.dirname(os.path.dirname(tkinter_so)))
        bundled = os.path.join(py_lib_dir, "tcl8.6")
        if os.path.isfile(os.path.join(bundled, "init.tcl")):
            os.environ["TCL_LIBRARY"] = bundled
            tk_path = os.path.join(py_lib_dir, "tk8.6")
            if os.path.isdir(tk_path):
                os.environ["TK_LIBRARY"] = tk_path
            return
    except ImportError:
        pass


def launch_gui() -> None:
    _ensure_tcl_tk()

    from iphone_mirror.gui.app import MirrorApp

    app = MirrorApp()
    app.mainloop()
