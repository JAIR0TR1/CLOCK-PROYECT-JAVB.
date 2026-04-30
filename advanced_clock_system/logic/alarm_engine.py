# logic/alarm_engine.py
import threading
import time
import winsound
from datetime import datetime
from typing import Optional, List, Callable

class Alarm:
    """Model class representing a single alarm entry."""
    def __init__(self, target_24h_time: str, label_time: str):
        self.target_24h_time = target_24h_time
        self.label_time = label_time
        self.is_active = True


class AlarmManager:
    """
    Core engine for managing and triggering alarms.
    Handles AM/PM conversion and background monitoring.
    """
    def __init__(self):
        self.alarms: List[Alarm] = []
        self.on_trigger_callback: Optional[Callable[[str], None]] = None
        self.is_currently_ringing: bool = False
        self._stop_event = threading.Event()
        self._service_thread = threading.Thread(target=self._monitor_time, daemon=True)

    def start(self):
        """Starts the background monitoring service."""
        if not self._service_thread.is_alive():
            self._service_thread.start()

    def add_alarm(self, hour: int, minute: int, second: int, period: str) -> str:
        """
        Calculates 24h target time and adds a new alarm.
        Returns the formatted display string.
        """
        # AM/PM Logic conversion
        hour_24 = hour
        if period.upper() == "PM" and hour < 12:
            hour_24 += 12
        elif period.upper() == "AM" and hour == 12:
            hour_24 = 0
            
        target_time = f"{hour_24:02d}:{minute:02d}:{second:02d}"
        display_label = f"{hour:02d}:{minute:02d}:{second:02d} {period}"
        
        self.alarms.append(Alarm(target_time, display_label))
        return display_label

    def _monitor_time(self):
        """Infinite loop checking for alarm matches every 500ms."""
        last_checked_second = ""
        while True:
            current_time = datetime.now().strftime("%H:%M:%S")
            if current_time != last_checked_second:
                last_checked_second = current_time
                for alarm in self.alarms:
                    if alarm.is_active and alarm.target_24h_time == current_time:
                        self._trigger(alarm)
            time.sleep(0.5)

    def _trigger(self, alarm: Alarm):
        """Activates visual/audio feedback for a matched alarm."""
        alarm.is_active = False
        self.is_currently_ringing = True
        self._stop_event.clear()
        
        if self.on_trigger_callback:
            self.on_trigger_callback(alarm.label_time)
            
        # Start sound pattern in a dedicated thread
        threading.Thread(target=self._play_sound_pattern, daemon=True).start()

    def _play_sound_pattern(self):
        """Drammatic pattern: (3 short fast, 1 long, 3 short fast) x 3 cycles."""
        try:
            # Keep playing the pattern in a loop until user stops the alarm.
            while not self._stop_event.is_set():
                # Opening flurry
                for _ in range(3):
                    if self._stop_event.is_set():
                        break
                    winsound.Beep(800, 100)
                    time.sleep(0.05)

                if self._stop_event.is_set():
                    break

                # Impact beep
                winsound.Beep(1000, 500)

                if self._stop_event.is_set():
                    break

                # Closing flurry
                for _ in range(3):
                    if self._stop_event.is_set():
                        break
                    winsound.Beep(800, 100)
                    time.sleep(0.05)

                # Short pause between cycles
                time.sleep(0.5)
        except Exception:
            pass

        # When the sound loop exits (user stopped), clear ringing flag.
        self.is_currently_ringing = False

    def stop_active_alarm(self):
        """Forcefully stops the current alarm feedback."""
        # Signal the sound thread to stop and keep the state consistent.
        self._stop_event.set()
        self.is_currently_ringing = False

    def get_latest_active_alarm_label(self) -> Optional[str]:
        """Returns the label of the most recently set active alarm."""
        active_alarms = [a.label_time for a in self.alarms if a.is_active]
        return active_alarms[-1] if active_alarms else None
