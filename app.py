# app.py
# ติดตั้ง: pip install streamlit pandas plotly pytz openpyxl
# รัน: streamlit run app.py

from io import BytesIO
from datetime import datetime, date, timedelta
import sqlite3
import html

import pandas as pd
import plotly.express as px
import pytz
import streamlit as st
import streamlit.components.v1 as components


# ============================================================
# ตั้งค่าแอป
# ============================================================

st.set_page_config(
    page_title="PK Output Work Progress",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "pk_work_progress.db"
BANGKOK = pytz.timezone("Asia/Bangkok")

USERNAME = "lNWBOOM"
PASSWORD = "Boomkub555"
DISPLAY_NAME = "Admin"

PRODUCTION_LINES = [
    "L1", "L2", "L3", "L4", "L5",
    "L6", "L7", "L8", "L9", "L10",
    "Fill", "อื่นๆ",
]

STAGES = [
    ("received_at", "📥 รับใบเบิก"),
    ("cut_at", "🖥️ ตัดของจากระบบ C-Smile"),
    ("issued_at", "📦 จ่าย PK ให้ฝ่ายผลิต"),
    ("returned_at", "↩️ รับ PK คืนจากฝ่ายผลิต"),
]

DB_COLUMNS = [
    "id", "request_date", "pk_number", "product_name", "quantity",
    "lot_number", "requester", "production_line", "notes",
    "received_at", "cut_at", "issued_at", "returned_at",
    "created_by", "updated_at",
]


# ============================================================
# ธีมและฟังก์ชันกลาง
# ============================================================

def apply_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');
        html, body, [class*="css"], button, input, textarea, select {
            font-family: 'Prompt', sans-serif !important;
        }
        .stApp {
            color:#1e293b;
            background:linear-gradient(180deg,#f8fafc 0%,#f1f5f9 100%);
        }
        [data-testid="stSidebar"] {background:#fff;border-right:1px solid #e2e8f0;}
        .topbar,.panel,.entry-card,.kpi-card,.timeline-card {
            border:1px solid #e2e8f0;border-radius:12px;background:#fff;
            box-shadow:0 10px 30px rgba(15,23,42,.05);
        }
        .topbar {
            display:flex;justify-content:space-between;align-items:center;
            gap:14px;padding:16px 20px;margin:4px 0 20px;
        }
        .brand {font-size:20px;font-weight:700;color:#0f172a;}
        .brand-subtitle,.muted {font-size:12px;color:#64748b;}
        .pill {border-radius:999px;padding:7px 12px;font-size:13px;font-weight:600;
            color:#15803d;background:#f0fdf4;border:1px solid #bbf7d0;}
        .page-title {margin:4px 0 18px;}
        .page-title h1 {font-size:27px;color:#0f172a;margin:0;font-weight:700;}
        .page-title p {font-size:13px;color:#64748b;margin:4px 0 0;}
        .panel {padding:18px;margin:8px 0 16px;}
        .entry-card {padding:14px 16px;margin:10px 0;}
        .kpi-card {height:100%;min-height:106px;padding:16px 18px;}
        .kpi-label {font-size:13px;color:#64748b;}
        .kpi-value {font-size:25px;color:#0f172a;font-weight:700;margin-top:6px;}
        .kpi-hint {font-size:12px;color:#94a3b8;}
        .timeline-card {padding:14px;margin:8px 0;}
        .timeline-label {font-size:12px;color:#64748b;}
        .timeline-time {font-weight:600;color:#0f172a;}
        .badge {display:inline-block;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:600;}
        .badge-progress {background:#fef3c7;color:#92400e;}
        .badge-issued {background:#dbeafe;color:#1d4ed8;}
        .badge-done {background:#dcfce7;color:#166534;}
        .badge-wait {background:#f1f5f9;color:#475569;}
        .footer {text-align:center;color:#94a3b8;font-size:11px;padding:22px 0;}
        div.stButton>button,div.stDownloadButton>button {
            border-radius:10px !important;transition:transform .16s,box-shadow .16s;
        }
        div.stButton>button:hover,div.stDownloadButton>button:hover {
            transform:translateY(-1px);box-shadow:0 7px 16px rgba(15,23,42,.1);
        }
        button[kind="primary"] {
            color:white !important;border:0 !important;
            background:linear-gradient(110deg,#16a34a,#15803d) !important;
        }
        div[data-testid="stTextInput"] input,div[data-testid="stNumberInput"] input,
        div[data-testid="stDateInput"] input,div[data-testid="stTimeInput"] input,
        div[data-testid="stSelectbox"] div[data-baseweb="select"]>div {
            border-radius:10px !important;
        }
        div[data-testid="stDataFrame"] {border:1px solid #e2e8f0;border-radius:12px;overflow:hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def heading(title, subtitle=""):
    st.markdown(
        f'<div class="page-title"><h1>{html.escape(title)}</h1>'
        f'<p>{html.escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def now_thai():
    return datetime.now(BANGKOK).replace(microsecond=0)


def timestamp_text(value):
    if value is None or pd.isna(value) or str(value).strip() == "":
        return "—"
    try:
        dt = pd.to_datetime(value, errors="coerce")
        if pd.isna(dt):
            return "—"
        if dt.tzinfo is None:
            dt = dt.tz_localize(BANGKOK)
        else:
            dt = dt.tz_convert(BANGKOK)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError, AttributeError):
        return "—"


def elapsed_minutes(start, end):
    if not start or not end:
        return None
    try:
        a = pd.to_datetime(start)
        b = pd.to_datetime(end)
        if a.tzinfo is None:
            a = a.tz_localize(BANGKOK)
        if b.tzinfo is None:
            b = b.tz_localize(BANGKOK)
        return (b - a).total_seconds() / 60
    except (ValueError, TypeError):
        return None


def duration_label(value):
    if value is None or pd.isna(value):
        return "—"
    minutes = max(0, int(round(float(value))))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours} ชม. {mins} นาที"
    if hours:
        return f"{hours} ชม."
    return f"{mins} นาที"


def status_of(row):
    if row.get("returned_at"):
        return "✅ รับ PK คืนแล้ว"
    if row.get("issued_at"):
        return "🔵 จ่าย PK แล้ว"
    if row.get("cut_at"):
        return "🟡 กำลังตัดของ"
    if row.get("received_at"):
        return "🟠 รับใบเบิกแล้ว"
    return "⚪ รอรับใบเบิก"


def progress_of(row):
    if row.get("returned_at"):
        return 100
    if row.get("issued_at"):
        return 75
    if row.get("cut_at"):
        return 50
    if row.get("received_at"):
        return 25
    return 0


def beep():
    components.html(
        """
        <script>
        try {
          const c=new(window.AudioContext||window.webkitAudioContext)();
          const o=c.createOscillator(),g=c.createGain();
          o.type="sine"; o.frequency.setValueAtTime(760,c.currentTime);
          g.gain.setValueAtTime(.08,c.currentTime);
          g.gain.exponentialRampToValueAtTime(.005,c.currentTime+.05);
          o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+.05);
          o.onended=()=>c.close();
        } catch(e) {}
        </script>
        """,
        height=0,
    )


def topbar():
    components.html(
        """
        <div style="text-align:right;color:#15803d;font:600 13px Arial">
          <span id="thai-clock">เวลาไทย</span>
        </div>
        <script>
        const el=document.getElementById('thai-clock');
        function tick(){
          el.textContent=new Intl.DateTimeFormat('th-TH',{
            timeZone:'Asia/Bangkok',dateStyle:'medium',timeStyle:'medium'
          }).format(new Date());
        }
        tick();setInterval(tick,1000);
        </script>
        """,
        height=34,
    )
    st.markdown(
        f"""
        <div class="topbar">
          <div>
            <div class="brand">📦 PK OUTPUT WORK PROGRESS</div>
            <div class="brand-subtitle">Packaging Output Work Flow CheckList</div>
          </div>
          <span class="pill">● {DISPLAY_NAME}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# SQLite
# ============================================================

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = connect_db()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pk_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_date TEXT NOT NULL DEFAULT '',
                pk_number TEXT NOT NULL UNIQUE,
                product_name TEXT NOT NULL DEFAULT '',
                quantity REAL NOT NULL DEFAULT 0,
                lot_number TEXT NOT NULL DEFAULT '',
                requester TEXT NOT NULL DEFAULT '',
                production_line TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                received_at TEXT NOT NULL DEFAULT '',
                cut_at TEXT NOT NULL DEFAULT '',
                issued_at TEXT NOT NULL DEFAULT '',
                returned_at TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.commit()

        required = {
            "request_date": "TEXT NOT NULL DEFAULT ''",
            "pk_number": "TEXT NOT NULL DEFAULT ''",
            "product_name": "TEXT NOT NULL DEFAULT ''",
            "quantity": "REAL NOT NULL DEFAULT 0",
            "lot_number": "TEXT NOT NULL DEFAULT ''",
            "requester": "TEXT NOT NULL DEFAULT ''",
            "production_line": "TEXT NOT NULL DEFAULT ''",
            "notes": "TEXT NOT NULL DEFAULT ''",
            "received_at": "TEXT NOT NULL DEFAULT ''",
            "cut_at": "TEXT NOT NULL DEFAULT ''",
            "issued_at": "TEXT NOT NULL DEFAULT ''",
            "returned_at": "TEXT NOT NULL DEFAULT ''",
            "created_by": "TEXT NOT NULL DEFAULT ''",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        }
        existing = {
            row["name"] for row in conn.execute("PRAGMA table_info(pk_requests)")
        }
        for name, definition in required.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE pk_requests ADD COLUMN {name} {definition}")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pk_date ON pk_requests(request_date)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pk_line ON pk_requests(production_line)")
        conn.commit()
    finally:
        conn.close()


def load_requests():
    conn = connect_db()
    try:
        return pd.read_sql_query(
            "SELECT * FROM pk_requests ORDER BY request_date DESC,id DESC",
            conn,
        )
    finally:
        conn.close()


def save_request(row, request_date):
    pk_number = str(row.get("pk_number", "")).strip()
    if not pk_number:
        return False, "กรุณาระบุ PK No."

    line = row.get("production_line", "")
    if line == "อื่นๆ":
        line = str(row.get("custom_line", "")).strip()

    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO pk_requests (
                request_date,pk_number,product_name,quantity,lot_number,
                requester,production_line,notes,received_at,created_by,updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                request_date.isoformat(),
                pk_number,
                str(row.get("product_name", "")).strip(),
                float(row.get("quantity") or 0),
                str(row.get("lot_number", "")).strip(),
                str(row.get("requester", "")).strip(),
                str(line or "").strip(),
                str(row.get("notes", "")).strip(),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                DISPLAY_NAME,
                now_thai().isoformat(sep=" ", timespec="seconds"),
            ),
        )
        conn.commit()
        return True, "บันทึกแล้ว"
    except sqlite3.IntegrityError:
        return False, f"PK No. {pk_number} มีในระบบแล้ว"
    except sqlite3.Error as exc:
        return False, f"บันทึกไม่สำเร็จ: {exc}"
    finally:
        conn.close()


def update_stage(request_id, column, value):
    allowed = {"received_at", "cut_at", "issued_at", "returned_at"}
    if column not in allowed:
        return False

    conn = connect_db()
    try:
        cursor = conn.execute(
            f"UPDATE pk_requests SET {column}=?,updated_at=? WHERE id=?",
            (
                value or "",
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def update_details(request_id, data):
    conn = connect_db()
    try:
        cursor = conn.execute(
            """
            UPDATE pk_requests
            SET request_date=?,pk_number=?,product_name=?,quantity=?,lot_number=?,
                requester=?,production_line=?,notes=?,updated_at=?
            WHERE id=?
            """,
            (
                data["request_date"],
                data["pk_number"].strip(),
                data["product_name"].strip(),
                float(data["quantity"]),
                data["lot_number"].strip(),
                data["requester"].strip(),
                data["production_line"].strip(),
                data["notes"].strip(),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_request(request_id):
    conn = connect_db()
    try:
        cursor = conn.execute("DELETE FROM pk_requests WHERE id=?", (int(request_id),))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


# ============================================================
# Data view, search and export
# ============================================================

def enrich_data(df):
    if df.empty:
        return df.copy()
    result = df.copy()
    result["สถานะ"] = result.apply(lambda r: status_of(r.to_dict()), axis=1)
    result["Progress (%)"] = result.apply(lambda r: progress_of(r.to_dict()), axis=1)
    result["เวลารับใบเบิก"] = result["received_at"].apply(timestamp_text)
    result["เวลาตัดของ C-Smile"] = result["cut_at"].apply(timestamp_text)
    result["เวลาจ่าย PK"] = result["issued_at"].apply(timestamp_text)
    result["เวลารับคืน PK"] = result["returned_at"].apply(timestamp_text)
    result["เวลารับใบเบิกถึงจ่าย PK (นาที)"] = result.apply(
        lambda r: elapsed_minutes(r.get("received_at"), r.get("issued_at")), axis=1
    )
    result["เวลาเบิก-จ่าย PK"] = result[
        "เวลารับใบเบิกถึงจ่าย PK (นาที)"
    ].apply(duration_label)
    return result


def filter_data(df, query="", start_date=None, end_date=None, line=None):
    if df is None or df.empty:
        return pd.DataFrame(columns=(df.columns if df is not None else []))
    result = df.copy()

    if start_date:
        dates = pd.to_datetime(result["request_date"], errors="coerce").dt.date
        result = result.loc[dates.loc[result.index] >= start_date]
    if end_date:
        dates = pd.to_datetime(result["request_date"], errors="coerce").dt.date
        result = result.loc[dates.loc[result.index] <= end_date]
    if line and line != "ทั้งหมด":
        result = result.loc[result["production_line"] == line]
    search = str(query or "").strip().casefold()
    if search:
        cols = ["pk_number", "product_name", "lot_number", "requester", "production_line", "notes"]
        mask = result[cols].fillna("").astype(str).apply(
            lambda col: col.str.casefold().str.contains(search, regex=False)
        ).any(axis=1)
        result = result.loc[mask]
    return result.copy()


def export_frame(df):
    view = enrich_data(df)
    if view.empty:
        return pd.DataFrame(columns=[
            "วันที่", "PK No.", "Product Name", "จำนวน (ชิ้น)", "Lot No.",
            "ผู้เบิก", "Line ผลิต", "หมายเหตุ", "เวลารับใบเบิก",
            "เวลาตัดของจากระบบ C-Smile", "เวลาจ่าย PK ให้ฝ่ายผลิต",
            "รับ PK คืนจากผลิต", "สถานะ", "ความคืบหน้า (%)",
            "รวมเวลาเบิก-จ่าย (นาที)",
        ])

    return pd.DataFrame({
        "วันที่": view["request_date"],
        "PK No.": view["pk_number"],
        "Product Name": view["product_name"],
        "จำนวน (ชิ้น)": view["quantity"],
        "Lot No.": view["lot_number"],
        "ผู้เบิก": view["requester"],
        "Line ผลิต": view["production_line"],
        "หมายเหตุ": view["notes"],
        "เวลารับใบเบิก": view["เวลารับใบเบิก"],
        "เวลาตัดของจากระบบ C-Smile": view["เวลาตัดของ C-Smile"],
        "เวลาจ่าย PK ให้ฝ่ายผลิต": view["เวลาจ่าย PK"],
        "รับ PK คืนจากผลิต": view["เวลารับคืน PK"],
        "สถานะ": view["สถานะ"],
        "ความคืบหน้า (%)": view["Progress (%)"],
        "รวมเวลาเบิก-จ่าย (นาที)": view["เวลารับใบเบิกถึงจ่าย PK (นาที)"],
    })


def excel_bytes(df):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="PK Work Progress")
        ws = writer.sheets["PK Work Progress"]
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for cells in ws.columns:
            width = max(
                (len(str(cell.value)) for cell in cells if cell.value is not None),
                default=10,
            )
            ws.column_dimensions[cells[0].column_letter].width = min(max(width + 2, 12), 48)
    output.seek(0)
    return output.getvalue()


# ============================================================
# Login
# ============================================================

def login_page():
    st.markdown("<div style='height:8vh'></div>", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1.1, 1])
    with center:
        st.markdown(
            '<div class="panel"><div class="brand">📦 PK OUTPUT WORK PROGRESS</div>'
            '<div class="muted">เข้าสู่ระบบ</div></div>',
            unsafe_allow_html=True,
        )
        with st.form("login_form"):
            user = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_password")
            submit = st.form_submit_button("เข้าสู่ระบบ", type="primary", use_container_width=True)
        if submit:
            if user == USERNAME and password == PASSWORD:
                st.session_state["authenticated"] = True
                st.rerun()
            st.error("Username หรือ Password ไม่ถูกต้อง")


# ============================================================
# หน้า 1: บันทึกหลายรายการ
# ============================================================

def init_entry_rows():
    if "entry_rows" not in st.session_state:
        st.session_state["entry_rows"] = ["r1"]
        st.session_state["entry_counter"] = 2


def add_entry():
    number = st.session_state["entry_counter"]
    st.session_state["entry_rows"].append(f"r{number}")
    st.session_state["entry_counter"] = number + 1


def remove_entry(row_key):
    rows = st.session_state["entry_rows"]
    if len(rows) > 1 and row_key in rows:
        rows.remove(row_key)


def page_input():
    heading(
        "📝 บันทึกใบเบิก",
        "กรอกข้อมูล PK No. และรายการสินค้าแต่ละแถว แล้วบันทึกรับเรื่องพร้อมกัน",
    )
    init_entry_rows()

    headers = st.columns([2, 4, 1.5, 1.5, 2, 1.2, 1])
    for col, label in zip(
        headers,
        ["PK No.", "Product Name", "จำนวน", "Lot No.", "ผู้เบิก", "Line ผลิต", "ลบ"],
    ):
        with col:
            st.markdown(f"**{label}**")

    request_date = st.date_input("วันที่เบิก", value=now_thai().date(), key="entry_date")
    rows_to_save = []

    for index, row_key in enumerate(st.session_state["entry_rows"], start=1):
        st.markdown('<div class="entry-card">', unsafe_allow_html=True)
        cols = st.columns([2, 4, 1.5, 1.5, 2, 1.2, 1])

        with cols[0]:
            pk_number = st.text_input(
                "PK No.", key=f"pk_number_{row_key}",
                placeholder="PK2607-0034", label_visibility="collapsed",
            )
        with cols[1]:
            product = st.text_input(
                "Product Name", key=f"product_{row_key}",
                placeholder="ชื่อสินค้า / รหัสสินค้า", label_visibility="collapsed",
            )
        with cols[2]:
            quantity = st.number_input(
                "จำนวน", min_value=0, step=1, value=0,
                key=f"quantity_{row_key}", label_visibility="collapsed",
            )
        with cols[3]:
            lot = st.text_input(
                "Lot No.", key=f"lot_{row_key}",
                placeholder="Lot", label_visibility="collapsed",
            )
        with cols[4]:
            requester = st.text_input(
                "ผู้เบิก", key=f"requester_{row_key}",
                placeholder="ชื่อผู้เบิก", label_visibility="collapsed",
            )
        with cols[5]:
            line = st.selectbox(
                "Line ผลิต", PRODUCTION_LINES,
                key=f"line_{row_key}", label_visibility="collapsed",
            )
            if line == "อื่นๆ":
                st.text_input("ระบุไลน์", key=f"custom_line_{row_key}")
        with cols[6]:
            st.button(
                "ลบ", key=f"remove_{row_key}",
                disabled=len(st.session_state["entry_rows"]) == 1,
                on_click=remove_entry, args=(row_key,), use_container_width=True,
            )

        notes = st.text_input(
            "หมายเหตุ",
            key=f"notes_{row_key}",
            placeholder=f"หมายเหตุรายการ {index} (ถ้ามี)",
        )

        rows_to_save.append({
            "pk_number": pk_number.strip(),
            "product_name": product.strip(),
            "quantity": quantity,
            "lot_number": lot.strip(),
            "requester": requester.strip(),
            "production_line": line,
            "custom_line": st.session_state.get(f"custom_line_{row_key}", ""),
            "notes": notes.strip(),
        })
        st.markdown("</div>", unsafe_allow_html=True)

    add_col, save_col = st.columns([1, 4])
    with add_col:
        if st.button("➕ เพิ่มรายการเบิก", key="add_entry", use_container_width=True):
            beep()
            add_entry()
            st.rerun()

    with save_col:
        if st.button(
            "📥 บันทึกรับเรื่องทั้งหมด",
            type="primary",
            key="save_all_entries",
            use_container_width=True,
        ):
            beep()
            filled = [row for row in rows_to_save if row["pk_number"]]
            if not filled:
                st.error("กรุณากรอก PK No. อย่างน้อย 1 รายการ")
                return

            normalized = [row["pk_number"].casefold() for row in filled]
            duplicates = sorted({x for x in normalized if normalized.count(x) > 1})
            if duplicates:
                st.error("พบ PK No. ซ้ำในฟอร์ม: " + ", ".join(duplicates))
                return

            saved, errors = 0, []
            for row in filled:
                if row["production_line"] == "อื่นๆ":
                    row["production_line"] = row["custom_line"].strip()
                ok, message = save_request(row, request_date)
                if ok:
                    saved += 1
                else:
                    errors.append(message)

            if saved:
                st.success(f"บันทึกรับใบเบิกสำเร็จ {saved} รายการ")
            for error in errors:
                st.warning(error)
            if saved:
                st.rerun()


# ============================================================
# หน้า 2: อัปเดตขั้นตอนงาน
# ============================================================

def stage_action(request_id, column, stage_label):
    value = now_thai().isoformat(sep=" ", timespec="seconds")
    if update_stage(request_id, column, value):
        st.success(f"บันทึกเวลา{stage_label}แล้ว")
        beep()
        st.rerun()
    st.error("ไม่พบรายการที่ต้องการอัปเดต")


def page_workflow(df):
    heading("⚙️ จัดการสถานะ", "บันทึกเวลารับใบเบิก ตัดของ จ่าย PK และรับ PK คืน")

    active = df.loc[df["returned_at"].fillna("") == ""].copy()
    if active.empty:
        st.success("ไม่มีรายการค้างดำเนินการ")
        return

    options = {
        f"{row['pk_number']} · {row['product_name']} · {status_of(row.to_dict())}": int(row["id"])
        for _, row in active.iterrows()
    }
    selected = st.selectbox("เลือกรายการ", list(options), key="workflow_select")
    request_id = options[selected]
    row = active.loc[active["id"] == request_id].iloc[0].to_dict()

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown(
        f"**PK No.:** `{row['pk_number']}` · **สินค้า:** {row['product_name'] or '—'} · "
        f"**จำนวน:** {row['quantity']} · **Lot:** {row['lot_number'] or '—'}"
    )
    st.markdown(
        f"**ผู้เบิก:** {row['requester'] or '—'} · **Line:** "
        f"{row['production_line'] or '—'} · **สถานะ:** {status_of(row)}"
    )

    for column, label in STAGES:
        current = row.get(column)
        stage_col, time_col, button_col = st.columns([2, 3, 2])
        with stage_col:
            st.markdown(f"**{label}**")
        with time_col:
            st.caption(timestamp_text(current))
        with button_col:
            disabled = bool(current)
            if column == "cut_at":
                disabled = disabled or not bool(row.get("received_at"))
            elif column == "issued_at":
                disabled = disabled or not bool(row.get("cut_at"))
            elif column == "returned_at":
                disabled = disabled or not bool(row.get("issued_at"))

            button_text = "✅ บันทึกแล้ว" if current else f"⏱️ บันทึกเวลา"
            if st.button(
                button_text,
                key=f"stage_{column}_{request_id}",
                disabled=disabled,
                use_container_width=True,
            ):
                stage_action(request_id, column, label)

    st.progress(progress_of(row) / 100, text=f"ความคืบหน้า {progress_of(row)}%")
    st.markdown("</div>", unsafe_allow_html=True)

    with st.expander("✏️ แก้ไขรายละเอียดรายการ"):
        with st.form(f"edit_request_{request_id}"):
            c1, c2 = st.columns(2)
            with c1:
                edit_date = st.date_input(
                    "วันที่", value=pd.to_datetime(row["request_date"]).date(),
                    key=f"edit_date_{request_id}",
                )
                edit_pk = st.text_input(
                    "PK No.", value=row["pk_number"], key=f"edit_pk_{request_id}",
                )
                edit_product = st.text_input(
                    "Product Name", value=row["product_name"], key=f"edit_product_{request_id}",
                )
                edit_qty = st.number_input(
                    "จำนวน", min_value=0, value=float(row["quantity"]),
                    key=f"edit_qty_{request_id}",
                )
            with c2:
                edit_lot = st.text_input(
                    "Lot No.", value=row["lot_number"], key=f"edit_lot_{request_id}",
                )
                edit_requester = st.text_input(
                    "ผู้เบิก", value=row["requester"], key=f"edit_requester_{request_id}",
                )
                edit_line = st.text_input(
                    "Line ผลิต", value=row["production_line"], key=f"edit_line_{request_id}",
                )
                edit_notes = st.text_input(
                    "หมายเหตุ", value=row["notes"], key=f"edit_notes_{request_id}",
                )

            save_edit = st.form_submit_button("💾 บันทึกการแก้ไข")
        if save_edit:
            data = {
                "request_date": edit_date.isoformat(),
                "pk_number": edit_pk,
                "product_name": edit_product,
                "quantity": edit_qty,
                "lot_number": edit_lot,
                "requester": edit_requester,
                "production_line": edit_line,
                "notes": edit_notes,
            }
            if update_details(request_id, data):
                st.success("อัปเดตรายการแล้ว")
                st.rerun()
            else:
                st.error("บันทึกไม่สำเร็จ ตรวจสอบ PK No. ว่าซ้ำหรือไม่")

    with st.expander("🗑️ ลบรายการ"):
        confirm_delete = st.checkbox(
            "ยืนยันการลบรายการนี้",
            key=f"confirm_delete_{request_id}",
        )
        if st.button("ลบรายการ", key=f"delete_{request_id}", disabled=not confirm_delete):
            if delete_request(request_id):
                beep()
                st.success("ลบรายการแล้ว")
                st.rerun()


# ============================================================
# หน้า 3: Dashboard
# ============================================================

def page_dashboard(df):
    heading("📊 Dashboard", "ภาพรวม PK Output, การคืน PK และระยะเวลาจ่ายงาน")
    if df.empty:
        st.info("ยังไม่มีข้อมูลสำหรับแสดง Dashboard")
        return

    today = now_thai().date()
    start_default = today - timedelta(days=6)
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        start_date = st.date_input("ตั้งแต่วันที่", start_default, key="dash_start")
    with c2:
        end_date = st.date_input("ถึงวันที่", today, key="dash_end")
    with c3:
        line_filter = st.selectbox(
            "Line ผลิต", ["ทั้งหมด"] + sorted(df["production_line"].dropna().unique().tolist()),
            key="dash_line",
        )

    query = st.text_input("🔎 ค้นหา PK No. / สินค้า / Lot / ผู้เบิก", key="dash_search")
    view = filter_data(df, query, start_date, end_date, line_filter)
    if view.empty:
        st.info("ไม่พบรายการในช่วงหรือเงื่อนไขที่เลือก")
        return

    total_rows = len(view)
    total_qty = pd.to_numeric(view["quantity"], errors="coerce").fillna(0).sum()
    returned = int(view["returned_at"].fillna("").astype(str).str.strip().ne("").sum())
    waiting_return = int(
        (view["issued_at"].fillna("").astype(str).str.strip().ne(""))
        & (view["returned_at"].fillna("").astype(str).str.strip().eq(""))
    )
    issue_mins = view.apply(
        lambda r: elapsed_minutes(r.get("received_at"), r.get("issued_at")), axis=1
    ).dropna().tolist()
    avg_issue = sum(issue_mins) / len(issue_mins) if issue_mins else None

    cards = [
        ("รายการเบิก", f"{total_rows:,}", "จำนวนแถว PK"),
        ("จำนวนรวม (ชิ้น)", f"{total_qty:,.0f}", "ยอดตามตัวกรอง"),
        ("รอรับคืน", f"{waiting_return:,}", "จ่าย PK แล้ว ยังไม่คืน"),
        ("เวลาเบิก-จ่ายเฉลี่ย", duration_label(avg_issue), "รับเรื่อง → จ่าย PK"),
    ]
    metric_cols = st.columns(4)
    for col, (label, value, hint) in zip(metric_cols, cards):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{value}</div><div class="kpi-hint">{hint}</div></div>',
                unsafe_allow_html=True,
            )

    left, right = st.columns(2)
    with left:
        st.markdown("#### สถานะงาน")
        status_counts = view.apply(lambda r: status_of(r.to_dict()), axis=1).value_counts()
        if not status_counts.empty:
            chart = px.pie(
                names=status_counts.index,
                values=status_counts.values,
                hole=.55,
                color_discrete_sequence=["#16a34a", "#2563eb", "#f59e0b", "#94a3b8"],
            )
            chart.update_layout(
                margin=dict(l=8, r=8, t=10, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt"),
                showlegend=True,
            )
            st.plotly_chart(chart, use_container_width=True, key="status_donut")

    with right:
        st.markdown("#### จำนวน PK แยกตาม Line")
        line_stats = (
            view.groupby("production_line", as_index=False)
            .agg(รายการ=("pk_number", "count"), จำนวนชิ้น=("quantity", "sum"))
        )
        if not line_stats.empty:
            chart = px.bar(
                line_stats,
                x="production_line",
                y="รายการ",
                color_discrete_sequence=["#16a34a"],
                labels={"production_line": "Line ผลิต"},
            )
            chart.update_layout(
                margin=dict(l=8, r=8, t=10, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt"),
                xaxis_title="Line ผลิต",
                yaxis_title="จำนวนรายการ",
            )
            st.plotly_chart(chart, use_container_width=True, key="line_bar")

    enriched = enrich_data(view)
    st.markdown("#### รายการในช่วงที่เลือก")
    display = pd.DataFrame({
        "วันที่": enriched["request_date"],
        "PK No.": enriched["pk_number"],
        "Product Name": enriched["product_name"],
        "จำนวน": enriched["quantity"],
        "Lot No.": enriched["lot_number"],
        "ผู้เบิก": enriched["requester"],
        "Line": enriched["production_line"],
        "สถานะ": enriched["สถานะ"],
        "Progress (%)": enriched["Progress (%)"],
        "เวลาเบิก-จ่าย PK": enriched["เวลาเบิก-จ่าย PK"],
    })
    st.dataframe(display, use_container_width=True, hide_index=True, key="dashboard_table")


# ============================================================
# หน้า 4: ประวัติและส่งออก
# ============================================================

def page_history(df):
    heading("📄 ประวัติและส่งออกข้อมูล", "ค้นหา ตรวจสอบ Timeline และดาวน์โหลดรายงาน")
    if df.empty:
        st.info("ยังไม่มีข้อมูลในประวัติ")
        return

    c1, c2, c3 = st.columns([1, 1, 2])
    today = now_thai().date()
    with c1:
        start_date = st.date_input("ตั้งแต่วันที่", today - timedelta(days=30), key="history_start")
    with c2:
        end_date = st.date_input("ถึงวันที่", today, key="history_end")
    with c3:
        line_filter = st.selectbox(
            "Line ผลิต",
            ["ทั้งหมด"] + sorted(df["production_line"].dropna().unique().tolist()),
            key="history_line",
        )
    query = st.text_input("🔎 ค้นหา PK No. / สินค้า / Lot / ผู้เบิก", key="history_search")
    filtered = filter_data(df, query, start_date, end_date, line_filter)

    if filtered.empty:
        st.info("ไม่พบข้อมูลในเงื่อนไขที่เลือก")
        return

    view = enrich_data(filtered)
    display = pd.DataFrame({
        "วันที่": view["request_date"],
        "PK No.": view["pk_number"],
        "Product Name": view["product_name"],
        "จำนวน (ชิ้น)": view["quantity"],
        "Lot No.": view["lot_number"],
        "ผู้เบิก": view["requester"],
        "Line ผลิต": view["production_line"],
        "สถานะ": view.apply(lambda r: status_of(r.to_dict()), axis=1),
        "Progress (%)": view.apply(lambda r: progress_of(r.to_dict()), axis=1),
        "เวลารับใบเบิก": view["received_at"].apply(timestamp_text),
        "เวลาตัดของ": view["cut_at"].apply(timestamp_text),
        "เวลาจ่าย PK": view["issued_at"].apply(timestamp_text),
        "เวลารับคืน PK": view["returned_at"].apply(timestamp_text),
        "เวลาเบิก-จ่าย PK": view["เวลารับใบเบิกถึงจ่าย PK (นาที)"].apply(duration_label),
        "หมายเหตุ": view["notes"],
    })
    st.dataframe(display, use_container_width=True, hide_index=True, key="history_table")

    st.markdown("#### Timeline รายการ")
    options = {
        f"{row['pk_number']} · {row['product_name']}": row.to_dict()
        for _, row in filtered.iterrows()
    }
    selected = st.selectbox("เลือกรายการเพื่อดู Timeline", list(options), key="timeline_select")
    if st.button("📄 ดู Timeline", key="open_timeline"):
        record = options[selected]
        stages = [
            ("📥", "รับใบเบิก", record.get("received_at")),
            ("🖥️", "ตัดของจากระบบ C-Smile", record.get("cut_at")),
            ("📦", "จ่าย PK ให้ฝ่ายผลิต", record.get("issued_at")),
            ("↩️", "รับ PK คืนจากฝ่ายผลิต", record.get("returned_at")),
        ]
        with st.container(border=True):
            st.subheader(f"PK No. {record['pk_number']}")
            st.write(f"สินค้า: {record['product_name']} · จำนวน: {record['quantity']}")
            for icon, label, value in stages:
                st.markdown(
                    f'<div class="timeline-card">{icon} <span class="timeline-label">{label}</span>'
                    f'<div class="timeline-time">{timestamp_text(value)}</div></div>',
                    unsafe_allow_html=True,
                )
            st.success(f"Progress {progress_of(record)}% · {status_of(record)}")

    st.markdown("#### ดาวน์โหลดรายงาน")
    report = export_frame(filtered)
    xlsx = excel_bytes(report)
    csv = report.to_csv(index=False).encode("utf-8-sig")
    a, b = st.columns(2)
    with a:
        st.download_button(
            "📥 ดาวน์โหลด Excel",
            data=xlsx,
            file_name="PK_Output_Work_Progress.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="download_excel",
            use_container_width=True,
        )
    with b:
        st.download_button(
            "📥 ดาวน์โหลด CSV",
            data=csv,
            file_name="PK_Output_Work_Progress.csv",
            mime="text/csv",
            key="download_csv",
            use_container_width=True,
        )


# ============================================================
# Main
# ============================================================

def main():
    apply_theme()
    init_db()

    if not st.session_state.get("authenticated", False):
        login_page()
        return

    topbar()
    with st.sidebar:
        st.markdown("### 📦 PK OUTPUT")
        st.markdown(f"ผู้ใช้งาน: **{DISPLAY_NAME}**")
        page = st.radio(
            "เมนู",
            [
                "📝 บันทึกใบเบิก",
                "⚙️ จัดการสถานะ",
                "📊 Dashboard",
                "📄 ประวัติและส่งออก",
            ],
            key="navigation",
        )
        st.divider()
        if st.button("ออกจากระบบ", key="logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

    df = load_requests()

    if page == "📝 บันทึกใบเบิก":
        page_input()
    elif page == "⚙️ จัดการสถานะ":
        page_workflow(df)
    elif page == "📊 Dashboard":
        page_dashboard(df)
    else:
        page_history(df)

    st.markdown(
        '<div class="footer">PK OUTPUT WORK PROGRESS · BUSINESS MANAGEMENT SYSTEM</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
