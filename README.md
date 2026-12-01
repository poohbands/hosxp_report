# HOSxP Herbal Drug Report (Read-Only)

โปรแกรมดึงรายงานการใช้ยาสมุนไพรจากฐานข้อมูล HOSxP (อ่านอย่างเดียว 100% ด้วย `SELECT` และ `SET SESSION TRANSACTION READ ONLY`) พร้อม Export เป็นไฟล์ CSV

## การติดตั้งและใช้งาน

1. ติดตั้งไลบรารีที่จำเป็น:
   ```bash
   pip install -r requirements.txt
   ```
2. คัดลอกไฟล์ `db_config.example.ini` เป็น `db_config.ini` แล้วแก้ไขค่าการเชื่อมต่อฐานข้อมูล HOSxP (หรือตั้งค่าแล้วกดปุ่ม **บันทึก Config** ในโปรแกรม)
3. รันโปรแกรม:
   ```bash
   python hosxp_herbal_drug_report.py
   ```
