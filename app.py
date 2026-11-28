# app.py
# ติดตั้ง: pip install streamlit pandas plotly pytz openpyxl
# รัน: streamlit run app.py

from io import BytesIO
from datetime import datetime, timedelta, time
import html
import sqlite3

import pandas as pd
import plotly.express as px
import pytz
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="SMART WAREHOUSE",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "smart_warehouse.db"
BANGKOK = pytz.timezone("Asia/Bangkok")
CUTOFF_TIME = time(16, 0)
USERNAME = "lNWBOOM"
PASSWORD = "Boomkub555"
DISPLAY_NAME = "Admin"

DEPARTMENTS = [
    "PD", "ธุรการPD", "จัดซื้อ", "วางแผน", "RD", "บัญชี", "ขนส่ง",
    "คลังสินค้าสำเร็จรูป", "CS", "คลังวัตถุดิบ&แพคเกจจิ้ง", "อื่นๆ",
]
PRODUCTION_LINES = [f"L{i}" for i in range(1, 11)]
RETURN_COLUMNS = ["id", "job_no", "return_type", "qty", "return_note", "created_at"]

THEMES = {
    "🟢 Enterprise Green & White": {
        "bg": "#f8fafc", "panel": "#ffffff", "text": "#1e293b",
        "muted": "#64748b", "border": "#e2e8f0", "accent": "#16a34a",
        "hover": "#15803d", "soft": "#f0fdf4", "shadow": "rgba(15,23,42,.06)",
        "plot": "#334155",
    },
    "☀️ Clean Light": {
        "bg": "#f8fafc", "panel": "#ffffff", "text": "#1e293b",
        "muted": "#64748b", "border": "#e2e8f0", "accent": "#2563eb",
        "hover": "#1d4ed8", "soft": "#eff6ff", "shadow": "rgba(15,23,42,.05)",
        "plot": "#334155",
    },
    "🌙 Smart Dark": {
        "bg": "#0b1120", "panel": "#151f32", "text": "#e5edf8",
        "muted": "#9aa9c0", "border": "#293750", "accent": "#579bff",
        "hover": "#367fe8", "soft": "#1c2940", "shadow": "rgba(0,0,0,.2)",
        "plot": "#dbeafe",
    },
}


# ============================================================
# Theme and helpers
# ============================================================

def apply_theme(theme_name):
    theme = THEMES.get(theme_name, THEMES["🟢 Enterprise Green & White"])
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');
        :root {{
          --bg:{theme["bg"]};--panel:{theme["panel"]};--text:{theme["text"]};
          --muted:{theme["muted"]};--border:{theme["border"]};
          --accent:{theme["accent"]};--hover:{theme["hover"]};
          --soft:{theme["soft"]};--shadow:{theme["shadow"]};
        }}
        html,body,[class*="css"],button,input,textarea,select {{
          font-family:'Prompt',sans-serif !important;
        }}
        .stApp {{color:var(--text);background:var(--bg);}}
        [data-testid="stHeader"] {{background:var(--bg);}}
        [data-testid="stSidebar"] {{background:var(--panel);border-right:1px solid var(--border);}}
        [data-testid="stSidebar"] * {{color:var(--text);}}
        .topbar,.panel,.entry-card,.kpi-card,.timeline-card {{
          border:1px solid var(--border);border-radius:12px;background:var(--panel);
          box-shadow:0 10px 30px var(--shadow);
        }}
        .topbar {{display:flex;align-items:center;justify-content:space-between;gap:14px;
          padding:16px 20px;margin:4px 0 20px;}}
        .brand {{font-size:20px;font-weight:700;color:var(--text);}}
        .brand-subtitle,.page-title p {{font-size:13px;color:var(--muted);margin:3px 0 0;}}
        .pill {{border-radius:999px;padding:7px 12px;font-size:13px;font-weight:600;}}
        .profile-pill {{color:#15803d;background:#f0fdf4;border:1px solid #bbf7d0;}}
        .clock-pill {{color:var(--accent);background:var(--soft);border:1px solid var(--border);}}
        .page-title {{margin:4px 0 18px;}}
        .page-title h1 {{font-size:27px;color:var(--text);margin:0;font-weight:700;}}
        .panel {{padding:18px;margin:8px 0 16px;}}
        .entry-card {{padding:14px;margin:10px 0;}}
        .kpi-card {{height:100%;min-height:108px;padding:16px 18px;}}
        .kpi-label {{font-size:13px;color:var(--muted);}}
        .kpi-value {{font-size:25px;color:var(--text);font-weight:700;margin-top:6px;}}
        .kpi-hint,.muted {{font-size:12px;color:var(--muted);}}
        .timeline-card {{padding:14px;margin:8px 0;}}
        .timeline-label {{font-size:12px;color:var(--muted);}}
        .timeline-time {{font-size:15px;font-weight:600;color:var(--text);}}
        .footer {{text-align:center;color:var(--muted);font-size:11px;padding:22px 0;}}
        div.stButton>button,div.stDownloadButton>button {{
          border-radius:10px !important;transition:transform .16s,box-shadow .16s;
        }}
        div.stButton>button:hover,div.stDownloadButton>button:hover {{
          transform:translateY(-1px);box-shadow:0 7px 16px var(--shadow);
        }}
        button[kind="primary"] {{color:white !important;border:0 !important;
          background:linear-gradient(110deg,var(--accent),var(--hover)) !important;}}
        div[data-testid="stTextInput"] input,div[data-testid="stNumberInput"] input,
        div[data-testid="stDateInput"] input,div[data-testid="stTimeInput"] input,
        div[data-testid="stSelectbox"] div[data-baseweb="select"]>div {{
          border-radius:10px !important;background:var(--panel);color:var(--text);
        }}
        div[data-testid="stDataFrame"] {{border:1px solid var(--border);border-radius:12px;overflow:hidden;}}
        </style>
        """,
        unsafe_allow_html=True,
    )


def heading(title, subtitle=""):
    st.markdown(
        f'<div class="page-title"><h1>{html.escape(str(title))}</h1>'
        f'<p>{html.escape(str(subtitle))}</p></div>',
        unsafe_allow_html=True,
    )


def now_thai():
    return datetime.now(BANGKOK).replace(microsecond=0)


def parse_datetime(value):
    if value is None or pd.isna(value) or not str(value).strip():
        return None
    try:
        parsed = pd.to_datetime(value, errors="coerce")
        if pd.isna(parsed):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.tz_localize(BANGKOK)
        else:
            parsed = parsed.tz_convert(BANGKOK)
        return parsed.to_pydatetime()
    except (TypeError, ValueError, AttributeError):
        return None


def format_datetime(value):
    parsed = parse_datetime(value)
    return parsed.strftime("%Y-%m-%d %H:%M:%S") if parsed else "—"


def minutes_between(start, end):
    first, last = parse_datetime(start), parse_datetime(end)
    if not first or not last:
        return None
    return (last - first).total_seconds() / 60


def duration_text(value):
    if value is None or pd.isna(value):
        return "—"
    try:
        mins = max(0, int(round(float(value))))
    except (TypeError, ValueError, OverflowError):
        return "—"
    hours, remainder = divmod(mins, 60)
    if hours and remainder:
        return f"{hours} ชม. {remainder} นาที"
    return f"{hours} ชม." if hours else f"{remainder} นาที"


def is_late(value):
    parsed = parse_datetime(value)
    return bool(parsed and parsed.time() > CUTOFF_TIME)


def request_status(row):
    if row.get("cancelled_at"):
        return "🔴 ยกเลิก"
    if row.get("handover_time"):
        return "✅ ส่งมอบแล้ว"
    if row.get("finish_pick_time"):
        return "🔵 จัดเสร็จ / รอส่งมอบ"
    if row.get("start_pick_time"):
        return "🟡 กำลังจัด"
    return "🟠 รอจัด"


def progress_percent(row):
    if row.get("handover_time"):
        return 100
    if row.get("finish_pick_time"):
        return 75
    if row.get("start_pick_time"):
        return 50
    if row.get("created_at"):
        return 25
    return 0


def play_click():
    components.html(
        """
        <script>
        try{
          const c=new(window.AudioContext||window.webkitAudioContext)();
          const o=c.createOscillator(),g=c.createGain();
          o.type="sine";o.frequency.setValueAtTime(760,c.currentTime);
          o.frequency.exponentialRampToValueAtTime(420,c.currentTime+.045);
          g.gain.setValueAtTime(.08,c.currentTime);
          g.gain.exponentialRampToValueAtTime(.006,c.currentTime+.05);
          o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+.05);
          o.onended=()=>c.close();
        }catch(e){}
        </script>
        """,
        height=0,
    )


def render_topbar():
    components.html(
        """
        <div style="text-align:right;color:#15803d;font:600 13px Arial">
          <span id="thai-clock">เวลาไทย</span>
        </div>
        <script>
        const el=document.getElementById("thai-clock");
        function tick(){
          el.textContent=new Intl.DateTimeFormat("th-TH",{
            timeZone:"Asia/Bangkok",dateStyle:"medium",timeStyle:"medium"
          }).format(new Date());
        }
        tick();setInterval(tick,1000);
        </script>
        """,
        height=34,
    )
    st.markdown(
        """
        <div class="topbar">
          <div><div class="brand">📦 SMART WAREHOUSE</div>
          <div class="brand-subtitle">Requisition · Picking · Handover · Returns</div></div>
          <div style="display:flex;gap:10px;flex-wrap:wrap">
            <span class="pill clock-pill">เวลาไทย · Asia/Bangkok</span>
            <span class="pill profile-pill">● Administrator</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# Database and schema update
# ============================================================

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = connect_db()
    try:
        # สร้างตารางหลักก่อนเพิ่ม index หรือ query ที่อ้างอิงตาราง
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS requisitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_number TEXT NOT NULL DEFAULT '',
                department TEXT NOT NULL DEFAULT '',
                line TEXT NOT NULL DEFAULT '',
                item_name TEXT NOT NULL DEFAULT '',
                quantity REAL NOT NULL DEFAULT 0,
                issued_qty REAL NOT NULL DEFAULT 0,
                backorder_qty REAL NOT NULL DEFAULT 0,
                fg_qty REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT '',
                start_pick_time TEXT NOT NULL DEFAULT '',
                finish_pick_time TEXT NOT NULL DEFAULT '',
                handover_time TEXT NOT NULL DEFAULT '',
                pd_receiver TEXT NOT NULL DEFAULT '',
                cancelled_at TEXT NOT NULL DEFAULT '',
                cancelled_by TEXT NOT NULL DEFAULT '',
                cancel_reason TEXT NOT NULL DEFAULT '',
                return_type TEXT NOT NULL DEFAULT '',
                return_note TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.commit()

        # เพิ่มคอลัมน์ที่อาจไม่มีในฐานข้อมูลเดิม
        required = {
            "job_number": "TEXT NOT NULL DEFAULT ''",
            "department": "TEXT NOT NULL DEFAULT ''",
            "line": "TEXT NOT NULL DEFAULT ''",
            "item_name": "TEXT NOT NULL DEFAULT ''",
            "quantity": "REAL NOT NULL DEFAULT 0",
            "issued_qty": "REAL NOT NULL DEFAULT 0",
            "backorder_qty": "REAL NOT NULL DEFAULT 0",
            "fg_qty": "REAL NOT NULL DEFAULT 0",
            "created_at": "TEXT NOT NULL DEFAULT ''",
            "start_pick_time": "TEXT NOT NULL DEFAULT ''",
            "finish_pick_time": "TEXT NOT NULL DEFAULT ''",
            "handover_time": "TEXT NOT NULL DEFAULT ''",
            "pd_receiver": "TEXT NOT NULL DEFAULT ''",
            "cancelled_at": "TEXT NOT NULL DEFAULT ''",
            "cancelled_by": "TEXT NOT NULL DEFAULT ''",
            "cancel_reason": "TEXT NOT NULL DEFAULT ''",
            "return_type": "TEXT NOT NULL DEFAULT ''",
            "return_note": "TEXT NOT NULL DEFAULT ''",
            "created_by": "TEXT NOT NULL DEFAULT ''",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        }
        req_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(requisitions)")
        }
        for name, definition in required.items():
            if name not in req_columns:
                conn.execute(
                    f"ALTER TABLE requisitions ADD COLUMN {name} {definition}"
                )
        conn.commit()

        # สำคัญ: สร้าง returns ให้เรียบร้อยก่อน index และก่อน query ใด ๆ
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_no TEXT,
                return_type TEXT,
                qty INTEGER,
                return_note TEXT,
                created_at TEXT
            )
            """
        )
        conn.commit()

        # คอลัมน์นี้เชื่อมรายการคืนกับบรรทัดสินค้า กรณี JOB มีหลายรายการ
        return_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(returns)")
        }
        if "requisition_id" not in return_columns:
            conn.execute("ALTER TABLE returns ADD COLUMN requisition_id INTEGER")
        conn.commit()

        # สร้าง index หลังจากสร้างตาราง requisitions และ returns แล้วเท่านั้น
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_req_job ON requisitions(job_number)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_req_created ON requisitions(created_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_returns_job ON returns(job_no)"
        )
        conn.commit()

        # อัปเดตยอดค้างส่งจากยอดเบิกและยอดจ่ายจริง
        conn.execute(
            """
            UPDATE requisitions
            SET backorder_qty=MAX(COALESCE(quantity,0)-COALESCE(issued_qty,0),0)
            """
        )
        conn.commit()
    finally:
        conn.close()


def load_data():
    conn = connect_db()
    try:
        df = pd.read_sql_query(
            """
            SELECT r.*,
                   COALESCE(x.returned_qty,0) AS returned_qty,
                   COALESCE(x.good_return_qty,0) AS good_return_qty,
                   COALESCE(x.waste_return_qty,0) AS waste_return_qty
            FROM requisitions r
            LEFT JOIN (
                SELECT requisition_id,
                       SUM(qty) AS returned_qty,
                       SUM(CASE WHEN return_type='PD-RET' THEN qty ELSE 0 END) AS good_return_qty,
                       SUM(CASE WHEN return_type='PD-WASTE' THEN qty ELSE 0 END) AS waste_return_qty
                FROM returns
                WHERE requisition_id IS NOT NULL
                GROUP BY requisition_id
            ) x ON x.requisition_id=r.id
            ORDER BY r.created_at DESC,r.id DESC
            """,
            conn,
        )
    finally:
        conn.close()

    if not df.empty:
        numbers = [
            "quantity", "issued_qty", "backorder_qty", "fg_qty",
            "returned_qty", "good_return_qty", "waste_return_qty",
        ]
        for column in numbers:
            df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0)

        df["status"] = df.apply(lambda row: request_status(row.to_dict()), axis=1)
        df["late"] = df["created_at"].apply(is_late)
        df["processing_minutes"] = df.apply(
            lambda row: minutes_between(row.get("start_pick_time"), row.get("finish_pick_time")),
            axis=1,
        )
        df["waiting_pd_minutes"] = df.apply(
            lambda row: minutes_between(row.get("finish_pick_time"), row.get("handover_time")),
            axis=1,
        )
        df["warehouse_total_minutes"] = df.apply(
            lambda row: minutes_between(row.get("created_at"), row.get("finish_pick_time")),
            axis=1,
        )
        df["net_pk_used"] = (df["issued_qty"] - df["returned_qty"]).clip(lower=0)
        df["variance_pct"] = df.apply(
            lambda row: (
                (row["net_pk_used"] - row["fg_qty"]) / row["fg_qty"] * 100
                if row["fg_qty"] > 0 else None
            ),
            axis=1,
        )
    else:
        for column in [
            "status", "late", "processing_minutes", "waiting_pd_minutes",
            "warehouse_total_minutes", "returned_qty", "good_return_qty",
            "waste_return_qty", "net_pk_used", "variance_pct",
        ]:
            df[column] = pd.Series(dtype="object")
    return df


def load_returns():
    """คืนข้อมูลรายการคืน หรือ DataFrame ว่าง หาก query/table ใช้งานไม่ได้."""
    try:
        conn = connect_db()
        try:
            returns_df = pd.read_sql_query(
                """
                SELECT id,job_no,return_type,qty,return_note,created_at
                FROM returns
                ORDER BY created_at DESC,id DESC
                """,
                conn,
            )
        finally:
            conn.close()
        return returns_df
    except Exception:
        return pd.DataFrame(columns=RETURN_COLUMNS)


def insert_request(item, created_at):
    job = str(item.get("job_number", "")).strip()
    department = str(item.get("department", "")).strip()
    line = str(item.get("line", "")).strip() if department == "PD" else ""
    quantity = max(0, float(item.get("quantity") or 0))
    issued_qty = max(0, float(item.get("issued_qty") or 0))

    if not job:
        return False, "กรุณาระบุรหัส JOB"

    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO requisitions (
                job_number,department,line,item_name,quantity,issued_qty,
                backorder_qty,fg_qty,created_at,created_by,updated_at
            ) VALUES (?,?,?,?,?,?,?,0,?,?,?)
            """,
            (
                job, department, line, str(item.get("item_name", "")).strip(),
                quantity, issued_qty, max(quantity - issued_qty, 0),
                created_at, DISPLAY_NAME,
                now_thai().isoformat(sep=" ", timespec="seconds"),
            ),
        )
        conn.commit()
        return True, "บันทึกแล้ว"
    except sqlite3.Error as exc:
        return False, f"บันทึกไม่สำเร็จ: {exc}"
    finally:
        conn.close()


def update_requisition_times(
    request_id,
    start_pick_time=None,
    finish_pick_time=None,
    issued_qty=None,
    handover_time=None,
    pd_receiver=None,
):
    conn = connect_db()
    try:
        old = conn.execute(
            "SELECT * FROM requisitions WHERE id=?",
            (int(request_id),),
        ).fetchone()
        if not old:
            return False

        start_value = start_pick_time if start_pick_time is not None else old["start_pick_time"]
        finish_value = finish_pick_time if finish_pick_time is not None else old["finish_pick_time"]
        handover_value = handover_time if handover_time is not None else old["handover_time"]
        receiver_value = pd_receiver if pd_receiver is not None else old["pd_receiver"]
        issue_value = float(issued_qty) if issued_qty is not None else float(old["issued_qty"] or 0)
        backorder = max(float(old["quantity"] or 0) - issue_value, 0)

        cursor = conn.execute(
            """
            UPDATE requisitions
            SET start_pick_time=?,finish_pick_time=?,handover_time=?,pd_receiver=?,
                issued_qty=?,backorder_qty=?,updated_at=?
            WHERE id=?
            """,
            (
                start_value or "", finish_value or "", handover_value or "",
                receiver_value or "", issue_value, backorder,
                now_thai().isoformat(sep=" ", timespec="seconds"), int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def save_cancellation(request_id, cancelled_by, reason):
    conn = connect_db()
    try:
        now_text = now_thai().isoformat(sep=" ", timespec="seconds")
        cursor = conn.execute(
            """
            UPDATE requisitions
            SET cancelled_at=?,cancelled_by=?,cancel_reason=?,updated_at=?
            WHERE id=?
            """,
            (now_text, cancelled_by.strip(), reason.strip(), now_text, int(request_id)),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def save_fg_quantity(request_id, quantity):
    conn = connect_db()
    try:
        cursor = conn.execute(
            "UPDATE requisitions SET fg_qty=?,updated_at=? WHERE id=?",
            (
                max(0, float(quantity)),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def add_return(request_id, job_number, return_type, quantity, note):
    if return_type not in ("PD-RET", "PD-WASTE") or float(quantity) <= 0:
        return False, "เลือกประเภทคืนและระบุจำนวนที่มากกว่า 0"

    conn = connect_db()
    try:
        created = now_thai().isoformat(sep=" ", timespec="seconds")
        conn.execute(
            """
            INSERT INTO returns (job_no,return_type,qty,return_note,created_at,requisition_id)
            VALUES (?,?,?,?,?,?)
            """,
            (
                str(job_number), return_type, int(quantity), note.strip(),
                created, int(request_id),
            ),
        )
        conn.execute(
            """
            UPDATE requisitions SET return_type=?,return_note=?,updated_at=?
            WHERE id=?
            """,
            (return_type, note.strip(), created, int(request_id)),
        )
        conn.commit()
        return True, "บันทึกรายการคืนแล้ว"
    except sqlite3.Error as exc:
        return False, f"บันทึกคืนไม่สำเร็จ: {exc}"
    finally:
        conn.close()


# ============================================================
# Filter / display / export helpers
# ============================================================

def filter_data(df, query="", start_date=None, end_date=None):
    if df is None or df.empty:
        return pd.DataFrame(columns=(df.columns if df is not None else []))

    result = df.copy()
    dates = pd.to_datetime(result["created_at"], errors="coerce")
    try:
        if dates.dt.tz is not None:
            dates = dates.dt.tz_convert(BANGKOK).dt.tz_localize(None)
    except (AttributeError, TypeError):
        pass

    if start_date:
        result = result.loc[dates.loc[result.index].dt.date >= start_date]
    if end_date:
        result = result.loc[dates.loc[result.index].dt.date <= end_date]

    search = str(query or "").strip().casefold()
    if search:
        cols = [
            col for col in [
                "job_number", "department", "line", "item_name",
                "pd_receiver", "cancel_reason",
            ] if col in result.columns
        ]
        if cols:
            mask = result[cols].fillna("").astype(str).apply(
                lambda col: col.str.casefold().str.contains(search, regex=False)
            ).any(axis=1)
            result = result.loc[mask]
    return result.copy()


def render_filters(df, prefix):
    today = now_thai().date()
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        start = st.date_input(
            "ตั้งแต่วันที่", today - timedelta(days=30), key=f"{prefix}_start"
        )
    with c2:
        end = st.date_input("ถึงวันที่", today, key=f"{prefix}_end")
    with c3:
        query = st.text_input("🔎 ค้นหา JOB / สินค้า / แผนก / ผู้รับ", key=f"{prefix}_search")
    return filter_data(df, query, start, end)


def export_frame(df):
    if df.empty:
        return pd.DataFrame()
    return pd.DataFrame({
        "เลขที่ JOB": df["job_number"],
        "แผนก": df["department"],
        "ไลน์ผลิต": df["line"],
        "รายการสินค้า": df["item_name"],
        "ยอดเบิก": df["quantity"],
        "จำนวนจ่ายจริง": df["issued_qty"],
        "จำนวนค้างส่ง": df["backorder_qty"],
        "ยอดผลิต FG": df["fg_qty"],
        "ยอดคืนทั้งหมด": df["returned_qty"],
        "คืนของดี PD-RET": df["good_return_qty"],
        "คืนของเสีย PD-WASTE": df["waste_return_qty"],
        "ผู้รับมอบ": df["pd_receiver"],
        "เวลารับใบเบิก": df["created_at"].apply(format_datetime),
        "เวลาเริ่มจัด": df["start_pick_time"].apply(format_datetime),
        "เวลาจัดเสร็จ": df["finish_pick_time"].apply(format_datetime),
        "เวลาส่งมอบ": df["handover_time"].apply(format_datetime),
        "สถานะ": df.apply(lambda row: request_status(row.to_dict()), axis=1),
        "หมายเหตุคืน": df["return_note"],
        "ผู้สั่งยกเลิก": df["cancelled_by"],
        "สาเหตุยกเลิก": df["cancel_reason"],
    })


def make_excel(data):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        data.to_excel(writer, index=False, sheet_name="รายงานคลังสินค้า")
        sheet = writer.sheets["รายงานคลังสินค้า"]
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cells in sheet.columns:
            longest = max(
                (len(str(cell.value)) for cell in cells if cell.value is not None),
                default=10,
            )
            sheet.column_dimensions[cells[0].column_letter].width = min(max(longest + 2, 12), 45)
    output.seek(0)
    return output.getvalue()


def show_table(df, key):
    if df.empty:
        st.info("ไม่มีข้อมูลในตัวกรองนี้")
        return
    display = pd.DataFrame({
        "JOB": df["job_number"],
        "แผนก": df["department"],
        "ไลน์": df["line"],
        "สินค้า": df["item_name"],
        "ยอดเบิก": df["quantity"],
        "จ่ายจริง": df["issued_qty"],
        "ค้างส่ง": df["backorder_qty"].apply(
            lambda qty: f"ค้างส่ง {qty:g} ชิ้น" if qty else "—"
        ),
        "สถานะ": df.apply(lambda row: request_status(row.to_dict()), axis=1),
        "ความคืบหน้า": df.apply(lambda row: progress_percent(row.to_dict()), axis=1),
        "รับใบเบิก": df["created_at"].apply(format_datetime),
        "เริ่มจัด": df["start_pick_time"].apply(format_datetime),
        "จัดเสร็จ": df["finish_pick_time"].apply(format_datetime),
        "ส่งมอบ": df["handover_time"].apply(format_datetime),
    })
    st.dataframe(display, use_container_width=True, hide_index=True, key=key)


def timeline_dialog(row):
    @st.dialog("📄 Timeline Slip", width="large")
    def show():
        st.markdown(
            f"""<div class="panel"><b style="font-size:20px">JOB
            {html.escape(str(row.get('job_number', '')))}</b><br>
            {html.escape(str(row.get('item_name') or '—'))} ·
            ยอดเบิก {float(row.get('quantity') or 0):g} ·
            จ่ายจริง {float(row.get('issued_qty') or 0):g} ·
            ค้างส่ง {float(row.get('backorder_qty') or 0):g}</div>""",
            unsafe_allow_html=True,
        )
        events = [
            ("📥", "T1 · รับใบเบิก", row.get("created_at")),
            ("⏱️", "T2 · เริ่มจัดของ", row.get("start_pick_time")),
            ("📦", "T3 · จัดเสร็จ / วาง Staging", row.get("finish_pick_time")),
            (
                "🟢",
                f"T4 · ส่งมอบสำเร็จ · {row.get('pd_receiver') or 'ยังไม่ส่งมอบ'}",
                row.get("handover_time"),
            ),
        ]
        for icon, label, value in events:
            st.markdown(
                f"""<div class="timeline-card">{icon}
                <div class="timeline-label">{html.escape(label)}</div>
                <div class="timeline-time">{html.escape(format_datetime(value))}</div>
                </div>""",
                unsafe_allow_html=True,
            )
        st.markdown(
            f"""<div class="panel">
            <b>เวลาจัดคลัง T2→T3:</b> {duration_text(row.get('processing_minutes'))}<br>
            <b>เวลารอ PD T3→T4:</b> {duration_text(row.get('waiting_pd_minutes'))}
            </div>""",
            unsafe_allow_html=True,
        )
        if row.get("cancelled_at"):
            st.error(
                f"ยกเลิกโดย {row.get('cancelled_by') or '—'} · "
                f"{row.get('cancel_reason') or 'ไม่ระบุสาเหตุ'}"
            )
        if st.button("ปิด", key=f"close_timeline_{row['id']}"):
            st.rerun()
    show()


# ============================================================
# Login
# ============================================================

def login_page():
    st.markdown("<div style='height:8vh'></div>", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1.1, 1])
    with center:
        st.markdown(
            '<div class="panel"><div class="brand">📦 SMART WAREHOUSE</div>'
            '<div class="muted">เข้าสู่ระบบ</div></div>',
            unsafe_allow_html=True,
        )
        with st.form("login_form"):
            user = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button(
                "เข้าสู่ระบบ", type="primary", use_container_width=True
            )
        if submitted:
            if user == USERNAME and password == PASSWORD:
                st.session_state["authenticated"] = True
                st.rerun()
            st.error("Username หรือ Password ไม่ถูกต้อง")


# ============================================================
# หน้า 1: บันทึกหลายรายการ
# ============================================================

def init_entry_rows():
    if "entry_rows" not in st.session_state:
        st.session_state["entry_rows"] = ["row_1"]
        st.session_state["entry_counter"] = 2


def add_entry_row():
    number = st.session_state["entry_counter"]
    st.session_state["entry_rows"].append(f"row_{number}")
    st.session_state["entry_counter"] = number + 1


def remove_entry_row(row_id):
    rows = st.session_state["entry_rows"]
    if len(rows) > 1 and row_id in rows:
        rows.remove(row_id)


def page_input():
    heading("📝 บันทึกใบเบิก", "กรอกหลาย JOB และสินค้าในหน้าเดียว พร้อมคำนวณ Backorder")
    init_entry_rows()

    if st.button("➕ เพิ่มรายการเบิก", key="add_entry"):
        play_click()
        add_entry_row()
        st.rerun()

    headers = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])
    for col, label in zip(
        headers,
        ["รหัส JOB", "แผนก", "ไลน์ผลิต", "รายการสินค้า", "จำนวนเบิก", "จ่ายจริง", "ลบ"],
    ):
        with col:
            st.markdown(f"**{label}**")

    for row_id in st.session_state["entry_rows"]:
        st.markdown('<div class="entry-card">', unsafe_allow_html=True)
        cols = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])

        with cols[0]:
            st.text_input(
                "JOB", key=f"job_{row_id}", placeholder="JOB-6901",
                label_visibility="collapsed",
            )
        with cols[1]:
            dept_key = f"dept_{row_id}"
            if dept_key not in st.session_state:
                old_dept = st.session_state.get("last_dept", "PD")
                st.session_state[dept_key] = old_dept if old_dept in DEPARTMENTS else "PD"
            department = st.selectbox(
                "แผนก", DEPARTMENTS, key=dept_key, label_visibility="collapsed"
            )
            if department == "อื่นๆ":
                st.text_input("ระบุแผนก", key=f"custom_dept_{row_id}")
        with cols[2]:
            if department == "PD":
                line_key = f"line_{row_id}"
                if line_key not in st.session_state:
                    st.session_state[line_key] = "L1"
                st.selectbox(
                    "ไลน์", PRODUCTION_LINES, key=line_key,
                    label_visibility="collapsed",
                )
            else:
                st.markdown('<div style="padding:8px;color:#94a3b8">—</div>', unsafe_allow_html=True)
        with cols[3]:
            st.text_input(
                "สินค้า", key=f"item_{row_id}",
                placeholder="ชื่อ / รหัสสินค้า", label_visibility="collapsed",
            )
        with cols[4]:
            requested = st.number_input(
                "จำนวนเบิก", min_value=0, step=1, value=0,
                key=f"requested_{row_id}", label_visibility="collapsed",
            )
        with cols[5]:
            issued = st.number_input(
                "จ่ายจริง", min_value=0, step=1, value=0,
                key=f"issued_{row_id}", label_visibility="collapsed",
            )
        with cols[6]:
            st.button(
                "ลบ", key=f"remove_{row_id}",
                disabled=len(st.session_state["entry_rows"]) <= 1,
                on_click=remove_entry_row, args=(row_id,),
                use_container_width=True,
            )

        remaining = max(float(requested) - float(issued), 0)
        if remaining:
            st.markdown(
                f'<span style="background:#fee2e2;color:#b91c1c;padding:4px 10px;'
                f'border-radius:999px;font-size:12px">ค้างส่ง {remaining:g} ชิ้น</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span style="background:#dcfce7;color:#166534;padding:4px 10px;'
                'border-radius:999px;font-size:12px">จ่ายครบตามจำนวน</span>',
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    if st.button(
        "📥 บันทึกรับเรื่องทั้งหมด",
        type="primary",
        key="save_all",
        use_container_width=True,
    ):
        play_click()
        rows = []
        for row_id in st.session_state["entry_rows"]:
            job = str(st.session_state.get(f"job_{row_id}", "")).strip()
            if not job:
                continue
            dept_choice = st.session_state.get(f"dept_{row_id}", "PD")
            department = (
                str(st.session_state.get(f"custom_dept_{row_id}", "")).strip() or "อื่นๆ"
                if dept_choice == "อื่นๆ" else dept_choice
            )
            line = st.session_state.get(f"line_{row_id}", "") if department == "PD" else ""
            rows.append({
                "job_number": job,
                "department": department,
                "line": line,
                "item_name": str(st.session_state.get(f"item_{row_id}", "")).strip(),
                "quantity": st.session_state.get(f"requested_{row_id}", 0),
                "issued_qty": st.session_state.get(f"issued_{row_id}", 0),
            })

        if not rows:
            st.error("กรุณาระบุรหัส JOB อย่างน้อยหนึ่งรายการ")
        else:
            created = now_thai().isoformat(sep=" ", timespec="seconds")
            success_count, errors = 0, []
            for row in rows:
                ok, message = insert_request(row, created)
                if ok:
                    success_count += 1
                else:
                    errors.append(message)
            if success_count:
                st.session_state["last_dept"] = rows[-1]["department"]
                st.success(f"บันทึกรับเรื่องสำเร็จ {success_count} รายการ")
            for error in errors:
                st.warning(error)
            if success_count:
                st.rerun()


# ============================================================
# หน้า 2: จัดการสถานะและส่งมอบ
# ============================================================

def page_management(df):
    heading("⚙️ จัดการสถานะ & ส่งมอบ", "ติดตามเวลา T1 → T2 → T3 → T4")

    active = df.loc[
        (df["cancelled_at"].fillna("") == "")
        & (df["handover_time"].fillna("") == "")
    ].copy()
    work = active.loc[
        active["finish_pick_time"].fillna("").astype(str).str.strip().eq("")
    ]
    ready = active.loc[
        active["finish_pick_time"].fillna("").astype(str).str.strip().ne("")
    ]

    st.markdown("#### งานรอจัด / กำลังจัด")
    if work.empty:
        st.success("ไม่มี JOB รอจัดหรือกำลังจัด")
    else:
        choices = {
            f"{r['job_number']} · {r['item_name']} · {request_status(r.to_dict())}": int(r["id"])
            for _, r in work.iterrows()
        }
        label = st.selectbox("เลือก JOB", list(choices), key="manage_job")
        request_id = choices[label]
        row = work.loc[work["id"] == request_id].iloc[0].to_dict()

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown(
            f"**JOB:** {row['job_number']} · **สินค้า:** {row['item_name'] or '—'} · "
            f"**แผนก:** {row['department']} · **ไลน์:** {row['line'] or '—'}"
        )
        st.markdown(
            f"ยอดเบิก **{row['quantity']:g}** · จ่ายจริง **{row['issued_qty']:g}** · "
            f"ค้างส่ง **{row['backorder_qty']:g}**"
        )

        if not row.get("start_pick_time"):
            if st.button("⏱️ เริ่มจัดสินค้า", type="primary",
                         key=f"start_{request_id}", use_container_width=True):
                play_click()
                update_requisition_times(
                    request_id,
                    start_pick_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                )
                st.rerun()
        else:
            st.success(f"เริ่มจัดเมื่อ {format_datetime(row['start_pick_time'])}")

        actual_qty = st.number_input(
            "จำนวนจ่ายจริง", min_value=0.0, value=float(row["issued_qty"]),
            step=1.0, key=f"actual_qty_{request_id}",
        )
        if row.get("start_pick_time") and not row.get("finish_pick_time"):
            if st.button("📦 จัดเสร็จ/วาง Staging", type="primary",
                         key=f"finish_{request_id}", use_container_width=True):
                play_click()
                update_requisition_times(
                    request_id,
                    finish_pick_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                    issued_qty=actual_qty,
                )
                st.success("จัดเสร็จแล้ว")
                st.rerun()

        with st.expander("🔴 ยกเลิก JOB"):
            with st.form(f"cancel_form_{request_id}"):
                who = st.text_input("ผู้สั่งยกเลิก (PN/PD) *", key=f"cancel_who_{request_id}")
                reason = st.text_area("สาเหตุการยกเลิก *", key=f"cancel_reason_{request_id}")
                confirm = st.checkbox("ยืนยันการยกเลิก", key=f"cancel_confirm_{request_id}")
                submit_cancel = st.form_submit_button("🔴 บันทึกยกเลิก")
            if submit_cancel:
                play_click()
                if not who.strip() or not reason.strip():
                    st.error("กรุณากรอกผู้สั่งยกเลิกและสาเหตุ")
                elif not confirm:
                    st.error("กรุณาติ๊กยืนยันก่อนยกเลิก")
                else:
                    save_cancellation(request_id, who, reason)
                    st.success("ยกเลิก JOB แล้ว")
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("#### 🔵 จัดเสร็จแล้ว — รอส่งมอบ")
    if ready.empty:
        st.caption("ไม่มีรายการรอส่งมอบ")
    else:
        options = {
            f"{r['job_number']} · {r['item_name']} · จ่าย {r['issued_qty']:g}": int(r["id"])
            for _, r in ready.iterrows()
        }
        selected = st.selectbox("เลือกรายการ", list(options), key="handover_select")
        request_id = options[selected]
        row = ready.loc[ready["id"] == request_id].iloc[0]
        receiver = st.text_input("ผู้รับของจาก PD (ชื่อหรือรหัสพนักงาน)", key=f"receiver_{request_id}")
        if st.button("🟢 ส่งมอบสำเร็จ", type="primary", key=f"handover_{request_id}"):
            play_click()
            if not receiver.strip():
                st.error("กรุณาระบุผู้รับ")
            else:
                update_requisition_times(
                    request_id,
                    handover_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                    pd_receiver=receiver.strip(),
                )
                st.success("ส่งมอบสำเร็จ")
                st.rerun()


# ============================================================
# หน้า 3: Dashboard และ Variance
# ============================================================

def page_dashboard(df):
    heading("📊 แดชบอร์ด & ตารางกระทบยอด", "ภาพรวมเวลาและยอด PK เทียบยอดผลิต FG")
    if df.empty:
        st.info("ยังไม่มีข้อมูล Dashboard")
        return

    today = now_thai().date()
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        start = st.date_input("ตั้งแต่วันที่", today - timedelta(days=30), key="dash_start")
    with c2:
        end = st.date_input("ถึงวันที่", today, key="dash_end")
    with c3:
        query = st.text_input("ค้นหา JOB / สินค้า / แผนก", key="dash_search")
    view = filter_data(df, query, start, end)
    if view.empty:
        st.info("ไม่พบข้อมูลในช่วงวันที่เลือก")
        return

    pending = int(view["finish_pick_time"].fillna("").astype(str).str.strip().eq("").sum())
    process_values = pd.to_numeric(view["processing_minutes"], errors="coerce").dropna().tolist()
    wait_values = pd.to_numeric(view["waiting_pd_minutes"], errors="coerce").dropna().tolist()
    avg_process = sum(process_values) / len(process_values) if process_values else None
    avg_wait = sum(wait_values) / len(wait_values) if wait_values else None
    late_count = int(view["created_at"].apply(is_late).sum())

    cards = [
        ("รวมใบเบิก", f"{len(view):,}", "จำนวนบรรทัดสินค้า"),
        ("จุดคอขวดรอจัด", f"{pending:,}", "ยังไม่จัดเสร็จ"),
        ("เวลาเฉลี่ย T2→T3", duration_text(avg_process), "เวลาจัดคลัง"),
        ("เวลารอ PD T3→T4", duration_text(avg_wait), "จัดเสร็จถึงส่งมอบ"),
    ]
    cols = st.columns(4)
    for col, (title, value, hint) in zip(cols, cards):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">{title}</div>'
                f'<div class="kpi-value">{value}</div><div class="kpi-hint">{hint}</div></div>',
                unsafe_allow_html=True,
            )

    theme = THEMES.get(
        st.session_state.get("theme_name"),
        THEMES["🟢 Enterprise Green & White"],
    )
    left, right = st.columns(2)
    with left:
        st.markdown("#### สัดส่วนใบเบิกปกติ / ใบเบิกเย็น")
        donut_data = pd.DataFrame({
            "ประเภท": ["ใบเบิกปกติ", "ใบเบิกเย็น"],
            "จำนวน": [len(view) - late_count, late_count],
        })
        if not donut_data.empty and len(donut_data) > 0:
            fig = px.pie(
                donut_data, names="ประเภท", values="จำนวน", hole=.58,
                color="ประเภท",
                color_discrete_map={"ใบเบิกปกติ": "#16a34a", "ใบเบิกเย็น": "#dc2626"},
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=theme["plot"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="late_donut")
        else:
            st.info("ℹ️ ยังไม่มีข้อมูลสำหรับแสดงกราฟ")

    with right:
        st.markdown("#### สถานะงาน")
        status_counts = view.apply(
            lambda row: request_status(row.to_dict()), axis=1
        ).value_counts().rename_axis("สถานะ").reset_index(name="จำนวน")
        if not status_counts.empty:
            fig = px.bar(
                status_counts, x="สถานะ", y="จำนวน",
                color_discrete_sequence=[theme["accent"]],
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=theme["plot"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="status_chart")

    st.markdown("#### กระทบยอด: (จ่าย PK − คืน PK) เทียบยอดผลิต FG")
    st.caption("ส่วนต่าง (%) = (ยอดใช้ PK สุทธิ − ยอด FG) ÷ ยอด FG × 100")
    choices = {
        f"{r['job_number']} · {r['item_name']} · #{r['id']}": int(r["id"])
        for _, r in view.iterrows()
    }
    selected = st.selectbox("เลือกรายการเพื่อบันทึกยอด FG", list(choices), key="fg_select")
    request_id = choices[selected]
    current_fg = float(view.loc[view["id"] == request_id, "fg_qty"].iloc[0])
    fg_qty = st.number_input(
        "ยอดผลิต FG", min_value=0.0, value=current_fg, step=1.0,
        key=f"fg_qty_{request_id}",
    )
    if st.button("💾 บันทึกยอด FG", key=f"save_fg_{request_id}"):
        play_click()
        save_fg_quantity(request_id, fg_qty)
        st.success("บันทึกยอด FG แล้ว")
        st.rerun()

    recon = view.copy()
    recon["ส่วนต่าง (%)"] = recon["variance_pct"]
    recon["ผลตรวจ"] = recon["variance_pct"].apply(
        lambda value: "⚠️ เกินเกณฑ์" if pd.notna(value) and abs(value) > 5 else "ปกติ"
    )
    shown = pd.DataFrame({
        "JOB": recon["job_number"],
        "สินค้า": recon["item_name"],
        "ไลน์": recon["line"],
        "จ่าย PK": recon["issued_qty"],
        "คืน PK": recon["returned_qty"],
        "ใช้ PK สุทธิ": recon["net_pk_used"],
        "ผลิต FG": recon["fg_qty"],
        "ส่วนต่าง (%)": recon["ส่วนต่าง (%)"],
        "ผลตรวจ": recon["ผลตรวจ"],
    })

    def red_if_over_limit(row):
        value = row.get("ส่วนต่าง (%)")
        style = "background-color:#7f1d1d;color:white;font-weight:bold;"
        return [
            style if pd.notna(value) and abs(value) > 5 else ""
            for _ in row
        ]

    st.dataframe(
        shown.style.apply(red_if_over_limit, axis=1).format({
            "ส่วนต่าง (%)": lambda value: "—" if pd.isna(value) else f"{value:.2f}%"
        }),
        use_container_width=True,
        hide_index=True,
        key="variance_table",
    )


# ============================================================
# หน้า 4: ประวัติ คืนสินค้า และส่งออก
# ============================================================

def page_history(df):
    heading("📄 ประวัติ, รับคืนสินค้า & ส่งออก", "ตรวจสอบรายการ คืนสินค้า และดาวน์โหลดรายงาน")
    if df.empty:
        st.info("ยังไม่มีข้อมูลในประวัติ")
        return

    filtered = render_filters(df, "history")
    if filtered.empty:
        st.info("ไม่พบข้อมูลตามตัวกรอง")
        return

    show_table(filtered, "history_table")

    st.markdown("#### ↩️ บันทึกรับคืนสินค้า")
    options = {
        f"{r['job_number']} · {r['item_name']} · #{r['id']}": int(r["id"])
        for _, r in filtered.iterrows()
    }
    selected = st.selectbox("เลือก JOB / รายการ", list(options), key="return_select")
    request_id = options[selected]
    row = filtered.loc[filtered["id"] == request_id].iloc[0]

    col1, col2 = st.columns([1, 2])
    with col1:
        label = st.selectbox(
            "ประเภทคืน",
            ["🟢 คืนของดี (PD-RET)", "🔴 คืนของเสีย (PD-WASTE)"],
            key=f"return_type_{request_id}",
        )
        return_type = "PD-RET" if label.startswith("🟢") else "PD-WASTE"
        qty = st.number_input(
            "จำนวนคืน", min_value=0, step=1, key=f"return_qty_{request_id}"
        )
    with col2:
        note = st.text_input(
            "หมายเหตุ",
            key=f"return_note_{request_id}",
            placeholder="เช่น ซองย่นจากเครื่องจักร",
        )

    if st.button("↩️ บันทึกรายการคืน", key=f"save_return_{request_id}"):
        play_click()
        if qty <= 0:
            st.error("ระบุจำนวนคืนให้มากกว่า 0")
        else:
            try:
                conn = connect_db()
                try:
                    created = now_thai().isoformat(sep=" ", timespec="seconds")
                    conn.execute(
                        """
                        INSERT INTO returns
                            (job_no,return_type,qty,return_note,created_at,requisition_id)
                        VALUES (?,?,?,?,?,?)
                        """,
                        (row["job_number"], return_type, int(qty), note.strip(), created, request_id),
                    )
                    conn.execute(
                        "UPDATE requisitions SET return_type=?,return_note=?,updated_at=? WHERE id=?",
                        (return_type, note.strip(), created, request_id),
                    )
                    conn.commit()
                finally:
                    conn.close()
                st.success("บันทึกรายการคืนแล้ว")
                st.rerun()
            except Exception as exc:
                st.error(f"บันทึกรายการคืนไม่สำเร็จ: {exc}")

    st.markdown("#### ประวัติการคืน")
    returns_df = load_returns()
    if returns_df.empty:
        st.info("ยังไม่มีรายการคืนสินค้า")
    else:
        st.dataframe(
            returns_df[RETURN_COLUMNS].rename(columns={
                "id": "ID",
                "job_no": "JOB",
                "return_type": "ประเภทคืน",
                "qty": "จำนวน",
                "return_note": "หมายเหตุ",
                "created_at": "เวลาที่คืน",
            }),
            use_container_width=True,
            hide_index=True,
            key="returns_table",
        )

    st.markdown("#### 📄 Timeline Slip")
    timeline_options = {
        f"{r['job_number']} · {r['item_name']} · #{r['id']}": r.to_dict()
        for _, r in filtered.iterrows()
    }
    timeline_label = st.selectbox(
        "เลือกรายการสำหรับ Timeline",
        list(timeline_options),
        key="timeline_select",
    )
    if st.button("📄 พิมพ์หลักฐาน / สรุป Timeline", key="open_timeline"):
        show = timeline_options[timeline_label]
        @st.dialog("📄 Timeline Slip", width="large")
        def timeline_dialog():
            for icon, title, timestamp in [
                ("📥", "T1 · รับใบเบิก", show.get("created_at")),
                ("⏱️", "T2 · เริ่มจัดของ", show.get("start_pick_time")),
                ("📦", "T3 · จัดเสร็จ / วาง Staging", show.get("finish_pick_time")),
                ("🟢", f"T4 · ส่งมอบ · {show.get('pd_receiver') or 'ยังไม่ส่งมอบ'}",
                 show.get("handover_time")),
            ]:
                st.markdown(
                    f'<div class="timeline-card">{icon}<div class="timeline-label">'
                    f'{html.escape(title)}</div><div class="timeline-time">'
                    f'{html.escape(format_datetime(timestamp))}</div></div>',
                    unsafe_allow_html=True,
                )
            st.write(
                f"เวลาจัดคลัง T2→T3: {duration_text(show.get('processing_minutes'))}"
            )
            st.write(
                f"เวลารอ PD T3→T4: {duration_text(show.get('waiting_pd_minutes'))}"
            )
            if st.button("ปิด", key=f"timeline_close_{show['id']}"):
                st.rerun()
        timeline_dialog()

    st.markdown("#### 📥 ส่งออกข้อมูล")
    report = export_frame(filtered)
    excel_data = make_excel(report)
    csv_data = report.to_csv(index=False).encode("utf-8-sig")
    a, b = st.columns(2)
    with a:
        st.download_button(
            "📥 ดาวน์โหลด Excel (.xlsx)",
            data=excel_data,
            file_name="SMART_WAREHOUSE_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_excel",
            use_container_width=True,
        )
    with b:
        st.download_button(
            "📥 ดาวน์โหลด CSV",
            data=csv_data,
            file_name="SMART_WAREHOUSE_Report.csv",
            mime="text/csv",
            key="export_csv",
            use_container_width=True,
        )


# ============================================================
# Main
# ============================================================

def main():
    # สร้างตารางทั้งหมดก่อนเรียกใช้ทุกหน้าและก่อนสร้าง index
    init_db()

    if not st.session_state.get("authenticated", False):
        apply_theme("🟢 Enterprise Green & White")
        login_page()
        st.markdown(
            '<div class="footer">SMART WAREHOUSE | BUSINESS MANAGEMENT SYSTEM</div>',
            unsafe_allow_html=True,
        )
        return

    with st.sidebar:
        st.markdown("### 📦 SMART WAREHOUSE")
        st.markdown(f"ผู้ใช้งาน: **{DISPLAY_NAME}**")
        theme_names = list(THEMES)
        if "theme_name" not in st.session_state:
            st.session_state["theme_name"] = theme_names[0]
        st.selectbox("🎨 เลือกธีมสี", theme_names, key="theme_name")
        st.divider()
        page = st.radio(
            "เมนูหลัก",
            [
                "📝 บันทึกใบเบิก",
                "⚙️ จัดการสถานะ & ส่งมอบ",
                "📊 แดชบอร์ด & กระทบยอด",
                "📄 ประวัติ, รับคืน & ส่งออก",
            ],
            key="main_navigation",
        )
        st.divider()
        if st.button("ออกจากระบบ", key="logout", use_container_width=True):
            play_click()
            st.session_state["authenticated"] = False
            st.rerun()

    apply_theme(st.session_state["theme_name"])
    render_topbar()

    try:
        data = load_data()
    except Exception as exc:
        st.error(f"อ่านข้อมูลใบเบิกไม่สำเร็จ: {exc}")
        data = pd.DataFrame()

    if page == "📝 บันทึกใบเบิก":
        page_input()
    elif page == "⚙️ จัดการสถานะ & ส่งมอบ":
        page_management(data)
    elif page == "📊 แดชบอร์ด & กระทบยอด":
        page_dashboard(data)
    else:
        page_history(data)

    st.markdown(
        '<div class="footer">SMART WAREHOUSE © 2026 | BUSINESS MANAGEMENT SYSTEM</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
        
