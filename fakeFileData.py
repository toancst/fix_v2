import os
import json
import random
import string

# Cấu hình thư mục gốc
BASE_DIR = "/app"
APP_DIR = os.path.join(BASE_DIR, "app_data")

DIR_STRUCTURE = {
    "var/log": [],
    "media/vea/data/logs": [],
    "media/vea/data/loki/chunks": [],
    "media/vea/data/loki/index": [],
    "media/vea/data/prometheus": [],
    "media/vea/data/200/debugger": [],
    "media/vea/data/200/recording": [],
    "media/vea/data/xltt/system/fusion/recording": [],
    "app_data": []  # Sẽ không tạo file trong thư mục này
}

sample_status = {
    "pid": 12345,
    "state": 1,
    "title": "Xóa dữ liệu sao lưu",
    "description": "Trạng thái mô phỏng"
}

sample_event = {
    "event": [
        {
            "controlId": "btLogSysClear",
            "eventType": "EventType_Clicked"
        }
    ]
}

def random_filename(extension=".log"):
    name = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return name + extension

def random_text():
    return "Nội dung giả lập: " + ''.join(random.choices(string.ascii_letters + string.digits + ' ', k=50))

def create_dirs_and_files():
    print(f"Tạo cây thư mục trong: {BASE_DIR}")
    for rel_path in DIR_STRUCTURE.keys():
        abs_path = os.path.join(BASE_DIR, rel_path)
        os.makedirs(abs_path, exist_ok=True)
        
        # Bỏ qua việc tạo file nếu là "app_data"
        if rel_path == "app_data":
            continue
        
        num_files = random.randint(3, 4)
        for _ in range(num_files):
            ext = random.choice([".log", ".txt", ".json", ".raw", ".db", ".bin", ".event"])
            file_path = os.path.join(abs_path, random_filename(extension=ext))
            with open(file_path, 'w') as f:
                if ext == ".json":
                    json.dump(random.choice([sample_status, sample_event]), f, indent=2)
                else:
                    f.write(random_text() + "\n")
    print("✅ Hoàn tất!")

if __name__ == "__main__":
    create_dirs_and_files()
