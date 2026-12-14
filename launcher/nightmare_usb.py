"""Read the 3537:1040 XInput interface exclusively for Nightmare on macOS."""
import ctypes as c
import logging
import time
from pathlib import Path

import pygame

log = logging.getLogger("launcher")
# Xbox report bits in SDL's controller button order, A through D-pad right.
BITS = (12, 13, 14, 15, 5, 10, 4, 6, 7, 8, 9, 0, 1, 2, 3)


class Wired:
    def __init__(self):
        self.reader = c.CDLL(str(Path(__file__).with_name("nightmare_pad.dylib")))
        self.axes = (c.c_int16 * 6)()
        self.sdl = s = c.CDLL(str(Path(pygame.__file__).parent / ".dylibs/libSDL2-2.0.0.dylib"))
        s.SDL_JoystickOpen.restype = c.c_void_p
        s.SDL_JoystickInstanceID.argtypes = [c.c_void_p]
        s.SDL_JoystickClose.argtypes = [c.c_void_p]
        s.SDL_JoystickSetVirtualButton.argtypes = [c.c_void_p, c.c_int, c.c_uint8]
        s.SDL_JoystickSetVirtualAxis.argtypes = [c.c_void_p, c.c_int, c.c_int16]
        self.handle = self.prev = self.lost = None
        self.moved = False

    def attach(self):
        s = self.sdl
        index = s.SDL_JoystickAttachVirtual(1, 6, len(BITS), 0)
        if index < 0:
            raise RuntimeError("SDL could not attach XInput adapter")
        self.handle = s.SDL_JoystickOpen(index)
        if not self.handle:
            s.SDL_JoystickDetachVirtual(index)
            raise RuntimeError("SDL could not open XInput adapter")
        self.iid = s.SDL_JoystickInstanceID(self.handle)
        log.info("Nightmare USB 3537:1040 conectado, SDL %d", self.iid)

    def detach(self):
        s = self.sdl
        for i in range(s.SDL_NumJoysticks()):
            if s.SDL_JoystickGetDeviceInstanceID(i) == self.iid:
                s.SDL_JoystickDetachVirtual(i)
                break
        s.SDL_JoystickClose(self.handle)
        self.handle = self.prev = self.lost = None
        self.moved = False
        log.info("Nightmare USB desconectado")

    def poll(self):
        buttons = self.reader.poll_pad(self.axes)
        if buttons < 0:
            if not self.handle:
                return
            self.lost = self.lost or time.monotonic()
            if time.monotonic() - self.lost > 2:
                self.detach()
                return
            self.send(0, (0, 0, 0, 0, -32768, -32768))
        else:
            self.lost = None
            if not self.handle:
                self.attach()
            self.send(buttons, tuple(self.axes))

    def send(self, buttons, axes):
        # Menus react to d-pad events only. Hysteresis prevents repeats near the threshold.
        for axis, direction, bit in ((0, -1, 2), (0, 1, 3), (1, -1, 0), (1, 1, 1)):
            threshold = 10500 if self.prev and self.prev[0] & (1 << bit) else 16000
            if axes[axis] * direction > threshold:
                buttons |= 1 << bit
        if self.prev == (buttons, axes):
            return
        if not self.moved and (buttons or max(axes[4:]) > 0 or max(map(abs, axes[2:4])) > 20000):
            self.moved = True
            log.info("Nightmare USB recebeu o primeiro comando")
        for i, bit in enumerate(BITS):
            if not self.prev or (buttons ^ self.prev[0]) & (1 << bit):
                self.sdl.SDL_JoystickSetVirtualButton(self.handle, i, (buttons >> bit) & 1)
        for i, value in enumerate(axes):
            if not self.prev or value != self.prev[1][i]:
                self.sdl.SDL_JoystickSetVirtualAxis(self.handle, i, value)
        self.prev = (buttons, axes)
