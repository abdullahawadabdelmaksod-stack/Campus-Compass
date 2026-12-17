"""Tkinter-independent timed playback of a search expansion order.

The controller is deliberately separated from the UI so its cancellation rules
can be unit-tested without creating a Tk root window.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

ScheduleCallback = Callable[[int, Callable[[], None]], object]
CancelCallback = Callable[[object], None]
StepCallback = Callable[[tuple[str, ...], int, int], None]
FinishCallback = Callable[[], None]


class SearchReplay:
    """Reveal explored node identifiers one step at a time.

    Args:
        schedule: Schedules a callback after a delay in milliseconds and returns
            a cancellable token.  The application passes ``Tk.after``.
        cancel: Cancels a token returned by ``schedule``.  The application
            passes ``Tk.after_cancel``.
        step_delay_ms: Delay between revealed nodes.
    """

    def __init__(
        self,
        schedule: ScheduleCallback,
        cancel: CancelCallback,
        step_delay_ms: int = 180,
    ) -> None:
        if step_delay_ms < 0:
            raise ValueError("step_delay_ms cannot be negative")
        self._schedule = schedule
        self._cancel = cancel
        self._step_delay_ms = step_delay_ms
        self._job: object | None = None
        self._steps: tuple[str, ...] = ()
        self._index = 0
        self._on_step: StepCallback | None = None
        self._on_finish: FinishCallback | None = None
        self._active = False

    @property
    def active(self) -> bool:
        """Whether a replay is currently running."""

        return self._active

    @property
    def revealed(self) -> int:
        """Number of nodes revealed so far."""

        return self._index

    @property
    def total(self) -> int:
        """Total number of nodes in the current replay."""

        return len(self._steps)

    def start(
        self,
        explored_ids: Sequence[str],
        on_step: StepCallback,
        on_finish: FinishCallback,
    ) -> None:
        """Start a replay, cancelling any previous one.

        ``on_step`` receives ``(revealed_ids, revealed_count, total_count)``.
        ``on_finish`` runs after the final step has been displayed.
        """

        self.cancel()
        self._steps = tuple(explored_ids)
        self._index = 0
        self._on_step = on_step
        self._on_finish = on_finish
        if not self._steps:
            self._finish()
            return
        self._active = True
        self._job = self._schedule(self._step_delay_ms, self._advance)

    def cancel(self) -> None:
        """Stop the replay and clear all callback state safely."""

        job = self._job
        self._job = None
        if job is not None:
            try:
                self._cancel(job)
            except Exception:
                # A destroyed Tk root can make after_cancel fail; cancellation
                # must never propagate during shutdown.
                pass
        self._active = False
        self._steps = ()
        self._index = 0
        self._on_step = None
        self._on_finish = None

    def _advance(self) -> None:
        if not self._active:
            return
        self._job = None
        if self._index >= len(self._steps):
            self._finish()
            return

        self._index += 1
        if self._on_step is not None:
            self._on_step(self._steps[: self._index], self._index, len(self._steps))
        if not self._active:
            return

        if self._index >= len(self._steps):
            self._job = self._schedule(self._step_delay_ms, self._finish)
        else:
            self._job = self._schedule(self._step_delay_ms, self._advance)

    def _finish(self) -> None:
        self._job = None
        self._active = False
        callback = self._on_finish
        self._steps = ()
        self._index = 0
        self._on_step = None
        self._on_finish = None
        if callback is not None:
            callback()
