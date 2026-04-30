# logic/alarm_service.py
import threading
import time
import winsound
from datetime import datetime

class Alarm:
    def __init__(self, alarm_time, display_time):
        self.alarm_time = alarm_time # 24h format for logic
        self.display_time = display_time # AM/PM format for UI
        self.is_active = True

class AlarmManager:
    def __init__(self):
        self.alarms = []
        self.triggered_callback = None
        self.is_ringing = False
        self.stop_signal = threading.Event()

    def add_alarm(self, h, m, s, period="AM"):
        """Adds an alarm, converting AM/PM to 24h format."""
        h_val = int(h)
        m_val = int(m)
        s_val = int(s)
        
        # Display version for the indicator
        display_str = f"{h_val:02d}:{m_val:02d}:{s_val:02d} {period}"
        
        # logic version in 24h
        if period.upper() == "PM" and h_val < 12:
            h_val += 12
        elif period.upper() == "AM" and h_val == 12:
            h_val = 0
            
        logic_time = f"{h_val:02d}:{m_val:02d}:{s_val:02d}"
        self.alarms.append(Alarm(logic_time, display_str))
        return display_str

    def start_service(self):
        def loop():
            last_check = ""
            while True:
                now = datetime.now().strftime("%H:%M:%S")
                if now != last_check:
                    last_check = now
                    for alarm in self.alarms:
                        if alarm.is_active and alarm.alarm_time == now:
                            alarm.is_active = False
                            self.is_ringing = True
                            self.stop_signal.clear()
                            if self.triggered_callback:
                                self.triggered_callback(alarm.display_time)
                            threading.Thread(target=self._play_dramatic_sound, daemon=True).start()
                time.sleep(0.5)
        
        thread = threading.Thread(target=loop, daemon=True)
        thread.start()

    def _play_dramatic_sound(self):
        try:
            for _ in range(3):
                if self.stop_signal.is_set(): break
                for _ in range(3):
                    if self.stop_signal.is_set(): break
                    winsound.Beep(800, 100)
                    time.sleep(0.05)
                if not self.stop_signal.is_set(): winsound.Beep(1000, 500)
                for _ in range(3):
                    if self.stop_signal.is_set(): break
                    winsound.Beep(800, 100)
                    time.sleep(0.05)
                time.sleep(0.5)
        except: pass
        time.sleep(5) 
        if not self.stop_signal.is_set(): self.is_ringing = False

    def stop_alarm(self):
        self.stop_signal.set()
        self.is_ringing = False

    def get_active_alarm_display(self):
        active = [a.display_time for a in self.alarms if a.is_active]
        return active[-1] if active else None
