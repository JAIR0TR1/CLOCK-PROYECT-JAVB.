import os
import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from datetime import datetime
import re
from ui.styles import RMTheme
from ui.analog_clock import AnalogClock
from logic.alarm_engine import AlarmManager
from logic.audio_engine import AudioEngine


class ClockApp:
    """
    Main Application Controller (Senior Level).
    Integrates all modules: Analog Face, Audio Engine, and Alarm Logic.
    UI Strings in Spanish / Logic and Code in English.
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self._configure_root()

        # Dependency Injection
        self.alarm_mgr = AlarmManager()
        self.audio_engine = AudioEngine()

        # State
        self.is_24h_format: bool = False

        # UI Setup
        self._initialize_ui()

        # Services Start
        self.alarm_mgr.start()
        self._run_main_loop()

    def _configure_root(self):
        self.root.title("RICHARD MILE JAVBUCC - EXCLUSIVE EDITION")
        self.root.geometry("500x880")
        self.root.configure(bg=RMTheme.BG_MAIN)
        self.root.resizable(False, False)

    def _initialize_ui(self):
        # Header Branding
        tk.Label(
            self.root,
            text="RICHARD MILE JAVBUCC",
            font=(RMTheme.FONT_GEORGIA, 16, "bold"),
            bg=RMTheme.BG_MAIN,
            fg=RMTheme.LIME_GREEN,
            pady=10,
        ).pack()

        # Analog Masterpiece
        self.analog_clock = AnalogClock(self.root, size=320)
        self.analog_clock.pack(pady=5)

        # Digital Precision Display
        self.digital_frame = tk.Frame(
            self.root, bg=RMTheme.BG_SUB_DIAL, highlightbackground=RMTheme.LIME_GREEN, highlightthickness=1
        )
        self.digital_frame.pack(pady=5)
        self.lbl_digital = tk.Label(
            self.digital_frame,
            text="--:--:--",
            font=(RMTheme.FONT_TECHNICAL, 24, "bold"),
            bg=RMTheme.BG_SUB_DIAL,
            fg=RMTheme.LIME_GREEN,
            padx=15,
            pady=5,
        )
        self.lbl_digital.pack()

        # Audio Control Panel
        self._setup_audio_panel()

        # Alarm Control Panel
        self._setup_alarm_panel()

        # Footer Actions
        tk.Button(
            self.root,
            text="CAMBIAR FORMATO 12h/24h",
            command=self._toggle_format,
            bg="#111111",
            fg=RMTheme.LIME_GREEN,
            font=(RMTheme.FONT_ARIAL, 7),
            relief="flat",
        ).pack(side="bottom", pady=5)

        # Alarm Stop (Floating Visibility)
        self.btn_stop_alarm = tk.Button(
            self.root,
            text="DETENER ALARMA",
            command=self._handle_alarm_stop,
            bg=RMTheme.ALARM_STOP,
            fg=RMTheme.WHITE,
            font=(RMTheme.FONT_ARIAL, 12, "bold"),
            highlightbackground=RMTheme.LIME_GREEN,
            highlightthickness=2,
        )

        self.root.bind("<space>", lambda e: self._handle_alarm_stop())

    def _setup_audio_panel(self):
        panel = tk.LabelFrame(
            self.root,
            text=" SISTEMA MUSICAL ",
            bg=RMTheme.BG_MAIN,
            fg=RMTheme.LIME_GREEN,
            font=(RMTheme.FONT_ARIAL, 8, "bold"),
            padx=10,
            pady=5,
        )
        panel.pack(pady=5, fill="x", padx=40)

        self.lbl_track_info = tk.Label(
            panel, text="Pista: ---", bg=RMTheme.BG_MAIN, fg=RMTheme.WHITE, font=(RMTheme.FONT_ARIAL, 9, "bold")
        )
        self.lbl_track_info.pack()

        self.progress_bar = ttk.Progressbar(
            panel, style="RM.Horizontal.TProgressbar", orient="horizontal", length=300, mode="determinate"
        )
        self.progress_bar.pack(pady=(10, 0))

        self.lbl_audio_timer = tk.Label(
            panel, text="00:00 / 00:00", bg=RMTheme.BG_MAIN, fg=RMTheme.LIME_GREEN, font=(RMTheme.FONT_TECHNICAL, 8)
        )
        self.lbl_audio_timer.pack(pady=(0, 5))

        btn_container = tk.Frame(panel, bg=RMTheme.BG_MAIN)
        btn_container.pack(pady=5)

        bs = {
            "bg": RMTheme.BG_BUTTON,
            "fg": RMTheme.LIME_GREEN,
            "relief": "flat",
            "width": 8,
            "font": (RMTheme.FONT_ARIAL, 7, "bold"),
        }
        tk.Button(btn_container, text="⏮ ATRÁS", command=self._audio_prev, **bs).pack(side="left", padx=3)
        self.btn_play_pause = tk.Button(btn_container, text="▶ PLAY", command=self._audio_toggle, **bs)
        self.btn_play_pause.pack(side="left", padx=3)
        tk.Button(btn_container, text="SIG ⏭", command=self._audio_next, **bs).pack(side="left", padx=3)

        tk.Button(
            panel,
            text="📁 AGREGAR CANCIÓN (WAV/MP3/MP4)",
            command=self._handle_audio_import,
            bg="#333333",
            fg=RMTheme.LIME_GREEN,
            font=(RMTheme.FONT_ARIAL, 7, "bold"),
            width=25,
        ).pack(pady=5)

        tk.Button(
            panel,
            text="🗑 ELIMINAR PISTA",
            command=self._handle_audio_delete,
            bg="#550000",
            fg=RMTheme.WHITE,
            font=(RMTheme.FONT_ARIAL, 7, "bold"),
            width=25,
        ).pack(pady=2)

    def _setup_alarm_panel(self):
        panel = tk.Frame(self.root, bg=RMTheme.BG_MAIN)
        panel.pack(pady=5)

        vcmd = (self.root.register(self._validate_alarm_entry), "%P")
        self.ent_alarm_time = tk.Entry(
            panel,
            font=(RMTheme.FONT_ARIAL, 14),
            bg=RMTheme.BG_ENTRY,
            fg=RMTheme.LIME_GREEN,
            insertbackground=RMTheme.LIME_GREEN,
            width=8,
            justify="center",
            highlightbackground=RMTheme.LIME_GREEN,
            highlightthickness=1,
            validate="key",
            validatecommand=vcmd,
        )
        self.ent_alarm_time.insert(0, "08:00:00")
        self.ent_alarm_time.pack(side="left", padx=5)

        self.cb_alarm_period = ttk.Combobox(
            panel, values=["AM", "PM"], width=4, state="readonly", font=(RMTheme.FONT_ARIAL, 10, "bold")
        )
        self.cb_alarm_period.set("AM")
        self.cb_alarm_period.pack(side="left", padx=5)

        tk.Button(
            panel,
            text="SET ALARMA",
            command=self._handle_alarm_set,
            bg=RMTheme.LIME_GREEN,
            fg=RMTheme.BG_MAIN,
            font=(RMTheme.FONT_ARIAL, 8, "bold"),
        ).pack(side="left", padx=5)

    def _validate_alarm_entry(self, p: str) -> bool:
        return True if p == "" or re.match(r"^[0-9:]*$", p) else False

    def _run_main_loop(self):
        """Infinite UI heartbeat for 10fps updates."""
        now = datetime.now()

        # Audio Sync
        self.progress_bar["value"] = self.audio_engine.playback_progress_percent
        self.lbl_audio_timer.config(text=f"{self.audio_engine.current_timestamp} / {self.audio_engine.total_timestamp}")

        track = self.audio_engine.playlist.get_current_data()
        if track:
            self.lbl_track_info.config(text=f"Reproduciendo: {track.title}")

        # Alarm UI Sync
        active_label = self.alarm_mgr.get_latest_active_alarm_label()
        self.analog_clock.update_alarm_status(self.alarm_mgr.is_currently_ringing, active_label)

        if self.alarm_mgr.is_currently_ringing:
            if not self.btn_stop_alarm.winfo_ismapped():
                self.btn_stop_alarm.pack(pady=10)
        else:
            if self.btn_stop_alarm.winfo_ismapped():
                self.btn_stop_alarm.pack_forget()

        # Digital Clock
        fmt = "%H:%M:%S" if self.is_24h_format else "%I:%M:%S %p"
        self.lbl_digital.config(text=now.strftime(fmt))

        # Render Analog Face
        self.analog_clock.render(
            now.hour, now.minute, now.second, self.audio_engine.playback_progress_percent
        )

        self.root.after(100, self._run_main_loop)

    def _audio_toggle(self):
        playing = self.audio_engine.toggle()
        self.btn_play_pause.config(text="⏸ PAUSA" if playing else "▶ PLAY")

    def _audio_next(self):
        self.audio_engine.next()
        self.btn_play_pause.config(text="⏸ PAUSA")

    def _audio_prev(self):
        self.audio_engine.prev()
        self.btn_play_pause.config(text="⏸ PAUSA")

    def _handle_audio_import(self):
        path = filedialog.askopenfilename(
            title="Seleccionar Archivo", filetypes=[("Audio/Video", "*.wav *.mp3 *.mp4")]
        )
        if path and self.audio_engine.add_track(path):
            messagebox.showinfo("Sistema", f"Añadido: {os.path.basename(path)}")

    def _handle_audio_delete(self):
        current = self.audio_engine.playlist.get_current_data()
        if not current:
            messagebox.showinfo("Sistema", "No hay pistas para eliminar.")
            return

        if messagebox.askyesno("Confirmar", f"Eliminar '{current.title}' de la lista?"):
            removed = self.audio_engine.remove_current_track()
            if removed:
                messagebox.showinfo("Sistema", f"Eliminado: {current.title}")
                # Update UI
                nxt = self.audio_engine.playlist.get_current_data()
                if nxt:
                    self.lbl_track_info.config(text=f"Pista: {nxt.title}")
                else:
                    self.lbl_track_info.config(text="Pista: ---")
                    self.lbl_audio_timer.config(text="00:00 / 00:00")
            else:
                messagebox.showerror("Error", "No se pudo eliminar la pista.")

    def _handle_alarm_set(self):
        try:
            parts = self.ent_alarm_time.get().strip().split(":")
            if len(parts) != 3:
                raise ValueError
            h, m, s = map(int, parts)
            if not (1 <= h <= 12 and 0 <= m <= 59 and 0 <= s <= 59):
                messagebox.showerror("Error", "Rangos inválidos (H:1-12, M:0-59, S:0-59)")
                return
            label = self.alarm_mgr.add_alarm(h, m, s, self.cb_alarm_period.get())
            messagebox.showinfo("Alarma", f"Programada para las {label}")
        except Exception:
            messagebox.showerror("Error", "Formato requerido: HH:MM:SS")

    def _handle_alarm_stop(self):
        self.alarm_mgr.stop_active_alarm()

    def _toggle_format(self):
        self.is_24h_format = not self.is_24h_format
