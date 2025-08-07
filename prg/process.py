#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#  chmod +x ./prg/process.py
# ./prg/process.py start app
# ./prg/process.py initialize app

import os
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

app_dir = "./app"

class DataCleaner:
    def __init__(self, app_dir: str):
        self.app_dir = app_dir
        self.status_file = os.path.join(app_dir, "app_data/status.json")
        self.stop_file = os.path.join(app_dir, "app_data/stop.event")
        self.event_file = os.path.join(app_dir, "app_data/event.json")
        
        # Theo dõi trạng thái của files để phát hiện thay đổi
        self.file_states = {
            'stop_file': {'exists': False, 'mtime': 0},
            'event_file': {'exists': False, 'mtime': 0}
        }
        
        # Đọc biến môi trường
        self.vea_startup = os.getenv("VEA_STARTUP", "false").lower() == "true"
        self.vea_advance = os.getenv("VEA_ADVANCE", "true").lower() == "true"
        
        # Các thư mục cần xóa
        self.sys_log_dirs = ["/varr/log"]
        self.app_log_status_dirs = ["/mediaa/vea/data/logs"]
        self.app_log_monitor_dirs = [
            "/mediaa/vea/data/loki/chunks",
            "/mediaa/vea/data/loki/index", 
            "/mediaa/vea/data/prometheus"
        ]
        self.app_log_data_dirs = ["/mediaa/vea/data/200/debugger"]
        self.recording_dirs = [
            "/mediaa/vea/data/xltt/system/fusion/recording",
            "/mediaa/vea/data/200/recording"
        ]
        
        # Trạng thái ứng dụng
        self.pid = os.getpid()
        self.state = 0
        self.is_running = False
        
        # Template JSON cho trạng thái
        self.status_template = {
            "advanced": self.vea_advance,
            "catalog": "Công cụ",
            "control": {
                "@type": "type.googleapis.com/vea.api.sys.ext_app.VerticalLayout",
                "children": [
                    {
                        "@type": "type.googleapis.com/vea.api.sys.ext_app.GridLayout",
                        "row": [
                            {
                                "children": [
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "text": "Dữ liệu tạm hệ thống"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "id": "lbLogSysSize",
                                        "enabled": False,
                                        "text": "377 MB"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.PushButton",
                                        "enabled": False,
                                        "id": "btLogSysClear",
                                        "text": "Xóa"
                                    }
                                ]
                            },
                            {
                                "children": [
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "text": "Dữ liệu tạm sao lưu hoạt động"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "id": "lbLogAppFlowSize",
                                        "enabled": False,
                                        "text": "0 B"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.PushButton",
                                        "enabled": False,
                                        "id": "btLogAppFlowClear",
                                        "text": "Xóa"
                                    }
                                ]
                            },
                            {
                                "children": [
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "text": "Dữ liệu tạm giám sát trạng thái"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "id": "lbLogAppStatusSize",
                                        "enabled": False,
                                        "text": "0 B"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.PushButton",
                                        "enabled": False,
                                        "id": "btLogAppStatusClear",
                                        "text": "Xóa"
                                    }
                                ]
                            },
                            {
                                "children": [
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "text": "Dữ liệu tạm debug"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "id": "lbLogAppDebugSize",
                                        "text": "0 B"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.PushButton",
                                        "enabled": False,
                                        "id": "btLogAppDebugClear",
                                        "text": "Xóa"
                                    }
                                ]
                            },
                            {
                                "children": [
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "enabled": False,
                                        "text": "Dữ liệu sao lưu"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.Label",
                                        "id": "lbLogAppRecordingSize",
                                        "enabled": False,
                                        "text": "0 B"
                                    },
                                    {
                                        "@type": "type.googleapis.com/vea.api.sys.ext_app.PushButton",
                                        "enabled": False,
                                        "id": "btRecordingClear",
                                        "text": "Xóa"
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            "description": "Xóa dữ liệu sao lưu, dữ liệu tạm thời",
            "is_startup": self.vea_startup,
            "pid": self.pid,
            "state": 0,
            "title": "Xóa dữ liệu sao lưu, dữ liệu tạm thời"
        }

    def print_with_timestamp(self, message: str):
        """In thông báo với timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")

    def monitor_file_changes(self):
        """Giám sát thay đổi của các file event và stop.event."""
        files_to_monitor = {
            'stop_file': self.stop_file,
            'event_file': self.event_file
        }
        
        for key, file_path in files_to_monitor.items():
            current_exists = os.path.exists(file_path)
            current_mtime = os.path.getmtime(file_path) if current_exists else 0
            
            previous_state = self.file_states[key]
            
            # Kiểm tra nếu file được tạo
            if current_exists and not previous_state['exists']:
                self.print_with_timestamp(f"📁 File được tạo: {file_path}")
                if key == 'event_file':
                    self._print_event_content(file_path)
            
            # Kiểm tra nếu file bị xóa
            elif not current_exists and previous_state['exists']:
                self.print_with_timestamp(f"🗑️  File bị xóa: {file_path}")
            
            # Kiểm tra nếu file được ghi/chỉnh sửa
            elif current_exists and previous_state['exists'] and current_mtime != previous_state['mtime']:
                self.print_with_timestamp(f"✏️  File được ghi/chỉnh sửa: {file_path}")
                if key == 'event_file':
                    self._print_event_content(file_path)
            
            # Cập nhật trạng thái
            self.file_states[key] = {
                'exists': current_exists,
                'mtime': current_mtime
            }

    def _print_event_content(self, event_file_path: str):
        """In nội dung của file event."""
        try:
            with open(event_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'event' in data and len(data['event']) > 0:
                event = data['event'][0]
                control_id = event.get('controlId', 'N/A')
                event_type = event.get('eventType', 'N/A')
                self.print_with_timestamp(f"   🎯 Event: controlId='{control_id}', eventType='{event_type}'")
            else:
                self.print_with_timestamp(f"   📄 Event file có nội dung trống hoặc không có event")
                
        except (json.JSONDecodeError, KeyError, OSError) as e:
            self.print_with_timestamp(f"   ❌ Lỗi khi đọc event file: {e}")

    def get_directory_size(self, directories: List[str]) -> int:
        """Tính tổng kích thước của các thư mục."""
        total_size = 0
        for directory in directories:
            if os.path.isdir(directory):
                try:
                    # Sử dụng du command để tính kích thước
                    result = subprocess.run(
                        ['du', '-sb', directory], 
                        capture_output=True, 
                        text=True, 
                        check=True
                    )
                    size = int(result.stdout.split()[0])
                    total_size += size
                except (subprocess.CalledProcessError, ValueError, IndexError):
                    # Nếu du command thất bại, sử dụng cách tính khác
                    try:
                        for root, dirs, files in os.walk(directory):
                            for file in files:
                                file_path = os.path.join(root, file)
                                if os.path.exists(file_path):
                                    total_size += os.path.getsize(file_path)
                    except (OSError, IOError):
                        continue
        return total_size

    def convert_size_to_human_readable(self, size: int) -> str:
        """Chuyển đổi kích thước từ bytes sang định dạng dễ đọc."""
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size // 1024} KB"
        elif size < 1024 * 1024 * 1024:
            return f"{size // (1024 * 1024)} MB"
        else:
            return f"{size // (1024 * 1024 * 1024)} GB"

    def update_status(self):
        """Cập nhật trạng thái của ứng dụng."""
        # Cập nhật kích thước các thư mục
        sys_size = self.get_directory_size(self.sys_log_dirs)
        app_flow_size = self.get_directory_size(self.app_log_status_dirs)
        app_status_size = self.get_directory_size(self.app_log_monitor_dirs)
        app_debug_size = self.get_directory_size(self.app_log_data_dirs)
        recording_size = self.get_directory_size(self.recording_dirs)

        # Cập nhật template
        status = self.status_template.copy()
        status["pid"] = self.pid
        status["state"] = self.state
        
        # Cập nhật kích thước trong control
        grid_rows = status["control"]["children"][0]["row"]
        grid_rows[0]["children"][1]["text"] = self.convert_size_to_human_readable(sys_size)
        grid_rows[1]["children"][1]["text"] = self.convert_size_to_human_readable(app_flow_size)
        grid_rows[2]["children"][1]["text"] = self.convert_size_to_human_readable(app_status_size)
        grid_rows[3]["children"][1]["text"] = self.convert_size_to_human_readable(app_debug_size)
        grid_rows[4]["children"][1]["text"] = self.convert_size_to_human_readable(recording_size)

        # Ghi vào file
        os.makedirs(os.path.dirname(self.status_file), exist_ok=True)  # Đảm bảo thư mục cha tồn tại
        with open(self.status_file, 'w', encoding='utf-8') as f:
            json.dump(status, f, ensure_ascii=False, indent=2)

    def clear_directories(self, directories: List[str], description: str):
        """Xóa tất cả files trong các thư mục."""
        self.print_with_timestamp(f"🧹 Bắt đầu xóa: {description}")
        for directory in directories:
            if os.path.isdir(directory):
                self.print_with_timestamp(f"   📂 Đang xóa thư mục: {directory}")
                try:
                    # Xóa tất cả files trong thư mục nhưng giữ lại cấu trúc thư mục
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            file_path = os.path.join(root, file)
                            try:
                                os.remove(file_path)
                            except OSError as e:
                                self.print_with_timestamp(f"   ❌ Không thể xóa file {file_path}: {e}")
                except OSError as e:
                    self.print_with_timestamp(f"   ❌ Lỗi khi xóa thư mục {directory}: {e}")
        self.print_with_timestamp(f"✅ Hoàn thành xóa: {description}")

    def destroy_app(self):
        """Dừng ứng dụng và đặt lại trạng thái."""
        self.print_with_timestamp("🔄 Dừng ứng dụng và reset trạng thái")
        self.state = 0
        self.is_running = False
        self.update_status()

    def initialize(self):
        """Khởi tạo ứng dụng."""
        self.print_with_timestamp("🚀 Khởi tạo ứng dụng")
        os.makedirs(self.app_dir, exist_ok=True)
        self.update_status()
        with open(self.status_file, 'r', encoding='utf-8') as f:
            print(f.read())

    def start(self):
        """Bắt đầu ứng dụng."""
        self.print_with_timestamp("🎬 Bắt đầu ứng dụng")
        os.makedirs(self.app_dir, exist_ok=True)
        
        # Xóa các file event cũ
        if os.path.exists(self.stop_file):
            os.remove(self.stop_file)
            self.print_with_timestamp(f"🗑️  Xóa file stop cũ: {self.stop_file}")
        if os.path.exists(self.event_file):
            os.remove(self.event_file)
            self.print_with_timestamp(f"🗑️  Xóa file event cũ: {self.event_file}")

        # Khởi tạo trạng thái giám sát file
        self.file_states = {
            'stop_file': {'exists': False, 'mtime': 0},
            'event_file': {'exists': False, 'mtime': 0}
        }

        # Bật GUI
        self.state = 1
        self.is_running = True
        self.update_status()

        # Chờ event
        self.print_with_timestamp("👁️  Ứng dụng đã khởi động. Đang chờ sự kiện...")
        while True:
            # Giám sát thay đổi file
            self.monitor_file_changes()
            
            # Kiểm tra file stop
            if os.path.exists(self.stop_file):
                self.print_with_timestamp("🛑 Phát hiện file stop.event - Dừng ứng dụng")
                break

            # Kiểm tra file event
            if os.path.exists(self.event_file):
                try:
                    with open(self.event_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if 'event' in data and len(data['event']) > 0:
                        event = data['event'][0]
                        control_id = event.get('controlId', '')
                        event_type = event.get('eventType', '')
                        
                        if control_id == 'btLogSysClear' and event_type == 'EventType_Clicked':
                            self.clear_directories(self.sys_log_dirs, "Dữ liệu tạm hệ thống")
                        elif control_id == 'btLogAppFlowClear' and event_type == 'EventType_Clicked':
                            self.clear_directories(self.app_log_status_dirs, "Dữ liệu tạm sao lưu hoạt động")
                        elif control_id == 'btLogAppStatusClear' and event_type == 'EventType_Clicked':
                            self.clear_directories(self.app_log_monitor_dirs, "Dữ liệu tạm giám sát trạng thái")
                        elif control_id == 'btLogAppDebugClear' and event_type == 'EventType_Clicked':
                            self.clear_directories(self.app_log_data_dirs, "Dữ liệu tạm debug")
                        elif control_id == 'btRecordingClear' and event_type == 'EventType_Clicked':
                            self.clear_directories(self.recording_dirs, "Dữ liệu sao lưu")
                    
                    # Xóa file event sau khi xử lý
                    os.remove(self.event_file)
                    self.print_with_timestamp("🗑️  Xóa file event sau khi xử lý")
                    self.update_status()
                    
                except (json.JSONDecodeError, KeyError, OSError) as e:
                    self.print_with_timestamp(f"❌ Lỗi khi xử lý event: {e}")
                    if os.path.exists(self.event_file):
                        os.remove(self.event_file)
                        self.print_with_timestamp("🗑️  Xóa file event lỗi")

            time.sleep(0.2)

        self.print_with_timestamp("🏁 Kết thúc ứng dụng")
        self.destroy_app()
        time.sleep(1)


def main():
    """Hàm main để xử lý command line arguments."""
    if len(sys.argv) < 3:
        print("Sử dụng:")
        print(f"  {sys.argv[0]} initialize <app_dir>")
        print(f"  {sys.argv[0]} start <app_dir>")
        sys.exit(1)

    command = sys.argv[1]
    app_dir = sys.argv[2]

    # Đọc file .env nếu có
    env_file = f"{sys.argv[0]}.env"
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

    cleaner = DataCleaner(app_dir)

    if command == "initialize":
        cleaner.initialize()
    elif command == "start":
        try:
            cleaner.start()
        except KeyboardInterrupt:
            cleaner.print_with_timestamp("⚠️  Ứng dụng bị dừng bởi người dùng")
            cleaner.destroy_app()
    else:
        print(f"Lệnh không hợp lệ: {command}")
        print("Các lệnh hợp lệ: initialize, start")
        sys.exit(1)


if __name__ == "__main__":
    main()
