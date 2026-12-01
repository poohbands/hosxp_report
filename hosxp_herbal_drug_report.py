import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pymysql
import configparser
import traceback
import csv
import datetime
import calendar
import os
import sys
import ctypes


# รายการยาทั้ง 34 รายการ: icode -> (รหัสยา 24 หลักอ้างอิง, ชื่อยาอ้างอิง)
# ใช้สำหรับกรองรหัสยา (คอลัมน์ E) และเป็นรหัสยา 24 หลักสำรองกรณีในฐานข้อมูล HOSxP ช่อง did ว่าง
TARGET_DRUGS = {
    "1000629": ("410000000039150020111253", "กระชายดำ(แคปซูล)"),
    "1000542": ("410000000059135020111253", "กระเทียมแคปซูล"),
    "1000543": ("410000000069120021511253", "กล้วยน้ำว้าลูกกลอน"),
    "1000740": ("410000000109150020111253", "แคปซูลขมิ้นชัน"),
    "1000546": ("410000000139200234111253", "ขิงผง"),
    "1000630": ("410000000159130020111253", "ดอกคำฝอย(แคปซูล)"),
    "1000565": ("410000000219200234111253", "ตะไคร้ผง"),
    "1000552": ("410000000239140020111253", "เถาวัลย์เปรียง"),
    "1000568": ("410000000389300140411253", "เสลดพังพอนคาลาไมด์"),
    "1000569": ("410000000389501041911253", "เสลดพังพอนทิงเจอร์"),
    "1000687": ("410000000429150020111253", "พลูคาว(แคปซูล)"),
    "1000567": ("410000000459301440181113", "PLAIVANA"),
    "1000555": ("410000000479137020111253", "ฟ้าทะลายโจรแคปซูล"),
    "1000735": ("410000000519150020111253", "มะระขี้นกแคปซูล"),
    "1000562": ("410000000579137020111253", "รางจืดแคปซูล"),
    "1000563": ("410000000579200234111253", "รางจืดผง"),
    "1000638": ("410000000609150020111253", "ส้มแขก(แคปซูล)"),
    "1000560": ("410000000680000099900000", "ยาลดความดันแคปซูล"),
    "1000558": ("420000001559402594711253", "ยาแก้ไอมะขามป้อม"),
    "1000744": ("420000001939301440611238", "ยาหม่องไพล"),
    "1000549": ("420000002220000020111253", "จันทลีลาแคปซูล"),
    "1000683": ("420000002379150020111253", "ตรีผลา(แคปซูล)"),
    "1000739": ("420000002939504094711253", "ยาธาตุอบเชย"),
    "1000553": ("420000003950000020111253", "ประสะไพลแคปซูล"),
    "1000755": ("420000003969125020382748", "ยาประสะมะแว้งชนิดเม็ด"),
    "1000554": ("420000004129147020111253", "เพชรสังฆาตแคปซูล"),
    "1000572": ("420000004489230044211253", "ลูกประคบสมุนไพรแห้ง"),
    "1000570": ("420000004869213594111253", "สมุนไพรอบตัว"),
    "1000551": ("420000004910000020111253", "สหัสธาราแคปซูล"),
    "1000756": ("420000005169202094511253", "ยาหอมเทพจิตร"),
    "1000550": ("420000005280000020111253", "ยาห้ารากแคปซูล"),
    "1000714": ("420000014769150020111253", "แคปซูลศุขไสยาศน์ (บางกระทุ่ม)"),
    "1000751": ("", "มัสคูลสเปรย์ (สารสกัดใบกระดูกไก่ดำ)"),
    "1000770": ("420000003069509094282748", "ยาน้ำมันผสมไพล"),
}

DEFAULT_DB_CONFIG = {
    "host": "127.0.0.1",
    "port": "3306",
    "database": "hos_pcu",
    "user": "",
    "password": "",
    "charset": "utf8",
}

THAI_MONTHS = [
    "",
    "มกราคม",
    "กุมภาพันธ์",
    "มีนาคม",
    "เมษายน",
    "พฤษภาคม",
    "มิถุนายน",
    "กรกฎาคม",
    "สิงหาคม",
    "กันยายน",
    "ตุลาคม",
    "พฤศจิกายน",
    "ธันวาคม",
]


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_PATH = os.path.join(get_app_dir(), "db_config.ini")


class CalendarPopup(tk.Toplevel):
    """ป๊อปอัปปฏิทินสำหรับเลือกวันที่ (ไม่ต้องติดตั้งไลบรารีเสริม)"""

    def __init__(self, parent, target_var, anchor_widget=None):
        super().__init__(parent)
        self.target_var = target_var
        self.title("เลือกวันที่")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.today = datetime.date.today()
        try:
            self.selected_date = datetime.datetime.strptime(
                target_var.get().strip(), "%Y-%m-%d"
            ).date()
        except ValueError:
            self.selected_date = self.today

        self.view_year = self.selected_date.year
        self.view_month = self.selected_date.month

        self._build_ui()
        self._render_days()

        self.update_idletasks()
        if anchor_widget is not None:
            x = anchor_widget.winfo_rootx()
            y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height() + 2
            self.geometry(f"+{x}+{y}")

        self.bind("<Escape>", lambda _e: self.destroy())

    def _build_ui(self):
        container = tk.Frame(self, padx=8, pady=8, bg="#ffffff")
        container.pack(fill="both", expand=True)

        # แถบเปลี่ยนเดือน/ปี
        nav = tk.Frame(container, bg="#ffffff")
        nav.pack(fill="x", pady=(0, 6))

        btn_opts = {"font": ("TH Sarabun New", 14, "bold"), "width": 3, "relief": "flat", "bg": "#eef3f8", "cursor": "hand2"}
        tk.Button(nav, text="«", command=lambda: self._change_year(-1), **btn_opts).pack(side="left", padx=2)
        tk.Button(nav, text="‹", command=lambda: self._change_month(-1), **btn_opts).pack(side="left", padx=2)

        self.lbl_month_year = tk.Label(
            nav, text="", font=("TH Sarabun New", 16, "bold"), bg="#ffffff", width=18
        )
        self.lbl_month_year.pack(side="left", expand=True)

        tk.Button(nav, text="›", command=lambda: self._change_month(1), **btn_opts).pack(side="left", padx=2)
        tk.Button(nav, text="»", command=lambda: self._change_year(1), **btn_opts).pack(side="left", padx=2)

        # หัววันในสัปดาห์ (อาทิตย์ - เสาร์)
        header = tk.Frame(container, bg="#ffffff")
        header.pack(fill="x")
        weekdays = ["อา", "จ", "อ", "พ", "พฤ", "ศ", "ส"]
        for i, wd in enumerate(weekdays):
            fg = "#c62828" if i == 0 else ("#1565c0" if i == 6 else "#333333")
            tk.Label(
                header, text=wd, font=("TH Sarabun New", 14, "bold"),
                width=4, bg="#f5f7fa", fg=fg
            ).grid(row=0, column=i, padx=1, pady=1)

        # ตารางวันที่
        self.days_frame = tk.Frame(container, bg="#ffffff")
        self.days_frame.pack(fill="both", expand=True, pady=(2, 6))

        # ปุ่มลัด "วันนี้" และ "ปิด"
        footer = tk.Frame(container, bg="#ffffff")
        footer.pack(fill="x")
        tk.Button(
            footer,
            text=f"วันนี้ ({self.today.strftime('%Y-%m-%d')})",
            font=("TH Sarabun New", 14),
            relief="groove",
            bg="#e8f5e9",
            cursor="hand2",
            command=lambda: self._select_date(self.today),
        ).pack(side="left")
        tk.Button(
            footer,
            text="ปิด",
            font=("TH Sarabun New", 14),
            relief="groove",
            bg="#f5f5f5",
            cursor="hand2",
            command=self.destroy,
        ).pack(side="right")

    def _change_month(self, delta):
        month = self.view_month + delta
        year = self.view_year
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        self.view_year, self.view_month = year, month
        self._render_days()

    def _change_year(self, delta):
        self.view_year += delta
        self._render_days()

    def _render_days(self):
        for w in self.days_frame.winfo_children():
            w.destroy()

        be_year = self.view_year + 543
        self.lbl_month_year.config(
            text=f"{THAI_MONTHS[self.view_month]} {be_year} ({self.view_year})"
        )

        cal = calendar.Calendar(firstweekday=6)  # เริ่มวันอาทิตย์
        weeks = cal.monthdayscalendar(self.view_year, self.view_month)

        for r, week in enumerate(weeks):
            for c, day in enumerate(week):
                if day == 0:
                    tk.Label(self.days_frame, text="", width=4, bg="#ffffff").grid(row=r, column=c, padx=1, pady=1)
                    continue

                d_obj = datetime.date(self.view_year, self.view_month, day)
                is_selected = d_obj == self.selected_date
                is_today = d_obj == self.today

                if is_selected:
                    bg, fg = "#1976d2", "#ffffff"
                elif is_today:
                    bg, fg = "#c8e6c9", "#1b5e20"
                else:
                    bg = "#ffffff"
                    fg = "#c62828" if c == 0 else ("#1565c0" if c == 6 else "#222222")

                btn = tk.Button(
                    self.days_frame,
                    text=str(day),
                    width=4,
                    font=("TH Sarabun New", 14, "bold" if (is_selected or is_today) else "normal"),
                    bg=bg,
                    fg=fg,
                    activebackground="#bbdefb",
                    relief="flat",
                    cursor="hand2",
                    command=lambda dt=d_obj: self._select_date(dt),
                )
                btn.grid(row=r, column=c, padx=1, pady=1)

    def _select_date(self, dt):
        self.target_var.set(dt.strftime("%Y-%m-%d"))
        self.destroy()


class HosxpHerbalReportApp:
    def __init__(self, root):
        self.root = root
        self.root.title("รายงานการใช้ยาสมุนไพร HOSxP (Read-Only)")
        self.root.geometry("1340x740")

        self.current_data = []
        self.summary_totals = (0, 0.0, 0.0)
        self.db_config = self.load_db_config()
        self.setup_ui()

    # ================= จัดการไฟล์ Config ฐานข้อมูล =================
    def load_db_config(self):
        cfg = configparser.ConfigParser()
        if not os.path.exists(CONFIG_PATH):
            cfg["database"] = DEFAULT_DB_CONFIG.copy()
            try:
                with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                    cfg.write(f)
            except Exception:
                pass
            return DEFAULT_DB_CONFIG.copy()

        try:
            cfg.read(CONFIG_PATH, encoding="utf-8")
            section = cfg["database"] if "database" in cfg else {}
            return {
                key: section.get(key, default_val)
                for key, default_val in DEFAULT_DB_CONFIG.items()
            }
        except Exception as e:
            messagebox.showwarning(
                "Config Warning",
                f"ไม่สามารถอ่านไฟล์ {os.path.basename(CONFIG_PATH)} ได้ จะใช้ค่าเริ่มต้นแทน:\n{e}",
            )
            return DEFAULT_DB_CONFIG.copy()

    def save_db_config(self):
        cfg = configparser.ConfigParser()
        cfg["database"] = {
            "host": self.host_var.get().strip(),
            "port": self.port_var.get().strip() or "3306",
            "database": self.db_var.get().strip(),
            "user": self.user_var.get().strip(),
            "password": self.pwd_var.get(),
            "charset": self.db_config.get("charset", "utf8"),
        }
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                cfg.write(f)
            self.db_config = dict(cfg["database"])
            messagebox.showinfo(
                "บันทึกสำเร็จ",
                f"บันทึกการตั้งค่าการเชื่อมต่อฐานข้อมูลไว้ที่:\n{CONFIG_PATH}",
            )
        except Exception as e:
            messagebox.showerror("Save Config Error", f"ไม่สามารถบันทึกไฟล์ตั้งค่าได้:\n{e}")

    def setup_ui(self):
        style = ttk.Style()
        style.configure(".", font=("TH Sarabun New", 16))
        style.configure("TLabelframe.Label", font=("TH Sarabun New", 16, "bold"))
        style.configure("Treeview", font=("TH Sarabun New", 16), rowheight=30)
        style.configure("Treeview.Heading", font=("TH Sarabun New", 16, "bold"))

        # ================= แถบแจ้งสถานะ Read-Only =================
        banner = ttk.Label(
            self.root,
            text="🔒 โหมดอ่านอย่างเดียว (Read-Only) — โปรแกรมจะอ่านข้อมูลด้วยคำสั่ง SELECT เท่านั้น ไม่มีการแก้ไขหรือเขียนข้อมูลลง HOSxP",
            font=("TH Sarabun New", 15, "bold"),
            foreground="#0b6e4f",
            padding=(10, 6),
        )
        banner.pack(fill="x")

        # ================= ส่วนตั้งค่าฐานข้อมูล (อ่านจาก db_config.ini) =================
        conn_frame = ttk.LabelFrame(
            self.root,
            text=f"การเชื่อมต่อฐานข้อมูล HOSxP (ไฟล์ตั้งค่า: {os.path.basename(CONFIG_PATH)})",
            padding=10,
        )
        conn_frame.pack(fill="x", padx=10, pady=4)

        ttk.Label(conn_frame, text="Host:").grid(row=0, column=0, padx=5, pady=4, sticky="e")
        self.host_var = tk.StringVar(value=self.db_config["host"])
        ttk.Entry(conn_frame, textvariable=self.host_var, width=15).grid(row=0, column=1, padx=5, pady=4)

        ttk.Label(conn_frame, text="Port:").grid(row=0, column=2, padx=5, pady=4, sticky="e")
        self.port_var = tk.StringVar(value=self.db_config["port"])
        ttk.Entry(conn_frame, textvariable=self.port_var, width=6).grid(row=0, column=3, padx=5, pady=4)

        ttk.Label(conn_frame, text="Database:").grid(row=0, column=4, padx=5, pady=4, sticky="e")
        self.db_var = tk.StringVar(value=self.db_config["database"])
        ttk.Entry(conn_frame, textvariable=self.db_var, width=13).grid(row=0, column=5, padx=5, pady=4)

        ttk.Label(conn_frame, text="User:").grid(row=0, column=6, padx=5, pady=4, sticky="e")
        self.user_var = tk.StringVar(value=self.db_config["user"])
        ttk.Entry(conn_frame, textvariable=self.user_var, width=9).grid(row=0, column=7, padx=5, pady=4)

        ttk.Label(conn_frame, text="Password:").grid(row=0, column=8, padx=5, pady=4, sticky="e")
        self.pwd_var = tk.StringVar(value=self.db_config["password"])
        ttk.Entry(conn_frame, textvariable=self.pwd_var, width=9, show="*").grid(row=0, column=9, padx=5, pady=4)

        ttk.Button(conn_frame, text="ทดสอบเชื่อมต่อ", command=self.test_connection).grid(row=0, column=10, padx=6)
        ttk.Button(conn_frame, text="💾 บันทึก Config", command=self.save_db_config).grid(row=0, column=11, padx=4)

        # ================= ส่วนเงื่อนไขการดึงรายงาน =================
        filter_frame = ttk.LabelFrame(self.root, text="เงื่อนไขรายงาน (กรองตามรหัสยาทั้ง 34 รายการ)", padding=10)
        filter_frame.pack(fill="x", padx=10, pady=4)

        today = datetime.date.today()
        first_of_month = today.replace(day=1)

        ttk.Label(filter_frame, text="ตั้งแต่วันที่:").grid(row=0, column=0, padx=5, pady=4, sticky="e")
        start_box = ttk.Frame(filter_frame)
        start_box.grid(row=0, column=1, padx=5, pady=4, sticky="w")
        self.start_date_var = tk.StringVar(value=first_of_month.strftime("%Y-%m-%d"))
        self.start_entry = ttk.Entry(start_box, textvariable=self.start_date_var, width=13)
        self.start_entry.pack(side="left")
        ttk.Button(
            start_box,
            text="📅",
            width=3,
            command=lambda: CalendarPopup(self.root, self.start_date_var, self.start_entry),
        ).pack(side="left", padx=(3, 0))

        ttk.Label(filter_frame, text="ถึงวันที่:").grid(row=0, column=2, padx=5, pady=4, sticky="e")
        end_box = ttk.Frame(filter_frame)
        end_box.grid(row=0, column=3, padx=5, pady=4, sticky="w")
        self.end_date_var = tk.StringVar(value=today.strftime("%Y-%m-%d"))
        self.end_entry = ttk.Entry(end_box, textvariable=self.end_date_var, width=13)
        self.end_entry.pack(side="left")
        ttk.Button(
            end_box,
            text="📅",
            width=3,
            command=lambda: CalendarPopup(self.root, self.end_date_var, self.end_entry),
        ).pack(side="left", padx=(3, 0))

        ttk.Button(filter_frame, text="เดือนนี้", command=self.set_this_month).grid(row=0, column=4, padx=4)
        ttk.Button(filter_frame, text="เดือนที่แล้ว", command=self.set_last_month).grid(row=0, column=5, padx=4)
        ttk.Button(filter_frame, text="ปีงบประมาณนี้", command=self.set_fiscal_year).grid(row=0, column=6, padx=4)

        # ตัวเลือกการนับจำนวนผู้มารับ
        self.count_mode_var = tk.StringVar(value="vn")
        ttk.Label(filter_frame, text="วิธีนับจำนวนผู้มารับ:").grid(row=1, column=0, padx=5, pady=4, sticky="e")
        ttk.Radiobutton(
            filter_frame, text="นับตามครั้งที่มารับ (VN)", variable=self.count_mode_var, value="vn"
        ).grid(row=1, column=1, columnspan=2, sticky="w", padx=5)
        ttk.Radiobutton(
            filter_frame, text="นับตามจำนวนคน (HN)", variable=self.count_mode_var, value="hn"
        ).grid(row=1, column=3, columnspan=2, sticky="w", padx=5)

        self.include_zero_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            filter_frame, text="แสดงรายการที่ยอดจ่ายเป็น 0 ด้วย", variable=self.include_zero_var
        ).grid(row=1, column=5, columnspan=2, sticky="w", padx=10)

        # ================= ส่วนปุ่มคำสั่ง =================
        action_frame = ttk.Frame(self.root, padding=(10, 6))
        action_frame.pack(fill="x", padx=10)

        ttk.Button(action_frame, text="🔄 ดึงรายงานการใช้ยา", command=self.fetch_report).pack(side="left", padx=5)

        self.lbl_status = ttk.Label(
            action_frame,
            text=f"รหัสยาที่ตั้งค่าไว้: {len(TARGET_DRUGS)} รายการ | ยังไม่ได้ดึงข้อมูล",
            font=("TH Sarabun New", 16, "bold"),
            foreground="blue",
        )
        self.lbl_status.pack(side="left", padx=15)

        ttk.Button(action_frame, text="📥 Export เป็น CSV", command=self.export_to_csv).pack(side="right", padx=5)

        # ================= ส่วนตารางแสดงผล =================
        columns = (
            "icode",
            "did24",
            "name",
            "patient_count",
            "qty",
            "units",
            "unitprice",
            "total_price",
        )

        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(4, 6))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=16)

        self.tree.heading("icode", text="รหัส")
        self.tree.heading("did24", text="รหัสยา 24 หลัก")
        self.tree.heading("name", text="ชื่อยา")
        self.tree.heading("patient_count", text="จำนวนผู้มารับ")
        self.tree.heading("qty", text="จำนวน")
        self.tree.heading("units", text="หน่วย")
        self.tree.heading("unitprice", text="ราคาต่อหน่วย")
        self.tree.heading("total_price", text="ราคารวม")

        self.tree.column("icode", width=105, anchor="center")
        self.tree.column("did24", width=230, anchor="center")
        self.tree.column("name", width=290, anchor="w")
        self.tree.column("patient_count", width=120, anchor="e")
        self.tree.column("qty", width=110, anchor="e")
        self.tree.column("units", width=140, anchor="center")
        self.tree.column("unitprice", width=120, anchor="e")
        self.tree.column("total_price", width=140, anchor="e")

        self.tree.tag_configure("summary", font=("TH Sarabun New", 16, "bold"), background="#eef5ff")

        v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscroll=v_scrollbar.set, xscroll=h_scrollbar.set)

        v_scrollbar.pack(side="right", fill="y")
        h_scrollbar.pack(side="bottom", fill="x")
        self.tree.pack(side="left", fill="both", expand=True)

        # ================= แถบสรุปด้านล่าง =================
        self.lbl_summary = ttk.Label(
            self.root,
            text="รวมทั้งหมด: 0 รายการ | ผู้มารับรวม: 0 | จำนวนจ่ายรวม: 0 | ราคารวม: 0.00 บาท",
            font=("TH Sarabun New", 16, "bold"),
            padding=(12, 6),
        )
        self.lbl_summary.pack(fill="x")

    # ================= ตัวช่วยเลือกช่วงวันที่ =================
    def set_this_month(self):
        today = datetime.date.today()
        self.start_date_var.set(today.replace(day=1).strftime("%Y-%m-%d"))
        self.end_date_var.set(today.strftime("%Y-%m-%d"))

    def set_last_month(self):
        today = datetime.date.today()
        first_this_month = today.replace(day=1)
        last_day_prev = first_this_month - datetime.timedelta(days=1)
        first_prev = last_day_prev.replace(day=1)
        self.start_date_var.set(first_prev.strftime("%Y-%m-%d"))
        self.end_date_var.set(last_day_prev.strftime("%Y-%m-%d"))

    def set_fiscal_year(self):
        today = datetime.date.today()
        fiscal_start_year = today.year if today.month >= 10 else today.year - 1
        start = datetime.date(fiscal_start_year, 10, 1)
        end_year = fiscal_start_year + 1
        last_day = calendar.monthrange(end_year, 9)[1]
        end = datetime.date(end_year, 9, last_day)
        self.start_date_var.set(start.strftime("%Y-%m-%d"))
        self.end_date_var.set(end.strftime("%Y-%m-%d"))

    # ================= การเชื่อมต่อแบบ READ-ONLY =================
    def connect_db_readonly(self):
        try:
            port = int(self.port_var.get().strip() or "3306")
            conn = pymysql.connect(
                host=self.host_var.get().strip(),
                port=port,
                user=self.user_var.get().strip(),
                password=self.pwd_var.get(),
                database=self.db_var.get().strip(),
                charset=self.db_config.get("charset", "utf8"),
                autocommit=False,
                cursorclass=pymysql.cursors.DictCursor,
            )
            # ล็อก Session เป็น READ ONLY ระดับฐานข้อมูล ป้องกันการเขียน/แก้ไขข้อมูลทุกกรณี
            try:
                with conn.cursor() as cur:
                    cur.execute("SET SESSION TRANSACTION READ ONLY")
            except Exception:
                pass
            return conn
        except Exception as e:
            messagebox.showerror("Connection Error", f"ไม่สามารถเชื่อมต่อฐานข้อมูลได้:\n{str(e)}")
            return None

    def test_connection(self):
        conn = self.connect_db_readonly()
        if conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok")
                messagebox.showinfo("Success", "เชื่อมต่อฐานข้อมูล HOSxP (โหมดอ่านอย่างเดียว) สำเร็จ!")
            finally:
                conn.close()

    def validate_dates(self):
        start_str = self.start_date_var.get().strip()
        end_str = self.end_date_var.get().strip()
        try:
            start_dt = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
            end_dt = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("วันที่ไม่ถูกต้อง", "กรุณากรอกวันที่ในรูปแบบ YYYY-MM-DD (เช่น 2026-01-01)")
            return None, None
        if start_dt > end_dt:
            messagebox.showwarning("ช่วงวันที่ไม่ถูกต้อง", "วันที่เริ่มต้นต้องไม่มากกว่าวันที่สิ้นสุด")
            return None, None
        return start_str, end_str

    @staticmethod
    def fmt_qty(val):
        fval = float(val or 0)
        return f"{int(fval):,}" if fval.is_integer() else f"{fval:,.2f}"

    @staticmethod
    def fmt_money(val):
        return f"{float(val or 0):,.2f}"

    def fetch_report(self):
        start_date, end_date = self.validate_dates()
        if not start_date:
            return

        conn = self.connect_db_readonly()
        if not conn:
            return

        try:
            icodes = list(TARGET_DRUGS.keys())
            placeholders = ", ".join(["%s"] * len(icodes))

            if self.count_mode_var.get() == "hn":
                count_expr = "COUNT(DISTINCT o.hn)"
            else:
                count_expr = "COUNT(DISTINCT COALESCE(NULLIF(o.vn, ''), o.an))"

            having_clause = "" if self.include_zero_var.get() else "HAVING COALESCE(SUM(o.qty), 0) > 0"

            # คำสั่ง SELECT อ่านอย่างเดียวเท่านั้น (ห้าม INSERT/UPDATE/DELETE)
            sql = f"""
                SELECT
                    d.icode,
                    COALESCE(NULLIF(TRIM(d.did), ''), '') AS db_did,
                    d.name,
                    {count_expr} AS patient_count,
                    COALESCE(SUM(o.qty), 0) AS total_qty,
                    COALESCE(d.units, '-') AS units,
                    COALESCE(d.unitprice, 0) AS unitprice,
                    COALESCE(SUM(COALESCE(o.sum_price, o.qty * o.unitprice)), 0) AS total_price
                FROM drugitems d
                LEFT JOIN opitemrece o
                    ON o.icode = d.icode
                    AND o.rxdate BETWEEN %s AND %s
                    AND o.qty > 0
                WHERE d.icode IN ({placeholders})
                GROUP BY d.icode, d.did, d.name, d.units, d.unitprice
                {having_clause}
                ORDER BY d.did ASC, d.name ASC
            """

            params = [start_date, end_date] + icodes

            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                rows = cursor.fetchall()

            for item in self.tree.get_children():
                self.tree.delete(item)

            self.current_data = []
            sum_patients = 0
            sum_qty = 0.0
            sum_price = 0.0

            processed_rows = []
            for row in rows:
                icode = str(row["icode"])
                ref_did, ref_name = TARGET_DRUGS.get(icode, ("", ""))
                did24 = row["db_did"] if row["db_did"] else ref_did
                name = row["name"] or ref_name
                patient_count = int(row["patient_count"] or 0)
                total_qty = float(row["total_qty"] or 0)
                units = row["units"] or "-"
                unitprice = float(row["unitprice"] or 0)
                total_price = float(row["total_price"] or 0)

                processed_rows.append(
                    (icode, did24, name, patient_count, total_qty, units, unitprice, total_price)
                )

            processed_rows.sort(key=lambda r: (r[1] == "", r[1], r[2]))

            for r in processed_rows:
                icode, did24, name, patient_count, total_qty, units, unitprice, total_price = r
                sum_patients += patient_count
                sum_qty += total_qty
                sum_price += total_price

                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        icode,
                        did24 or "-",
                        name,
                        f"{patient_count:,}",
                        self.fmt_qty(total_qty),
                        units,
                        self.fmt_money(unitprice),
                        self.fmt_money(total_price),
                    ),
                )
                self.current_data.append(
                    [icode, did24, name, patient_count, total_qty, units, unitprice, total_price]
                )

            if self.current_data:
                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        "",
                        "",
                        "รวมทั้งหมด",
                        f"{sum_patients:,}",
                        self.fmt_qty(sum_qty),
                        "",
                        "",
                        self.fmt_money(sum_price),
                    ),
                    tags=("summary",),
                )

            self.summary_totals = (sum_patients, sum_qty, sum_price)

            mode_text = "คน (HN)" if self.count_mode_var.get() == "hn" else "ครั้ง (VN)"
            self.lbl_status.config(
                text=f"ดึงข้อมูลสำเร็จ: {len(self.current_data)} รายการ (ช่วง {start_date} ถึง {end_date} | นับแบบ {mode_text})"
            )
            self.lbl_summary.config(
                text=(
                    f"รวมทั้งหมด: {len(self.current_data):,} รายการ | "
                    f"จำนวนผู้มารับรวม: {sum_patients:,} | "
                    f"จำนวนรวม: {self.fmt_qty(sum_qty)} | "
                    f"ราคารวม: {self.fmt_money(sum_price)} บาท"
                )
            )

            if not self.current_data:
                messagebox.showinfo("ผลลัพธ์", "ไม่พบข้อมูลการจ่ายยาในช่วงวันที่ที่เลือก")

        except Exception as e:
            messagebox.showerror("Database Error", f"เกิดข้อผิดพลาดในการดึงข้อมูล:\n{str(e)}")
        finally:
            conn.close()

    def export_to_csv(self):
        if not self.current_data:
            messagebox.showwarning("Warning", "ไม่มีข้อมูลให้ Export กรุณากดปุ่ม 'ดึงรายงานการใช้ยา' ก่อนครับ")
            return

        start_s = self.start_date_var.get().strip().replace("-", "")
        end_s = self.end_date_var.get().strip().replace("-", "")
        default_name = f"Herbal_Drug_Report_{start_s}_{end_s}.csv"

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV (Excel)", "*.csv"), ("All files", "*.*")],
            title="บันทึกรายงานการใช้ยาเป็นไฟล์ CSV",
            initialfile=default_name,
        )
        if not file_path:
            return

        try:
            with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "รหัส",
                    "รหัสยา 24 หลัก",
                    "ชื่อยา",
                    "จำนวนผู้มารับ",
                    "จำนวน",
                    "หน่วย",
                    "ราคาต่อหน่วย",
                    "ราคารวม",
                ])

                for row in self.current_data:
                    icode, did24, name, patient_count, total_qty, units, unitprice, total_price = row
                    safe_icode = f'="{icode}"' if str(icode).isdigit() else icode
                    safe_did24 = f'="{did24}"' if str(did24).isdigit() else did24
                    qty_val = int(total_qty) if float(total_qty).is_integer() else round(total_qty, 2)

                    writer.writerow([
                        safe_icode,
                        safe_did24,
                        name,
                        patient_count,
                        qty_val,
                        units,
                        f"{unitprice:.2f}",
                        f"{total_price:.2f}",
                    ])

                sum_patients, sum_qty, sum_price = self.summary_totals
                sum_qty_val = int(sum_qty) if float(sum_qty).is_integer() else round(sum_qty, 2)
                writer.writerow([
                    "",
                    "",
                    "รวมทั้งหมด",
                    sum_patients,
                    sum_qty_val,
                    "",
                    "",
                    f"{sum_price:.2f}",
                ])

            messagebox.showinfo("Success", f"Export ข้อมูลเรียบร้อยแล้ว!\nบันทึกไว้ที่:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"เกิดข้อผิดพลาดในการ Export ไฟล์:\n{str(e)}")


if __name__ == "__main__":
    try:
        if os.name == "nt":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                try:
                    ctypes.windll.user32.SetProcessDPIAware()
                except Exception:
                    pass

        root = tk.Tk()
        app = HosxpHerbalReportApp(root)
        root.mainloop()
    except Exception:
        error_root = tk.Tk()
        error_root.withdraw()
        messagebox.showerror("Critical Error", f"โปรแกรมเกิดข้อผิดพลาด:\n\n{traceback.format_exc()}")
        error_root.destroy()
