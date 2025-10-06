import os
import win32file
import win32con

def RealTime():
    # الحصول على اسم المستخدم الحالي (للتصفية)
    username = os.environ.get('USERNAME')
    # الحصول على اسم المستخدم مع تحويله لأحرف كبيرة وتقسيمه (للتصفية لاسم المستخدم المختصر)
    usernameUp = os.environ.get('USERNAME').upper().split(' ')

    # تعريف الإجراءات المحتملة لتسهيل القراءة
    ACTIONS = {
        1: "Created",
        2: "Deleted",
        3: "Updated",
        4: "Renamed from something",
        5: "Renamed to something"
    }

    # متغيرات لفتح مقبض المجلد
    FILE_LIST_DIRECTORY = 0x0001
    path_to_watch = "C:\\"

    # فتح مقبض (handle) لمسار المراقبة (C:\)
    # ملاحظة: قد يتطلب هذا التشغيل بصلاحيات المسؤول (Administrator)
    hDir = win32file.CreateFile(
        path_to_watch,
        FILE_LIST_DIRECTORY,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None,
        win32con.OPEN_EXISTING,
        win32con.FILE_FLAG_BACKUP_SEMANTICS,
        None
    )

    print(f"File System Monitor started on: {path_to_watch}")
    print("Press Ctrl+C to stop.")

    # حلقة لا نهائية للمراقبة المستمرة
    while True:
        # الانتظار حتى حدوث تغيير (تحظر التنفيذ هنا)
        results = win32file.ReadDirectoryChangesW(
            hDir,
            1024, # حجم المخزن المؤقت
            True, # True للمراقبة بشكل تكراري (بما في ذلك المجلدات الفرعية)
            win32con.FILE_NOTIFY_CHANGE_FILE_NAME |
            win32con.FILE_NOTIFY_CHANGE_DIR_NAME |
            win32con.FILE_NOTIFY_CHANGE_ATTRIBUTES |
            win32con.FILE_NOTIFY_CHANGE_SIZE |
            win32con.FILE_NOTIFY_CHANGE_LAST_WRITE |
            win32con.FILE_NOTIFY_CHANGE_SECURITY,
            None,
            None
        )

        paths = []

        # معالجة النتائج وتطبيق التصفية
        for action, file in results:
            path = os.path.join(path_to_watch, file)
            paths.append(path)
            
            # ملاحظة: يتم طباعة القائمة paths هنا قبل التصفية
            # وهذا هو سبب ظهور مسارات النظام المزعجة في المخرجات
            print(paths)

            # ------------------------------------------------------------------
            # شروط التصفية: إذا كان المسار يتبع أحد أنماط "ضوضاء النظام"، يتم مسح القائمة
            # ------------------------------------------------------------------
            
            # مسارات المستخدم (AppData)
            if paths and paths[0].startswith("C:\\Users\\{}\\AppData\\".format(username)):
                paths.clear()
            # اسم المستخدم المختصر (Short Name)
            elif paths and paths[0].startswith("C:\\Users\\{}~1\\".format(usernameUp[0])):
                paths.clear()
            # ملفات الجلب المسبق (Prefetch)
            elif paths and paths[0].startswith("C:\\Windows\\Prefetch\\"):
                paths.clear()
            # ملفات مؤقتة (Temp)
            elif paths and paths[0].startswith("C:\\Windows\\Temp"):
                paths.clear()
            # سلة المحذوفات (Recycle Bin)
            elif paths and paths[0].startswith("C:\\$Recycle.Bin"):
                paths.clear()
            # بيانات البرامج العامة (ProgramData)
            elif paths and paths[0].startswith("C:\\ProgramData"):
                paths.clear()
            # مسارات ويندوز شائعة أخرى للتصفية
            elif paths and paths[0].startswith("C:\\Windows\\ServiceState"):
                paths.clear()
            elif paths and paths[0].startswith("C:\\Windows\\Logs"):
                paths.clear()
            elif paths and paths[0].startswith("C:\\Windows\\ServiceProfiles"):
                paths.clear()
            elif paths and paths[0].startswith("C:\\Windows\\System32"):
                paths.clear()
            # مسارات خاصة لبرامج معينة (CUAssistant)
            elif paths and paths[0].startswith("C:\\Program Files\\CUAssistant"):
                paths.clear()
            elif paths and paths[0].startswith("C:\\Windows\\bootstat.dat"):
                paths.clear()

if __name__ == "__main__":
    RealTime()