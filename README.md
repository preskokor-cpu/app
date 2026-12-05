# Ritme Minggu

Aplikasi Python interaktif untuk menyusun jadwal piket atau jadwal kuliah mingguan.

## Menjalankan lokal

Pastikan Python 3 sudah terpasang, lalu jalankan dari folder proyek:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Streamlit akan membuka aplikasi di browser, biasanya pada `http://localhost:8501`.

Versi desktop Tkinter juga tersedia dengan `python app.py`.

## Deploy ke Streamlit Community Cloud

1. Unggah repository ini ke GitHub.
2. Masuk ke Streamlit Community Cloud dan pilih **Create app**.
3. Hubungkan repository GitHub, pilih branch `main`, dan isi **Main file path** dengan `streamlit_app.py`.
4. Pilih **Deploy**. Streamlit memasang dependensi dari `requirements.txt`.

## Fitur

- Beralih antara mode jadwal piket dan jadwal kuliah.
- Melihat agenda satu minggu dan berpindah pekan.
- Menambah, mengubah, dan menghapus jadwal.
- Membuat rotasi tugas piket Senin sampai Jumat dari daftar nama dan tugas.
- Mengunduh jadwal minggu aktif sebagai CSV.
- Menyimpan jadwal ke `jadwal_mingguan.json`.

Penyimpanan file lokal pada Streamlit Community Cloud bersifat sementara dan dapat hilang saat aplikasi dimulai ulang.