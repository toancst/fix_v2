#!/usr/bin/env python3\

# ./prg/GUI.py

import os
import json
import tkinter as tk
from tkinter import ttk, scrolledtext, font
import subprocess
import time
from datetime import datetime

APP_DIR = "./app"
DATA_DIR = os.path.join(APP_DIR, "app_data")
STATUS_FILE = os.path.join(DATA_DIR, "status.json")
EVENT_FILE = os.path.join(DATA_DIR, "event.json")
STOP_FILE = os.path.join(DATA_DIR, "stop.event")
PROCESS_SCRIPT = "./prg/process.py"

CONTROL_BUTTONS = {
    "btLogSysClear": "Xóa log hệ thống",
    "btLogAppFlowClear": "Xóa log ứng dụng",
    "btLogAppStatusClear": "Xóa giám sát",
    "btLogAppDebugClear": "Xóa debug",
    "btRecordingClear": "Xóa ghi hình"
}

# Ánh xạ ID nút tới ID label trạng thái trong status.json
STATUS_LABEL_MAPPING = {
    "btLogSysClear": "lbLogSysSize",
    "btLogAppFlowClear": "lbLogAppFlowSize",
    "btLogAppStatusClear": "lbLogAppStatusSize",
    "btLogAppDebugClear": "lbLogAppDebugSize",
    "btRecordingClear": "lbLogAppRecordingSize"
}

class ModernApp:
    def __init__(self, root):
        self.root = root
        self.backend_process = None
        self.is_running = False
        
        # Trạng thái file để theo dõi thay đổi
        self.file_mtimes = {EVENT_FILE: 0, STOP_FILE: 0}

        self.setup_styles()
        self.setup_ui()
        self.log_message("GUI đã khởi tạo. Sẵn sàng để bắt đầu.", "SYS")
        self.update_loop()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_styles(self):
        """Cấu hình giao diện Dark Mode"""
        self.BG_COLOR = "#2e2e2e"
        self.FRAME_COLOR = "#3c3c3c"
        self.TEXT_COLOR = "#e0e0e0"
        self.ACCENT_COLOR = "#007acc"
        self.SUCCESS_COLOR = "#28a745"
        self.ERROR_COLOR = "#dc3545"

        self.root.configure(bg=self.BG_COLOR)
        self.default_font = font.nametofont("TkDefaultFont")
        self.default_font.configure(family="Segoe UI", size=10)

        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('.', background=self.BG_COLOR, foreground=self.TEXT_COLOR, font=self.default_font)
        style.configure('TFrame', background=self.BG_COLOR)
        style.configure('TLabel', background=self.BG_COLOR, foreground=self.TEXT_COLOR)
        style.configure('TButton', background=self.ACCENT_COLOR, foreground='white', borderwidth=0, focusthickness=0, padding=8)
        style.map('TButton', background=[('active', '#005f9e'), ('disabled', '#555555')])
        
        style.configure('TLabelframe', background=self.FRAME_COLOR, bordercolor=self.ACCENT_COLOR)
        style.configure('TLabelframe.Label', background=self.FRAME_COLOR, foreground=self.TEXT_COLOR, font=("Segoe UI", 11, "bold"))
        style.configure('Status.TLabel', background=self.BG_COLOR)

    def setup_ui(self):
        self.root.title("Trình điều khiển Xóa dữ liệu")
        self.root.geometry("850x650")

        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # --- KHU VỰC ĐIỀU KHIỂN CHÍNH ---
        top_frame = ttk.Frame(main_frame)
        top_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        top_frame.columnconfigure(1, weight=1)

        self.start_stop_button = ttk.Button(top_frame, text="▶ Bắt đầu", command=self.toggle_process)
        self.start_stop_button.grid(row=0, column=0, padx=(0, 10))

        self.status_label = ttk.Label(top_frame, text="Đã dừng", font=("Segoe UI", 12, "bold"), foreground=self.ERROR_COLOR)
        self.status_label.grid(row=0, column=1, sticky="w")

        # --- KHU VỰC CHỨC NĂNG ---
        controls_frame = ttk.LabelFrame(main_frame, text="Chức năng", padding=10)
        controls_frame.grid(row=1, column=0, sticky="ew", pady=10)
        controls_frame.columnconfigure(1, weight=1)
        self.action_widgets = {}

        for i, (cid, label) in enumerate(CONTROL_BUTTONS.items()):
            btn = ttk.Button(controls_frame, text=label, state="disabled", command=lambda c=cid, l=label: self.send_event(c, l))
            btn.grid(row=i, column=0, pady=5, sticky="ew")
            
            size_label = ttk.Label(controls_frame, text="Kích thước: -", style='Status.TLabel')
            size_label.grid(row=i, column=1, padx=10, sticky="w")
            self.action_widgets[cid] = {'button': btn, 'label': size_label}

        # --- KHU VỰC LOG ---
        log_frame = ttk.LabelFrame(main_frame, text="Nhật ký hoạt động", padding=10)
        log_frame.grid(row=2, column=0, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_widget = scrolledtext.ScrolledText(log_frame, state="disabled", wrap=tk.WORD,
                                                    bg=self.FRAME_COLOR, fg=self.TEXT_COLOR,
                                                    font=("Consolas", 10), borderwidth=0, relief="flat")
        self.log_widget.grid(row=0, column=0, sticky="nsew")
        
        # Cấu hình màu cho tag log
        self.log_widget.tag_config("SYS", foreground="#4fc3f7") # Light Blue
        self.log_widget.tag_config("CMD", foreground="#fdd835") # Yellow
        self.log_widget.tag_config("FILE", foreground="#9ccc65") # Light Green
        self.log_widget.tag_config("ERROR", foreground=self.ERROR_COLOR) # Red
        self.log_widget.tag_config("TIME", foreground="#9e9e9e") # Grey

    def log_message(self, message, tag):
        """Ghi log vào widget với timestamp và màu sắc."""
        self.log_widget.config(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_widget.insert(tk.END, f"[{timestamp}] ", "TIME")
        self.log_widget.insert(tk.END, f"[{tag}] {message}\n", tag)
        self.log_widget.config(state="disabled")
        self.log_widget.see(tk.END)

    def toggle_process(self):
        if self.is_running:
            self.stop_process()
        else:
            self.start_process()

    def start_process(self):
        self.log_message("Đang khởi chạy tiến trình backend...", "SYS")
        try:
            # Dọn dẹp các file event cũ trước khi bắt đầu
            if os.path.exists(STOP_FILE): os.remove(STOP_FILE)
            if os.path.exists(EVENT_FILE): os.remove(EVENT_FILE)
            
            # Đảm bảo thư mục tồn tại
            os.makedirs(DATA_DIR, exist_ok=True)

            self.backend_process = subprocess.Popen([PROCESS_SCRIPT, "start", APP_DIR])
            self.is_running = True
            self.update_button_state(True)
            self.log_message(f"Tiến trình backend đã bắt đầu với PID: {self.backend_process.pid}", "SYS")
        except FileNotFoundError:
            self.log_message(f"Lỗi: Không tìm thấy script '{PROCESS_SCRIPT}'.", "ERROR")
            self.is_running = False
        except Exception as e:
            self.log_message(f"Lỗi khi khởi chạy tiến trình: {e}", "ERROR")
            self.is_running = False

    def stop_process(self):
        if not self.backend_process:
            self.log_message("Không có tiến trình nào đang chạy để dừng.", "ERROR")
            self.is_running = False
            return

        self.log_message("Đang gửi tín hiệu dừng đến tiến trình backend...", "SYS")
        try:
            # Gửi tín hiệu dừng mềm
            with open(STOP_FILE, 'w') as f:
                pass
            
            # Chờ tiến trình tự kết thúc
            self.backend_process.wait(timeout=3)
            self.log_message("Tiến trình backend đã dừng một cách an toàn.", "SYS")
        except subprocess.TimeoutExpired:
            self.log_message("Tiến trình không phản hồi, buộc dừng...", "SYS")
            self.backend_process.terminate() # Gửi SIGTERM
            time.sleep(0.5)
            if self.backend_process.poll() is None:
                 self.backend_process.kill() # Gửi SIGKILL
                 self.log_message("Tiến trình đã bị buộc dừng.", "SYS")

        self.backend_process = None
        self.is_running = False
        self.update_button_state(False)

    def update_button_state(self, is_running):
        """Cập nhật trạng thái của các nút điều khiển."""
        if is_running:
            self.start_stop_button.config(text="■ Dừng")
            self.status_label.config(text="Đang chạy", foreground=self.SUCCESS_COLOR)
            state = "normal"
        else:
            self.start_stop_button.config(text="▶ Bắt đầu")
            self.status_label.config(text="Đã dừng", foreground=self.ERROR_COLOR)
            state = "disabled"
            # Reset size labels khi dừng
            for cid in self.action_widgets:
                self.action_widgets[cid]['label'].config(text="Kích thước: -")

        for cid in self.action_widgets:
            self.action_widgets[cid]['button'].config(state=state)

    def send_event(self, control_id, label):
        self.log_message(f"Gửi lệnh: '{label}'", "CMD")
        event = {"event": [{"controlId": control_id, "eventType": "EventType_Clicked"}]}
        try:
            with open(EVENT_FILE, 'w') as f:
                json.dump(event, f)
        except Exception as e:
            self.log_message(f"Lỗi khi ghi file event: {e}", "ERROR")

    def monitor_files(self):
        """Theo dõi sự thay đổi của các file event và stop"""
        for fpath in [EVENT_FILE, STOP_FILE]:
            try:
                if os.path.exists(fpath):
                    mtime = os.path.getmtime(fpath)
                    if self.file_mtimes.get(fpath) != mtime:
                        self.log_message(f"File '{os.path.basename(fpath)}' đã được tạo/cập nhật.", "FILE")
                        self.file_mtimes[fpath] = mtime
                        # Xóa event file sau khi phát hiện để tránh xử lý lặp lại
                        if fpath == EVENT_FILE and self.is_running:
                             time.sleep(0.3) # Đợi backend xử lý
                             if os.path.exists(fpath):
                                 os.remove(fpath)
                                 self.log_message(f"File '{os.path.basename(fpath)}' đã được xóa sau khi xử lý.", "FILE")
                                 self.file_mtimes[fpath] = 0
                else:
                    if self.file_mtimes.get(fpath) != 0:
                        self.log_message(f"File '{os.path.basename(fpath)}' đã bị xóa.", "FILE")
                        self.file_mtimes[fpath] = 0
            except Exception as e:
                # Bỏ qua lỗi file not found
                pass

    def update_loop(self):
        """Vòng lặp chính cập nhật UI và trạng thái."""
        # 1. Kiểm tra trạng thái tiến trình backend
        if self.is_running and self.backend_process and self.backend_process.poll() is not None:
            self.log_message("Tiến trình backend đã dừng đột ngột!", "ERROR")
            self.is_running = False
            self.backend_process = None
            self.update_button_state(False)

        # 2. Cập nhật kích thước từ status.json nếu đang chạy
        if self.is_running:
            try:
                if os.path.exists(STATUS_FILE):
                    with open(STATUS_FILE, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # Tạo map để tra cứu widget dễ dàng
                    controls_map = {
                        item['id']: item 
                        for row in data.get("control", {}).get("children", [{}])[0].get("row", [])
                        for item in row.get("children", [])
                        if 'id' in item
                    }
                    
                    for btn_id, lbl_id in STATUS_LABEL_MAPPING.items():
                        status_text = controls_map.get(lbl_id, {}).get("text", "N/A")
                        self.action_widgets[btn_id]['label'].config(text=f"Kích thước: {status_text}")
            except (json.JSONDecodeError, KeyError):
                # Bỏ qua lỗi nếu file đang được ghi hoặc chưa hoàn chỉnh
                pass
        
        # 3. Theo dõi file
        self.monitor_files()

        self.root.after(1000, self.update_loop)

    def on_closing(self):
        """Xử lý khi người dùng đóng cửa sổ."""
        if self.is_running:
            self.log_message("Cửa sổ đóng, đang dừng tiến trình backend...", "SYS")
            self.stop_process()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernApp(root)
    root.mainloop()
