# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466 on Windows.
# Workflow step: 5-11 (Images). Does: captures the Houdini window with PrintWindow, including the Animate controls.
# Where it goes: exec; capture(path) (path = output image path).
# Change for a new character: nothing fixed; the window must be visible.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Captures the Houdini main window with PrintWindow (user32, flag 2): it draws the Animate controls, which the
# viewport capture does not show. The window must be visible (minimized it comes out 160x28). Use: exec; capture(path).
import hou, ctypes, ctypes.wintypes as wt
from PIL import Image


def redraw(n=3):
    from PySide6 import QtWidgets
    for _ in range(n):
        hou.ui.triggerUpdate()
        QtWidgets.QApplication.processEvents()


def capture(path=None, crop=None):
    hwnd = int(hou.qt.mainWindow().winId()); u, g = ctypes.windll.user32, ctypes.windll.gdi32
    r = wt.RECT(); u.GetWindowRect(hwnd, ctypes.byref(r)); w, h = r.right - r.left, r.bottom - r.top
    hdc = u.GetWindowDC(hwnd); mdc = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, w, h); g.SelectObject(mdc, bmp)
    u.PrintWindow(hwnd, mdc, 2)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                    ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                    ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]
    bi = BIH(); bi.biSize = ctypes.sizeof(BIH); bi.biWidth = w; bi.biHeight = -h; bi.biPlanes = 1; bi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4); g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    im = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(hwnd, hdc)
    if crop:
        im = im.crop(crop)
    if path:
        im.save(path)
    return im
