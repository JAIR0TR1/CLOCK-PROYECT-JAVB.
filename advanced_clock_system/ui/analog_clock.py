# ui/analog_clock.py
import math
import tkinter as tk
from typing import Optional
from ui.styles import RMTheme

class AnalogClock(tk.Canvas):
    """
    High-fidelity Richard Mille Analog Clock Face.
    Handles all procedural drawing for the skeleton mechanism and animations.
    """
    def __init__(self, master, size: int = 320, **kwargs):
        super().__init__(master, width=size, height=size + 80, bg=RMTheme.BG_MAIN, highlightthickness=0, **kwargs)
        self.size_w = size
        self.size_h = size + 80
        self.center_x = self.size_w // 2
        self.center_y = self.size_h // 2
        self.case_w = 260
        self.case_h = 360
        
        # Internal Animation State
        self.is_alarm_active: bool = False
        self.anim_step: int = 0
        self.ripples = []
        self.alarm_font_size: int = 10
        self.current_alarm_label: Optional[str] = None
        self.pulse_state: bool = False

    def _draw_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        """Helper to draw smooth rounded corners using polygons."""
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1, x2, y1,
                  x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius, x2, y2,
                  x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2, x1, y2,
                  x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)

    def update_alarm_status(self, is_ringing: bool, label: Optional[str] = None):
        """Updates the visual state of the alarm."""
        self.is_alarm_active = is_ringing
        self.current_alarm_label = label
        if not is_ringing:
            self.ripples = []
            self.alarm_font_size = 10

    def render(self, h: int, m: int, s: int, music_prog: float = 0.0):
        """Main rendering pipeline called every frame."""
        self.delete("all")
        cx, cy = self.center_x, self.center_y
        cw, ch = self.case_w, self.case_h
        self.anim_step += 1
        
        if self.anim_step % 3 == 0:
            self.pulse_state = not self.pulse_state

        # Flash Effect
        bg_color = RMTheme.BG_MAIN
        outer_color = RMTheme.GRAY_LIGHT
        if self.is_alarm_active and self.pulse_state:
            bg_color = RMTheme.ALARM_FLASH
            outer_color = RMTheme.LIME_GREEN
        self.configure(bg=bg_color)

        # 1. CASE CONSTRUCTION
        self._draw_rounded_rect(cx-cw//2-4, cy-ch//2-4, cx+cw//2+4, cy+ch//2+4, radius=40, fill=outer_color)
        self._draw_rounded_rect(cx-cw//2, cy-ch//2, cx+cw//2, cy+ch//2, radius=35, fill=RMTheme.BG_CASE)
        self._draw_rounded_rect(cx-cw//2+6, cy-ch//2+6, cx+cw//2-6, cy+ch//2-6, radius=30, fill=RMTheme.GRAY_DARK)

        # 2. BEZEL SCREWS
        screw_coords = [(cx-cw//2+20, cy-ch//2+20), (cx+cw//2-20, cy-ch//2+20),
                        (cx-cw//2+20, cy+ch//2-20), (cx+cw//2-20, cy+ch//2-20),
                        (cx-cw//2+12, cy), (cx+cw//2-12, cy), (cx, cy-ch//2+12), (cx, cy+ch//2-12)]
        for sx, sy in screw_coords:
            self.create_oval(sx-5, sy-5, sx+5, sy+5, fill=RMTheme.GRAY_SCREW, outline="")
            self.create_oval(sx-2, sy-2, sx+2, sy+2, fill=RMTheme.GRAY_DARK, outline="")

        # 3. INNER SKELETON DIAL
        dw, dh = cw-30, ch-50
        self._draw_rounded_rect(cx-dw//2, cy-dh//2, cx+dw//2, cy+dh//2, radius=25, fill="#050505")
        
        # Audio Waves (Expanding Ripples)
        if self.is_alarm_active:
            if self.anim_step % 6 == 0: self.ripples.append(10)
            new_ripples = []
            for r in self.ripples:
                if r < 180:
                    self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=RMTheme.LIME_GREEN, width=1)
                    new_ripples.append(r + 8)
            self.ripples = new_ripples

        # Gears & Technical Pattern
        for i in range(-15, 15):
            off = i * 22
            self.create_line(cx-dw//2, cy+off, cx+dw//2, cy+off-dw, fill=RMTheme.GRAY_TECH, width=1)
        
        self._draw_component_gear(cx-50, cy-80, 30)
        self._draw_component_gear(cx+60, cy+70, 25)

        # 4. MARKERS
        for i in range(60):
            rad = math.radians(i * 6)
            rout, rinn = dw//2-4, dw//2-12
            if i % 5 == 0: rinn -= 4
            color = RMTheme.GRAY_LIGHT if i % 5 == 0 else RMTheme.GRAY_MEDIUM
            self.create_line(cx+rinn*math.sin(rad), cy-rinn*math.cos(rad), cx+rout*math.sin(rad), cy-rout*math.cos(rad), fill=color, width=1)

        # Tech Numerals
        points = {0: "12", 15: "3", 30: "6", 45: "9"}
        for deg, val in points.items():
            ang = math.radians(deg * 6)
            nx, ny = cx+(dw//2-18)*math.sin(ang), cy-(dh//2-30 if deg%30==0 else dw//2-18)*math.cos(ang)
            if deg == 0: ny = cy-dh//2+22
            if deg == 30: ny = cy+dh//2-22
            self.create_text(nx, ny, text=val, fill=RMTheme.WHITE, font=(RMTheme.FONT_TECHNICAL, 11, "bold"))

        # 5. SUB-DIALS
        self._draw_sub_mechanism(cx+60, cy, 28, "MIN", m*6)
        self._draw_sub_mechanism(cx, cy+90, 28, "SEC", s*6)
        pwr = (music_prog / 100) * 360 if music_prog > 0 else 330
        self._draw_sub_mechanism(cx-60, cy, 28, "POW", pwr)

        # 6. HANDS
        hand_c = RMTheme.LIME_GREEN if not (self.is_alarm_active and self.pulse_state) else RMTheme.WHITE
        self._draw_diamond_hand((h%12)*30+m*0.5, 65, 10, hand_c)
        self._draw_diamond_hand(m*6+s*0.1, 100, 7, hand_c)
        
        # Second needle
        rs = math.radians(s*6)
        self.create_line(cx-25*math.sin(rs), cy+25*math.cos(rs), cx+115*math.sin(rs), cy-115*math.cos(rs), fill=hand_c, width=1)
        self.create_oval(cx-5, cy-5, cx+5, cy+5, fill=hand_c, outline="")

        # Alarm Text Overlay
        if self.is_alarm_active:
            if self.alarm_font_size < 42: self.alarm_font_size += 2
            tc = RMTheme.LIME_GREEN if self.pulse_state else RMTheme.WHITE
            self.create_text(cx, cy, text="ALARMA", fill=tc, font=(RMTheme.FONT_TECHNICAL, self.alarm_font_size, "bold"))

        # 7. PRECISION ALARM INDICATOR BOX (Strictly Integrated)
        if self.current_alarm_label:
            # Shifted to exact top-right integrated position
            ix, iy = cx + cw//2 - 95, cy - ch//2 + 15
            # Box
            self.create_rectangle(ix, iy-10, ix+90, iy+12, fill=RMTheme.BG_SUB_DIAL, outline=RMTheme.LIME_GREEN, width=0.5)
            # LED
            lc = RMTheme.LIME_GREEN if not self.pulse_state else RMTheme.GRAY_TECH
            self.create_oval(ix+5, iy-2, ix+11, iy+4, fill=lc, outline="")
            # Text
            self.create_text(ix+16, iy+1, text=f"ALM: {self.current_alarm_label}", fill=RMTheme.LIME_GREEN, 
                             font=(RMTheme.FONT_TECHNICAL, 7, "bold"), anchor="w")

    def _draw_component_gear(self, x, y, r):
        self.create_oval(x-r, y-r, x+r, y+r, outline=RMTheme.GRAY_GEAR, width=2)
        for i in range(12):
            a = math.radians(i * 30)
            self.create_line(x+r*math.sin(a), y-r*math.cos(a), x+(r+3)*math.sin(a), y-(r+3)*math.cos(a), fill=RMTheme.GRAY_GEAR, width=2)

    def _draw_sub_mechanism(self, x, y, r, lbl, ang):
        self.create_oval(x-r, y-r, x+r, y+r, fill=RMTheme.BG_SUB_DIAL, outline=RMTheme.LIME_GREEN, width=0.5)
        ra = math.radians(ang)
        self.create_line(x, y, x+(r-6)*math.sin(ra), y-(r-6)*math.cos(ra), fill=RMTheme.LIME_GREEN, width=1.5)
        self.create_text(x, y+r+8, text=lbl, fill=RMTheme.WHITE, font=(RMTheme.FONT_ARIAL, 6))

    def _draw_diamond_hand(self, angle, length, width, color):
        cx, cy = self.center_x, self.center_y
        rad = math.radians(angle)
        # Main Polygon
        p_tip = (cx + length * math.sin(rad), cy - length * math.cos(rad))
        p_base = (cx - 12 * math.sin(rad), cy + 12 * math.cos(rad))
        p_l = (cx + width * math.sin(rad - 1.57), cy - width * math.cos(rad - 1.57))
        p_r = (cx + width * math.sin(rad + 1.57), cy - width * math.cos(rad + 1.57))
        self.create_polygon([p_base, p_l, p_tip, p_r], fill=color, outline="black")
        # Hollow inner
        h_tip = (cx + length*0.7 * math.sin(rad), cy - length*0.7 * math.cos(rad))
        h_base = (cx + 8 * math.sin(rad), cy - 8 * math.cos(rad))
        h_l = (cx + width*0.5 * math.sin(rad - 1.57), cy - width*0.5 * math.cos(rad - 1.57))
        h_r = (cx + width*0.5 * math.sin(rad + 1.57), cy - width*0.5 * math.cos(rad + 1.57))
        self.create_polygon([h_base, h_l, h_tip, h_r], fill="#050505")
