# ui/clock_face.py
import math
import tkinter as tk
from ui.theme_config import RMStyle

class SwissClockCanvas(tk.Canvas):
    """Richard Mille inspired Skeleton Clock Face with Precision Alarm and Sync."""
    def __init__(self, master, size=320, **kwargs):
        super().__init__(master, width=size, height=size + 80, bg=RMStyle.BG_WINDOW, highlightthickness=0, **kwargs)
        self.size_w = size
        self.size_h = size + 80
        self.center_x = self.size_w // 2
        self.center_y = self.size_h // 2
        self.case_w = 260
        self.case_h = 360
        self.is_alarm_animating = False
        self.anim_frame = 0
        self.expanding_circles = []
        self.alarm_text_size = 10
        self.active_alarm_time = None
        self.blink_state = False

    def _create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1, x2, y1,
                  x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius, x2, y2,
                  x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2, x1, y2,
                  x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)

    def set_alarm_state(self, is_animating, active_time=None):
        self.is_alarm_animating = is_animating
        self.active_alarm_time = active_time
        if not is_animating:
            self.expanding_circles = []
            self.alarm_text_size = 10

    def draw_clock(self, h, m, s, music_progress=0):
        self.delete("all")
        cx, cy = self.center_x, self.center_y
        cw, ch = self.case_w, self.case_h
        self.anim_frame += 1
        if self.anim_frame % 2 == 0: self.blink_state = not self.blink_state

        bg_fill = RMStyle.BG_WINDOW
        border_fill = RMStyle.CASE_OUTER
        if self.is_alarm_animating and self.blink_state:
            bg_fill = "#1a2a00"
            border_fill = RMStyle.LIME_GREEN
        self.configure(bg=bg_fill)

        # 1. OUTER CASE
        self._create_rounded_rect(cx-cw//2-4, cy-ch//2-4, cx+cw//2+4, cy+ch//2+4, radius=40, fill=border_fill)
        self._create_rounded_rect(cx-cw//2, cy-ch//2, cx+cw//2, cy+ch//2, radius=35, fill=RMStyle.CASE_TITANIUM)
        self._create_rounded_rect(cx-cw//2+6, cy-ch//2+6, cx+cw//2-6, cy+ch//2-6, radius=30, fill=RMStyle.CASE_INNER)

        # 2. SCREWS
        screw_pos = [(cx-cw//2+20, cy-ch//2+20), (cx+cw//2-20, cy-ch//2+20),
                     (cx-cw//2+20, cy+ch//2-20), (cx+cw//2-20, cy+ch//2-20),
                     (cx-cw//2+12, cy), (cx+cw//2-12, cy), (cx, cy-ch//2+12), (cx, cy+ch//2-12)]
        for sx, sy in screw_pos:
            self.create_oval(sx-5, sy-5, sx+5, sy+5, fill=RMStyle.SCREW_GRAY, outline="")
            self.create_oval(sx-2, sy-2, sx+2, sy+2, fill=RMStyle.CASE_INNER, outline="")

        # 3. INNER DIAL
        dw, dh = cw-30, ch-50
        self._create_rounded_rect(cx-dw//2, cy-dh//2, cx+dw//2, cy+dh//2, radius=25, fill=RMStyle.FACE_BLACK)
        
        # EFFECT 5: Expanding Circles
        if self.is_alarm_animating:
            if self.anim_frame % 5 == 0: self.expanding_circles.append(10)
            new_circles = []
            for r in self.expanding_circles:
                if r < 200:
                    self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=RMStyle.LIME_GREEN, width=2)
                    new_circles.append(r + 10)
            self.expanding_circles = new_circles

        # Skeleton details
        for i in range(-15, 15):
            offset = i * 20
            self.create_line(cx-dw//2, cy+offset, cx+dw//2, cy+offset-dw, fill=RMStyle.TECH_LINE, width=1)

        # Gears
        self._draw_gear(cx-50, cy-80, 30)
        self._draw_gear(cx+60, cy+70, 25)

        # 4. MARKERS & NUMBERS
        for i in range(60):
            angle = math.radians(i * 6)
            r_outer, r_inner = dw // 2 - 4, dw // 2 - 8
            if i % 5 == 0: r_inner -= 4
            color = RMStyle.GRAY_44 if i % 5 == 0 else RMStyle.GRAY_33
            x1, y1 = cx + r_inner * math.sin(angle), cy - r_inner * math.cos(angle)
            x2, y2 = cx + r_outer * math.sin(angle), cy - r_outer * math.cos(angle)
            self.create_line(x1, y1, x2, y2, fill=color, width=1)

        nums = {0: "12", 15: "3", 30: "6", 45: "9"}
        for step, val in nums.items():
            ang = math.radians(step * 6)
            nx = cx + (dw//2 - 15) * math.sin(ang)
            ny = cy - (dh//2 - 30 if step % 30 == 0 else dw//2 - 15) * math.cos(ang)
            if step == 0: ny = cy - dh//2 + 20
            if step == 30: ny = cy + dh//2 - 20
            self.create_text(nx, ny, text=val, fill=RMStyle.WHITE, font=("Courier", 11, "bold"))

        # 5. SUB-DIALS
        self._draw_subdial(cx + 60, cy, 28, "MIN", m * 6)    
        self._draw_subdial(cx, cy + 90, 28, "SEC", s * 6) 
        pwr_angle = (music_progress / 100) * 360 if music_progress > 0 else 320
        self._draw_subdial(cx - 60, cy, 28, "POW", pwr_angle)

        # 6. HANDS
        h_ang, m_ang, s_ang = (h % 12) * 30 + m * 0.5, m * 6 + s * 0.1, s * 6
        hand_color = RMStyle.LIME_GREEN
        if self.is_alarm_animating and self.blink_state: hand_color = RMStyle.WHITE
        self._draw_skeleton_hand(h_ang, 65, 10, hand_color)
        self._draw_skeleton_hand(m_ang, 100, 7, hand_color)
        rad_s = math.radians(s_ang)
        self.create_line(cx - 25 * math.sin(rad_s), cy + 25 * math.cos(rad_s), cx + 115 * math.sin(rad_s), cy - 115 * math.cos(rad_s), fill=hand_color, width=1)
        self.create_oval(cx-5, cy-5, cx+5, cy+5, fill=hand_color, outline="")

        # EFFECT 3: ALARMA Text Animation
        if self.is_alarm_animating:
            if self.alarm_text_size < 40: self.alarm_text_size += 2
            t_color = RMStyle.LIME_GREEN if self.blink_state else RMStyle.WHITE
            self.create_text(cx, cy, text="ALARMA", fill=t_color, font=("Courier", self.alarm_text_size, "bold"))

        # IMPROVED INDICATOR: Repositioned to far corner to avoid numbers
        if self.active_alarm_time:
            # Shifted higher and more to the right (ix, iy updated)
            ix, iy = cx + cw//2 - 90, cy - ch//2 + 20
            # Wider box to ensure text fits
            self.create_rectangle(ix, iy-10, ix+85, iy+10, fill="#0d0d0d", outline=RMStyle.LIME_GREEN, width=0.5)
            led_color = RMStyle.LIME_GREEN if not self.blink_state else "#1a2a00"
            self.create_oval(ix+5, iy-3, ix+11, iy+3, fill=led_color, outline="")
            # Compact technical font for precise fit
            self.create_text(ix+15, iy, text=f"ALM: {self.active_alarm_time}", fill=RMStyle.LIME_GREEN, font=("Consolas", 6, "bold"), anchor="w")

    def _draw_gear(self, gx, gy, r):
        self.create_oval(gx-r, gy-r, gx+r, gy+r, outline=RMStyle.GEAR_GRAY, width=2)
        for i in range(12):
            ang = math.radians(i * 30)
            self.create_line(gx + r * math.sin(ang), gy - r * math.cos(ang), gx + (r+3) * math.sin(ang), gy - (r+3) * math.cos(ang), fill=RMStyle.GEAR_GRAY, width=2)

    def _draw_subdial(self, scx, scy, sr, label, angle):
        self.create_oval(scx-sr, scy-sr, scx+sr, scy+sr, fill=RMStyle.SUB_BG, outline=RMStyle.LIME_GREEN, width=0.5)
        rad = math.radians(angle)
        self.create_line(scx, scy, scx + (sr-6) * math.sin(rad), scy - (sr-6) * math.cos(rad), fill=RMStyle.LIME_GREEN, width=1.2)
        self.create_text(scx, scy + sr + 8, text=label, fill=RMStyle.WHITE, font=("Arial", 6))

    def _draw_skeleton_hand(self, angle, length, width, color):
        cx, cy = self.center_x, self.center_y
        rad = math.radians(angle)
        p_tip = (cx + length * math.sin(rad), cy - length * math.cos(rad))
        p_base = (cx - 12 * math.sin(rad), cy + 12 * math.cos(rad))
        p_left = (cx + (width) * math.sin(rad - 1.57), cy - (width) * math.cos(rad - 1.57))
        p_right = (cx + (width) * math.sin(rad + 1.57), cy - (width) * math.cos(rad + 1.57))
        self.create_polygon([p_base, p_left, p_tip, p_right], fill=color, outline="black")
        h_tip = (cx + length*0.7 * math.sin(rad), cy - length*0.7 * math.cos(rad))
        h_base = (cx + 8 * math.sin(rad), cy - 8 * math.cos(rad))
        h_left = (cx + (width*0.5) * math.sin(rad - 1.57), cy - (width*0.5) * math.cos(rad - 1.57))
        h_right = (cx + (width*0.5) * math.sin(rad + 1.57), cy - (width*0.5) * math.cos(rad + 1.57))
        self.create_polygon([h_base, h_left, h_tip, h_right], fill=RMStyle.FACE_BLACK)
