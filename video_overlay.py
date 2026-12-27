"""Per-pixel Win32 layers for controls over the LibVLC video window."""
import ctypes as c
from ctypes import wintypes as w
from base64 import b64decode
from io import BytesIO

from catalog_metadata import Image


class BitmapInfo(c.Structure):
    _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                ("planes", w.WORD), ("bits", w.WORD), ("compression", w.DWORD),
                ("image_size", w.DWORD), ("x_density", w.LONG), ("y_density", w.LONG),
                ("colors", w.DWORD), ("important_colors", w.DWORD)]


class Blend(c.Structure):
    _fields_ = [("operation", w.BYTE), ("flags", w.BYTE),
                ("opacity", w.BYTE), ("use_alpha", w.BYTE)]


def win_function(library, name, result, *parameters):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = parameters
    return function


user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
common = c.WinDLL("comctl32", use_last_error=True)
handle = w.HANDLE
point = c.POINTER(w.POINT)
subclass_proc = c.WINFUNCTYPE(c.c_ssize_t, handle, w.UINT, c.c_size_t, c.c_ssize_t, c.c_size_t, c.c_size_t)
create_window = win_function(user, "CreateWindowExW", handle, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                             c.c_int, c.c_int, c.c_int, c.c_int, handle, handle, handle, c.c_void_p)
show_window = win_function(user, "ShowWindow", w.BOOL, handle, c.c_int)
destroy_window = win_function(user, "DestroyWindow", w.BOOL, handle)
set_pos = win_function(user, "SetWindowPos", w.BOOL, handle, handle, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT)
set_alpha = win_function(user, "SetLayeredWindowAttributes", w.BOOL, handle, w.DWORD, w.BYTE, w.DWORD)
get_cursor = win_function(user, "GetCursorPos", w.BOOL, point)
to_client = win_function(user, "ScreenToClient", w.BOOL, handle, point)
to_screen = win_function(user, "ClientToScreen", w.BOOL, handle, point)
window_at = win_function(user, "WindowFromPoint", handle, w.POINT)
root_owner = win_function(user, "GetAncestor", handle, handle, w.UINT)
key_state = win_function(user, "GetAsyncKeyState", w.SHORT, c.c_int)
load_cursor = win_function(user, "LoadCursorW", handle, handle, c.c_void_p)
set_cursor = win_function(user, "SetCursor", handle, handle)
capture_mouse = win_function(user, "SetCapture", handle, handle)
release_mouse = win_function(user, "ReleaseCapture", w.BOOL)
update_layer = win_function(user, "UpdateLayeredWindow", w.BOOL, handle, handle,
                            point, c.POINTER(w.SIZE), handle, point, w.DWORD, c.POINTER(Blend), w.DWORD)
create_dc = win_function(gdi, "CreateCompatibleDC", handle, handle)
delete_dc = win_function(gdi, "DeleteDC", w.BOOL, handle)
create_bitmap = win_function(gdi, "CreateDIBSection", handle, handle, c.POINTER(BitmapInfo),
                             w.UINT, c.POINTER(c.c_void_p), handle, w.DWORD)
select_object = win_function(gdi, "SelectObject", handle, handle, handle)
delete_object = win_function(gdi, "DeleteObject", w.BOOL, handle)
install_subclass = win_function(common, "SetWindowSubclass", w.BOOL, handle, subclass_proc, c.c_size_t, c.c_size_t)
default_subclass = win_function(common, "DefSubclassProc", c.c_ssize_t, handle, w.UINT, c.c_size_t, c.c_ssize_t)


class VideoOverlay:
    def __init__(self, owner, on_click=None, cursor_at=None, on_gesture=None):
        self.owner = owner
        self.on_click = on_click
        self.cursor_at = cursor_at or self._control_cursor
        self.on_gesture = on_gesture
        self.captured = False
        self.hit_areas = []
        self.cursors = {kind: load_cursor(None, identifier) for kind, identifier in
                        {"arrow": 32512, "hand": 32649, "move": 32646, "resize-nwse": 32642,
                         "resize-nesw": 32643, "resize-x": 32644, "resize-y": 32645}.items()}
        self.layers = {}
        self.proc = subclass_proc(self._message)
        self.input_window = None
        self.input_bounds = None

    def place_input(self, bounds):
        self.input_bounds = bounds
        if not bounds:
            self.release_input()
            if self.input_window:
                show_window(self.input_window, 0)
            return
        if not self.input_window:
            hwnd = create_window(0x08080080, "Static", None, 0x80000000,
                                 0, 0, 1, 1, self.owner, None, None, None)
            if not hwnd:
                return
            if not install_subclass(hwnd, self.proc, 1, 0) or not set_alpha(hwnd, 0, 1, 2):
                destroy_window(hwnd)
                return
            self.input_window = hwnd
        x, y, width, height = bounds
        screen = w.POINT(x, y)
        to_screen(self.owner, c.byref(screen))
        # The VLC child owns the video pixels. A nearly transparent owned window
        # receives clicks over them, below the interactive player controls.
        set_pos(self.input_window, None, screen.x, screen.y, width, height, 0x0050)
        for hwnd, _data, position in self.layers.values():
            if position is not None:
                set_pos(hwnd, None, 0, 0, 0, 0, 0x0013)

    def release_input(self):
        if self.captured:
            self.captured = False
            release_mouse()

    def pointer(self, captured=False):
        cursor = w.POINT()
        if not get_cursor(c.byref(cursor)):
            return None
        if not captured:
            target = window_at(cursor)
            if not target or root_owner(target, 3) != self.owner:
                return None
        if not to_client(self.owner, c.byref(cursor)):
            return None
        return cursor.x, cursor.y, bool(key_state(1) & 0x8000)

    def sync_cursor(self):
        pointer = self.pointer(self.captured)
        if pointer is None or self.input_bounds is None:
            return
        x, y, _pressed = pointer
        left, top, width, height = self.input_bounds
        if self.captured or left <= x < left + width and top <= y < top + height:
            set_cursor(self.cursors[self.cursor_at(x, y)])

    def _gesture_point(self, hwnd, lparam):
        # Keep press and release coordinates from the queued message, even if the cursor has moved since.
        cursor = w.POINT(c.c_short(lparam & 0xffff).value, c.c_short((lparam >> 16) & 0xffff).value)
        if to_screen(hwnd, c.byref(cursor)) and to_client(self.owner, c.byref(cursor)):
            return cursor.x, cursor.y
        return None

    def _message(self, hwnd, message, wparam, lparam, _id, _data):
        if message == 0x0084:  # WM_NCHITTEST
            return 1  # HTCLIENT
        if message == 0x0021:  # WM_MOUSEACTIVATE
            return 3  # MA_NOACTIVATE
        if message == 0x0020:  # WM_SETCURSOR
            self.sync_cursor()
            return 1
        if message == 0x0200 and not self.on_gesture:  # WM_MOUSEMOVE
            self.sync_cursor()
        if self.on_gesture and message in (0x0200, 0x0201, 0x0202, 0x0203, 0x0215):
            if message == 0x0215:  # WM_CAPTURECHANGED
                self.captured = False
                self.on_gesture("cancel", 0, 0)
            elif message in (0x0201, 0x0203):
                position = self._gesture_point(hwnd, lparam)
                if position:
                    self.captured = True
                    self.on_gesture("down", *position)
                    capture_mouse(hwnd)
            elif message == 0x0202 and self.captured:
                position = self._gesture_point(hwnd, lparam)
                if position:
                    self.on_gesture("up", *position)
                self.release_input()
            return 0
        if self.on_click and message in (0x0201, 0x0203):  # WM_LBUTTONDOWN / WM_LBUTTONDBLCLK
            pointer = self.pointer()
            if pointer:
                self.on_click(*pointer[:2])
            return 0
        return default_subclass(hwnd, message, wparam, lparam)

    def has_control_at(self, x, y):
        return any(left <= x < right and top <= y < bottom for left, top, right, bottom in self.hit_areas)

    def _control_cursor(self, x, y):
        return "hand" if self.has_control_at(x, y) else "arrow"

    def present(self, frames, hit_areas=()):
        self.hit_areas = hit_areas
        active = set()
        for index, x, y, encoded in frames:
            active.add(index)
            screen = w.POINT(x, y)
            to_screen(self.owner, c.byref(screen))
            hwnd, last, position = self.layers.get(index, (None, None, None))
            if hwnd is None:
                # An owned tool window can be placed above the video without taking focus.
                hwnd = create_window(0x08080080, "Static", None, 0x80000000,
                                     0, 0, 1, 1, self.owner, None, None, None)
                if not hwnd:
                    raise c.WinError(c.get_last_error())
                if not install_subclass(hwnd, self.proc, 1, 0):
                    destroy_window(hwnd)
                    raise c.WinError(c.get_last_error())
                self.layers[index] = (hwnd, None, None)
            if encoded != last:
                self._paint(hwnd, screen, encoded)
            elif position != (screen.x, screen.y):
                set_pos(hwnd, None, screen.x, screen.y, 0, 0, 0x0015)
            if position is None:
                show_window(hwnd, 4)  # SW_SHOWNOACTIVATE
            self.layers[index] = (hwnd, encoded, (screen.x, screen.y))
        for index in self.layers.keys() - active:
            hwnd, data, position = self.layers[index]
            if position is not None:
                show_window(hwnd, 0)
                self.layers[index] = (hwnd, data, None)
        if frames:
            self.sync_cursor()

    @staticmethod
    def _paint(hwnd, position, encoded):
        if not Image or len(encoded) > 2_000_000:
            raise ValueError("Imagem da sobreposição indisponível.")
        with Image.open(BytesIO(b64decode(encoded, validate=True))) as image:
            width, height = image.size
            if width * height > 2_400_000:
                raise ValueError("A sobreposição excede o tamanho suportado.")
            pixels = image.convert("RGBA").convert("RGBa").tobytes("raw", "BGRa")
        dc = create_dc(None)
        bitmap = previous = None
        try:
            bits = c.c_void_p()
            info = BitmapInfo(c.sizeof(BitmapInfo), width, -height, 1, 32)
            bitmap = create_bitmap(dc, c.byref(info), 0, c.byref(bits), None, 0)
            if not dc or not bitmap:
                raise c.WinError(c.get_last_error())
            c.memmove(bits, pixels, len(pixels))
            previous = select_object(dc, bitmap)
            if not update_layer(hwnd, None, c.byref(position), c.byref(w.SIZE(width, height)),
                                dc, c.byref(w.POINT()), 0, c.byref(Blend(0, 0, 255, 1)), 2):
                raise c.WinError(c.get_last_error())
        finally:
            if previous:
                select_object(dc, previous)
            if bitmap:
                delete_object(bitmap)
            if dc:
                delete_dc(dc)

    def close(self):
        for hwnd, _, _ in self.layers.values():
            destroy_window(hwnd)
        self.layers.clear()
        if self.input_window:
            destroy_window(self.input_window)
            self.input_window = None
