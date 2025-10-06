import os
import win32file
import win32con
import time
import threading
from pathlib import Path
from typing import List, Dict, Optional

# استيراد Tkinter
import tkinter as tk
from tkinter import scrolledtext

# --- الثوابت والوظائف المساعدة (من الكود السابق) ---

# تعريف الإجراءات المحتملة لتسهيل القراءة
ACTIONS: Dict[int, str] = {
    1: "Created",
    2: "Deleted",
    3: "Updated",
    4: "Renamed from something",
    5: "Renamed to something"
}

FILE_LIST_DIRECTORY: int = 0x0001
WATCH_FLAGS: int = (
    win32con.FILE_NOTIFY_CHANGE_FILE_NAME |
    win32con.FILE_NOTIFY_CHANGE_DIR_NAME |
    win32con.FILE_NOTIFY_CHANGE_ATTRIBUTES |
    win32con.FILE_NOTIFY_CHANGE_SIZE |
    win32con.FILE_NOTIFY_CHANGE_LAST_WRITE |
    win32con.FILE_NOTIFY_CHANGE_SECURITY
)

def get_system_noise_patterns(username: str) -> List[str]:
    """تُرجع قائمة بأنماط المسارات التي تعتبر 'ضوضاء نظام' شائعة يجب تجاهلها."""
    # (نفس منطق الحصول على أنماط التصفية من الكود المطور)
    try:
        username_up_short = Path(f"C:/Users/{username}").resolve().parts[-1].upper()
    except Exception:
        username_up_short = username.upper().split(' ')[0]

    patterns: List[str] = [
        f"C:\\Users\\{username}\\AppData\\",
        f"C:\\Users\\{username_up_short}~1\\",
        "C:\\Windows\\Prefetch\\",
        "C:\\Windows\\Temp\\",
        "C:\\$Recycle.Bin\\",
        "C:\\ProgramData\\",
        "C:\\Windows\\ServiceState\\",
        "C:\\Windows\\Logs\\",
        "C:\\Windows\\ServiceProfiles\\",
        "C:\\Windows\\System32\\",
        "C:\\Windows\\bootstat.dat",
        "C:\\Program Files\\CUAssistant\\"
    ]
    return [p.lower() for p in patterns]

def is_system_noise(path: str, noise_patterns: List[str]) -> bool:
    """تتحقق مما إذا كان المسار يطابق أيًا من أنماط ضوضاء النظام."""
    path_lower = path.lower()
    for pattern in noise_patterns:
        if path_lower.startswith(pattern):
            return True
    return False

# --- وظيفة المراقبة المعدلة للعمل في خيط منفصل ---

class FileMonitorThread(threading.Thread):
    def __init__(self, path_to_watch: str, log_callback):
        super().__init__()
        self.path_to_watch = path_to_watch
        self.log_callback = log_callback # الدالة التي ستحدث واجهة المستخدم
        self._stop_event = threading.Event() # لـ الإيقاف الآمن
        self.hDir = None

    def stop(self):
        """يطلب إيقاف الخيط ويحاول فك حظر ReadDirectoryChangesW."""
        self._stop_event.set()
        if self.hDir:
            # يجب إغلاق المقبض لفك حظر ReadDirectoryChangesW
            try:
                win32file.CloseHandle(self.hDir)
                self.hDir = None
            except Exception as e:
                self.log_callback(f"Error closing handle: {e}", "ERROR")

    def stopped(self):
        return self._stop_event.is_set()

    def run(self):
        """الدالة التي تنفذ مهمة المراقبة."""
        self.log_callback(f"Monitor started on: {self.path_to_watch}", "INFO")

        username: Optional[str] = os.environ.get('USERNAME')
        if not username:
            self.log_callback("Warning: Could not get USERNAME.", "WARNING")
            return

        noise_patterns: List[str] = get_system_noise_patterns(username)

        # فتح المقبض
        try:
            self.hDir = win32file.CreateFile(
                self.path_to_watch,
                FILE_LIST_DIRECTORY,
                win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
                None,
                win32con.OPEN_EXISTING,
                win32con.FILE_FLAG_BACKUP_SEMANTICS,
                None
            )
        except Exception as e:
            self.log_callback(f"Error opening handle: {e}. Run as Administrator.", "ERROR")
            return

        # حلقة المراقبة
        while not self.stopped():
            try:
                results = win32file.ReadDirectoryChangesW(
                    self.hDir,
                    1024 * 10,
                    True,
                    WATCH_FLAGS,
                    None,
                    None
                )

                if self.stopped(): # تحقق بعد إلغاء الحظر
                    break
                    
                for action, filename in results:
                    full_path = Path(self.path_to_watch) / filename

                    if not is_system_noise(str(full_path), noise_patterns):
                        timestamp = time.strftime('%H:%M:%S')
                        action_name = ACTIONS.get(action, "Unknown Action")
                        
                        log_message = f"[{timestamp}] {action_name.ljust(20)}: {full_path}"
                        self.log_callback(log_message, "EVENT")

            except Exception as e:
                if not self.stopped():
                    self.log_callback(f"Monitor thread error: {e}", "ERROR")
                break
            
        self.log_callback("Monitor stopped successfully.", "INFO")
        
# --- بناء الواجهة الرسومية (GUI) ---

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Real-Time File System Monitor")
        self.geometry("800x600")

        self.monitor_thread = None
        self.path_to_watch = "C:\\"

        self.create_widgets()

    def create_widgets(self):
        # 1. إطار التحكم
        control_frame = tk.Frame(self)
        control_frame.pack(pady=10, padx=10, fill='x')

        tk.Label(control_frame, text="Path:").pack(side='left', padx=(0, 5))
        
        self.path_entry = tk.Entry(control_frame, width=50)
        self.path_entry.insert(0, self.path_to_watch)
        self.path_entry.pack(side='left', padx=(0, 10), expand=True, fill='x')

        self.start_button = tk.Button(control_frame, text="Start Monitor", command=self.start_monitor, bg='green', fg='white')
        self.start_button.pack(side='left', padx=5)

        self.stop_button = tk.Button(control_frame, text="Stop Monitor", command=self.stop_monitor, state=tk.DISABLED, bg='red', fg='white')
        self.stop_button.pack(side='left', padx=5)
        
        # 2. صندوق عرض السجلات
        self.log_area = scrolledtext.ScrolledText(self, wrap=tk.WORD, state='disabled', height=30)
        self.log_area.pack(pady=10, padx=10, fill='both', expand=True)

        # تهيئة الألوان
        self.log_area.tag_config('EVENT', foreground='blue')
        self.log_area.tag_config('INFO', foreground='black')
        self.log_area.tag_config('WARNING', foreground='orange')
        self.log_area.tag_config('ERROR', foreground='red')

    def log_message(self, message: str, tag: str = "INFO"):
        """تضيف رسالة إلى صندوق السجلات بشكل آمن."""
        # يجب أن يتم التحديث في الخيط الرئيسي
        self.log_area.after(0, self._append_log, message, tag)

    def _append_log(self, message: str, tag: str):
        """وظيفة داخلية لتحديث صندوق السجلات."""
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, message + "\n", tag)
        self.log_area.see(tk.END) # التمرير إلى الأسفل
        self.log_area.config(state='disabled')

    def start_monitor(self):
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.log_message("Monitor is already running.", "WARNING")
            return

        self.path_to_watch = self.path_entry.get().strip()
        if not self.path_to_watch:
            self.log_message("Please enter a path to monitor.", "ERROR")
            return
            
        self.log_area.config(state='normal')
        self.log_area.delete('1.0', tk.END)
        self.log_area.config(state='disabled')
        
        # إنشاء وتشغيل الخيط
        self.monitor_thread = FileMonitorThread(self.path_to_watch, self.log_message)
        self.monitor_thread.daemon = True # سيتم إيقافه عند إغلاق التطبيق
        self.monitor_thread.start()

        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)

    def stop_monitor(self):
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.log_message("Stopping monitor...", "INFO")
            self.monitor_thread.stop()
            # يمكن إضافة انتظر هنا، لكن الإيقاف يتم التعامل معه داخل الخيط
            
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
        else:
            self.log_message("Monitor is not running.", "WARNING")

if __name__ == "__main__":
    app = App()
    app.mainloop()