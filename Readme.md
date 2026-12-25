# DoubleSpect 0.1

Terjemahkan error Python jadi penjelasan yang gampang dipahami, lengkap dengan analogi, solusi, dan 1 baris **Fix-Prompt** siap tempel ke coding assistant.

*English version below.*

```
[DoubleSpect 0.1] TypeError (kasir.py, baris 3)
  Kode       : pesan = "Umur gw: " + umur
  Artinya    : Lu mencoba menggabungkan teks (str) dengan angka (int) secara langsung.
  Analogi    : Kayak nyuruh kalkulator menjumlahkan kata "Halo" ditambah 15 — beda tipe, tidak bisa digabung langsung.
  Solusi     : Ubah angka jadi teks pakai str(umur) atau gunakan f-string seperti f"Umur gw: {umur}".
  Fix-Prompt : Perbaiki TypeError di kasir.py baris 3 (`pesan = "Umur gw: " + umur`). Konversi int ke str() atau pakai f-string. Ubah HANYA baris ini tanpa mengubah logika lain.
  Asli       : TypeError: can only concatenate str (not "int") to str
```

## Cara Pasang (3 langkah)

1. Download file [`DoubleSpect.py`](DoubleSpect.py) (klik file-nya, lalu tombol **Download raw file**).
2. Taruh di **folder yang sama** dengan file Python utama lu:
   ```
   proyek-gw/
   ├── DoubleSpect.py
   └── main.py
   ```
3. Tulis ini di **baris paling atas** `main.py`, lalu klik **Run** seperti biasa:
   ```python
   import DoubleSpect
   ```

Selesai. Tidak perlu `pip install`, tidak perlu perintah terminal tambahan. Kalau kode lu jalan normal, DoubleSpect diam total.

### Ganti Bahasa

```python
import DoubleSpect
DoubleSpect.set_lang("en")
```

Pilihan: `"id"` (Bahasa Indonesia, default) dan `"en"` (English).

### Google Colab / Jupyter

Upload `DoubleSpect.py` ke panel **Files** Colab (atau folder notebook), lalu jalankan di sel pertama:

```python
import DoubleSpect
```

Semua error di sel berikutnya akan diterjemahkan otomatis. Kalau habis mengganti isi `DoubleSpect.py`, pilih **Runtime > Restart session** dulu.

## Cara Baca Warnanya

| Baris | Warna | Fungsi |
|---|---|---|
| `[DoubleSpect 0.1] NamaError` | Merah keruh, tebal | Jenis error |
| `Artinya` | Merah muda keruh | Penjelasan utama, baca ini dulu |
| `Analogi` | Krem/amber | Perumpamaan dunia nyata |
| `Solusi`, `Fix-Prompt` | Putih gading | Cara memperbaiki |
| `Kode`, `Asli`, `Jejak` | Abu-abu | Lokasi, potongan kode, pesan asli Python |

Warna otomatis menyesuaikan tema gelap/terang dan aktif di Terminal, VS Code (**Run Python File** / Debug Console), PyCharm, Replit, Google Colab, dan Jupyter. Di VS Code, gunakan tombol **Run Python File** (Terminal) — bukan tab *Output* dari ekstensi Code Runner — agar teks merah muda keruh tampil penuh. Di terminal yang tidak mendukung ANSI (misalnya IDLE, output yang dialihkan ke file, atau variabel lingkungan `NO_COLOR`), warna otomatis dimatikan agar teks tetap bersih. Atur manual dengan `DoubleSpect.set_color(True)` atau `DoubleSpect.set_color(False)`.

## Error yang Dikenali

`TypeError` (gabung `str + int`, operand tidak cocok, perbandingan beda tipe seperti `str > int`, `NoneType`, not callable, not subscriptable, kurang/kelebihan/salah nama argumen, not iterable, `has no len()`, perkalian teks/list, item assignment, index bukan angka), `ValueError` (`int()` / `float()` gagal, unpack, item tidak ada di list), `NameError` (plus saran nama yang mirip), `UnboundLocalError`, `IndexError`, `KeyError`, `AttributeError` (termasuk `NoneType` dan modul), `ZeroDivisionError`, `SyntaxError` (lupa `:`, `=` di `if`, salah sisi `=`, kurung/kutip terbuka, lupa koma, `print` tanpa kurung), `IndentationError`, `TabError`, `ModuleNotFoundError` (lengkap dengan nama paket pip yang benar, misal `cv2` jadi `opencv-python`), `ImportError`, `FileNotFoundError`, `IsADirectoryError`, `PermissionError`, `RecursionError`, `OverflowError`, `AssertionError`, `StopIteration`, `UnicodeDecodeError`, `JSONDecodeError`. Error lain tetap ditampilkan rapi dengan pesan aslinya.

Untuk proyek multi-file, baris `Jejak` menunjukkan jalur pemanggilan antar file, misalnya `main.py:3 (<module>) -> helper.py:2 (bagi)`.

## Fitur Tambahan

```python
try:
    hasil = 10 / 0
except Exception as e:
    DoubleSpect.explain(e)
```

`DoubleSpect.uninstall()` mengembalikan tampilan error bawaan Python.

## Batasan yang Perlu Diketahui

- **Salah ketik (`SyntaxError`/`IndentationError`) di file yang sama dengan `import DoubleSpect`** tidak bisa ditangkap, karena Python menolak file itu sebelum baris mana pun dijalankan. Salah ketik di file lain yang di-import tetap diterjemahkan.
- Error di dalam `threading.Thread` memakai jalur error terpisah milik Python dan tidak diterjemahkan.
- Butuh Python 3.7 atau lebih baru.

---

## English

DoubleSpect turns Python errors into plain-language explanations with a real-world analogy, a fix, and a one-line **Fix-Prompt** you can paste into any coding assistant.

### Install

1. Download [`DoubleSpect.py`](DoubleSpect.py).
2. Put it in the same folder as your main Python file.
3. Add this to the very first line, then press **Run**:
   ```python
   import DoubleSpect
   DoubleSpect.set_lang("en")
   ```

No `pip install`, no extra commands, zero dependencies. When your code runs fine, DoubleSpect stays silent.

In Google Colab or Jupyter, upload `DoubleSpect.py` next to the notebook and run `import DoubleSpect` in the first cell.

### Colors

The error header is dusty red, the **Meaning** line is soft dusty pink (read this first), the analogy is muted amber, the fix and Fix-Prompt are ivory, and location/raw details are gray. Colors turn off automatically where they are not supported (IDLE, redirected output, `NO_COLOR`). Override with `DoubleSpect.set_color(True)` or `DoubleSpect.set_color(False)`.

### Limits

- A syntax error inside the same file that contains `import DoubleSpect` cannot be caught, because Python rejects that file before running any line. Syntax errors in imported files are explained.
- Exceptions raised inside `threading.Thread` are not translated.
- Requires Python 3.7+.

## License

MIT
