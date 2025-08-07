# touch ./app/app_data/stop.event
import json
import os

app_data_dir = "./app/app_data"
os.makedirs(app_data_dir, exist_ok=True)

event_data = {
    "event": [
        {
            "controlId": "btLogSysClear", # btLogSysClear, btLogAppFlowClear, btLogAppStatusClear, btLogAppDebugClear, btRecordingClear
            "eventType": "EventType_Clicked"
        }
    ]
}

event_file_path = os.path.join(app_data_dir, "event.json")
with open(event_file_path, "w", encoding="utf-8") as f:
    json.dump(event_data, f, ensure_ascii=False, indent=2)

print(event_data)
