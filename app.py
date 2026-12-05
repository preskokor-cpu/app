import csv
import json
import tkinter as tk
import uuid
from datetime import date, time, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


DATA_FILE = Path(__file__).with_name("jadwal_mingguan.json")
DAY_NAMES = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


class WeeklyScheduleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ritme Minggu | Jadwal Interaktif")
        self.root.geometry("1120x760")
        self.root.minsize(860, 620)
        self.root.configure(bg="#f1f4ef")

        self.mode = tk.StringVar(value="Piket")
        today = date.today()
        self.week_start = today - timedelta(days=today.weekday())
        self.entries = self._load_entries()
        self.selected_id = None
        self.row_ids = {}

        self._configure_style()
        self._build_layout()
        self._render_schedule()

    def _configure_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background="#f1f4ef")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f1f4ef", foreground="#1d332d", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#ffffff", foreground="#1d332d", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#ffffff", foreground="#718079", font=("Segoe UI", 9))
        style.configure("Section.TLabel", background="#ffffff", foreground="#123d35", font=("Segoe UI", 13, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 7))
        style.configure("Accent.TButton", background="#e7684a", foreground="#ffffff", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#d55538")])
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", foreground="#20342e", rowheight=36, font=("Segoe UI", 10), borderwidth=0)
        style.configure("Treeview.Heading", background="#e8eee8", foreground="#43584f", font=("Segoe UI", 9, "bold"), padding=(8, 9))
        style.map("Treeview", background=[("selected", "#d8e9df")], foreground=[("selected", "#123d35")])
        style.configure("TRadiobutton", background="#123d35", foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(7, 5))

    def _build_layout(self):
        header = tk.Frame(self.root, bg="#123d35", padx=28, pady=20)
        header.pack(fill="x")
        header.columnconfigure(0, weight=1)

        title_box = tk.Frame(header, bg="#123d35")
        title_box.grid(row=0, column=0, sticky="w")
        tk.Label(title_box, text="Ritme Minggu", bg="#123d35", fg="#ffffff", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        tk.Label(title_box, text="Satu tempat untuk merapikan jadwal pekanmu.", bg="#123d35", fg="#d7e8df", font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

        mode_box = tk.Frame(header, bg="#123d35")
        mode_box.grid(row=0, column=1, sticky="e")
        for value in ("Piket", "Kuliah"):
            ttk.Radiobutton(mode_box, text=value, value=value, variable=self.mode, command=self._on_mode_change).pack(side="left", padx=(0, 5))

        toolbar = ttk.Frame(self.root, padding=(24, 17, 24, 12))
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="‹", width=3, command=lambda: self._shift_week(-1)).pack(side="left")
        ttk.Button(toolbar, text="Minggu ini", command=self._go_to_current_week).pack(side="left", padx=7)
        ttk.Button(toolbar, text="›", width=3, command=lambda: self._shift_week(1)).pack(side="left")
        self.week_label = ttk.Label(toolbar, text="", font=("Segoe UI", 12, "bold"))
        self.week_label.pack(side="left", padx=15)
        ttk.Button(toolbar, text="Ekspor CSV", command=self._export_csv).pack(side="right")

        content = ttk.Frame(self.root, padding=(24, 0, 24, 22))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0, minsize=310)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        self.form_panel = ttk.Frame(content, style="Panel.TFrame", padding=20)
        self.form_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.schedule_panel = ttk.Frame(content, style="Panel.TFrame", padding=(16, 16, 16, 12))
        self.schedule_panel.grid(row=0, column=1, sticky="nsew")
        self.schedule_panel.rowconfigure(1, weight=1)
        self.schedule_panel.columnconfigure(0, weight=1)

        self._build_form()
        ttk.Label(self.schedule_panel, text="Jadwal pekan ini", style="Section.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 12))
        table_frame = ttk.Frame(self.schedule_panel, style="Panel.TFrame")
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        columns = ("day", "time", "title", "detail")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in (
            ("day", "TANGGAL", 135),
            ("time", "WAKTU", 115),
            ("title", "KEGIATAN", 190),
            ("detail", "KETERANGAN", 170),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=75, anchor="w", stretch=column in ("title", "detail"))
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        actions = ttk.Frame(self.schedule_panel, style="Panel.TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        ttk.Button(actions, text="Hapus pilihan", command=self._delete_selected).pack(side="left")
        self.count_label = ttk.Label(actions, text="", style="Muted.TLabel")
        self.count_label.pack(side="right", pady=7)
        self._on_mode_change()

    def _build_form(self):
        ttk.Label(self.form_panel, text="Tambah jadwal", style="Section.TLabel").pack(anchor="w")
        ttk.Label(self.form_panel, text="Isi kegiatan, lalu simpan ke minggu terpilih.", style="Muted.TLabel", wraplength=265).pack(anchor="w", pady=(4, 17))

        self.title_label = ttk.Label(self.form_panel, text="Kegiatan", style="Panel.TLabel")
        self.title_label.pack(anchor="w")
        self.title_entry = ttk.Entry(self.form_panel)
        self.title_entry.pack(fill="x", pady=(5, 12))

        ttk.Label(self.form_panel, text="Tanggal (YYYY-MM-DD)", style="Panel.TLabel").pack(anchor="w")
        self.date_entry = ttk.Entry(self.form_panel)
        self.date_entry.insert(0, self.week_start.isoformat())
        self.date_entry.pack(fill="x", pady=(5, 12))

        time_row = ttk.Frame(self.form_panel, style="Panel.TFrame")
        time_row.pack(fill="x")
        time_row.columnconfigure(0, weight=1)
        time_row.columnconfigure(1, weight=1)
        ttk.Label(time_row, text="Mulai", style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(time_row, text="Selesai", style="Panel.TLabel").grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.start_entry = ttk.Entry(time_row, width=10)
        self.start_entry.insert(0, "07:00")
        self.start_entry.grid(row=1, column=0, sticky="ew", pady=(5, 12), padx=(0, 6))
        self.end_entry = ttk.Entry(time_row, width=10)
        self.end_entry.insert(0, "08:00")
        self.end_entry.grid(row=1, column=1, sticky="ew", pady=(5, 12), padx=(2, 0))

        self.detail_label = ttk.Label(self.form_panel, text="Keterangan", style="Panel.TLabel")
        self.detail_label.pack(anchor="w")
        self.detail_entry = ttk.Entry(self.form_panel)
        self.detail_entry.pack(fill="x", pady=(5, 16))

        self.save_button = ttk.Button(self.form_panel, text="Simpan jadwal", style="Accent.TButton", command=self._save_entry)
        self.save_button.pack(fill="x")
        self.cancel_button = ttk.Button(self.form_panel, text="Batal ubah", command=self._reset_form)
        self.cancel_button.pack(fill="x", pady=(7, 0))
        self.cancel_button.pack_forget()

        ttk.Separator(self.form_panel).pack(fill="x", pady=18)
        ttk.Label(self.form_panel, text="Buat rotasi piket", style="Section.TLabel").pack(anchor="w")
        ttk.Label(self.form_panel, text="Masukkan nama dan tugas, pisahkan dengan koma.", style="Muted.TLabel", wraplength=265).pack(anchor="w", pady=(4, 12))
        ttk.Label(self.form_panel, text="Nama petugas", style="Panel.TLabel").pack(anchor="w")
        self.people_entry = ttk.Entry(self.form_panel)
        self.people_entry.insert(0, "Andi, Budi, Citra, Dini")
        self.people_entry.pack(fill="x", pady=(5, 10))
        ttk.Label(self.form_panel, text="Daftar tugas", style="Panel.TLabel").pack(anchor="w")
        self.tasks_entry = ttk.Entry(self.form_panel)
        self.tasks_entry.insert(0, "Sapu kelas, Rapikan meja, Papan tulis")
        self.tasks_entry.pack(fill="x", pady=(5, 12))
        self.generate_button = ttk.Button(self.form_panel, text="Buat jadwal Senin–Jumat", command=self._generate_roster)
        self.generate_button.pack(fill="x")

    def _load_entries(self):
        try:
            with DATA_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _persist(self):
        with DATA_FILE.open("w", encoding="utf-8") as file:
            json.dump(self.entries, file, ensure_ascii=False, indent=2)

    def _on_mode_change(self):
        is_duty = self.mode.get() == "Piket"
        self.title_label.configure(text="Nama tugas" if is_duty else "Mata kuliah")
        self.detail_label.configure(text="Petugas" if is_duty else "Ruang / dosen")
        self.generate_button.configure(state="normal" if is_duty else "disabled")
        self._reset_form()
        self._render_schedule()

    def _week_bounds(self):
        return self.week_start, self.week_start + timedelta(days=7)

    def _shift_week(self, amount):
        self.week_start += timedelta(days=7 * amount)
        if not self.selected_id:
            self._set_form_date(self.week_start)
        self._render_schedule()

    def _go_to_current_week(self):
        today = date.today()
        self.week_start = today - timedelta(days=today.weekday())
        if not self.selected_id:
            self._set_form_date(self.week_start)
        self._render_schedule()

    def _set_form_date(self, value):
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, value.isoformat())

    def _render_schedule(self):
        start, end = self._week_bounds()
        end_day = end - timedelta(days=1)
        self.week_label.configure(text=f"{start.strftime('%d %b')} – {end_day.strftime('%d %b %Y')}")
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.row_ids.clear()
        visible = [entry for entry in self.entries if entry.get("mode") == self.mode.get() and start.isoformat() <= entry.get("date", "") < end.isoformat()]
        visible.sort(key=lambda entry: (entry["date"], entry.get("start", ""), entry.get("title", "").casefold()))
        for entry in visible:
            entry_date = date.fromisoformat(entry["date"])
            row = self.tree.insert("", "end", values=(f"{DAY_NAMES[entry_date.weekday()]}, {entry_date.strftime('%d %b')}", f"{entry['start']}–{entry['end']}", entry["title"], entry.get("detail", "")))
            self.row_ids[row] = entry["id"]
        self.count_label.configure(text=f"{len(visible)} kegiatan")

    def _save_entry(self):
        title = self.title_entry.get().strip()
        detail = self.detail_entry.get().strip()
        try:
            entry_date = date.fromisoformat(self.date_entry.get().strip())
            start = time.fromisoformat(self.start_entry.get().strip())
            end = time.fromisoformat(self.end_entry.get().strip())
            if end <= start:
                raise ValueError("Waktu selesai harus setelah waktu mulai.")
        except ValueError as error:
            messagebox.showerror("Jadwal belum valid", f"Periksa tanggal dan waktu. {error}", parent=self.root)
            return
        if not title:
            messagebox.showerror("Jadwal belum lengkap", "Nama kegiatan wajib diisi.", parent=self.root)
            return
        week_start, week_end = self._week_bounds()
        if not week_start <= entry_date < week_end:
            messagebox.showerror("Tanggal di luar minggu", "Pilih tanggal yang termasuk dalam minggu yang sedang dibuka.", parent=self.root)
            return

        if self.selected_id:
            entry = next(item for item in self.entries if item["id"] == self.selected_id)
            entry.update(mode=self.mode.get(), date=entry_date.isoformat(), start=start.strftime("%H:%M"), end=end.strftime("%H:%M"), title=title, detail=detail)
        else:
            self.entries.append({"id": uuid.uuid4().hex, "mode": self.mode.get(), "date": entry_date.isoformat(), "start": start.strftime("%H:%M"), "end": end.strftime("%H:%M"), "title": title, "detail": detail})
        self._persist()
        self._reset_form()
        self._render_schedule()

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        entry_id = self.row_ids.get(selection[0])
        entry = next((item for item in self.entries if item["id"] == entry_id), None)
        if entry is None:
            return
        self.selected_id = entry_id
        fields = ((self.title_entry, entry["title"]), (self.date_entry, entry["date"]), (self.start_entry, entry["start"]), (self.end_entry, entry["end"]), (self.detail_entry, entry.get("detail", "")))
        for widget, value in fields:
            widget.delete(0, tk.END)
            widget.insert(0, value)
        self.save_button.configure(text="Perbarui jadwal")
        self.cancel_button.pack(fill="x", pady=(7, 0))

    def _reset_form(self):
        self.selected_id = None
        for widget in (self.title_entry, self.detail_entry):
            widget.delete(0, tk.END)
        self._set_form_date(self.week_start)
        self.start_entry.delete(0, tk.END)
        self.start_entry.insert(0, "07:00")
        self.end_entry.delete(0, tk.END)
        self.end_entry.insert(0, "08:00")
        self.save_button.configure(text="Simpan jadwal")
        self.cancel_button.pack_forget()
        for row in self.tree.selection():
            self.tree.selection_remove(row)

    def _delete_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Pilih jadwal", "Pilih satu jadwal dari daftar terlebih dahulu.", parent=self.root)
            return
        entry_id = self.row_ids.get(selection[0])
        if messagebox.askyesno("Hapus jadwal", "Hapus jadwal yang dipilih?", parent=self.root):
            self.entries = [entry for entry in self.entries if entry["id"] != entry_id]
            self._persist()
            self._reset_form()
            self._render_schedule()

    def _generate_roster(self):
        people = list(dict.fromkeys(name.strip() for name in self.people_entry.get().split(",") if name.strip()))
        tasks = [task.strip() for task in self.tasks_entry.get().split(",") if task.strip()]
        if not people or not tasks:
            messagebox.showerror("Data belum lengkap", "Isi minimal satu nama petugas dan satu tugas.", parent=self.root)
            return
        week_dates = [self.week_start + timedelta(days=offset) for offset in range(5)]
        target_days = {day.isoformat() for day in week_dates}
        if any(entry.get("mode") == "Piket" and entry.get("date") in target_days for entry in self.entries):
            confirmed = messagebox.askyesno("Jadwal piket sudah ada", "Jadwal piket minggu ini akan ditambah, bukan diganti. Lanjutkan?", parent=self.root)
            if not confirmed:
                return

        counts = {person: 0 for person in people}
        already_assigned = {day.isoformat(): set() for day in week_dates}
        for entry in self.entries:
            if entry.get("mode") == "Piket" and entry.get("date") in already_assigned and entry.get("detail") in counts:
                counts[entry["detail"]] += 1
                already_assigned[entry["date"]].add(entry["detail"])
        for day_index, day in enumerate(week_dates):
            for task_index, task in enumerate(tasks):
                available = [person for person in people if person not in already_assigned[day.isoformat()]] or people
                person = min(available, key=lambda name: (counts[name], (people.index(name) - day_index - task_index) % len(people)))
                counts[person] += 1
                already_assigned[day.isoformat()].add(person)
                self.entries.append({"id": uuid.uuid4().hex, "mode": "Piket", "date": day.isoformat(), "start": "07:00", "end": "07:15", "title": task, "detail": person})
        self._persist()
        self._render_schedule()
        messagebox.showinfo("Jadwal dibuat", f"{len(tasks) * len(week_dates)} tugas piket sudah dibagikan untuk Senin–Jumat.", parent=self.root)

    def _export_csv(self):
        start, end = self._week_bounds()
        visible = [entry for entry in self.entries if entry.get("mode") == self.mode.get() and start.isoformat() <= entry.get("date", "") < end.isoformat()]
        if not visible:
            messagebox.showinfo("Belum ada jadwal", "Tidak ada jadwal untuk diekspor pada minggu ini.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Ekspor jadwal ke CSV", defaultextension=".csv", initialfile=f"jadwal-{self.mode.get().lower()}-{start.isoformat()}.csv", filetypes=(("CSV", "*.csv"),))
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(("Tanggal", "Hari", "Mulai", "Selesai", "Kegiatan", "Keterangan", "Jenis"))
            for entry in sorted(visible, key=lambda item: (item["date"], item["start"])):
                entry_date = date.fromisoformat(entry["date"])
                writer.writerow((entry["date"], DAY_NAMES[entry_date.weekday()], entry["start"], entry["end"], entry["title"], entry.get("detail", ""), entry["mode"]))
        messagebox.showinfo("Ekspor selesai", "File CSV berhasil disimpan.", parent=self.root)


if __name__ == "__main__":
    window = tk.Tk()
    app = WeeklyScheduleApp(window)
    window.mainloop()