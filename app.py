# app.py
# ติดตั้ง dependencies:
# pip install streamlit pandas plotly pytz openpyxl
# รันแอป:
# streamlit run app.py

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
# SMART WAREHOUSE — ค่าตั้งต้น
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
    "PD",
    "ธุรการPD",
    "จัดซื้อ",
    "วางแผน",
    "RD",
    "บัญชี",
    "ขนส่ง",
    "คลังสินค้าสำเร็จรูป",
    "CS",
    "คลังวัตถุดิบ&แพคเกจจิ้ง",
    "อื่นๆ",
]
PRODUCTION_LINES = [f"L{i}" for i in range(1, 11)]

THEMES = {
    "🟢 Enterprise Green & White": {
        "bg": "#f8fafc",
        "panel": "#ffffff",
        "text": "#1e293b",
        "muted": "#64748b",
        "border": "#e2e8f0",
        "accent": "#16a34a",
        "accent_hover": "#15803d",
        "soft": "#f0fdf4",
        "shadow": "rgba(15,23,42,.06)",
        "plot_text": "#334155",
    },
    "☀️ Clean Light": {
        "bg": "#f8fafc",
        "panel": "#ffffff",
        "text": "#1e293b",
        "muted": "#64748b",
        "border": "#e2e8f0",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "soft": "#eff6ff",
        "shadow": "rgba(15,23,42,.05)",
        "plot_text": "#334155",
    },
    "🌙 Smart Dark": {
        "bg": "#0b1120",
        "panel": "#151f32",
        "text": "#e5edf8",
        "muted": "#9aa9c0",
        "border": "#293750",
        "accent": "#579bff",
        "accent_hover": "#367fe8",
        "soft": "#1c2940",
        "shadow": "rgba(0,0,0,.20)",
        "plot_text": "#dbeafe",
    },
}


# ============================================================
# Theme และ helper functions
# ============================================================

def apply_theme(theme_name):
    theme = THEMES.get(theme_name, THEMES["🟢 Enterprise Green & White"])
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');
        :root {{
            --bg:{theme["bg"]}; --panel:{theme["panel"]}; --text:{theme["text"]};
            --muted:{theme["muted"]}; --border:{theme["border"]};
            --accent:{theme["accent"]}; --accent-hover:{theme["accent_hover"]};
            --soft:{theme["soft"]}; --shadow:{theme["shadow"]};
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
        .topbar {{
            display:flex;align-items:center;justify-content:space-between;gap:14px;
            padding:16px 20px;margin:4px 0 20px;
        }}
        .brand {{font-size:20px;font-weight:700;color:var(--text);letter-spacing:.03em;}}
        .brand-subtitle,.page-title p {{font-size:13px;color:var(--muted);margin:3px 0 0;}}
        .pill {{border-radius:999px;padding:7px 12px;font-size:13px;font-weight:600;}}
        .profile-pill {{color:#15803d;background:#f0fdf4;border:1px solid #bbf7d0;}}
        .clock-pill {{color:var(--accent);background:var(--soft);border:1px solid var(--border);}}
        .page-title {{margin:4px 0 18px;}}
        .page-title h1 {{font-size:27px;color:var(--text);margin:0;font-weight:700;}}
        .panel {{padding:18px;margin:8px 0 16px;}}
        .entry-card {{padding:14px 14px 8px;margin:10px 0;}}
        .kpi-card {{height:100%;min-height:108px;padding:16px 18px;}}
        .kpi-label {{font-size:13px;color:var(--muted);}}
        .kpi-value {{font-size:25px;color:var(--text);font-weight:700;margin-top:6px;}}
        .kpi-hint,.muted {{font-size:12px;color:var(--muted);}}
        .timeline-card {{padding:14px;margin:8px 0;}}
        .timeline-label {{font-size:12px;color:var(--muted);}}
        .timeline-time {{font-size:15px;font-weight:600;color:var(--text);}}
        .footer {{text-align:center;color:var(--muted);font-size:11px;padding:22px 0;}}
        .badge {{display:inline-block;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:600;}}
        .badge-late {{background:#fee2e2;color:#b91c1c;}}
        .badge-normal {{background:#dcfce7;color:#166534;}}
        .badge-wait {{background:#fef3c7;color:#92400e;}}
        .badge-progress {{background:#fef9c3;color:#854d0e;}}
        .badge-finished {{background:#dbeafe;color:#1d4ed8;}}
        .badge-done {{background:#dcfce7;color:#166534;}}
        div.stButton>button,div.stDownloadButton>button {{
            border-radius:10px !important;transition:transform .16s,box-shadow .16s;
        }}
        div.stButton>button:hover,div.stDownloadButton>button:hover {{
            transform:translateY(-1px);box-shadow:0 7px 16px var(--shadow);
        }}
        button[kind="primary"] {{
            color:white !important;border:0 !important;
            background:linear-gradient(110deg,var(--accent),var(--accent-hover)) !important;
        }}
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
        result = pd.to_datetime(value, errors="coerce")
        if pd.isna(result):
            return None
        if result.tzinfo is None:
            result = result.tz_localize(BANGKOK)
        else:
            result = result.tz_convert(BANGKOK)
        return result.to_pydatetime()
    except (TypeError, ValueError, AttributeError):
        return None


def format_datetime(value):
    parsed = parse_datetime(value)
    return parsed.strftime("%Y-%m-%d %H:%M:%S") if parsed else "—"


def minutes_between(start, end):
    start_dt, end_dt = parse_datetime(start), parse_datetime(end)
    if not start_dt or not end_dt:
        return None
    return (end_dt - start_dt).total_seconds() / 60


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


def is_late(created_at):
    parsed = parse_datetime(created_at)
    return bool(parsed and parsed.time() > CUTOFF_TIME)


def request_status(row):
    if str(row.get("cancelled_at") or "").strip():
        return "🔴 ยกเลิก"
    if str(row.get("handover_time") or "").strip():
        return "✅ ส่งมอบแล้ว"
    if str(row.get("finish_pick_time") or "").strip():
        return "🔵 จัดเสร็จ / รอส่งมอบ"
    if str(row.get("start_pick_time") or "").strip():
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
        try {
          const ctx=new(window.AudioContext||window.webkitAudioContext)();
          const osc=ctx.createOscillator(),gain=ctx.createGain();
          osc.type="sine";
          osc.frequency.setValueAtTime(760,ctx.currentTime);
          osc.frequency.exponentialRampToValueAtTime(420,ctx.currentTime+.045);
          gain.gain.setValueAtTime(.08,ctx.currentTime);
          gain.gain.exponentialRampToValueAtTime(.006,ctx.currentTime+.05);
          osc.connect(gain);gain.connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.05);
          osc.onended=()=>ctx.close();
        } catch(e) {}
        </script>
        """,
        height=0,
    )


def render_topbar():
    components.html(
        """
        <div style="text-align:right;color:#15803d;font:600 13px Arial">
          <span id="clock">เวลาไทย</span>
        </div>
        <script>
        const clock=document.getElementById("clock");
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
# SQLite / Schema migration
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

        # เพิ่มคอลัมน์ที่ยังไม่มีในฐานข้อมูลเดิม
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
        existing = {
            row["name"] for row in conn.execute("PRAGMA table_info(requisitions)")
        }
        legacy_aliases = {
            "job_number": ("job_id", "job"),
            "department": ("dept", "department_name"),
            "line": ("production_line", "line_name"),
            "item_name": ("product", "item"),
            "quantity": ("requested_qty", "qty", "amount"),
            "created_at": ("received_at", "received_time"),
        }
        for column, definition in required.items():
            if column not in existing:
                conn.execute(f"ALTER TABLE requisitions ADD COLUMN {column} {definition}")
        conn.commit()

        existing = {
            row["name"] for row in conn.execute("PRAGMA table_info(requisitions)")
        }
        for target, candidates in legacy_aliases.items():
            for old_column in candidates:
                if old_column in existing:
                    conn.execute(
                        f"""UPDATE requisitions
                            SET {target}=COALESCE(NULLIF({target},''),{old_column},'')
                            WHERE {old_column} IS NOT NULL"""
                    )

        conn.execute(
            """UPDATE requisitions
               SET backorder_qty=MAX(COALESCE(quantity,0)-COALESCE(issued_qty,0),0)"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_req_job ON requisitions(job_number)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_req_created ON requisitions(created_at)")
        conn.commit()

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requisition_id INTEGER NOT NULL,
                return_type TEXT NOT NULL,
                quantity REAL NOT NULL DEFAULT 0,
                note TEXT NOT NULL DEFAULT '',
                returned_at TEXT NOT NULL,
                created_by TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(requisition_id) REFERENCES requisitions(id)
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_returns_req ON returns(requisition_id)")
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
                       SUM(quantity) AS returned_qty,
                       SUM(CASE WHEN return_type='PD-RET' THEN quantity ELSE 0 END) AS good_return_qty,
                       SUM(CASE WHEN return_type='PD-WASTE' THEN quantity ELSE 0 END) AS waste_return_qty
                FROM returns GROUP BY requisition_id
            ) x ON x.requisition_id=r.id
            ORDER BY r.created_at DESC,r.id DESC
            """,
            conn,
        )
    finally:
        conn.close()

    if not df.empty:
        numeric = [
            "quantity", "issued_qty", "backorder_qty", "fg_qty",
            "returned_qty", "good_return_qty", "waste_return_qty",
        ]
        for column in numeric:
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
        # ใช้ยอดจ่ายจริงหักของคืนทั้งหมด เทียบกับ FG ที่ผลิตได้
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


def insert_request(item, created_at):
    job_number = str(item.get("job_number", "")).strip()
    department = str(item.get("department", "")).strip()
    line = str(item.get("line", "")).strip() if department == "PD" else ""
    quantity = max(0, float(item.get("quantity") or 0))
    issued_qty = max(0, float(item.get("issued_qty") or 0))
    backorder = max(quantity - issued_qty, 0)

    if not job_number:
        return False, "กรุณาระบุรหัส JOB"

    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO requisitions (
                job_number,department,line,item_name,quantity,issued_qty,backorder_qty,
                fg_qty,created_at,created_by,updated_at
            ) VALUES (?,?,?,?,?,?,?,0,?,?,?)
            """,
            (
                job_number, department, line, str(item.get("item_name", "")).strip(),
                quantity, issued_qty, backorder, created_at, DISPLAY_NAME,
                now_thai().isoformat(sep=" ", timespec="seconds"),
            ),
        )
        conn.commit()
        return True, "บันทึกแล้ว"
    except sqlite3.IntegrityError:
        return False, f"บันทึก JOB {job_number} ไม่สำเร็จ เนื่องจากข้อมูลซ้ำ"
    except sqlite3.Error as exc:
        return False, str(exc)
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
    """อัปเดตเวลา/ยอดจ่าย และตรวจผลด้วย cursor.rowcount"""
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
                start_value or "",
                finish_value or "",
                handover_value or "",
                pd_receiver if pd_receiver is not None else old["pd_receiver"],
                issue_value,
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
        cursor = conn.execute(
            """UPDATE requisitions
               SET cancelled_at=?,cancelled_by=?,cancel_reason=?,updated_at=?
               WHERE id=?""",
            (
                now_thai().isoformat(sep=" ", timespec="seconds"),
                cancelled_by.strip(),
                reason.strip(),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def save_fg_quantity(request_id, fg_quantity):
    conn = connect_db()
    try:
        cursor = conn.execute(
            "UPDATE requisitions SET fg_qty=?,updated_at=? WHERE id=?",
            (
                max(0, float(fg_quantity)),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def add_return(request_id, return_type, quantity, note):
    if return_type not in ("PD-RET", "PD-WASTE") or float(quantity) <= 0:
        return False, "เลือกประเภทคืนและระบุจำนวนที่มากกว่า 0"
    conn = connect_db()
    try:
        conn.execute(
            """
            INSERT INTO returns (requisition_id,return_type,quantity,note,returned_at,created_by)
            VALUES (?,?,?,?,?,?)
            """,
            (
                int(request_id),
                return_type,
                float(quantity),
                note.strip(),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                DISPLAY_NAME,
            ),
        )
        conn.execute(
            """UPDATE requisitions SET return_type=?,return_note=?,updated_at=? WHERE id=?""",
            (
                return_type,
                note.strip(),
                now_thai().isoformat(sep=" ", timespec="seconds"),
                int(request_id),
            ),
        )
        conn.commit()
        return True, "บันทึกการคืนสินค้าแล้ว"
    except sqlite3.Error as exc:
        return False, str(exc)
    finally:
        conn.close()


def load_returns():
    conn = connect_db()
    try:
        return pd.read_sql_query(
            """
            SELECT x.id,x.requisition_id,x.return_type,x.quantity,x.note,x.returned_at,
                   r.job_number,r.item_name,r.lot_number
            FROM returns x JOIN requisitions r ON r.id=x.requisition_id
            ORDER BY x.returned_at DESC
            """,
            conn,
        )
    finally:
        conn.close()


# ============================================================
# Filtering, tables, exports and timeline
# ============================================================

def filter_data(df, query="", start_date=None, end_date=None, department=None):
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
    if department and department != "ทั้งหมด":
        result = result.loc[result["department"] == department]

    search = str(query or "").strip().casefold()
    if search:
        columns = [
            c for c in ["job_number", "department", "line", "item_name", "lot_number", "pd_receiver"]
            if c in result.columns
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
            "🔎 ค้นหา JOB / แผนก / สินค้า / Lot / ผู้รับ",
            key=f"{prefix}_search",
        )
    return filter_data(df, query, start, end)


def display_table(df, key):
    if df.empty:
        st.info("ยังไม่มีข้อมูลในเงื่อนไขที่เลือก")
        return
    view = df.copy()
    view["สถานะ"] = view.apply(lambda r: request_status(r.to_dict()), axis=1)
    view["ความคืบหน้า (%)"] = view.apply(lambda r: progress_percent(r.to_dict()), axis=1)
    view["เวลารับใบเบิก"] = view["created_at"].apply(format_datetime)
    view["เริ่มจัด"] = view["start_pick_time"].apply(format_datetime)
    view["จัดเสร็จ"] = view["finish_pick_time"].apply(format_datetime)
    view["ส่งมอบ"] = view["handover_time"].apply(format_datetime)
    view["เวลาจัด"] = view["processing_minutes"].apply(duration_text)
    view["เวลารอส่งมอบ"] = view["waiting_pd_minutes"].apply(duration_text)
    view["ค้างส่ง"] = view["backorder_qty"].apply(lambda v: f"ค้างส่ง {v:g} ชิ้น" if v else "—")

    show = pd.DataFrame({
        "JOB": view["job_number"],
        "แผนก": view["department"],
        "ไลน์": view["line"],
        "สินค้า": view["item_name"],
        "ยอดเบิก": view["quantity"],
        "จ่ายจริง": view["issued_qty"],
        "ค้างส่ง": view["ค้างส่ง"],
        "สถานะ": view["สถานะ"],
        "Progress": view["ความคืบหน้า (%)"],
        "รับใบเบิก": view["เวลารับใบเบิก"],
        "เริ่มจัด": view["เริ่มจัด"],
        "จัดเสร็จ": view["จัดเสร็จ"],
        "ส่งมอบ": view["ส่งมอบ"],
        "เวลาจัด": view["เวลาจัด"],
        "เวลารอ PD": view["เวลารอส่งมอบ"],
    })
    st.dataframe(show, use_container_width=True, hide_index=True, key=key)


def export_frame(df):
    if df.empty:
        return pd.DataFrame()
    out = df.copy()
    return pd.DataFrame({
        "เลขที่ JOB": out["job_number"],
        "แผนก": out["department"],
        "ไลน์ผลิต": out["line"],
        "รายการสินค้า": out["item_name"],
        "ยอดเบิก": out["quantity"],
        "จำนวนจ่ายจริง": out["issued_qty"],
        "จำนวนค้างส่ง": out["backorder_qty"],
        "ยอดผลิต FG": out["fg_qty"],
        "ยอดคืนทั้งหมด": out["returned_qty"],
        "คืนของดี PD-RET": out["good_return_qty"],
        "คืนของเสีย PD-WASTE": out["waste_return_qty"],
        "ผู้รับมอบ": out["pd_receiver"],
        "เวลารับใบเบิก": out["created_at"].apply(format_datetime),
        "เวลาเริ่มจัด": out["start_pick_time"].apply(format_datetime),
        "เวลาจัดเสร็จ": out["finish_pick_time"].apply(format_datetime),
        "เวลาส่งมอบ": out["handover_time"].apply(format_datetime),
        "สถานะ": out.apply(lambda r: request_status(r.to_dict()), axis=1),
        "หมายเหตุคืน": out["return_note"],
        "ผู้สั่งยกเลิก": out["cancelled_by"],
        "สาเหตุยกเลิก": out["cancel_reason"],
    })


def make_excel(data):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        data.to_excel(writer, index=False, sheet_name="รายงานคลังสินค้า")
        sheet = writer.sheets["รายงานคลังสินค้า"]
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cells in sheet.columns:
            longest = max(
                (len(str(c.value)) for c in cells if c.value is not None),
                default=10,
            )
            sheet.column_dimensions[cells[0].column_letter].width = min(max(longest + 2, 12), 45)
    buffer.seek(0)
    return buffer.getvalue()


def timeline_dialog(record):
    @st.dialog("📄 Timeline Slip", width="large")
    def show():
        st.markdown(
            f"""<div class="panel"><b style="font-size:20px">JOB {html.escape(str(record['job_number']))}</b><br>
            {html.escape(str(record['item_name'] or ''))} · จำนวนเบิก {record['quantity']:g}
            · จ่ายจริง {record['issued_qty']:g} · ค้างส่ง {record['backorder_qty']:g}</div>""",
            unsafe_allow_html=True,
        )
        milestones = [
            ("📥", "T1 · รับใบเบิก", record.get("created_at")),
            ("⏱️", "T2 · เริ่มจัดของ", record.get("start_pick_time")),
            ("📦", "T3 · จัดเสร็จ / วาง Staging", record.get("finish_pick_time")),
            ("🟢", f"T4 · ส่งมอบสำเร็จ · {record.get('pd_receiver') or 'ยังไม่ส่งมอบ'}",
             record.get("handover_time")),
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
            <b>เวลาจัดฝั่งคลัง (T2 → T3):</b> {duration_text(record.get('processing_minutes'))}<br>
            <b>เวลารอ PD รับ (T3 → T4):</b> {duration_text(record.get('waiting_pd_minutes'))}<br>
            <b>ยอดค้างส่ง:</b> {record.get('backorder_qty', 0):g} ชิ้น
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
# หน้า 1 · บันทึกหลายรายการพร้อม Backorder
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
    heading("📝 บันทึกใบเบิก", "กรอกหลาย JOB และหลายรายการสินค้าในครั้งเดียว")
    init_entry_rows()

    if st.button("➕ เพิ่มรายการเบิก", key="add_request_row"):
        play_click()
        add_entry_row()
        st.rerun()

    st.caption("ใส่จำนวนเบิกและจำนวนจ่ายจริง ระบบคำนวณจำนวนค้างส่งให้อัตโนมัติ")

    headers = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])
    for col, label in zip(
        headers,
        ["รหัส JOB", "แผนก", "ไลน์ผลิต", "รายการสินค้า", "จำนวนเบิก", "จ่ายจริง", "ลบ"],
    ):
        with col:
            st.markdown(f"**{label}**")

    rows_data = []
    for index, row_id in enumerate(st.session_state["entry_rows"], start=1):
        st.markdown('<div class="entry-card">', unsafe_allow_html=True)
        cols = st.columns([2, 1.7, 1.5, 3.5, 1.5, 1.5, 1])

        with cols[0]:
            job = st.text_input(
                "รหัส JOB", key=f"job_{row_id}", placeholder="JOB-6901",
                label_visibility="collapsed",
            )
        with cols[1]:
            dept_key = f"dept_{row_id}"
            if dept_key not in st.session_state:
                old_dept = st.session_state.get("last_department", "PD")
                st.session_state[dept_key] = old_dept if old_dept in DEPARTMENTS else "PD"
            department = st.selectbox(
                "แผนก", DEPARTMENTS, key=dept_key, label_visibility="collapsed",
            )
            if department == "อื่นๆ":
                st.text_input("ระบุแผนก", key=f"custom_dept_{row_id}", placeholder="ชื่อแผนก")

        with cols[2]:
            line = ""
            if department == "PD":
                line_key = f"line_{row_id}"
                if line_key not in st.session_state:
                    old_line = st.session_state.get("last_line", "L1")
                    st.session_state[line_key] = old_line if old_line in PRODUCTION_LINES else "L1"
                line = st.selectbox(
                    "ไลน์ผลิต", PRODUCTION_LINES, key=line_key,
                    label_visibility="collapsed",
                )
            else:
                st.markdown('<div style="padding:8px;color:#94a3b8">—</div>', unsafe_allow_html=True)

        with cols[3]:
            product = st.text_input(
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

        if requested > issued:
            st.markdown(
                f'<span class="badge badge-late">ค้างส่ง {requested-issued:g} ชิ้น</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="badge badge-normal">จ่ายครบตามจำนวน</span>',
                unsafe_allow_html=True,
            )

        actual_department = department
        if department == "อื่นๆ":
            actual_department = (
                st.session_state.get(f"custom_dept_{row_id}", "").strip() or "อื่นๆ"
            )
        rows_data.append({
            "job_number": job.strip(),
            "department": actual_department,
            "line": line if actual_department == "PD" else "",
            "item_name": product.strip(),
            "quantity": requested,
            "issued_qty": issued,
        })
        st.markdown("</div>", unsafe_allow_html=True)

    if st.button(
        "📥 บันทึกรับเรื่องทั้งหมด",
        type="primary",
        key="save_all_requests",
        use_container_width=True,
    ):
        play_click()
        filled = [row for row in rows_data if row["job_number"]]
        if not filled:
            st.error("กรุณาระบุรหัส JOB อย่างน้อยหนึ่งรายการ")
            return

        created = now_thai().isoformat(sep=" ", timespec="seconds")
        saved, errors = 0, []
        for row in filled:
            # อนุญาตหลายบรรทัดต่อ JOB เพื่อบันทึกสินค้าแต่ละรายการแยกกัน
            ok, message = insert_request(row, created)
            if ok:
                saved += 1
            else:
                errors.append(message)

        if saved:
            last = filled[-1]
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
# หน้า 2 · สถานะและส่งมอบ
# ============================================================

def page_management(df):
    heading("⚙️ จัดการสถานะ & ส่งมอบ", "บันทึกเวลาเริ่มจัด จัดเสร็จ และส่งมอบให้ PD")

    active = df.loc[
        (df["cancelled_at"].fillna("") == "")
        & (df["handover_time"].fillna("") == "")
    ].copy()
    work_queue = active.loc[
        active.apply(
            lambda r: not r.get("finish_pick_time")
            and not r.get("handover_time")
            and not r.get("cancelled_at"),
            axis=1,
        )
    ]
    handover_queue = active.loc[
        active["finish_pick_time"].fillna("").astype(str).str.strip().ne("")
    ]

    st.markdown("#### งานที่กำลังดำเนินการ")
    if work_queue.empty:
        st.success("ไม่มี JOB รอจัดหรือกำลังจัด")
    else:
        choices = {
            f"{r['job_number']} · {r['item_name']} · {request_status(r.to_dict())}": int(r["id"])
            for _, r in work_queue.iterrows()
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

        st.number_input(
            "จำนวนจ่ายจริงเมื่อจัดเสร็จ",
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
                actual_qty = float(st.session_state[f"issue_qty_{request_id}"])
                update_requisition_times(
                    request_id,
                    finish_pick_time=now_thai().isoformat(sep=" ", timespec="seconds"),
                    issued_qty=actual_qty,
                )
                st.success("บันทึกจัดเสร็จแล้ว")
                st.rerun()

        with st.expander("🔴 ยกเลิก JOB"):
            with st.form(f"cancel_form_{request_id}"):
                cancelled_by = st.text_input("ผู้สั่งยกเลิก (PN/PD) *", key=f"cancel_by_{request_id}")
                reason = st.text_area("สาเหตุการยกเลิก *", key=f"cancel_reason_{request_id}")
                confirmed = st.checkbox("ยืนยันการยกเลิก", key=f"cancel_confirm_{request_id}")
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

    # แยกคิว T3 ที่เสร็จแล้ว เพื่อให้ทำ T4 ได้โดยไม่ปนกับงานกำลังจัด
    st.markdown("#### 🔵 จัดเสร็จแล้ว — รอส่งมอบให้ PD")
    if handover_queue.empty:
        st.caption("ไม่มีรายการรอส่งมอบ")
    else:
        handover_options = {
            f"{r['job_number']} · {r['item_name']} · จ่าย {r['issued_qty']:g}": int(r["id"])
            for _, r in handover_queue.iterrows()
        }
        handover_label = st.selectbox(
            "เลือกรายการรอส่งมอบ",
            list(handover_options),
            key="handover_job_select",
        )
        handover_id = handover_options[handover_label]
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
                st.success(
                    f"ส่งมอบ JOB {handover_row['job_number']} สำเร็จ"
                )
                st.rerun()


# ============================================================
# หน้า 3 · Dashboard และกระทบยอด
# ============================================================

def page_dashboard(df):
    heading("📊 แดชบอร์ด", "สรุปงานคลังสินค้า เวลา และยอดกระทบยอด PK กับ FG")

    if df.empty:
        st.info("ยังไม่มีข้อมูลสำหรับแสดง Dashboard")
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

    active_count = int(
        view["finish_pick_time"].fillna("").astype(str).str.strip().eq("").sum()
    )
    processing = pd.to_numeric(view["processing_minutes"], errors="coerce").dropna().tolist()
    waiting = pd.to_numeric(view["waiting_pd_minutes"], errors="coerce").dropna().tolist()
    avg_processing = sum(processing) / len(processing) if processing else None
    avg_waiting = sum(waiting) / len(waiting) if waiting else None
    late_count = int(view["created_at"].apply(is_late).sum())

    cards = [
        ("รวมใบเบิก", f"{len(view):,}", "จำนวนบรรทัดสินค้า"),
        ("จุดคอขวดรอจัด", f"{active_count:,}", "ยังไม่จัดเสร็จ"),
        ("เวลาจัดเฉลี่ย T2→T3", duration_text(avg_processing), "เริ่มจัดถึงจัดเสร็จ"),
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
    with left:
        st.markdown("#### สัดส่วนใบเบิกปกติ / ใบเบิกเย็น")
        late_stats = pd.DataFrame({
            "ประเภท": ["ใบเบิกปกติ", "ใบเบิกเย็น"],
            "จำนวน": [len(view) - late_count, late_count],
        })
        if not late_stats.empty:
            fig = px.pie(
                late_stats, names="ประเภท", values="จำนวน",
                hole=.58, color="ประเภท",
                color_discrete_map={"ใบเบิกปกติ": "#16a34a", "ใบเบิกเย็น": "#dc2626"},
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                margin=dict(l=8, r=8, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=THEMES[st.session_state.get("theme_name")]["plot_text"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="dashboard_donut")

    with right:
        st.markdown("#### สถานะงาน")
        status_counts = view.apply(
            lambda r: request_status(r.to_dict()), axis=1
        ).value_counts().rename_axis("สถานะ").reset_index(name="จำนวน")
        if not status_counts.empty:
            fig = px.bar(
                status_counts, x="สถานะ", y="จำนวน",
                color_discrete_sequence=[
                    THEMES[st.session_state.get("theme_name")]["accent"]
                ],
            )
            fig.update_layout(
                margin=dict(l=8, r=8, t=8, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Prompt", color=THEMES[st.session_state.get("theme_name")]["plot_text"]),
            )
            st.plotly_chart(fig, use_container_width=True, key="dashboard_status_bar")

    # ตารางกระทบยอด: (จ่าย PK - คืน PK) เทียบกับ FG
    st.markdown("#### ตารางกระทบยอด PK กับ FG")
    st.caption(
        "ยอดใช้ PK สุทธิ = จำนวนจ่ายจริง − จำนวนคืนทั้งหมด · "
        "ส่วนต่าง (%) = (ยอดใช้ PK สุทธิ − ยอดผลิต FG) ÷ ยอดผลิต FG × 100"
    )

    fg_options = {
        f"{r['job_number']} · {r['item_name']} · {r['line'] or '—'}": int(r["id"])
        for _, r in view.iterrows()
    }
    fg_label = st.selectbox("เลือกรายการเพื่อบันทึกยอดผลิต FG", list(fg_options), key="fg_job_select")
    fg_id = fg_options[fg_label]
    fg_record = view.loc[view["id"] == fg_id].iloc[0]
    fg_value = st.number_input(
        "ยอดผลิต FG",
        min_value=0.0,
        value=float(fg_record["fg_qty"]),
        step=1.0,
        key=f"fg_qty_input_{fg_id}",
    )
    if st.button("💾 บันทึกยอด FG", key=f"save_fg_{fg_id}"):
        play_click()
        save_fg_quantity(fg_id, fg_value)
        st.success("บันทึกยอด FG แล้ว")
        st.rerun()

    recon = view.copy()
    recon["ยอดใช้ PK สุทธิ"] = recon["net_pk_used"]
    recon["ส่วนต่าง (%)"] = recon["variance_pct"]
    recon["กระทบยอด"] = recon["variance_pct"].apply(
        lambda value: "⚠️ เกินเกณฑ์" if pd.notna(value) and abs(value) > 5 else "ปกติ"
    )
    recon_show = pd.DataFrame({
        "JOB": recon["job_number"],
        "สินค้า": recon["item_name"],
        "ไลน์": recon["line"],
        "จ่าย PK": recon["issued_qty"],
        "คืน PK": recon["returned_qty"],
        "ใช้ PK สุทธิ": recon["ยอดใช้ PK สุทธิ"],
        "ยอดผลิต FG": recon["fg_qty"],
        "ส่วนต่าง (%)": recon["ส่วนต่าง (%)"],
        "ผลตรวจ": recon["กระทบยอด"],
    })

    def highlight_variance(row):
        value = row.get("ส่วนต่าง (%)")
        if pd.notna(value) and abs(value) > 5:
            return ["background-color:#7f1d1d;color:#fff;font-weight:bold;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        recon_show.style.apply(highlight_variance, axis=1).format(
            {"ส่วนต่าง (%)": lambda value: "—" if pd.isna(value) else f"{value:.2f}%"}
        ),
        use_container_width=True,
        hide_index=True,
        key="variance_table",
    )


# ============================================================
# หน้า 4 · ประวัติ คืนสินค้า และ Export
# ============================================================

def page_history(df):
    heading("📄 ประวัติ, รับคืนสินค้า & ส่งออก", "ตรวจสอบ Timeline และบันทึกรายการคืนจากฝ่ายผลิต")
    if df.empty:
        st.info("ยังไม่มีข้อมูลในประวัติ")
        return

    filtered = render_filters(df, "history")
    if filtered.empty:
        st.info("ไม่พบข้อมูลตามตัวกรอง")
        return

    view = filtered.copy()
    view["สถานะ"] = view.apply(lambda r: request_status(r.to_dict()), axis=1)
    view["รับใบเบิก"] = view["created_at"].apply(format_datetime)
    view["เริ่มจัด"] = view["start_pick_time"].apply(format_datetime)
    view["จัดเสร็จ"] = view["finish_pick_time"].apply(format_datetime)
    view["ส่งมอบ"] = view["handover_time"].apply(format_datetime)
    view["Backorder"] = view["backorder_qty"].apply(
        lambda x: f"ค้างส่ง {x:g} ชิ้น" if x else "—"
    )
    st.dataframe(
        pd.DataFrame({
            "JOB": view["job_number"],
            "แผนก": view["department"],
            "ไลน์": view["line"],
            "สินค้า": view["item_name"],
            "ยอดเบิก": view["quantity"],
            "จ่ายจริง": view["issued_qty"],
            "Backorder": view["Backorder"],
            "สถานะ": view["สถานะ"],
            "ผู้รับมอบ": view["pd_receiver"],
            "รับใบเบิก": view["รับใบเบิก"],
            "เริ่มจัด": view["เริ่มจัด"],
            "จัดเสร็จ": view["จัดเสร็จ"],
            "ส่งมอบ": view["ส่งมอบ"],
        }),
        use_container_width=True,
        hide_index=True,
        key="history_table",
    )

    st.markdown("#### ↩️ บันทึกรับคืนสินค้า")
    return_options = {
        f"{r['job_number']} · {r['item_name']} · Lot {r.get('lot_number') or '—'}": int(r["id"])
        for _, r in filtered.iterrows()
    }
    return_label = st.selectbox(
        "เลือก JOB / รายการ",
        list(return_options),
        key="return_request_select",
    )
    return_id = return_options[return_label]
    rc1, rc2 = st.columns([1, 2])
    with rc1:
        return_type = st.selectbox(
            "ประเภทคืน",
            ["PD-RET · คืนของดี", "PD-WASTE · คืนของเสีย"],
            key=f"return_type_{return_id}",
        )
        return_code = "PD-RET" if return_type.startswith("PD-RET") else "PD-WASTE"
        return_qty = st.number_input(
            "จำนวนคืน",
            min_value=0.0,
            step=1.0,
            key=f"return_qty_{return_id}",
        )
    with rc2:
        return_note = st.text_input(
            "หมายเหตุ",
            key=f"return_note_{return_id}",
            placeholder="เช่น ซองย่นจากเครื่องจักร",
        )

    if st.button("↩️ บันทึกรายการคืน", key=f"save_return_{return_id}"):
        play_click()
        ok, message = add_return(return_id, return_code, return_qty, return_note)
        if ok:
            st.success(message)
            st.rerun()
        else:
            st.error(message)

    return_df = load_returns()
    if not return_df.empty:
        st.markdown("#### ประวัติการคืน")
        return_view = return_df.copy()
        return_view["เวลาคืน"] = return_view["returned_at"].apply(format_datetime)
        st.dataframe(
            return_view[["job_number", "item_name", "return_type", "quantity", "note", "เวลาคืน"]]
            .rename(columns={
                "job_number": "JOB",
                "item_name": "สินค้า",
                "return_type": "ประเภทคืน",
                "quantity": "จำนวน",
                "note": "หมายเหตุ",
            }),
            use_container_width=True,
            hide_index=True,
            key="returns_table",
        )

    st.markdown("#### 📄 Timeline Slip")
    timeline_options = {
        f"{r['job_number']} · {r['item_name']}": r.to_dict()
        for _, r in filtered.iterrows()
    }
    timeline_label = st.selectbox(
        "เลือกรายการสำหรับดู Timeline",
        list(timeline_options),
        key="timeline_request_select",
    )
    if st.button("📄 พิมพ์หลักฐาน / สรุป Timeline", key="open_timeline_dialog"):
        timeline_dialog(timeline_options[timeline_label])

    st.markdown("#### 📥 ส่งออกข้อมูล")
    report = export_frame(filtered)
    xlsx = make_excel(report)
    csv = report.to_csv(index=False).encode("utf-8-sig")
    a, b = st.columns(2)
    with a:
        st.download_button(
            "📥 ดาวน์โหลด Excel (.xlsx)",
            data=xlsx,
            file_name="SMART_WAREHOUSE_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_excel",
            use_container_width=True,
        )
    with b:
        st.download_button(
            "📥 ดาวน์โหลด CSV",
            data=csv,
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
    data = load_data()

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
