"""Non-blocking audio feedback for cheat toggles and errors."""

from __future__ import annotations

import threading
import winsound


class SoundFeedback:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def play_enable(self) -> None:
        if self.enabled:
            threading.Thread(target=self._beep_seq, args=([(660, 65), (880, 85)],), daemon=True).start()

    def play_disable(self) -> None:
        if self.enabled:
            threading.Thread(target=self._beep_seq, args=([(520, 65), (360, 85)],), daemon=True).start()

    def play_error(self) -> None:
        if self.enabled:
            threading.Thread(target=self._beep_seq, args=([(240, 140)],), daemon=True).start()

    @staticmethod
    def _beep_seq(tones: list[tuple[int, int]]) -> None:
        for freq, dur in tones:
            try:
                winsound.Beep(freq, dur)
            except RuntimeError:
                pass
