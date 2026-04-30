# logic/music_service.py
import threading
import time
import os
import ctypes
import json
from models.linked_structures import DoublyLinkedList

class Track:
    def __init__(self, title, data, is_file=False):
        self.title = title
        self.data = data
        self.is_file = is_file

    def to_dict(self):
        return {"title": self.title, "data": self.data, "is_file": self.is_file}

    @staticmethod
    def from_dict(d):
        return Track(d["title"], d["data"], d["is_file"])

class MusicPlayer:
    def __init__(self):
        self.playlist = DoublyLinkedList()
        self.is_playing = False
        self.playback_progress = 0
        self.current_time_str = "00:00"
        self.total_time_str = "00:00"
        self.stop_signal = threading.Event()
        self.track_count = 0
        self._mci_device = "current_track"
        self.db_path = "playlist.json"
        self._load_from_disk()
        threading.Thread(target=self._audio_worker, daemon=True).start()

    def _mci_send(self, command):
        buffer = ctypes.create_unicode_buffer(255)
        ctypes.windll.winmm.mciSendStringW(command, buffer, 254, 0)
        return buffer.value

    def _format_ms(self, ms):
        try:
            total_seconds = int(ms) // 1000
            return f"{total_seconds // 60:02d}:{total_seconds % 60:02d}"
        except: return "00:00"

    def _load_from_disk(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for t_dict in data: self.playlist.append(Track.from_dict(t_dict))
                return
            except: pass
        ucc = [(392, 400), (440, 400), (349, 400), (261, 800)]
        self.add_new_track(ucc)

    def _save_to_disk(self):
        tracks = []
        if self.playlist.head:
            curr = self.playlist.head
            while curr:
                tracks.append(curr.data.to_dict())
                curr = curr.next
                if curr == self.playlist.head: break
        try:
            with open(self.db_path, "w", encoding="utf-8") as f: json.dump(tracks, f, indent=4)
        except: pass

    def add_new_track(self, raw_data):
        self.track_count += 1
        is_file = False
        valid_ext = ('.wav', '.mp3', '.mp4')
        if isinstance(raw_data, str) and (raw_data.lower().endswith(valid_ext) or os.path.sep in raw_data):
            is_file, data = True, raw_data.strip().replace('"', '')
            title = os.path.splitext(os.path.basename(data))[0]
            if not title: title = f"Archivo #{self.track_count}"
        elif isinstance(raw_data, list): is_file, data, title = False, raw_data, f"Melodía #{self.track_count}"
        else:
            try:
                data = []
                for part in raw_data.split(";"):
                    if not part.strip(): continue
                    f, d = part.split(",")
                    data.append((int(f), int(d)))
                title = f"Melodía #{self.track_count}"
            except: return False
        self.playlist.append(Track(title, data, is_file))
        self._save_to_disk()
        return True

    def _audio_worker(self):
        """Ultra-precise audio worker for strict synchronization."""
        while not self.stop_signal.is_set():
            if self.is_playing:
                track = self.get_current()
                if not track:
                    self.is_playing = False
                    continue
                
                if track.is_file:
                    if os.path.exists(track.data):
                        self._mci_send(f"close {self._mci_device}")
                        self._mci_send(f'open "{track.data}" type mpegvideo alias {self._mci_device}')
                        self._mci_send(f"set {self._mci_device} time format milliseconds")
                        
                        total_l = 0
                        for _ in range(15): # More retries for VBR files
                            l_str = self._mci_send(f"status {self._mci_device} length")
                            if l_str and l_str.isdigit() and int(l_str) > 0:
                                total_l = int(l_str)
                                self.total_time_str = self._format_ms(total_l)
                                break
                            time.sleep(0.1)
                        
                        self._mci_send(f"play {self._mci_device}")
                        
                        while self.is_playing and not self.stop_signal.is_set():
                            if self.get_current() != track: break
                            
                            p_str = self._mci_send(f"status {self._mci_device} position")
                            if p_str and p_str.isdigit():
                                p_ms = int(p_str)
                                self.current_time_str = self._format_ms(p_ms)
                                if total_l > 0:
                                    # Use float for smoother progress
                                    self.playback_progress = min(100.0, (p_ms / total_l) * 100)
                            
                            if "playing" not in self._mci_send(f"status {self._mci_device} mode").lower():
                                # Check if it just ended
                                if total_l > 0 and int(self._mci_send(f"status {self._mci_device} position") or 0) >= total_l - 500:
                                    self.playback_progress = 100.0
                                break
                            time.sleep(0.05) # High frequency polling
                        
                        self._mci_send(f"close {self._mci_device}")
                        if self.get_current() == track and not self.stop_signal.is_set():
                            self.is_playing = False
                    else: self.is_playing = False
                else:
                    total_beeps = len(track.data)
                    for i, (freq, duration) in enumerate(track.data):
                        if self.stop_signal.is_set() or not self.is_playing or self.get_current() != track: break
                        try:
                            import winsound
                            winsound.Beep(int(freq), int(duration))
                        except: pass
                        self.playback_progress = ((i + 1) / total_beeps) * 100
                    self.is_playing = False
            time.sleep(0.1)

    def toggle_play(self):
        self.is_playing = not self.is_playing
        if not self.is_playing: self._mci_send(f"stop {self._mci_device}")
        return self.is_playing

    def next_track(self):
        self._stop_mci_only()
        self.playlist.get_next()
        self.is_playing = True
        return self.get_current()

    def prev_track(self):
        self._stop_mci_only()
        self.playlist.get_prev()
        self.is_playing = True
        return self.get_current()

    def _stop_mci_only(self):
        self._mci_send(f"stop {self._mci_device}")
        self._mci_send(f"close {self._mci_device}")
        self.playback_progress = 0
        self.current_time_str = "00:00"

    def get_current(self):
        return self.playlist.current.data if self.playlist.current else None
