# ui/main_window.py
import tkinter as tk
from tkinter import messagebox, Toplevel, filedialog, ttk
from datetime import datetime
import re
from ui.theme_config import RMStyle
from ui.clock_face import SwissClockCanvas
from logic.alarm_service import AlarmManager
from logic.music_service import MusicPlayer

class MainWindow:
    """Integrated Richard Mille inspired Timepiece with Advanced Alarm and AM/PM."""
    def __init__(self, root):
        self.root = root
        self.root.title("RM EXCLUSIVE: RICHARD MILE JAVBUCC")
        self.root.geometry("500x880")
        self.root.configure(bg=RMStyle.BG_WINDOW)
        self.root.resizable(False, False)

        self.alarm_mgr = AlarmManager()
        self.player_mgr = MusicPlayer()
        self.is_24h = False 

        self.alarm_mgr.triggered_callback = self.notify_alarm
        self.alarm_mgr.start_service()

        self.setup_gui()
        
        self.btn_stop_alarm = tk.Button(self.root, text="DETENER ALARMA", command=self.stop_alarm,
                                        bg="#8B0000", fg="white", font=("Arial", 12, "bold"),
                                        highlightbackground=RMStyle.LIME_GREEN, highlightthickness=2)
        
        self.root.bind("<space>", lambda e: self.stop_alarm())
        self.main_loop()

    def setup_gui(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("RM.Horizontal.TProgressbar", thickness=10, troughcolor="#222222", 
                        background=RMStyle.LIME_GREEN, bordercolor="#000000", lightcolor=RMStyle.LIME_GREEN, darkcolor=RMStyle.LIME_GREEN)

        tk.Label(self.root, text="RICHARD MILE JAVBUCC", font=("Georgia", 16, "bold"), 
                 bg=RMStyle.BG_WINDOW, fg=RMStyle.LIME_GREEN, pady=10).pack()

        self.clock_canvas = SwissClockCanvas(self.root, size=320)
        self.clock_canvas.pack(pady=5)

        d_frame = tk.Frame(self.root, bg=RMStyle.SUB_BG, highlightbackground=RMStyle.LIME_GREEN, highlightthickness=1)
        d_frame.pack(pady=5)
        self.lbl_digital = tk.Label(d_frame, text="--:--:--", font=("Courier", 24, "bold"), 
                                   bg=RMStyle.SUB_BG, fg=RMStyle.LIME_GREEN, padx=15, pady=5)
        self.lbl_digital.pack()

        m_box = tk.LabelFrame(self.root, text=" SISTEMA MUSICAL ", bg="#0D0D0D", 
                              fg=RMStyle.LIME_GREEN, font=("Arial", 8, "bold"), padx=10, pady=5)
        m_box.pack(pady=5, fill="x", padx=40)

        self.lbl_track = tk.Label(m_box, text="Pista: ---", bg="#0D0D0D", fg="white", font=("Arial", 9, "bold"))
        self.lbl_track.pack()
        
        self.progress = ttk.Progressbar(m_box, style="RM.Horizontal.TProgressbar", orient="horizontal", length=300, mode="determinate")
        self.progress.pack(pady=(10, 0))
        
        self.lbl_time = tk.Label(m_box, text="00:00 / 00:00", bg="#0D0D0D", fg=RMStyle.LIME_GREEN, font=("Consolas", 8))
        self.lbl_time.pack(pady=(0, 5))

        btns = tk.Frame(m_box, bg="#0D0D0D")
        btns.pack(pady=5)
        
        b_s = {"bg": "#222222", "fg": RMStyle.LIME_GREEN, "relief": "flat", "width": 8, "font": ("Arial", 7, "bold")}
        tk.Button(btns, text="⏮ PREV", command=self.prev_track, **b_s).pack(side="left", padx=3)
        self.btn_play = tk.Button(btns, text="▶ PLAY", command=self.play_pause, **b_s)
        self.btn_play.pack(side="left", padx=3)
        tk.Button(btns, text="NEXT ⏭", command=self.next_track, **b_s).pack(side="left", padx=3)

        tk.Button(m_box, text="📁 AGREGAR CANCIÓN (WAV/MP3/MP4)", command=self.browse_and_add,
                  bg="#333333", fg=RMStyle.LIME_GREEN, font=("Arial", 7, "bold"), width=25).pack(pady=5)

        a_row = tk.Frame(self.root, bg=RMStyle.BG_WINDOW)
        a_row.pack(pady=5)
        vcmd = (self.root.register(self.validate_time_input), '%P')
        self.ent_alarm = tk.Entry(a_row, font=("Arial", 14), bg="#222222", fg=RMStyle.LIME_GREEN, 
                                  insertbackground=RMStyle.LIME_GREEN, width=8, justify="center",
                                  highlightbackground=RMStyle.LIME_GREEN, highlightthickness=1,
                                  validate='key', validatecommand=vcmd)
        self.ent_alarm.insert(0, "08:00:00")
        self.ent_alarm.pack(side="left", padx=5)
        self.cb_period = ttk.Combobox(a_row, values=["AM", "PM"], width=4, state="readonly", font=("Arial", 10, "bold"))
        self.cb_period.set("AM")
        self.cb_period.pack(side="left", padx=5)
        style.map('TCombobox', fieldbackground=[('readonly','#222222')], background=[('readonly','#222222')], foreground=[('readonly', RMStyle.LIME_GREEN)])
        tk.Button(a_row, text="SET ALARMA", command=self.set_alarm, bg=RMStyle.LIME_GREEN, fg="black", font=("Arial", 8, "bold")).pack(side="left", padx=5)

        tk.Button(self.root, text="12h/24h", command=self.toggle_fmt, bg="#111111", fg=RMStyle.LIME_GREEN, font=("Arial", 7), relief="flat").pack(side="bottom", pady=5)

    def validate_time_input(self, p):
        if p == "" or re.match(r'^[0-9:]*$', p): return True
        return False

    def browse_and_add(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar Archivo de Audio/Video",
            filetypes=[("Archivos de Audio/Video", "*.wav *.mp3 *.mp4")]
        )
        if file_path:
            if self.player_mgr.add_new_track(file_path):
                messagebox.showinfo("Sistema", f"Añadido: {self.player_mgr.playlist.tail.data.title}")

    def main_loop(self):
        now = datetime.now()
        prog = self.player_mgr.playback_progress
        self.progress['value'] = prog
        self.lbl_time.config(text=f"{self.player_mgr.current_time_str} / {self.player_mgr.total_time_str}")

        # SYNC: Pass the correct display string (including AM/PM) to the canvas
        active_display_time = self.alarm_mgr.get_active_alarm_display()
        self.clock_canvas.set_alarm_state(self.alarm_mgr.is_ringing, active_display_time)
        self.clock_canvas.draw_clock(now.hour, now.minute, now.second, prog)
        
        if self.alarm_mgr.is_ringing:
            if not self.btn_stop_alarm.winfo_ismapped(): self.btn_stop_alarm.pack(pady=10)
        else:
            if self.btn_stop_alarm.winfo_ismapped(): self.btn_stop_alarm.pack_forget()

        fmt = "%H:%M:%S" if self.is_24h else "%I:%M:%S %p"
        self.lbl_digital.config(text=now.strftime(fmt))
        t = self.player_mgr.get_current()
        if t: self.lbl_track.config(text=f"Reproduciendo: {t.title}")
        self.root.after(100, self.main_loop)

    def play_pause(self):
        p = self.player_mgr.toggle_play()
        self.btn_play.config(text="⏸ PAUSE" if p else "▶ PLAY")

    def next_track(self): 
        self.player_mgr.next_track()
        self.btn_play.config(text="⏸ PAUSE")

    def prev_track(self): 
        self.player_mgr.prev_track()
        self.btn_play.config(text="⏸ PAUSE")

    def toggle_fmt(self): self.is_24h = not self.is_24h
    
    def set_alarm(self):
        try:
            val = self.ent_alarm.get().strip()
            time_parts = val.split(":")
            if len(time_parts) != 3: raise ValueError
            h, m, s = map(int, time_parts)
            if not (1 <= h <= 12 and 0 <= m <= 59 and 0 <= s <= 59):
                messagebox.showerror("Error", "Hora inválida (H:1-12, M:0-59, S:0-59)")
                return
            period = self.cb_period.get()
            display_time = self.alarm_mgr.add_alarm(str(h), str(m), str(s), period)
            messagebox.showinfo("Sistema", f"Alarma programada a las {display_time}")
        except: messagebox.showerror("Error", "Use formato HH:MM:SS con números válidos.")

    def stop_alarm(self):
        self.alarm_mgr.stop_alarm()

    def notify_alarm(self, t):
        pass
