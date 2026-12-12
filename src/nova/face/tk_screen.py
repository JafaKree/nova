"""Draws the face full screen with tkinter in its own thread (Linux may need python3-tk)."""

import gc
import queue
import threading
import time
from typing import Any

from nova.face.animator import Animator
from nova.face.cards import Card
from nova.face.moods import MOODS
from nova.face.names import check_name
from nova.face.reactions import REACTIONS
from nova.face.shapes import (
    BACKGROUND,
    HEIGHT,
    WIDTH,
    Arc,
    Label,
    Oval,
    Poly,
    Shape,
    Stroke,
)

FONT = "DejaVu Sans"


def paint(canvas: Any, shapes: list[Shape], scale: float, ox: float = 0.0, oy: float = 0.0) -> None:
    """Draw one frame on a Tk canvas (or anything with the same create_* methods)."""

    def xy(points):
        return [v for x, y in points for v in (ox + x * scale, oy + y * scale)]

    canvas.delete("all")
    for s in shapes:
        if isinstance(s, Poly):
            canvas.create_polygon(xy(s.points), fill=s.fill, outline="")
        elif isinstance(s, Oval):
            canvas.create_oval(xy([s.box[:2], s.box[2:]]), fill=s.fill, outline="")
        elif isinstance(s, Stroke):
            canvas.create_line(xy(s.points), fill=s.color, width=s.width * scale, capstyle="round")
        elif isinstance(s, Arc):
            canvas.create_arc(xy([s.box[:2], s.box[2:]]), start=s.start, extent=s.extent, style="arc",
                              outline=s.color, width=s.width * scale)
        elif isinstance(s, Label):
            canvas.create_text(ox + s.x * scale, oy + s.y * scale, text=s.text, fill=s.color, anchor=s.anchor,
                               font=(FONT, -max(1, round(s.size * scale)), "bold"))


def apply_commands(inbox: queue.Queue, animator: Animator, now: float) -> bool:
    """Hand queued commands to the animator; False once a close command arrives."""
    while not inbox.empty():
        kind, value = inbox.get_nowait()
        if kind == "close":
            return False
        if kind == "mood":
            animator.set_mood(value, now)
        elif kind == "react":
            animator.react(value, now)
        else:
            animator.set_card(value)
    return True


def fit(width: int, height: int) -> tuple[float, float, float]:
    """Scale and offset that fit the 800 x 480 design into a window, centred."""
    scale = min(width / WIDTH, height / HEIGHT)
    return scale, (width - WIDTH * scale) / 2, (height - HEIGHT * scale) / 2


class TkFace:
    def __init__(self, fullscreen: bool = True, size: tuple[int, int] = (WIDTH, HEIGHT), fps: int = 30) -> None:
        self._inbox: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._run, args=(fullscreen, size, fps), daemon=True)
        self._thread.start()

    def show(self, mood: str) -> None:
        check_name(mood, MOODS)
        self._inbox.put(("mood", mood))

    def react(self, reaction: str) -> None:
        check_name(reaction, REACTIONS)
        self._inbox.put(("react", reaction))

    def card(self, card: Card | None) -> None:
        self._inbox.put(("card", card))

    def close(self) -> None:
        self._inbox.put(("close", None))
        self._thread.join(timeout=2)

    def _run(self, fullscreen: bool, size: tuple[int, int], fps: int) -> None:
        self._window(fullscreen, size, fps)
        gc.collect()  # Tk objects must be freed on the thread that made them

    def _window(self, fullscreen: bool, size: tuple[int, int], fps: int) -> None:
        import tkinter

        root = tkinter.Tk()
        root.title("face")
        root.configure(bg=BACKGROUND)
        if fullscreen:
            root.attributes("-fullscreen", True)
            root.configure(cursor="none")
        else:
            root.geometry(f"{size[0]}x{size[1]}")
        canvas = tkinter.Canvas(root, bg=BACKGROUND, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        root.bind("<Escape>", lambda _: root.destroy())
        animator = Animator(now=time.monotonic())

        def tick() -> None:
            now = time.monotonic()
            if not apply_commands(self._inbox, animator, now):
                root.destroy()
                return
            paint(canvas, animator.frame(now), *fit(canvas.winfo_width(), canvas.winfo_height()))
            root.after(1000 // fps, tick)

        tick()
        root.mainloop()
