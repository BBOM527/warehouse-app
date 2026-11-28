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


# ============================================================
# SMART WAREHOUSE — Configuration
# ============================================================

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
    "PD", "ธุรการPD", "จัดซื้อ", "วางแผน", "RD", "บัญชี",
    "ขนส่ง", "คลังสินค้าสำเร็จรูป", "CS",
    "คลังวัตถุดิบ&แพคเกจจิ้ง", "อื่นๆ",
]
PRODUCTION_LINES = [f"L{i}" for i in range(1, 11)]

THEMES = {
    "🟢 Enterprise Green & White": {
        "bg": "#f8fafc", "panel": "#ffffff", "text": "#1e293b",
        "muted": "#64748b", "border": "#e2e8f0", "accent": "#16a34a",
        "accent_hover": "#15803d", "soft": "#f0fdf4", "shadow": "rgba(15,23,42,.06)",
        "plot_text": "#334155",
    },
    "☀️ Clean Light": {
        "bg": "#f8fafc", "panel": "#ffffff", "text": "#1e293b",
        "muted": "#64748b", "border": "#e2e8f0", "accent": "#2563eb",
        "accent_hover": "#1d4ed8", "soft": "#eff6ff", "shadow": "rgba(15,23,42,.05)",
        "plot_text": "#334155",
    },
    "🌙 Smart Dark": {
        "bg": "#0b1120", "panel": "#151f32", "text": "#e5edf8",
        "muted": "#9aa9c0", "border": "#293750", "accent": "#579bff",
        "accent_hover": "#367fe8", "soft": "#1c2940", "shadow": "rgba(0,0,0,.20)",
        "plot_text": "#dbeafe",
    },
}

RETURN_EMPTY_COLUMNS = [
    "id", "job_no", "return_type", "qty", "return_note", "created_at"
]


# ============================================================
# Theme & shared helper functions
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
          --accent:{theme["accent"]};--accent-hover:{theme["accent_hover"]};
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
        .brand {{font-size:20px;font-weight:700;color:var(--text);letter-spacing:.03em;}}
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
          background:linear-gradient(110deg,var(--accent),var(--accent-hover)) !important;}}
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
        minutes = max(0, int(round(float(value))))
    except (TypeError, ValueError, OverflowError):
        return "—"
    hours, remainder = divmod(minutes, 60)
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
          const ctx=new(window.AudioContext||window.webkitAudioContext)();
          const osc=ctx.createOscillator(),gain=ctx.createGain();
          osc.type="sine";
          osc.frequency.setValueAtTime(760,ctx.currentTime);
          osc.frequency.exponentialRampToValueAtTime(420,ctx.currentTime+.045);
          gain.gain.setValueAtTime(.08,ctx.currentTime);
          gain.gain.exponentialRampToValueAtTime(.006,ctx.currentTime+.05);
          osc.connect(gain);gain.connect(ctx.destination);
          osc.start();osc.stop(ctx.currentTime+.05);osc.onended=()=>ctx.close();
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
        const clock=document.getElementById("thai-clock");
        function tick(){
          clock.textContent=new Intl.DateTimeFormat("th-TH",{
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
# Database / Automatic schema update
# ============================================================

def connect_db():
    connection = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    conn = connect_db()
    try:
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

        required_columns = {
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
        existing = {
            row["name"] for row in conn.execute("PRAGMA table_info(requisitions)")
        }
        for name, definition in required_columns.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE requisitions ADD COLUMN {name} {definition}")
        conn.commit()

        # สร้าง returns ด้วยคอลัมน์ตามที่ระบบรับคืนสินค้าใช้งาน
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

        # เพิ่ม requisition_id เพื่อผูกรายการคืนกับบรรทัดสินค้า กรณี JOB มีหลายสินค้า
        return_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(returns)")
        }
        if "requisition_id" not in return_columns:
            conn.execute("ALTER TABLE returns ADD COLUMN requisition_id INTEGER")
        conn.commit()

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
        number_columns = [
            "quantity", "issued_qty", "backorder_qty", "fg_qty",
            "returned_qty", "good_return_qty", "waste_return_qty",
        ]
        for column in number_columns:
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
                ((row["net_pk_used"] - row["fg_qty"]) / row["fg_qty"] * 100)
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
    """อ่านรายการคืน; หากตารางหรือ query มีปัญหา คืน DataFrame ว่างแทนการทำให้แอปหยุด."""
    try:
        conn = connect_db()
        try:
            result = pd.read_sql_query(
                """
                SELECT id,job_no,return_type,qty,return_note,created_at,requisition_id
                FROM returns
                ORDER BY created_at DESC,id DESC
                """,
                conn,
            )
        finally:
            conn.close()
        return result
    except Exception:
        return pd.DataFrame(columns=RETURN_EMPTY_COLUMNS)


def insert_request(row, created_at):
    job_number = str(row.get("job_number", "")).strip()
    department = str(row.get("department", "")).strip()
    line = str(row.get("line", "")).strip() if department == "PD" else ""
    quantity = max(0, float(row.get("quantity") or 0))
    issued_qty = max(0, float(row.get("issued_qty") or 0))
    backorder = max(quantity - issued_qty, 0)

    if not job_number:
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
                job_number, department, line, str(row.get("item_name", "")).strip(),
                quantity, issued_qty, backorder, created_at, DISPLAY_NAME,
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
        current = conn.execute(
            "SELECT * FROM requisitions WHERE id=?",
            (int(request_id),),
        ).fetchone()
        if not current:
            return False

        start_value = (
            start_pick_time if start_pick_time is not None
            else current["start_pick_time"]
        )
        finish_value = (
            finish_pick_time if finish_pick_time is not None
            else current["finish_pick_time"]
        )
        handover_value = (
            handover_time if handover_time is not None
            else current["handover_time"]
        )
        receiver_value = (
            pd_receiver if pd_receiver is not None
            else current["pd_receiver"]
        )
        issued_value = (
            float(issued_qty) if issued_qty is not None
            else float(current["issued_qty"] or 0)
        )
        backorder = max(float(current["quantity"] or 0) - issued_value, 0)

        cursor = conn.execute(
            """
            UPDATE requisitions
            SET start_pick_time=?,finish_pick_time=?,handover_time=?,pd_receiver=?,
                issued_qty=?,backorder_qty=?,updated_at=?
            WHERE id=?
            """,
            (
                start_value or "",
                finish_value or "",
                handover_value or "",
                receiver_value or "",
                issued_value,
                backorder,
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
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
        now_text = now_thai().isoformat(sep=" ", timespec="seconds")
        conn.execute(
            """
            INSERT INTO returns (job_no,return_type,qty,return_note,created_at,requisition_id)
            VALUES (?,?,?,?,?,?)
            """,
            (
                str(job_number),
                return_type,
                int(quantity),
                note.strip(),
                now_text,
                int(request_id),
            ),
        )
        conn.execute(
            """
            UPDATE requisitions
            SET return_type=?,return_note=?,updated_at=?
            WHERE id=?
            """,
            (return_type, note.strip(), now_text, int(request_id)),
        )
        conn.commit()
        return True, "บันทึกรายการคืนแล้ว"
    except sqlite3.Error as exc:
        return False, f"บันทึกคืนไม่สำเร็จ: {exc}"
    finally:
        conn.close()


def load_return_history():
    """ใช้ load_returns() เป็นทางผ่านและจัดการกรณี query ล้มเหลว."""
    try:
        returns_df = load_returns()
        if returns_df.empty:
            return returns_df
        conn = connect_db()
        try:
            jobs = pd.read_sql_query(
                "SELECT id,job_number,item_name FROM requisitions",
                conn,
            )
        finally:
            conn.close()
        if "requisition_id" in returns_df.columns:
            returns_df = returns_df.merge(
                jobs,
                left_on="requisition_id",
                right_on="id",
                how="left",
                suffixes=("", "_job"),
            )
            if "id_job" in returns_df:
                returns_df = returns_df.drop(columns=["id_job"])
        return returns_df
    except Exception:
        return pd.DataFrame(columns=RETURN_EMPTY_COLUMNS)


# ============================================================
# Search, tables and exports
# ============================================================

def filter_data(df, query="", start_date=None, end_date=None, department=None):
    if df is None or df.empty:
        return pd.DataFrame(columns=(df.columns if df is not None else []))

    result = df.copy()
    parsed_dates = pd.to_datetime(result["created_at"], errors="coerce")
    try:
        if parsed_dates.dt.tz is not None:
            parsed_dates = parsed_dates.dt.tz_convert(BANGKOK).dt.tz_localize(None)
    except (AttributeError, TypeError):
        pass

    if start_date:
        result = result.loc[parsed_dates.loc[result.index].dt.date >= start_date]
    if end_date:
        result = result.loc[parsed_dates.loc[result.index].dt.date <= end_date]
    if department and department != "ทั้งหมด":
        result = result.loc[result["department"] == department]

    search = str(query or "").strip().casefold()
    if search:
        columns = [
            col for col in [
                "job_number", "department", "line", "item_name", "pd_receiver"
            ] if col in result.columns
        ]
        if columns:
            mask = result[columns].fillna("").astype(str).apply(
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
        query = st.text_input(
            "🔎 ค้นหา JOB / สินค้า / แผนก / ผู้รับ",
            key=f"{prefix}_search",
        )
    return filter_data(df, query, start, end)


def display_table(df, key):
    if df.empty:
        st.info("ยังไม่มีข้อมูลในเงื่อนไขที่เลือก")
        return

    view = df.copy()
    view["สถานะ"] = view.apply(lambda row: request_status(row.to_dict()), axis=1)
    view["Progress (%)"] = view.apply(lambda row: progress_percent(row.to_dict()), axis=1)
    view["ค้างส่ง"] = view["backorder_qty"].apply(
        lambda value: f"ค้างส่ง {value:g} ชิ้น" if value else "—"
    )
    table = pd.DataFrame({
        "JOB": view["job_number"],
        "แผนก": view["department"],
        "ไลน์": view["line"],
        "สินค้า": view["item_name"],
        "ยอดเบิก": view["quantity"],
        "จ่ายจริง": view["issued_qty"],
        "ค้างส่ง": view["ค้างส่ง"],
        "สถานะ": view["สถานะ"],
        "ความคืบหน้า": view["Progress (%)"],
        "รับใบเบิก": view["created_at"].apply(format_datetime),
        "เริ่มจัด": view["start_pick_time"].apply(format_datetime),
        "จัดเสร็จ": view["finish_pick_time"].apply(format_datetime),
        "ส่งมอบ": view["handover_time"].apply(format_datetime),
    })
    st.dataframe(table, use_container_width=True, hide_index=True, key=key)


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
            width = max(
                (len(str(cell.value)) for cell in cells if cell.value is not None),
                default=10,
            )
            sheet.column_dimensions[cells[0].column_letter].width = min(max(width + 2, 12), 45)
    output.seek(0)
    return output.getvalue()


def timeline_dialog(record):
    @st.dialog("📄 Timeline Slip", width="large")
    def show():
        st.markdown(
            f"""<div class="panel"><b style="font-size:20px">JOB
            {html.escape(str(record.get('job_number', '')))}</b><br>
            สินค้า: {html.escape(str(record.get('item_name') or '—'))} ·
            ยอดเบิก {float(record.get('quantity') or 0):g} ·
            จ่ายจริง {float(record.get('issued_qty') or 0):g} ·
            ค้างส่ง {float(record.get('backorder_qty') or 0):g}</div>""",
            unsafe_allow_html=True,
        )
        milestones = [
            ("📥", "T1 · รับใบเบิก", record.get("created_at")),
            ("⏱️", "T2 · เริ่มจัดของ", record.get("start_pick_time")),
            ("📦", "T3 · จัดเสร็จ / วาง Staging", record.get("finish_pick_time")),
            (
                "🟢",
                f"T4 · ส่งมอบสำเร็จ · {record.get('pd_receiver') or 'ยังไม่ส่งมอบ'}",
                record.get("handover_time"),
            ),
        ]
        for icon, label, value in milestones:
            st.markdown(
                f"""<div class="timeline-card">{icon}
                <div class="timeline-label">{html.escape(label)}</div>
                <div class="timeline-time">{html.escape(format_datetime(value))}</div></div>""",
                unsafe_allow_html=True,
            )
        st.markdown(
            f"""<div class="panel">
            <b>เวลาจัดฝั่งคลัง T2→T3:</b> {duration_text(record.get('processing_minutes'))}<br>
            <b>เวลารอ PD T3→T4:</b> {duration_text(record.get('waiting_pd_minutes'))}
            </div>""",
            unsafe_allow_html=True,
        )
        if record.get("cancelled_at"):
            st.error(
                f"ยกเลิกโดย {record.get('cancelled_by') or '—'} · "
                f"{record.get('cancel_reason') or 'ไม่ระบุสาเหตุ'}"
            )
        if st.button("ปิด", key=f"timeline_close_{record['id']}"):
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
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button(
                "เข้าสู่ระบบ", type="primary", use_container_width=True
            )
        if submitted:
            if username == USERNAME and password == PASSWORD:
                st.session_state["authenticated"] = True
                st.rerun()
            st.error("Username หรือ Password ไม่ถูกต้อง")


# ============================================================
# หน้า 1 · Multi-row requisition + Backorder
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
    heading("📝 บันทึกใบเบิก", "กรอกหลาย JOB และหลายรายการสินค้าได้ในครั้งเดียว")
    init_entry_rows()

    if st.button("➕ เพิ่มรายการเบิก", key="add_request_row"):
        play_click()
        add_entry_row()
        st.rerun()

    st.caption("ระบุยอดเบิกและจำนวนจ่ายจริง ระบบคำนวณยอดค้างส่งให้อัตโนมัติ")
    header_cols = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])
    for col, label in zip(
        header_cols,
        ["รหัส JOB", "แผนก", "ไลน์ผลิต", "รายการสินค้า", "จำนวนเบิก", "จ่ายจริง", "ลบ"],
    ):
        with col:
            st.markdown(f"**{label}**")

    for row_id in st.session_state["entry_rows"]:
        st.markdown('<div class="entry-card">', unsafe_allow_html=True)
        cols = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])

        with cols[0]:
            st.text_input(
                "รหัส JOB", key=f"job_{row_id}",
                placeholder="JOB-6901", label_visibility="collapsed",
            )
        with cols[1]:
            dept_key = f"dept_{row_id}"
            if dept_key not in st.session_state:
                previous = st.session_state.get("last_department", "PD")
                st.session_state[dept_key] = previous if previous in DEPARTMENTS else "PD"
            dept = st.selectbox(
                "แผนก", DEPARTMENTS, key=dept_key, label_visibility="collapsed",
            )
            if dept == "อื่นๆ":
                st.text_input(
                    "ระบุแผนก", key=f"custom_dept_{row_id}", placeholder="ชื่อแผนก",
                )
        with cols[2]:
            line = ""
            if dept == "PD":
                line_key = f"line_{row_id}"
                if line_key not in st.session_state:
                    previous_line = st.session_state.get("last_line", "L1")
                    st.session_state[line_key] = (
                        previous_line if previous_line in PRODUCTION_LINES else "L1"
                    )
                line = st.selectbox(
                    "ไลน์ผลิต", PRODUCTION_LINES, key=line_key,
                    label_visibility="collapsed",
                )
            else:
                st.markdown(
                    '<div style="padding:8px;color:#94a3b8">—</div>',
                    unsafe_allow_html=True,
                )
        with cols[3]:
            st.text_input(
                "รายการสินค้า", key=f"product_{row_id}",
                placeholder="ชื่อสินค้า / รหัสสินค้า", label_visibility="collapsed",
            )
        with cols[4]:
            requested = st.number_input(
                "จำนวนเบิก", min_value=0, step=1, value=0,
                key=f"requested_{row_id}", label_visibility="collapsed",
            )
        with cols[5]:
            issued = st.number_input(
                "จำนวนจ่ายจริง", min_value=0, step=1, value=0,
                key=f"issued_{row_id}", label_visibility="collapsed",
            )
        with cols[6]:
            st.button(
                "ลบ", key=f"remove_{row_id}",
                disabled=len(st.session_state["entry_rows"]) <= 1,
                on_click=remove_entry_row, args=(row_id,),
                use_container_width=True,
            )

        backorder = max(float(requested) - float(issued), 0)
        if backorder:
            st.markdown(
                f'<span style="display:inline-block;background:#fee2e2;color:#b91c1c;'
                f'padding:4px 10px;border-radius:999px;font-size:12px;font-weight:600">'
                f'ค้างส่ง {backorder:g} ชิ้น</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span style="display:inline-block;background:#dcfce7;color:#166534;'
                'padding:4px 10px;border-radius:999px;font-size:12px;font-weight:600">'
                'จ่ายครบตามจำนวน</span>',
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    if st.button(
        "📥 บันทึกรับเรื่องทั้งหมด",
        type="primary",
        key="save_all_requests",
        use_container_width=True,
    ):
        play_click()
        rows = []
        for row_id in st.session_state["entry_rows"]:
            job = str(st.session_state.get(f"job_{row_id}", "")).strip()
            if not job:
                continue
            dept_choice = st.session_state.get(f"dept_{row_id}", "PD")
            dept = (
                str(st.session_state.get(f"custom_dept_{row_id}", "")).strip() or "อื่นๆ"
                if dept_choice == "อื่นๆ" else dept_choice
            )
            line = st.session_state.get(f"line_{row_id}", "") if dept == "PD" else ""
            rows.append({
                "job_number": job,
                "department": dept,
                "line": line if dept == "PD" else "",
                "item_name": str(st.session_state.get(f"product_{row_id}", "")).strip(),
                "quantity": float(st.session_state.get(f"requested_{row_id}", 0)),
                "issued_qty": float(st.session_state.get(f"issued_{row_id}", 0)),
            })

        if not rows:
            st.error("กรุณากรอกรหัส JOB อย่างน้อยหนึ่งรายการ")
        else:
            received_at = now_thai().isoformat(sep=" ", timespec="seconds")
            saved, errors = 0, []
            for row in rows:
                if row["department"] == "PD" and row["line"] not in PRODUCTION_LINES:
                    errors.append(f"{row['job_number']}: เลือกไลน์ผลิต L1-L10")
                    continue
                ok, message = insert_request(row, received_at)
                if ok:
                    saved += 1
                else:
                    errors.append(message)

            if saved:
                last = rows[-1]
                st.session_state["last_department"] = (
                    last["department"] if last["department"] in DEPARTMENTS else "อื่นๆ"
                )
                st.session_state["last_line"] = last["line"] or "L1"
                st.success(f"บันทึกรับเรื่องสำเร็จ {saved} รายการ")
            for error in errors:
                st.warning(error)
            if saved:
                st.rerun()


# ============================================================
# หน้า 2 · จัดการสถานะและส่งมอบ
# ============================================================

def page_management(df):
    heading("⚙️ จัดการสถานะ & ส่งมอบ", "บันทึกเวลาเริ่มจัด จัดเสร็จ และส่งมอบให้ PD")

    active = df.loc[
        (df["cancelled_at"].fillna("") == "")
        & (df["handover_time"].fillna("") == "")
    ].copy()

    work_queue = active.loc[
        active["finish_pick_time"].fillna("").astype(str).str.strip().eq("")
    ]
    handover_queue = active.loc[
        active["finish_pick_time"].fillna("").astype(str).str.strip().ne("")
    ]

    st.markdown("#### งานรอจัด / กำลังจัด")
    if work_queue.empty:
        st.success("ไม่มี JOB รอจัดหรือกำลังจัด")
    else:
        choices = {
            f"{row['job_number']} · {row['item_name']} · {request_status(row.to_dict())}": int(row["id"])
            for _, row in work_queue.iterrows()
        }
        selected = st.selectbox("เลือก JOB", list(choices), key="management_job")
        request_id = choices[selected]
        row = work_queue.loc[work_queue["id"] == request_id].iloc[0].to_dict()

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
            if st.button(
                "⏱️ เริ่มจัดสินค้า",
                type="primary",
                key=f"start_{request_id}",
                use_container_width=True,
            ):
                play_click()
                update_requisition_times(
                    request_id,
                    start_pick_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                )
                st.rerun()
        else:
            st.success(f"เริ่มจัดเมื่อ {format_datetime(row['start_pick_time'])}")

        actual_qty = st.number_input(
            "จำนวนจ่ายจริง",
            min_value=0.0,
            value=float(row["issued_qty"]),
            step=1.0,
            key=f"issue_qty_{request_id}",
        )
        if row.get("start_pick_time") and not row.get("finish_pick_time"):
            if st.button(
                "📦 จัดเสร็จ/วาง Staging",
                type="primary",
                key=f"finish_{request_id}",
                use_container_width=True,
            ):
                play_click()
                update_requisition_times(
                    request_id,
                    finish_pick_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                    issued_qty=actual_qty,
                )
                st.success("บันทึกจัดเสร็จแล้ว")
                st.rerun()

        with st.expander("🔴 ยกเลิก JOB"):
            with st.form(f"cancel_form_{request_id}"):
                cancelled_by = st.text_input(
                    "ผู้สั่งยกเลิก (PN/PD) *", key=f"cancel_by_{request_id}"
                )
                reason = st.text_area(
                    "สาเหตุการยกเลิก *", key=f"cancel_reason_{request_id}"
                )
                confirmed = st.checkbox(
                    "ยืนยันการยกเลิก", key=f"cancel_confirm_{request_id}"
                )
                cancel_submit = st.form_submit_button("🔴 บันทึกยกเลิก")
            if cancel_submit:
                play_click()
                if not cancelled_by.strip() or not reason.strip():
                    st.error("กรุณากรอกผู้สั่งยกเลิกและสาเหตุ")
                elif not confirmed:
                    st.error("กรุณาติ๊กยืนยันก่อนยกเลิก")
                else:
                    save_cancellation(request_id, cancelled_by, reason)
                    st.success("ยกเลิก JOB แล้ว")
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # คิวนี้ใช้บันทึก T4 หลังจาก T3; แยกจากงานที่กำลังจัด
    st.markdown("#### 🔵 จัดเสร็จแล้ว — รอส่งมอบให้ PD")
    if handover_queue.empty:
        st.caption("ไม่มีรายการรอส่งมอบ")
    else:
        options = {
            f"{row['job_number']} · {row['item_name']} · จ่าย {row['issued_qty']:g}": int(row["id"])
            for _, row in handover_queue.iterrows()
        }
        selected = st.selectbox("เลือกรายการรอส่งมอบ", list(options), key="handover_job")
        handover_id = options[selected]
        handover_row = handover_queue.loc[
            handover_queue["id"] == handover_id
        ].iloc[0].to_dict()
        receiver = st.text_input(
            "ผู้รับของจาก PD (ชื่อหรือรหัสพนักงาน)",
            key=f"receiver_{handover_id}",
        )
        if st.button(
            "🟢 ส่งมอบสำเร็จ",
            type="primary",
            key=f"handover_{handover_id}",
        ):
            play_click()
            if not receiver.strip():
                st.error("กรุณาระบุชื่อหรือรหัสพนักงานผู้รับ")
            else:
                update_requisition_times(
                    handover_id,
                    handover_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                    pd_receiver=receiver.strip(),
                )
                st.success(f"ส่งมอบ JOB {handover_row['job_number']} สำเร็จ")
                st.rerun()


# ============================================================
# หน้า 3 · Dashboard และกระทบยอด
# ============================================================

def page_dashboard(df):
    heading("📊 แดชบอร์ด & ตารางกระทบยอด", "สรุปงานคลัง เวลา และยอด PK เทียบ FG")
    if df.empty:
        st.info("ยังไม่มีข้อมูลสำหรับ Dashboard")
        return

    today = now_thai().date()
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        start = st.date_input("ตั้งแต่วันที่", today - timedelta(days=30), key="dash_start")
    with c2:
        end = st.date_input("ถึงวันที่", today, key="dash_end")
    with c3:
        search = st.text_input("ค้นหา JOB / สินค้า / แผนก", key="dash_search")

    view = filter_data(df, search, start, end)
    if view.empty:
        st.info("ไม่พบข้อมูลในช่วงวันที่ที่เลือก")
        return

    pending = int(view["finish_pick_time"].fillna("").astype(str).str.strip().eq("").sum())
    processing = pd.to_numeric(view["processing_minutes"], errors="coerce").dropna().tolist()
    waiting = pd.to_numeric(view["waiting_pd_minutes"], errors="coerce").dropna().tolist()
    avg_processing = sum(processing) / len(processing) if processing else None
    avg_waiting = sum(waiting) / len(waiting) if waiting else None
    late_count = int(view["created_at"].apply(is_late).sum())

    cards = [
        ("รวมใบเบิก", f"{len(view):,}", "จำนวนบรรทัดสินค้า"),
        ("จุดคอขวดรอจัด", f"{pending:,}", "ยังไม่จัดเสร็จ"),
        ("เวลาเฉลี่ย T2→T3", duration_text(avg_processing), "เวลาใช้จัดของ"),
        ("เวลารอ PD T3→T4", duration_text(avg_waiting), "จัดเสร็จถึงส่งมอบ"),
    ]
    cols = st.columns(4)
    for col, (label, value, hint) in zip(cols, cards):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-value">{value}</div><div class="kpi-hint">{hint}</div></div>',
                unsafe_allow_html=True,
            )

    left, right = st.columns(2)
    theme = THEMES.get(
        st.session_state.get("theme_name"),
        THEMES["🟢 Enterprise Green & White"],
    )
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
                color_discrete_map={
                    "ใบเบิกปกติ": "#16a34a",
                    "ใบเบิกเย็น": "#dc2626",
                },
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                margin=dict(l=8, r=8, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=theme["plot_text"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="late_donut")
        else:
            st.info("ℹ️ ยังไม่มีข้อมูลสำหรับแสดงกราฟ")

    with right:
        st.markdown("#### สถานะงาน")
        statuses = view.apply(
            lambda row: request_status(row.to_dict()), axis=1
        ).value_counts().rename_axis("สถานะ").reset_index(name="จำนวน")
        if not statuses.empty:
            fig = px.bar(
                statuses,
                x="สถานะ",
                y="จำนวน",
                color_discrete_sequence=[theme["accent"]],
            )
            fig.update_layout(
                margin=dict(l=8, r=8, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=theme["plot_text"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="status_bar")

    st.markdown("#### ตารางกระทบยอด PK กับ FG")
    st.caption(
        "ยอดใช้ PK สุทธิ = จำนวนจ่ายจริง − จำนวนคืนทั้งหมด · "
        "ส่วนต่าง (%) = (ยอดใช้ PK สุทธิ − ยอดผลิต FG) ÷ ยอดผลิต FG × 100"
    )

    fg_choices = {
        f"{row['job_number']} · {row['item_name']} · {row['line'] or '—'} · #{row['id']}": int(row["id"])
        for _, row in view.iterrows()
    }
    fg_label = st.selectbox(
        "เลือกรายการเพื่อบันทึกยอดผลิต FG",
        list(fg_choices),
        key="fg_record_select",
    )
    fg_id = fg_choices[fg_label]
    current_fg = float(view.loc[view["id"] == fg_id, "fg_qty"].iloc[0])
    fg_qty = st.number_input(
        "ยอดผลิต FG",
        min_value=0.0,
        value=current_fg,
        step=1.0,
        key=f"fg_qty_{fg_id}",
    )
    if st.button("💾 บันทึกยอด FG", key=f"save_fg_{fg_id}"):
        play_click()
        save_fg_quantity(fg_id, fg_qty)
        st.success("บันทึกยอด FG แล้ว")
        st.rerun()

    reconciliation = view.copy()
    reconciliation["ยอดใช้ PK สุทธิ"] = reconciliation["net_pk_used"]
    reconciliation["ส่วนต่าง (%)"] = reconciliation["variance_pct"]
    reconciliation["ผลตรวจ"] = reconciliation["variance_pct"].apply(
        lambda value: "⚠️ เกินเกณฑ์"
        if pd.notna(value) and abs(value) > 5
        else "ปกติ"
    )
    shown = pd.DataFrame({
        "JOB": reconciliation["job_number"],
        "สินค้า": reconciliation["item_name"],
        "ไลน์": reconciliation["line"],
        "จ่าย PK": reconciliation["issued_qty"],
        "คืน PK": reconciliation["returned_qty"],
        "ใช้ PK สุทธิ": reconciliation["ยอดใช้ PK สุทธิ"],
        "ผลิต FG": reconciliation["fg_qty"],
        "ส่วนต่าง (%)": reconciliation["ส่วนต่าง (%)"],
        "ผลตรวจ": reconciliation["ผลตรวจ"],
    })

    def highlight_variance(row):
        value = row.get("ส่วนต่าง (%)")
        color = "background-color:#7f1d1d;color:white;font-weight:bold;"
        return [color if pd.notna(value) and abs(value) > 5 else "" for _ in row]

    st.dataframe(
        shown.style.apply(highlight_variance, axis=1).format({
            "ส่วนต่าง (%)": lambda value: "—" if pd.isna(value) else f"{value:.2f}%"
        }),
        use_container_width=True,
        hide_index=True,
        key="variance_table",
    )


# ============================================================
# หน้า 4 · ประวัติ รับคืนสินค้า และส่งออก
# ============================================================

def page_history(df):
    heading("📄 ประวัติ, รับคืนสินค้า & ส่งออก", "ตรวจสอบ Timeline และจัดการรายการคืนจาก PD")
    if df.empty:
        st.info("ยังไม่มีข้อมูลในประวัติ")
        return

    filtered = render_filters(df, "history")
    if filtered.empty:
        st.info("ไม่พบข้อมูลตามตัวกรอง")
        return

    display_table(filtered, "history_table")

    st.markdown("#### ↩️ บันทึกรับคืนสินค้า")
    return_choices = {
        f"{row['job_number']} · {row['item_name']} · Lot {row.get('lot_number') or '—'} · #{row['id']}": int(row["id"])
        for _, row in filtered.iterrows()
    }
    return_label = st.selectbox(
        "เลือก JOB / รายการ",
        list(return_choices),
        key="return_request_select",
    )
    request_id = return_choices[return_label]
    return_row = filtered.loc[filtered["id"] == request_id].iloc[0]

    col1, col2 = st.columns([1, 2])
    with col1:
        return_type_label = st.selectbox(
            "ประเภทคืน",
            ["🟢 คืนของดี (PD-RET)", "🔴 คืนของเสีย (PD-WASTE)"],
            key=f"return_type_{request_id}",
        )
        return_type = "PD-RET" if return_type_label.startswith("🟢") else "PD-WASTE"
        return_qty = st.number_input(
            "จำนวนคืน",
            min_value=0,
            step=1,
            key=f"return_qty_{request_id}",
        )
    with col2:
        return_note = st.text_input(
            "หมายเหตุ",
            key=f"return_note_{request_id}",
            placeholder="เช่น ซองย่นจากเครื่องจักร",
        )

    if st.button("↩️ บันทึกรายการคืน", key=f"save_return_{request_id}"):
        play_click()
        ok, message = add_return(
            request_id,
            return_row["job_number"],
            return_type,
            return_qty,
            return_note,
        )
        if ok:
            st.success(message)
            st.rerun()
        else:
            st.error(message)

    st.markdown("#### ประวัติการคืน")
    returns_df = load_returns()
    if returns_df.empty:
        st.info("ยังไม่มีรายการคืนสินค้า")
    else:
        st.dataframe(
            returns_df[RETURN_EMPTY_COLUMNS].rename(columns={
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
        f"{row['job_number']} · {row['item_name']} · #{row['id']}": row.to_dict()
        for _, row in filtered.iterrows()
    }
    timeline_label = st.selectbox(
        "เลือกรายการสำหรับดู Timeline",
        list(timeline_options),
        key="timeline_select",
    )
    if st.button("📄 พิมพ์หลักฐาน / สรุป Timeline", key="open_timeline"):
        timeline_dialog(timeline_options[timeline_label])

    st.markdown("#### 📥 ส่งออกข้อมูล")
    report = export_frame(filtered)
    xlsx = make_excel(report)
    csv_data = report.to_csv(index=False).encode("utf-8-sig")
    col_a, col_b = st.columns(2)
    with col_a:
        st.download_button(
            "📥 ดาวน์โหลด Excel (.xlsx)",
            data=xlsx,
            file_name="SMART_WAREHOUSE_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_excel",
            use_container_width=True,
        )
    with col_b:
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
        st.error(f"อ่านฐานข้อมูลใบเบิกไม่สำเร็จ: {exc}")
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
