import sqlite3
from datetime import date, time, datetime
import streamlit as st
import pandas as pd

DB_NAME = "studybuddy.db"

st.set_page_config(
    page_title="StudyBuddy",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- DATABASE ----------
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course TEXT NOT NULL,
                lecturer TEXT,
                day TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                room TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                course TEXT NOT NULL,
                description TEXT,
                deadline TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Belum dikerjakan',
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

def read_data(query, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=params)

def execute(query, params=()):
    with get_connection() as conn:
        conn.execute(query, params)
        conn.commit()

init_db()

# ---------- STYLE ----------
st.markdown("""
<style>
    .stApp { background: #fff8fc; }
    [data-testid="stSidebar"] { background: #fce7f3; }
    h1, h2, h3 { color: #9d3974; }
    div[data-testid="stMetric"] {
        background: white; padding: 15px; border-radius: 14px;
        border: 1px solid #f4cfe2;
    }
    .small-note { color: #8b6680; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)

# ---------- SIDEBAR ----------
st.sidebar.title("🎓 StudyBuddy")
st.sidebar.caption("Teman mengatur kegiatan kuliahmu")
page = st.sidebar.radio(
    "MENU UTAMA",
    ["Dashboard", "Jadwal Kuliah", "Daftar Tugas", "Progres Tugas"]
)
st.sidebar.markdown("---")
st.sidebar.caption("StudyBuddy • Versi 1.0")

# ---------- DASHBOARD ----------
if page == "Dashboard":
    st.title("Halo! Selamat datang di StudyBuddy 💗")
    st.write("Atur jadwal kuliah, catat tugas, dan pantau progres belajarmu.")

    schedules = read_data("SELECT * FROM schedules")
    tasks = read_data("SELECT * FROM tasks")

    total_tasks = len(tasks)
    completed = int((tasks["status"] == "Selesai").sum()) if total_tasks else 0
    in_progress = int((tasks["status"] == "Sedang dikerjakan").sum()) if total_tasks else 0
    not_started = int((tasks["status"] == "Belum dikerjakan").sum()) if total_tasks else 0
    percent = round(completed / total_tasks * 100) if total_tasks else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Mata Kuliah", len(schedules))
    c2.metric("Total Tugas", total_tasks)
    c3.metric("Tugas Selesai", completed)
    c4.metric("Progres Keseluruhan", f"{percent}%")

    st.subheader("Ringkasan Progres Tugas")
    st.progress(percent / 100 if total_tasks else 0)
    p1, p2, p3 = st.columns(3)
    p1.metric("Belum dikerjakan", not_started)
    p2.metric("Sedang dikerjakan", in_progress)
    p3.metric("Selesai", completed)

    st.subheader("Deadline Terdekat")
    if tasks.empty:
        st.info("Belum ada tugas. Tambahkan tugas melalui menu Daftar Tugas.")
    else:
        upcoming = tasks[tasks["status"] != "Selesai"].copy()
        if upcoming.empty:
            st.success("Semua tugas sudah selesai. Hebat! 🎉")
        else:
            upcoming["deadline"] = pd.to_datetime(upcoming["deadline"], errors="coerce")
            upcoming = upcoming.sort_values("deadline").head(5)
            upcoming["deadline"] = upcoming["deadline"].dt.strftime("%d-%m-%Y")
            st.dataframe(
                upcoming[["title", "course", "deadline", "status"]].rename(columns={
                    "title": "Nama Tugas", "course": "Mata Kuliah",
                    "deadline": "Deadline", "status": "Status"
                }),
                use_container_width=True, hide_index=True
            )

    st.subheader("Jadwal Kuliah")
    if schedules.empty:
        st.info("Belum ada jadwal kuliah yang ditambahkan.")
    else:
        day_order = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        schedules["day_order"] = schedules["day"].map({d:i for i,d in enumerate(day_order)})
        schedules = schedules.sort_values(["day_order", "start_time"])
        st.dataframe(
            schedules[["course", "day", "start_time", "end_time", "room"]].rename(columns={
                "course": "Mata Kuliah", "day": "Hari", "start_time": "Mulai",
                "end_time": "Selesai", "room": "Ruangan"
            }),
            use_container_width=True, hide_index=True
        )

# ---------- SCHEDULES ----------
elif page == "Jadwal Kuliah":
    st.title("📅 Jadwal Kuliah")
    st.write("Tambahkan dan kelola jadwal perkuliahanmu.")

    with st.form("schedule_form", clear_on_submit=True):
        st.subheader("Tambah Jadwal")
        course = st.text_input("Nama mata kuliah *")
        lecturer = st.text_input("Nama dosen")
        day = st.selectbox("Hari", ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])
        col1, col2 = st.columns(2)
        start_time = col1.time_input("Jam mulai", value=time(8, 0))
        end_time = col2.time_input("Jam selesai", value=time(10, 0))
        room = st.text_input("Ruang kelas")
        submitted = st.form_submit_button("Simpan Jadwal", use_container_width=True)

        if submitted:
            if not course.strip():
                st.error("Nama mata kuliah wajib diisi.")
            elif end_time <= start_time:
                st.error("Jam selesai harus setelah jam mulai.")
            else:
                execute(
                    """INSERT INTO schedules (course, lecturer, day, start_time, end_time, room)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (course.strip(), lecturer.strip(), day, start_time.strftime("%H:%M"),
                     end_time.strftime("%H:%M"), room.strip())
                )
                st.success("Jadwal berhasil disimpan!")
                st.rerun()

    st.subheader("Daftar Jadwal")
    schedules = read_data("SELECT * FROM schedules ORDER BY id DESC")
    if schedules.empty:
        st.info("Belum ada jadwal kuliah.")
    else:
        st.dataframe(
            schedules[["id", "course", "lecturer", "day", "start_time", "end_time", "room"]].rename(columns={
                "id": "ID", "course": "Mata Kuliah", "lecturer": "Dosen",
                "day": "Hari", "start_time": "Mulai", "end_time": "Selesai", "room": "Ruangan"
            }),
            use_container_width=True, hide_index=True
        )
        ids = schedules["id"].tolist()
        selected_id = st.selectbox("Pilih ID jadwal untuk dihapus", ids)
        if st.button("Hapus Jadwal Terpilih", type="secondary"):
            execute("DELETE FROM schedules WHERE id = ?", (int(selected_id),))
            st.success("Jadwal berhasil dihapus.")
            st.rerun()

# ---------- TASKS ----------
elif page == "Daftar Tugas":
    st.title("📝 Daftar Tugas")
    st.write("Catat tugas dan deadline agar tidak ada yang terlewat.")

    with st.form("task_form", clear_on_submit=True):
        st.subheader("Tambah Tugas")
        title = st.text_input("Nama tugas *")
        course = st.text_input("Mata kuliah *")
        description = st.text_area("Deskripsi tugas")
        deadline = st.date_input("Tanggal deadline", value=date.today())
        submitted = st.form_submit_button("Simpan Tugas", use_container_width=True)

        if submitted:
            if not title.strip() or not course.strip():
                st.error("Nama tugas dan mata kuliah wajib diisi.")
            else:
                execute(
                    """INSERT INTO tasks (title, course, description, deadline, status, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (title.strip(), course.strip(), description.strip(),
                     deadline.isoformat(), "Belum dikerjakan", datetime.now().isoformat(timespec="seconds"))
                )
                st.success("Tugas berhasil ditambahkan!")
                st.rerun()

    st.subheader("Semua Tugas")
    tasks = read_data("SELECT * FROM tasks ORDER BY deadline ASC")
    if tasks.empty:
        st.info("Belum ada tugas yang dicatat.")
    else:
        display = tasks[["id", "title", "course", "deadline", "status"]].rename(columns={
            "id": "ID", "title": "Nama Tugas", "course": "Mata Kuliah",
            "deadline": "Deadline", "status": "Status"
        })
        st.dataframe(display, use_container_width=True, hide_index=True)

        with st.expander("Hapus tugas"):
            task_options = {f'{row["title"]} (ID: {row["id"]})': int(row["id"])
                            for _, row in tasks.iterrows()}
            chosen = st.selectbox("Pilih tugas", list(task_options.keys()))
            if st.button("Hapus Tugas Terpilih"):
                execute("DELETE FROM tasks WHERE id = ?", (task_options[chosen],))
                st.success("Tugas berhasil dihapus.")
                st.rerun()

# ---------- PROGRESS ----------
elif page == "Progres Tugas":
    st.title("📊 Progres Penyelesaian Tugas")
    st.write("Perbarui status tugas sesuai perkembangan pengerjaan.")

    tasks = read_data("SELECT * FROM tasks ORDER BY deadline ASC")
    if tasks.empty:
        st.info("Belum ada tugas. Tambahkan tugas terlebih dahulu.")
    else:
        for _, task in tasks.iterrows():
            with st.container(border=True):
                col1, col2 = st.columns([3, 2])
                with col1:
                    st.markdown(f"**{task['title']}**")
                    st.caption(f"{task['course']} • Deadline: {task['deadline']}")
                    if task["description"]:
                        st.write(task["description"])
                with col2:
                    statuses = ["Belum dikerjakan", "Sedang dikerjakan", "Selesai"]
                    current = task["status"] if task["status"] in statuses else statuses[0]
                    new_status = st.selectbox(
                        "Status tugas",
                        statuses,
                        index=statuses.index(current),
                        key=f"status_{task['id']}"
                    )
                    if new_status != current:
                        execute("UPDATE tasks SET status = ? WHERE id = ?",
                                (new_status, int(task["id"])))
                        st.rerun()

        tasks = read_data("SELECT * FROM tasks")
        total = len(tasks)
        completed = int((tasks["status"] == "Selesai").sum())
        percent = round(completed / total * 100) if total else 0
        st.subheader("Persentase Penyelesaian")
        st.progress(percent / 100 if total else 0)
        st.metric("Tugas selesai", f"{completed} dari {total}", f"{percent}%")

st.sidebar.markdown("---")
st.sidebar.caption("Dibuat untuk proyek Tugas Akhir • StudyBuddy")
