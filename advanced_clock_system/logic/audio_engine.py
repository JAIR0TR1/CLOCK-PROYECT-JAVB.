# logic/audio_engine.py
import threading
import time
import os
import ctypes
import json
from typing import Optional, List, Dict, Union
from models.linked_list import CircularDoublyLinkedList

class MusicTrack:
    """Encapsulates track metadata and data (file path or melody)."""
    def __init__(self, title: str, data: Union[str, List], is_file: bool = False):
        self.title = title
        self.data = data
        self.is_file = is_file

    def serialize(self) -> Dict:
        return {"title": self.title, "data": self.data, "is_file": self.is_file}

    @classmethod
    def deserialize(cls, d: Dict) -> 'MusicTrack':
        return cls(d["title"], d["data"], d["is_file"])


class AudioEngine:
    """
    Senior-level Audio Engine using Windows MCI (Media Control Interface).
    Ensures perfect synchronization between playback and progress data.
    """
    def __init__(self):
        self.playlist = CircularDoublyLinkedList()
        self.is_playing = False
        self.playback_progress_percent = 0.0
        self.current_timestamp = "00:00"
        self.total_timestamp = "00:00"
        self._stop_event = threading.Event()
        self._device_alias = "ENGINE_DEVICE"
        self._persistence_file = "playlist_data.json"
        
        self._initialize_playlist()
        threading.Thread(target=self._playback_controller, daemon=True).start()

    def _mci_execute(self, command: str) -> str:
        """Executes an MCI command and returns the string response."""
        buffer = ctypes.create_unicode_buffer(255)
        ctypes.windll.winmm.mciSendStringW(command, buffer, 254, 0)
        return buffer.value

    def _format_time(self, ms: int) -> str:
        """Formats milliseconds into MM:SS."""
        secs = int(ms) // 1000
        return f"{secs // 60:02d}:{secs % 60:02d}"

    def _initialize_playlist(self):
        """Loads saved tracks or creates default melody."""
        if os.path.exists(self._persistence_file):
            try:
                with open(self._persistence_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        self.playlist.append(MusicTrack.deserialize(item))
                return
            except Exception: pass
        
        # Default UCC Melody (List of Frequency, Duration)
        default_melody = [(392, 400), (440, 400), (349, 400), (261, 800)]
        self.add_track(default_melody)

    def _save_state(self):
        """Serializes current playlist to disk."""
        try:
            data = [t.serialize() for t in self.playlist.to_list()]
            with open(self._persistence_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception: pass

    def add_track(self, raw_source: Union[str, List]) -> bool:
        """Validates source and appends a new track with automatic naming."""
        is_file = False
        valid_ext = ('.mp3', '.mp4', '.wav')
        
        if isinstance(raw_source, str) and (raw_source.lower().endswith(valid_ext) or os.path.sep in raw_source):
            is_file = True
            path = raw_source.strip().replace('"', '')
            title = os.path.splitext(os.path.basename(path))[0] or f"Pista {self.playlist.size + 1}"
            track = MusicTrack(title, path, is_file=True)
        elif isinstance(raw_source, list):
            track = MusicTrack(f"Melodía {self.playlist.size + 1}", raw_source)
        else:
            return False

        self.playlist.append(track)
        self._save_state()
        return True

    def remove_current_track(self) -> bool:
        """Removes the currently selected track from the playlist.

        Stops playback if necessary and persists the updated playlist.
        Returns True if a track was removed, False otherwise.
        """
        # Stop playback to safely modify MCI device
        self._hard_stop()
        removed = False
        try:
            removed = self.playlist.remove_current()
            if removed:
                self._save_state()
        except Exception:
            removed = False
        return removed

    def _playback_controller(self):
        """High-precision monitoring loop for MCI playback."""
        while not self._stop_event.is_set():
            if self.is_playing:
                current_track = self.playlist.get_current_data()
                if not current_track:
                    self.is_playing = False
                    continue

                if current_track.is_file:
                    self._process_file_playback(current_track)
                else:
                    self._process_melody_playback(current_track)
            time.sleep(0.1)

    def _process_file_playback(self, track: MusicTrack):
        """Handles heavy file playback with strict duration sync."""
        if not os.path.exists(track.data):
            self.is_playing = False
            return

        self._mci_execute(f"close {self._device_alias}")
        self._mci_execute(f'open "{track.data}" type mpegvideo alias {self._device_alias}')
        self._mci_execute(f"set {self._device_alias} time format milliseconds")
        
        # Precision check for length (Retries for VBR/Encrypted headers)
        duration_ms = 0
        for _ in range(20):
            l_str = self._mci_execute(f"status {self._device_alias} length")
            try:
                if l_str:
                    # Attempt to parse any digits returned
                    digits = ''.join(ch for ch in l_str if ch.isdigit())
                    if digits:
                        duration_ms = int(digits)
                        if duration_ms > 0:
                            self.total_timestamp = self._format_time(duration_ms)
                            break
            except Exception:
                pass
            time.sleep(0.05)

        self._mci_execute(f"play {self._device_alias}")

        pos_ms = 0
        while self.is_playing and not self._stop_event.is_set():
            # Exit if track changed via next/prev buttons
            if self.playlist.get_current_data() != track:
                break

            pos_str = self._mci_execute(f"status {self._device_alias} position")
            try:
                if pos_str:
                    digits = ''.join(ch for ch in pos_str if ch.isdigit())
                    if digits:
                        pos_ms = int(digits)
            except Exception:
                pos_ms = 0

            # Update timestamps and progress (safe even if pos_ms==0)
            try:
                self.current_timestamp = self._format_time(pos_ms)
            except Exception:
                self.current_timestamp = "00:00"

            if duration_ms > 0:
                try:
                    self.playback_progress_percent = min(100.0, (pos_ms / duration_ms) * 100)
                except Exception:
                    self.playback_progress_percent = 0.0

            # Check for natural termination
            mode = self._mci_execute(f"status {self._device_alias} mode").lower()
            if "playing" not in mode and "paused" not in mode:
                if duration_ms > 0 and pos_ms >= duration_ms - 300:
                    self.playback_progress_percent = 100.0
                break

            time.sleep(0.05) # Precise 50ms polling

        self._mci_execute(f"close {self._device_alias}")
        # If the track finished naturally, leave is_playing False; if user skipped, caller sets the state.
        if self.playlist.get_current_data() == track and not self._stop_event.is_set():
            self.is_playing = False

    def _process_melody_playback(self, track: MusicTrack):
        """Legacy Beep playback for melodies."""
        import winsound
        total_notes = len(track.data)
        for i, (freq, dur) in enumerate(track.data):
            if not self.is_playing or self.playlist.get_current_data() != track or self._stop_event.is_set():
                break
            try:
                winsound.Beep(int(freq), int(dur))
            except: pass
            self.playback_progress_percent = ((i + 1) / total_notes) * 100
        self.is_playing = False

    def toggle(self) -> bool:
        """Toggles play/pause state."""
        self.is_playing = not self.is_playing
        if not self.is_playing:
            self._mci_execute(f"stop {self._device_alias}")
        return self.is_playing

    def next(self):
        """Skips to next track and forces start."""
        self._hard_stop()
        self.playlist.move_next()
        self.is_playing = True

    def prev(self):
        """Skips to previous track and forces start."""
        self._hard_stop()
        self.playlist.move_prev()
        self.is_playing = True

    def _hard_stop(self):
        """Cleans up device for atomic track transition."""
        self._mci_execute(f"stop {self._device_alias}")
        self._mci_execute(f"close {self._device_alias}")
        self.playback_progress_percent = 0.0
        self.current_timestamp = "00:00"
