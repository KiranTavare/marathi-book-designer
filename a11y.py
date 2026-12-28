"""Names a screen reader can read, for the parts that carry none of their own.

Two controls in this program are made of several pieces, and the piece a screen
reader lands on is not the piece that has a name:

- a spin control (a number box with a pair of arrows) is a plain edit box with
  an arrow button beside it. The name set on the control as a whole is what gets
  read on the arrows; the edit box, which is where typing actually happens, has
  nothing at all.
- a notebook is a row of tabs with an empty area behind it.

So after a panel or a dialog is built, every edit box inside a spin control is
given the same name as the spin control, and the notebooks are named by hand.
"""

import wx


def _is_text_field(control) -> bool:
    if isinstance(control, wx.TextCtrl):
        return True
    return type(control).__name__ == "TextCtrl"


def name_inner_fields(window) -> None:
    """Give every spin control's edit box the name of the spin control itself.

    Safe to call on a whole window: it walks down through every child, so one
    call after a panel is built covers all the number fields in it.
    """
    try:
        children = window.GetChildren()
    except Exception:
        return
    for child in children:
        if isinstance(child, (wx.SpinCtrl, wx.SpinCtrlDouble)):
            name = ""
            try:
                name = child.GetName() or ""
            except Exception:
                name = ""
            if name:
                for inner in child.GetChildren():
                    if _is_text_field(inner) or type(inner).__name__ == "SpinButton":
                        try:
                            inner.SetName(name)
                        except Exception:
                            pass
        name_inner_fields(child)


def name_control(control, spoken_name: str) -> None:
    """Set the words a screen reader reads for a control that has no label."""
    try:
        control.SetName(spoken_name)
    except Exception:
        pass
