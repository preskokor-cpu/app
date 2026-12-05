# Ritme Minggu

Aplikasi desktop Python untuk menyusun jadwal piket atau jadwal kuliah mingguan.

## Menjalankan aplikasi

Pastikan Python 3 sudah terpasang, lalu jalankan dari folder aplikasi:

```powershell
python app.py
```

Di Windows, perintah berikut juga bisa digunakan jika Python Launcher tersedia:

```powershell
py app.py
```

Aplikasi menggunakan Tkinter dari pustaka standar Python, jadi tidak perlu memasang paket tambahan.

## Fitur

- Beralih antara mode jadwal piket dan jadwal kuliah.
- Melihat jadwal per minggu dan berpindah ke minggu sebelumnya atau berikutnya.
- Menambah, mengubah, dan menghapus kegiatan beserta waktu dan keterangannya.
- Membuat rotasi tugas piket Senin sampai Jumat dari daftar nama dan tugas.
- Mengekspor jadwal minggu aktif ke CSV.
- Menyimpan jadwal otomatis ke `jadwal_mingguan.json` di folder aplikasi.