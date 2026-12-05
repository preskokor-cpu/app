import csv
import html
import io
import json
import uuid
from datetime import date, time, timedelta
from pathlib import Path

import streamlit as st


DATA_FILE = Path(__file__).with_name("jadwal_mingguan.json")
DAY_NAMES = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
DAY_SHORT_NAMES = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
MONTH_NAMES = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def load_entries():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return [entry for entry in data if isinstance(entry, dict)] if isinstance(data, list) else []


def save_entries(entries):
    temporary_file = DATA_FILE.with_suffix(".tmp")
    temporary_file.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_file.replace(DATA_FILE)


def week_dates(week_start):
    return [week_start + timedelta(days=offset) for offset in range(7)]


def format_date(value):
    return f"{value.day} {MONTH_NAMES[value.month - 1]} {value.year}"


def entry_label(entry):
    entry_date = date.fromisoformat(entry["date"])
    return f"{entry['date']} · {entry['start']} · {entry['title']}"


def make_roster(entries, people, tasks, week_start, replace_existing):
    people = list(dict.fromkeys(name.strip() for name in people if name.strip()))
    tasks = [task.strip() for task in tasks if task.strip()]
    if not people or not tasks:
        return None

    roster_days = week_dates(week_start)[:5]
    roster_day_keys = {day.isoformat() for day in roster_days}
    if replace_existing:
        entries = [
            entry for entry in entries
            if not (entry.get("mode") == "Piket" and entry.get("date") in roster_day_keys)
        ]

    counts = {person: 0 for person in people}
    assigned_by_day = {day.isoformat(): set() for day in roster_days}
    for entry in entries:
        if entry.get("mode") == "Piket" and entry.get("date") in roster_day_keys:
            person = entry.get("detail", "")
            if person in counts:
                counts[person] += 1
                assigned_by_day[entry["date"]].add(person)

    for day_index, day in enumerate(roster_days):
        for task_index, task in enumerate(tasks):
            assigned_today = assigned_by_day[day.isoformat()]
            available = [person for person in people if person not in assigned_today] or people
            person = min(
                available,
                key=lambda name: (counts[name], (people.index(name) - day_index - task_index) % len(people)),
            )
            counts[person] += 1
            assigned_today.add(person)
            entries.append({
                "id": uuid.uuid4().hex,
                "mode": "Piket",
                "date": day.isoformat(),
                "start": "07:00",
                "end": "07:15",
                "title": task,
                "detail": person,
            })
    return entries


def csv_bytes(entries):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("Tanggal", "Hari", "Mulai", "Selesai", "Kegiatan", "Keterangan", "Jenis"))
    for entry in sorted(entries, key=lambda item: (item["date"], item["start"])):
        entry_date = date.fromisoformat(entry["date"])
        writer.writerow((
            entry["date"], DAY_NAMES[entry_date.weekday()], entry["start"], entry["end"],
            entry["title"], entry.get("detail", ""), entry["mode"],
        ))
    return output.getvalue().encode("utf-8-sig")


st.set_page_config(page_title="Ritme Minggu", page_icon="RM", layout="wide")
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
    :root { --forest:#17483d; --coral:#df684c; --ink:#23352f; --muted:#75847d; --paper:#f3f5ef; --line:#e4e9e2; }
    .stApp { background:var(--paper); color:var(--ink); font-family:'DM Sans',sans-serif; }
    [data-testid="stHeader"] { background:transparent; }
    .block-container { max-width:1420px; padding-top:2rem; padding-bottom:3rem; }
    h1,h2,h3 { font-family:'Manrope','DM Sans',sans-serif; color:var(--forest); letter-spacing:0; }
    .hero { background:var(--forest); color:white; padding:24px 30px; border-radius:10px; margin-bottom:18px; }
    .hero h1 { color:white; font-size:30px; margin:0 0 3px 0; }
    .hero p { color:#d5e5dd; margin:0; font-size:14px; }
    .section-label { color:var(--forest); font-family:'Manrope',sans-serif; font-size:18px; font-weight:800; margin:2px 0 12px; }
    .day-heading { color:var(--forest); font-weight:700; font-size:13px; border-bottom:1px solid var(--line); padding-bottom:8px; margin-bottom:8px; }
    .day-date { color:var(--muted); font-size:11px; font-weight:500; }
    .slot { background:#f7f8f4; border-left:3px solid var(--coral); padding:8px 8px 8px 10px; margin:8px 0; border-radius:0 5px 5px 0; overflow-wrap:anywhere; }
    .slot-time { display:block; color:var(--coral); font-size:11px; font-weight:700; }
    .slot-title { display:block; color:var(--ink); font-size:12px; font-weight:700; margin-top:3px; }
    .slot-detail { display:block; color:var(--muted); font-size:11px; margin-top:2px; }
    [data-testid="stMetric"] { background:white; border:1px solid var(--line); border-radius:7px; padding:12px 14px; }
    [data-testid="stMetricLabel"] { color:var(--muted); }
    [data-testid="stMetricValue"] { color:var(--forest); }
    div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] { background:var(--coral); border-color:var(--coral); color:white; }
    div.stButton > button, div.stDownloadButton > button { border-radius:6px; }
    [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--line); background:white; }
    @media (max-width: 760px) { .block-container { padding:1rem 1rem 2rem; } .hero { padding:20px; } .hero h1 { font-size:25px; } }
    </style>
    <div class="hero"><h1>Ritme Minggu</h1><p>Rencanakan tugas piket dan jadwal kuliah dalam satu tampilan.</p></div>
    """,
    unsafe_allow_html=True,
)

if "week_start" not in st.session_state:
    today = date.today()
    st.session_state.week_start = today - timedelta(days=today.weekday())

mode = st.radio("Jenis jadwal", ("Piket", "Kuliah"), horizontal=True, label_visibility="collapsed")
week_start = st.session_state.week_start
week_end = week_start + timedelta(days=6)

previous_col, current_col, week_col, next_col, export_col = st.columns((0.8, 1, 4, 0.8, 1.2))
with previous_col:
    if st.button("‹ Pekan", use_container_width=True):
        st.session_state.week_start -= timedelta(days=7)
        st.rerun()
with current_col:
    if st.button("Minggu ini", use_container_width=True):
        today = date.today()
        st.session_state.week_start = today - timedelta(days=today.weekday())
        st.rerun()
with week_col:
    st.markdown(f"<div style='padding:8px 0;font-weight:700;color:#17483d'>{format_date(week_start)} — {format_date(week_end)}</div>", unsafe_allow_html=True)
with next_col:
    if st.button("Pekan ›", use_container_width=True):
        st.session_state.week_start += timedelta(days=7)
        st.rerun()

entries = load_entries()
week_end_exclusive = week_start + timedelta(days=7)
visible_entries = [
    entry for entry in entries
    if entry.get("mode") == mode and week_start.isoformat() <= entry.get("date", "") < week_end_exclusive.isoformat()
]
visible_entries.sort(key=lambda item: (item["date"], item.get("start", "")))

with export_col:
    st.download_button(
        "Ekspor CSV",
        data=csv_bytes(visible_entries),
        file_name=f"jadwal-{mode.lower()}-{week_start.isoformat()}.csv",
        mime="text/csv",
        use_container_width=True,
        disabled=not visible_entries,
    )

metric_total, metric_week, metric_mode = st.columns(3)
metric_total.metric("Kegiatan minggu ini", len(visible_entries))
metric_week.metric("Rentang", f"{week_start.strftime('%d/%m')} – {week_end.strftime('%d/%m')}")
metric_mode.metric("Tampilan", mode)

form_column, schedule_column = st.columns((1, 2.1), gap="large")
with form_column:
    st.markdown('<div class="section-label">Kelola jadwal</div>', unsafe_allow_html=True)
    entry_ids = [entry["id"] for entry in visible_entries]
    selected_id = st.selectbox(
        "Pilih kegiatan untuk diubah atau dihapus",
        options=[None, *entry_ids],
        format_func=lambda value: "Tambah jadwal baru" if value is None else entry_label(next(item for item in visible_entries if item["id"] == value)),
        key=f"edit_{mode}_{week_start.isoformat()}",
    )
    selected_entry = next((entry for entry in visible_entries if entry["id"] == selected_id), None)
    default_date = date.fromisoformat(selected_entry["date"]) if selected_entry else max(week_start, min(date.today(), week_end))
    title_label = "Nama tugas" if mode == "Piket" else "Mata kuliah"
    detail_label = "Petugas" if mode == "Piket" else "Ruang / dosen"

    with st.form(f"schedule_form_{mode}_{selected_id or 'new'}", clear_on_submit=False):
        title = st.text_input(title_label, value=selected_entry.get("title", "") if selected_entry else "")
        entry_date = st.date_input("Tanggal", value=default_date, min_value=week_start, max_value=week_end)
        start_col, end_col = st.columns(2)
        with start_col:
            start_time = st.time_input("Mulai", value=time.fromisoformat(selected_entry["start"]) if selected_entry else time(7, 0))
        with end_col:
            end_time = st.time_input("Selesai", value=time.fromisoformat(selected_entry["end"]) if selected_entry else time(8, 0))
        detail = st.text_input(detail_label, value=selected_entry.get("detail", "") if selected_entry else "")
        submitted = st.form_submit_button("Perbarui jadwal" if selected_entry else "Tambah jadwal", type="primary", use_container_width=True)

    if submitted:
        if not title.strip():
            st.error(f"{title_label} wajib diisi.")
        elif end_time <= start_time:
            st.error("Waktu selesai harus setelah waktu mulai.")
        elif not week_start <= entry_date <= week_end:
            st.error("Tanggal harus berada di minggu yang sedang dibuka.")
        else:
            record = {
                "id": selected_id or uuid.uuid4().hex,
                "mode": mode,
                "date": entry_date.isoformat(),
                "start": start_time.strftime("%H:%M"),
                "end": end_time.strftime("%H:%M"),
                "title": title.strip(),
                "detail": detail.strip(),
            }
            if selected_id:
                entries = [record if item.get("id") == selected_id else item for item in entries]
            else:
                entries.append(record)
            save_entries(entries)
            st.rerun()

    if selected_entry and st.button("Hapus jadwal terpilih", use_container_width=True):
        save_entries([item for item in entries if item.get("id") != selected_id])
        st.rerun()

    if mode == "Piket":
        with st.expander("Buat rotasi piket Senin–Jumat"):
            with st.form("roster_form"):
                people_text = st.text_area("Nama petugas, pisahkan dengan koma", value="Andi, Budi, Citra, Dini", height=75)
                tasks_text = st.text_area("Daftar tugas, pisahkan dengan koma", value="Sapu kelas, Rapikan meja, Papan tulis", height=75)
                replace_existing = st.checkbox("Ganti jadwal piket yang sudah ada minggu ini")
                generate = st.form_submit_button("Buat rotasi", use_container_width=True)
            if generate:
                people = [name.strip() for name in people_text.split(",") if name.strip()]
                tasks = [task.strip() for task in tasks_text.split(",") if task.strip()]
                updated_entries = make_roster(entries, people, tasks, week_start, replace_existing)
                if updated_entries is None:
                    st.error("Isi minimal satu nama petugas dan satu tugas.")
                else:
                    save_entries(updated_entries)
                    st.rerun()

with schedule_column:
    st.markdown('<div class="section-label">Agenda pekan ini</div>', unsafe_allow_html=True)
    days = week_dates(week_start)
    day_tabs = st.tabs(DAY_SHORT_NAMES)
    for day_tab, day in zip(day_tabs, days):
        with day_tab:
            st.markdown(f"**{DAY_NAMES[day.weekday()]}, {format_date(day)}**")
            day_entries = [entry for entry in visible_entries if entry.get("date") == day.isoformat()]
            if not day_entries:
                st.caption("Tidak ada jadwal untuk hari ini.")
            for entry in day_entries:
                safe_title = html.escape(entry.get("title", ""))
                safe_detail = html.escape(entry.get("detail", ""))
                st.markdown(
                    f'<div class="slot"><span class="slot-time">{html.escape(entry.get("start", ""))}–{html.escape(entry.get("end", ""))}</span><span class="slot-title">{safe_title}</span><span class="slot-detail">{safe_detail}</span></div>',
                    unsafe_allow_html=True,
                )

st.caption("Data jadwal disimpan di file lokal jadwal_mingguan.json. Pada Streamlit Community Cloud, penyimpanan lokal bersifat sementara.")
