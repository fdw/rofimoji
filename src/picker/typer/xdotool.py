import ctypes
import time
from subprocess import run

from ..abstractionhelper import is_installed, is_wayland
from .typer import Typer


def _wait_for_enter_release(timeout: float = 0.6) -> None:
    # Synthetic keys sent while the Enter that closed the selector is still
    # held are rendered ~250ms late by the receiving application.
    try:
        x11 = ctypes.CDLL("libX11.so.6")
    except OSError:
        return
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XQueryKeymap.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    x11.XQueryKeymap.restype = ctypes.c_int
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    dpy = x11.XOpenDisplay(None)
    if not dpy:
        return
    try:
        keys = (ctypes.c_ubyte * 32)()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            x11.XQueryKeymap(dpy, keys)
            if not any((keys[k // 8] >> (k % 8)) & 1 for k in (36, 104)):
                break
            time.sleep(0.005)
    except Exception:
        pass
    finally:
        x11.XCloseDisplay(dpy)


class XDoToolTyper(Typer):
    @staticmethod
    def supported() -> bool:
        return not is_wayland() and is_installed("xdotool")

    @staticmethod
    def name() -> str:
        return "xdotool"

    def get_active_window(self) -> str:
        return run(args=["xdotool", "getactivewindow"], capture_output=True, encoding="utf-8").stdout[:-1]

    def type_characters(self, characters: str, active_window: str) -> None:
        _wait_for_enter_release()
        # There is a timing issue for some applications that do not correctly handle inputs this fast.
        # Slowing down xdotool from 12ms per keystroke to 50ms per keystroke resolves the issue.
        run(["xdotool", "windowactivate", active_window, "type", "--delay=50ms", "--clearmodifiers", characters])

    def insert_from_clipboard(self, active_window: str) -> None:
        _wait_for_enter_release()
        run(
            [
                "xdotool",
                "windowfocus",
                "--sync",
                active_window,
                "key",
                "--clearmodifiers",
                "Shift+Insert",
            ]
        )

    def type_numerical(self, codepoints: list[int], active_window: str) -> None:
        _wait_for_enter_release()
        codepoint_list = " ".join([f"U{codepoint:x}" for codepoint in codepoints])

        run(
            [
                "xdotool",
                "windowfocus",
                "--sync",
                active_window,
                "key",
                "--clearmodifiers",
                "Ctrl+Shift",
                codepoint_list,
                "sleep",
                "0.05",
            ]
        )
