import math
import tkinter as tk

from ..base_view import BaseView

class WorkflowCanvas(BaseView):
    def __init__(self, parent, events):
        self.events = events
        self.canvas = tk.Canvas(parent, bg=self.COLORS["bg"], highlightthickness=0)
        self.canvas.config(scrollregion=(0, 0, 2000, 2000))

        # Canvas item ids. line_ids holds None where a line has been cut.
        self.node_ids = []
        self.text_ids = []
        self.line_ids = []
        
        self.current_zoom = 1.0
        self.is_welcome_mode = False
        self.cancel_icon_id = None
        self.cancel_bg_id = None
        self.hide_timer = None
        self.hover_tooltip = None
        self.dash_offset = 0
        
        # Pulse on the running step
        self.pulse_node_idx = -1
        self.pulse_step = 0
        self.pulse_job = None

        self._bind_events()

    def pack(self, **kwargs):
        self.canvas.pack(**kwargs)

    def grid(self, **kwargs):
        self.canvas.grid(**kwargs)

    def _bind_events(self):
        self.canvas.bind("<Button-3>", self._start_pan)
        self.canvas.bind("<B3-Motion>", self._do_pan)
        self.canvas.bind("<MouseWheel>", self._on_zoom)

    # --- Drawing ---

    def create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [
            x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1,
            x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius,
            x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2,
            x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1
        ]
        return self.canvas.create_polygon(points, **kwargs, smooth=True)

    def draw_workflow(self, steps, disabled_lines, selected_idx):
        self.canvas.delete("all")
        self.node_ids, self.text_ids, self.line_ids = [], [], []
        x = 250
        
        # Reset Pulse
        self.stop_pulse_animation()

        for i, step in enumerate(steps):
            y = 100 + (i * 120)
            
            if i < len(steps) - 1:
                if i not in disabled_lines:
                    line_id = self.canvas.create_line(x, y+35, x, y+85, arrow=tk.LAST, width=4, fill=self.COLORS["line"])
                    self.line_ids.append(line_id)
                    self.canvas.tag_bind(line_id, "<Enter>", lambda e, lid=i, item=line_id: self.show_cancel_icon(lid, item))
                    self.canvas.tag_bind(line_id, "<Leave>", lambda e: self.hide_cancel_icon_delayed())
                else:
                    self.line_ids.append(None)

            rect = self.create_rounded_rect(x-110, y-30, x+110, y+30, radius=20, fill=self.COLORS["node_pending"], outline="#333333", width=1)
            text_id = self.canvas.create_text(x, y, text=f"{i+1}. {step.get('name', '')}", font=(self.FONT, 16), width=205, justify="center", fill=self.COLORS["text"])
            
            self.canvas.tag_bind(rect, "<Button-1>", lambda e, idx=i: self.events.node_clicked.emit(idx))
            self.canvas.tag_bind(rect, "<Enter>", lambda e, idx=i: self.events.node_hover.emit(e, idx, True))
            self.canvas.tag_bind(rect, "<Leave>", lambda e, idx=i: self.events.node_hover.emit(e, idx, False))
            self.canvas.tag_bind(text_id, "<Button-1>", lambda e, idx=i: self.events.node_clicked.emit(idx))
            
            self.node_ids.append(rect)
            self.text_ids.append(text_id)

        self.current_zoom = 1.0
        self.canvas.config(scrollregion=self.canvas.bbox("all") or (0, 0, 1, 1))
        self.update_node_colors(-1, -1, selected_idx)

    def update_node_colors(self, current_idx, error_idx, start_idx):
        STATUS_COLORS = {
            "start": (self.COLORS["node_start"], "#FFFFFF"),
            "running": (self.COLORS["node_running"], "#FFFFFF"),
            "finished": (self.COLORS["node_finished"], self.COLORS["text"]),
            "pending": (self.COLORS["node_pending"], self.COLORS["text"]),
            "skipped": (self.COLORS["node_skipped"], "#666666"),
            "error": (self.COLORS["node_error"], "#3A0A12")
        }

        running_node_found = False

        for i, rect in enumerate(self.node_ids):
            bg_color, txt_color = STATUS_COLORS["pending"]

            if i == error_idx: 
                bg_color, txt_color = STATUS_COLORS["error"]
            elif i == current_idx: 
                bg_color, txt_color = STATUS_COLORS["running"]
                running_node_found = True
                if self.pulse_node_idx != i:
                    self.pulse_node_idx = i
                    self.start_pulse_animation()
            elif i < start_idx: 
                bg_color, txt_color = STATUS_COLORS["skipped"]
            elif i < current_idx and current_idx != -1: 
                bg_color, txt_color = STATUS_COLORS["finished"]
            elif i == start_idx and current_idx == -1: 
                bg_color, txt_color = STATUS_COLORS["start"]
            
            self.canvas.itemconfig(rect, fill=bg_color, outline="#8B929B", width=1)
            if i < len(self.text_ids):
                self.canvas.itemconfig(self.text_ids[i], fill=txt_color)

        if not running_node_found:
            self.stop_pulse_animation()

    # --- Pulse on the running step ---
    def start_pulse_animation(self):
        self.pulse_step = 0
        self._animate_pulse()

    def stop_pulse_animation(self):
        self.pulse_node_idx = -1
        if self.pulse_job:
            self.canvas.after_cancel(self.pulse_job)
            self.pulse_job = None

    def _animate_pulse(self):
        if self.pulse_node_idx == -1 or self.pulse_node_idx >= len(self.node_ids):
            return

        # Swing between the running colour and a lighter one
        alpha = (math.sin(self.pulse_step * 0.2) + 1) / 2 # 0 ~ 1
        
        c1 = self.COLORS["node_running"]
        c2 = "#00509E"

        new_color = self._interpolate_color(c1, c2, alpha)
        
        rect = self.node_ids[self.pulse_node_idx]
        self.canvas.itemconfig(rect, fill=new_color)

        self.pulse_step += 1
        self.pulse_job = self.canvas.after(50, self._animate_pulse)

    def _interpolate_color(self, c1, c2, alpha):
        def hex_to_rgb(h): return tuple(int(h.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
        def rgb_to_hex(r): return '#%02x%02x%02x' % tuple(int(x) for x in r)
        
        rgb1 = hex_to_rgb(c1)
        rgb2 = hex_to_rgb(c2)
        new_rgb = [rgb1[i] + (rgb2[i] - rgb1[i]) * alpha for i in range(3)]
        return rgb_to_hex(new_rgb)

    # --- Moving line into the running step ---
    def animate_lines_step(self, active_line_idx, is_animating):
        if not is_animating:
            for lid in self.line_ids:
                if lid: self.canvas.itemconfig(lid, dash=(), width=4, fill=self.COLORS["line"])
            return

        self.dash_offset = (self.dash_offset + 1) % 20
        if 0 <= active_line_idx < len(self.line_ids):
            line_id = self.line_ids[active_line_idx]
            if line_id:
                self.canvas.itemconfig(line_id, dash=(8, 4), dashoffset=self.dash_offset, fill=self.COLORS["accent"], width=4)
    
    # --- Zoom and pan ---
    def _start_pan(self, event):
        if self.is_welcome_mode: return
        self.canvas.scan_mark(event.x, event.y)

    def _do_pan(self, event):
        if self.is_welcome_mode: return
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_zoom(self, event):
        if self.is_welcome_mode: return
        zoom_factor = 1.1 if (event.num == 4 or event.delta > 0) else 0.9
        new_zoom = self.current_zoom * zoom_factor
        if not (0.5 < new_zoom < 3.0): return
        self.current_zoom = new_zoom
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        self.canvas.scale("all", x, y, zoom_factor, zoom_factor)
        for text_id in self.text_ids:  # scale() moves text but does not resize it
            self.canvas.itemconfig(text_id, font=(self.FONT, max(6, round(16 * new_zoom))), width=205 * new_zoom)
        self.canvas.config(scrollregion=self.canvas.bbox("all") or (0, 0, 1, 1))

    # --- Button that cuts a line ---
    def show_cancel_icon(self, line_idx, line_item_id):
        coords = self.canvas.coords(line_item_id)
        if len(coords) != 4: return
        x1, y1, x2, y2 = coords
        mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
        self.cancel_hide_timer()

        if self.cancel_icon_id: 
            self.canvas.delete(self.cancel_icon_id)
        if self.cancel_bg_id:
            self.canvas.delete(self.cancel_bg_id)
            
        # The box behind the icon makes it easier to click
        bg_x1, bg_y1 = mid_x +15, mid_y - 15
        bg_x2, bg_y2 = mid_x +45, mid_y + 15
        self.cancel_bg_id = self.canvas.create_rectangle(bg_x1, bg_y1, bg_x2, bg_y2, fill="#FFFFFF", outline="#FF0000", width=1)
        self.cancel_icon_id = self.canvas.create_text(mid_x +30, mid_y, text="❌", font=('Arial', 14), fill="red")
        
        for item in [self.cancel_bg_id, self.cancel_icon_id]:
            self.canvas.tag_bind(item, "<Button-1>", lambda e: self._cut_line(line_idx))
            self.canvas.tag_bind(item, "<Enter>", lambda e: self.cancel_hide_timer())
            self.canvas.tag_bind(item, "<Leave>", lambda e: self.hide_cancel_icon_delayed())

    def _cut_line(self, line_idx):
        self._perform_hide_icon()
        self.events.line_canceled.emit(line_idx)

    def hide_cancel_icon_delayed(self):
        self.cancel_hide_timer()
        self.hide_timer = self.canvas.after(300, self._perform_hide_icon)

    def cancel_hide_timer(self):
        if self.hide_timer:
            self.canvas.after_cancel(self.hide_timer)
            self.hide_timer = None

    def _perform_hide_icon(self):
        if self.cancel_icon_id:
            self.canvas.delete(self.cancel_icon_id)
            self.cancel_icon_id = None
        if self.cancel_bg_id:
            self.canvas.delete(self.cancel_bg_id)
            self.cancel_bg_id = None

    # --- Tooltip ---
    def show_tooltip(self, event, text):
        if self.hover_tooltip:
            self.hover_tooltip.destroy()
            self.hover_tooltip = None
        if text:
            x, y = event.x_root + 20, event.y_root + 10
            self.hover_tooltip = tk.Toplevel(self.canvas)
            self.hover_tooltip.wm_overrideredirect(True)
            self.hover_tooltip.wm_geometry(f"+{x}+{y}")
            tk.Label(self.hover_tooltip, text=text, bg=self.COLORS["text"], fg="#FFFFFF", padx=12, pady=8, justify="left", wraplength=420, font=(self.FONT, 14)).pack()
            
    # --- Follow the running step ---
    def center_on_node(self, node_idx):
        if node_idx < 0 or node_idx >= len(self.node_ids): return
        rect_id = self.node_ids[node_idx]
        bbox = self.canvas.bbox(rect_id)
        if not bbox: return
        
        node_cx, node_cy = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        sr = self.canvas.config("scrollregion")[4]
        if not sr: return
        sr = [float(val) for val in sr.split()]
        sr_w, sr_h = sr[2] - sr[0], sr[3] - sr[1]
        
        if sr_w == 0 or sr_h == 0: return # Avoid divide by zero

        target_left = node_cx - (w / 2)
        target_top = node_cy - (h / 2)
        
        self.canvas.xview_moveto((target_left - sr[0]) / sr_w)
        self.canvas.yview_moveto((target_top - sr[1]) / sr_h)

    # --- Welcome screen ---
    def start_welcome_animation(self, icon_img=None):
        self.stop_welcome_animation()
        self.is_welcome_mode = True
        self.canvas.delete("all")
        self.canvas.config(scrollregion=(0,0,1,1))
        
        cx, cy = 0, 0
        if icon_img:
            self.welcome_icon_id = self.canvas.create_image(cx, cy - 20, image=icon_img)
        
        self.welcome_text_id = self.canvas.create_text(
            cx, cy + 50, 
            text="Workflow Engine", 
            font=(self.FONT, 36, 'bold'), 
            fill=self.COLORS["accent"]
        )
        self.welcome_resize_bind = self.canvas.bind("<Configure>", self._on_welcome_resize)
        self.welcome_step = 0
        self._animate_welcome_step()

    def stop_welcome_animation(self):
        self.is_welcome_mode = False
        if hasattr(self, 'welcome_anim_id') and self.welcome_anim_id:
            self.canvas.after_cancel(self.welcome_anim_id)
            self.welcome_anim_id = None
        if hasattr(self, 'welcome_resize_bind'):
            self.canvas.unbind("<Configure>", self.welcome_resize_bind)
            del self.welcome_resize_bind
        self.canvas.delete("all")

    def _on_welcome_resize(self, event):
        cx, cy = event.width / 2, event.height / 2
        if hasattr(self, 'welcome_text_id'):
            self.canvas.coords(self.welcome_text_id, cx, cy + 50)
        if hasattr(self, 'welcome_icon_id'):
            self.canvas.coords(self.welcome_icon_id, cx, cy - 20)

    def _animate_welcome_step(self):
        if not self.is_welcome_mode: return
        alpha = (math.sin(self.welcome_step * 0.1) + 1) / 2
        new_color = self._interpolate_color(self.COLORS["accent"], "#6699CC", alpha)
        self.canvas.itemconfig(self.welcome_text_id, fill=new_color)
        self.welcome_step += 1
        self.welcome_anim_id = self.canvas.after(50, self._animate_welcome_step)
    
    def reset_view(self):
        self.current_zoom = 1.0
        self.canvas.config(scrollregion=(0, 0, 2000, 2000))
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.canvas.delete("all")
