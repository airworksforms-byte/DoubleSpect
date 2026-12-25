import sys
import re
import traceback
from pathlib import Path

__version__ = "0.1"
__all__ = ["set_lang", "get_lang", "set_color", "explain", "install", "uninstall"]

_RED = "\033[38;5;167m"
_RED_SOFT = "\033[38;5;174m"
_AMBER = "\033[38;5;180m"
_IVORY = "\033[38;5;252m"
_GRAY = "\033[38;5;244m"
_BOLD = "\033[1m"
_RESET = "\033[0m"

_state = {
    "lang": "id",
    "installed": False,
    "prev_hook": None,
    "ipython": None,
    "prev_syntax": None,
    "color": None,
    "vt": False,
}

_LABELS = {
    "id": {
        "line": "baris",
        "code": "Kode",
        "meaning": "Artinya",
        "analogy": "Analogi",
        "fix": "Solusi",
        "prompt": "Fix-Prompt",
        "raw": "Asli",
        "trace": "Jejak",
        "unknown": "tidak diketahui",
        "prompt_tpl": "Perbaiki {exc} di {file} baris {line}{code}. {hint} Ubah HANYA baris ini tanpa mengubah logika lain.",
    },
    "en": {
        "line": "line",
        "code": "Code",
        "meaning": "Meaning",
        "analogy": "Analogy",
        "fix": "Fix",
        "prompt": "Fix-Prompt",
        "raw": "Raw",
        "trace": "Trace",
        "unknown": "unknown",
        "prompt_tpl": "Fix {exc} at {file} line {line}{code}. {hint} Modify ONLY this line without altering other logic.",
    },
}

_TYPES = {
    "id": {
        "int": "angka (int)",
        "float": "angka desimal (float)",
        "str": "teks (str)",
        "list": "list",
        "dict": "dictionary (dict)",
        "NoneType": "None (kosong)",
        "tuple": "tuple",
        "bool": "boolean (bool)",
        "set": "set",
    },
    "en": {
        "int": "an integer (int)",
        "float": "a float (float)",
        "str": "a string (str)",
        "list": "a list",
        "dict": "a dictionary (dict)",
        "NoneType": "None",
        "tuple": "a tuple",
        "bool": "a boolean (bool)",
        "set": "a set",
    },
}

_RULES = [
    ("ZeroDivisionError", None, None,
     ("Lu membagi sebuah angka dengan nol.",
      "Kayak membagi 10 kue ke 0 orang — pembagiannya tidak masuk akal.",
      "Cek dulu pembaginya, misal `if pembagi != 0:` sebelum melakukan pembagian.",
      "Tambahkan pengecekan agar pembagi tidak bernilai 0 sebelum dibagi."),
     ("You divided a number by zero.",
      "Like splitting 10 cakes among 0 people — it makes no sense.",
      "Check the divisor first, e.g. `if divisor != 0:` before dividing.",
      "Add a check so the divisor is never 0 before dividing.")),
    ("IndexError", None, None,
     ("Lu mengambil posisi (index) yang tidak ada di dalam {obj}.",
      "Kayak nyari kursi nomor 10 di bioskop yang cuma punya 5 kursi.",
      "Cek panjangnya pakai len({obj}). Index dimulai dari 0, jadi index terakhir adalah len({obj}) - 1.",
      "Pastikan index berada di rentang 0 sampai len({obj}) - 1 sebelum diakses."),
     ("You accessed a position (index) that does not exist in {obj}.",
      "Like looking for seat number 10 in a cinema that only has 5 seats.",
      "Check the size with len({obj}). Indexes start at 0, so the last one is len({obj}) - 1.",
      "Make sure the index stays between 0 and len({obj}) - 1 before accessing it.")),
    ("KeyError", None, None,
     ("Lu mencari kunci {key} di dictionary, tapi kunci itu tidak ada.",
      "Kayak nyari kontak {key} di HP padahal belum pernah disimpan.",
      "Cek dulu pakai `if {key} in {obj}:` atau ambil dengan aman pakai {obj}.get({key}).",
      "Gunakan {obj}.get({key}) atau cek keberadaan kunci sebelum diakses."),
     ("You looked up the key {key} in a dictionary, but it does not exist.",
      "Like searching your phone for the contact {key} that was never saved.",
      "Check first with `if {key} in {obj}:` or read it safely with {obj}.get({key}).",
      "Use {obj}.get({key}) or check that the key exists before accessing it.")),
    ("UnboundLocalError", r"'(?P<name>[^']+)'", None,
     ("Variabel `{name}` dipakai di dalam fungsi sebelum diberi nilai di fungsi itu.",
      "Kayak mau minum kopi dari gelas yang baru akan diisi nanti.",
      "Beri nilai `{name}` sebelum dipakai, atau kirim lewat parameter / tambahkan `global {name}`.",
      "Inisialisasi `{name}` sebelum dipakai di fungsi atau kirim lewat parameter."),
     ("The variable `{name}` is used inside a function before it gets a value there.",
      "Like drinking coffee from a cup that will only be filled later.",
      "Assign `{name}` before using it, or pass it as a parameter / add `global {name}`.",
      "Initialize `{name}` before use inside the function or pass it as a parameter.")),
    ("NameError", r"name '(?P<name>[^']+)' is not defined", None,
     ("Lu memakai nama `{name}` yang belum pernah dibuat atau salah ketik.",
      "Kayak manggil teman bernama \"{name}\" di kelas, padahal tidak ada murid dengan nama itu.",
      "Cek ejaan `{name}` (huruf besar/kecil berpengaruh), atau buat/import dulu sebelum dipakai.",
      "Definisikan atau import `{name}` sebelum dipakai, atau perbaiki salah ketiknya."),
     ("You used the name `{name}`, which was never created or is misspelled.",
      "Like calling a classmate named \"{name}\" when nobody in class has that name.",
      "Check the spelling of `{name}` (case matters), or define/import it before use.",
      "Define or import `{name}` before using it, or fix the typo.")),
    ("NameError", None, None,
     ("Ada nama variabel/fungsi yang dipakai sebelum dibuat.",
      "Kayak manggil orang yang belum datang ke ruangan.",
      "Pastikan nama tersebut sudah dibuat atau di-import sebelum baris ini.",
      "Definisikan nama yang hilang sebelum baris ini dipakai."),
     ("A variable or function name is used before it exists.",
      "Like calling someone who has not entered the room yet.",
      "Make sure the name is defined or imported before this line.",
      "Define the missing name before this line runs.")),
    ("TypeError", r'can only concatenate str \(not "(?P<t>\w+)"\) to str', None,
     ("Lu mencoba menggabungkan teks (str) dengan {tdesc} secara langsung.",
      "Kayak nyuruh kalkulator menjumlahkan kata \"Halo\" ditambah 15 — beda tipe, tidak bisa digabung langsung.",
      "Ubah {val_kind} jadi teks pakai str({var}) atau gunakan f-string seperti {fstr}.",
      "Konversi {t} ke str() atau pakai f-string."),
     ("You tried to concatenate a string (str) directly with {tdesc}.",
      "Like asking a calculator to add the word \"Hello\" plus 15 — incompatible types.",
      "Convert {val_kind} with str({var}) or use an f-string like {fstr}.",
      "Convert {t} to str() or use an f-string.")),
    ("TypeError", r"unsupported operand type\(s\) for (?P<op>.+?): '(?P<a>NoneType|\w+)' and '(?P<b>NoneType|\w+)'", None,
     ("Lu memakai operator `{op}` pada dua tipe yang tidak cocok: {a} dan {b}.",
      "Kayak menjumlahkan 3 apel dengan sebuah lagu — dua hal yang tidak bisa dihitung bareng.",
      "{op_fix}",
      "Samakan tipe data {a} dan {b} (dan pastikan tidak None) sebelum operasi `{op}`."),
     ("You used the `{op}` operator on two incompatible types: {a} and {b}.",
      "Like adding 3 apples to a song — they cannot be counted together.",
      "{op_fix}",
      "Make {a} and {b} compatible types (and not None) before the `{op}` operation.")),
    ("TypeError", r"'(?P<op><|>|<=|>=)' not supported between instances of '(?P<a>\w+)' and '(?P<b>\w+)'", None,
     ("Lu membandingkan {a} dan {b} pakai `{op}`, padahal dua tipe ini tidak bisa dibandingkan langsung.",
      "Kayak nanya mana yang lebih besar antara kata \"20\" dan angka 18 — satunya teks, satunya angka.",
      "Samakan tipenya dulu. Kalau berasal dari input(), ubah ke angka pakai int() atau float().",
      "Konversi kedua sisi perbandingan `{op}` ke tipe yang sama (misal int() atau float())."),
     ("You compared {a} and {b} with `{op}`, which cannot be compared directly.",
      "Like asking whether the word \"20\" is bigger than the number 18 — one is text, one is a number.",
      "Convert both sides to the same type first. If a value came from input(), convert it with int() or float().",
      "Convert both sides of `{op}` to the same type (e.g. int() or float()).")),
    ("TypeError", r"'NoneType' object is not callable", None,
     ("Lu memanggil variabel yang nilainya None seolah-olah itu fungsi.",
      "Kayak menekan tombol panggilan pada kontak yang kosong — tidak ada siapa-siapa yang bisa dipanggil.",
      "Cek dari mana variabel itu berasal; biasanya fungsi lupa `return` atau nilai belum diisi fungsi yang benar.",
      "Pastikan variabel bukan None sebelum dipanggil dengan ()."),
     ("You called a variable whose value is None as if it were a function.",
      "Like pressing call on an empty contact — there is nothing to call.",
      "Check where that variable came from; usually a function forgot `return` or was never assigned.",
      "Make sure the variable is not None before calling it with ().")),
    ("TypeError", r"'(?P<t>\w+)' object is not callable", None,
     ("Lu memanggil nilai bertipe {t} seolah-olah fungsi (pakai tanda kurung).",
      "Kayak mencoba menelepon sebuah buku — bukunya tidak bisa diangkat seperti telepon.",
      "Hapus tanda kurung (), atau cek apakah nama fungsi tertimpa variabel lain (misal `list = [...]`).",
      "Hapus pemanggilan () pada objek {t} atau ganti nama variabel yang menimpa fungsi."),
     ("You called a value of type {t} as if it were a function (with parentheses).",
      "Like trying to make a phone call with a book.",
      "Remove the (), or check whether a function name was overwritten by a variable (e.g. `list = [...]`).",
      "Remove the () call on the {t} object or rename the variable that shadows the function.")),
    ("TypeError", r"'NoneType' object is not subscriptable", None,
     ("Lu memakai kurung siku [] pada variabel yang ternyata bernilai None (kosong).",
      "Kayak mau ambil barang dari kotak yang ternyata tidak ada kotaknya.",
      "Cek baris sebelumnya: biasanya ada fungsi yang lupa `return`, atau method seperti `.sort()`/`.append()` disimpan ke variabel.",
      "Pastikan variabel tidak bernilai None sebelum diakses dengan []."),
     ("You used square brackets [] on a variable whose value is None.",
      "Like trying to grab an item out of a box that isn't there.",
      "Check earlier lines: usually a function forgot `return`, or an in-place method like `.sort()`/`.append()` was assigned to a variable.",
      "Make sure the variable is not None before indexing with [].")),
    ("TypeError", r"'(?P<t>\w+)' object is not subscriptable", None,
     ("Lu memakai kurung siku [] pada nilai bertipe {t} yang tidak bisa diambil isinya per bagian.",
      "Kayak minta halaman ke-3 dari sebuah batu bata — batu bata tidak punya halaman.",
      "Pastikan variabelnya benar-benar list, dict, tuple, atau teks (str) sebelum diakses pakai [].",
      "Pastikan objek yang diakses dengan [] berupa list/dict/str, bukan {t}."),
     ("You used square brackets [] on a {t} value, which cannot be indexed.",
      "Like asking for page 3 of a brick — bricks have no pages.",
      "Make sure the variable is actually a list, dict, tuple, or string before using [].",
      "Make sure the object accessed with [] is a list/dict/str, not {t}.")),
    ("TypeError", r"(?P<f>[\w.<>]+)\(\) missing (?P<n>\d+) required \S+ arguments?: (?P<args>.+)", None,
     ("Fungsi `{f}()` kurang {n} argumen wajib: {args}.",
      "Kayak pesan nasi goreng tapi tidak bilang mau level pedas berapa — kokinya bingung.",
      "Tambahkan argumen {args} saat memanggil `{f}()`, atau beri nilai default di definisinya.",
      "Lengkapi argumen {args} saat memanggil {f}()."),
     ("The function `{f}()` is missing {n} required argument(s): {args}.",
      "Like ordering fried rice without telling the cook how spicy — the cook is stuck.",
      "Pass {args} when calling `{f}()`, or give it a default value in the definition.",
      "Provide the {args} argument(s) when calling {f}().")),
    ("TypeError", r"(?P<f>[\w.<>]+)\(\) takes (?P<a>\d+) positional arguments? but (?P<b>\d+) (?:was|were) given", None,
     ("Fungsi `{f}()` hanya menerima {a} argumen, tapi lu mengirim {b}.",
      "Kayak memaksa 3 orang naik motor yang cuma muat 2.",
      "Kurangi argumen saat memanggil `{f}()`. Kalau ini method di class, pastikan ada parameter `self`.",
      "Sesuaikan jumlah argumen saat memanggil {f}() atau tambahkan self/parameter di definisinya."),
     ("The function `{f}()` accepts {a} argument(s), but you passed {b}.",
      "Like squeezing 3 people onto a bike built for 2.",
      "Pass fewer arguments to `{f}()`. If it is a class method, make sure it has a `self` parameter.",
      "Match the number of arguments when calling {f}() or add self/parameters to its definition.")),
    ("TypeError", r"(?P<f>[\w.<>]+)\(\) got an unexpected keyword argument '(?P<kw>[^']+)'", None,
     ("Fungsi `{f}()` tidak mengenal parameter bernama `{kw}`.",
      "Kayak pesan kopi sambil minta \"tambah bensin\" — menu itu tidak ada.",
      "Cek ejaan parameter `{kw}` atau lihat daftar parameter yang diterima `{f}()`.",
      "Perbaiki atau hapus argumen `{kw}` saat memanggil {f}()."),
     ("The function `{f}()` does not accept a keyword argument named `{kw}`.",
      "Like ordering coffee and asking for \"extra gasoline\" — that option does not exist.",
      "Check the spelling of `{kw}` or inspect the parameters accepted by `{f}()`.",
      "Fix or remove the `{kw}` keyword argument when calling {f}().")),
    ("TypeError", r"'NoneType' object is not iterable", None,
     ("Lu mencoba mengulang (for/unpack) variabel yang nilainya None (kosong).",
      "Kayak mau mengabsen isi ruangan yang bahkan pintunya belum ada.",
      "Cek sumber variabelnya: biasanya fungsi lupa `return` atau hasil `.sort()`/`.append()` disimpan ke variabel.",
      "Pastikan variabel berisi list/iterable dan bukan None sebelum diulang."),
     ("You tried to loop over (or unpack) a variable whose value is None.",
      "Like taking attendance in a room that doesn't exist.",
      "Check where the variable came from: usually a function forgot `return` or `.sort()`/`.append()` was assigned to it.",
      "Make sure the variable holds an iterable and is not None before looping.")),
    ("TypeError", r"'(?P<t>\w+)' object is not iterable", None,
     ("Lu mencoba mengulang (for/unpack) nilai bertipe {t} yang tidak bisa diulang.",
      "Kayak mau menghitung satu-satu isi sebuah angka — angka tidak punya isi.",
      "Pakai range() untuk angka, misal `for i in range(n)`, atau pastikan nilainya list/teks.",
      "Ganti nilai {t} dengan list/range() agar bisa diulang."),
     ("You tried to loop over (or unpack) a {t} value, which is not iterable.",
      "Like counting the items inside a single number — it has none.",
      "Use range() for numbers, e.g. `for i in range(n)`, or make sure the value is a list/str.",
      "Replace the {t} value with a list or range() so it can be iterated.")),
    ("TypeError", r"object of type '(?P<t>\w+)' has no len\(\)", None,
     ("Nilai bertipe {t} tidak punya panjang, jadi tidak bisa diukur pakai len().",
      "Kayak mau mengukur panjang angka 42 pakai penggaris — angka bukan kumpulan barang.",
      "Pastikan yang dikirim ke len() adalah teks, list, dict, atau tuple. Kalau mau hitung digit angka, ubah dulu pakai len(str(x)).",
      "Pastikan argumen len() bertipe str/list/dict/tuple, bukan {t}."),
     ("A value of type {t} has no length, so len() cannot measure it.",
      "Like measuring the number 42 with a ruler — a number is not a collection.",
      "Pass a string, list, dict, or tuple to len(). To count digits of a number, use len(str(x)).",
      "Pass a str/list/dict/tuple to len() instead of {t}.")),
    ("TypeError", r"can't multiply sequence by non-int of type '(?P<t>\w+)'", None,
     ("Teks atau list hanya bisa dikali dengan angka bulat (int), bukan {t}.",
      "Kayak nyuruh orang tepuk tangan sebanyak \"tiga\" kali atau 2.5 kali — tidak jelas.",
      "Ubah pengalinya ke angka bulat pakai int(), atau kalau maksudnya perkalian angka, ubah teksnya dulu ke int()/float().",
      "Konversi nilai bertipe {t} ke int() atau ubah kedua sisi ke angka sebelum dikali."),
     ("A string or list can only be multiplied by an integer (int), not {t}.",
      "Like asking someone to clap \"three\" times or 2.5 times — it is unclear.",
      "Convert the multiplier with int(), or if you meant math multiplication, convert the string to int()/float() first.",
      "Convert the {t} value to int() or convert both operands to numbers before multiplying.")),
    ("TypeError", r"'(?P<t>\w+)' object does not support item assignment", None,
     ("Lu mencoba mengubah isi nilai bertipe {t} yang tidak bisa diubah (immutable).",
      "Kayak mencoba menghapus satu huruf di batu prasasti — tulisannya sudah permanen.",
      "Buat nilai baru, misal pakai .replace() atau slicing untuk teks, atau ubah dulu jadi list().",
      "Buat salinan baru dari objek {t} alih-alih mengubah isinya langsung."),
     ("You tried to change part of a {t} value, which is immutable.",
      "Like trying to erase one letter carved into stone.",
      "Build a new value instead, e.g. .replace() or slicing for text, or convert it with list() first.",
      "Create a new copy of the {t} object instead of modifying it in place.")),
    ("TypeError", r"(?P<t>\w+) indices must be integers", None,
     ("Index untuk {t} harus berupa angka bulat, bukan teks atau tipe lain.",
      "Kayak minta loker nomor \"merah\" — lokernya cuma bernomor angka.",
      "Pakai angka sebagai index (misal int(i)), atau kalau butuh kunci teks, gunakan dictionary.",
      "Ubah index {t} menjadi int atau ganti strukturnya ke dict."),
     ("Indexes for {t} must be integers, not text or another type.",
      "Like asking for locker number \"red\" — lockers only have numbers.",
      "Use an integer index (e.g. int(i)), or switch to a dictionary if you need text keys.",
      "Convert the {t} index to int or use a dict instead.")),
    ("TypeError", None, None,
     ("Ada operasi yang dipakai pada tipe data yang salah.",
      "Kayak memasukkan kunci motor ke lubang kunci rumah — bentuknya tidak cocok.",
      "Cek tipe setiap variabel di baris ini pakai type(), lalu sesuaikan tipenya.",
      "Sesuaikan tipe data di baris ini sesuai pesan: {msg}."),
     ("An operation was used on the wrong data type.",
      "Like putting a car key into a house lock — the shapes do not fit.",
      "Check each variable's type on this line with type() and convert as needed.",
      "Fix the data types on this line according to: {msg}.")),
    ("JSONDecodeError", None, None,
     ("Teks yang dibaca sebagai JSON formatnya rusak atau kosong.",
      "Kayak mengisi formulir resmi dengan asal-asalan — petugasnya menolak.",
      "Pastikan JSON memakai kutip ganda, tanpa koma berlebih, dan tidak kosong. Kalau dari API, print dulu responsnya.",
      "Validasi teks JSON sebelum di-parse dan tangani respons kosong/rusak."),
     ("The text being parsed as JSON is malformed or empty.",
      "Like filling an official form carelessly — the clerk rejects it.",
      "Make sure the JSON uses double quotes, no trailing commas, and is not empty. If it comes from an API, print the response first.",
      "Validate the JSON text before parsing and handle empty or broken responses.")),
    ("UnicodeDecodeError", None, None,
     ("File/teks dibaca dengan encoding yang salah, jadi ada karakter yang tidak bisa diterjemahkan.",
      "Kayak membaca surat berbahasa Jepang memakai kamus bahasa Inggris.",
      "Tambahkan encoding saat membuka file, misal `open(nama_file, encoding=\"utf-8\")` atau coba `encoding=\"latin-1\"`.",
      "Tambahkan parameter encoding yang benar saat membuka file."),
     ("A file or text was read with the wrong encoding, so some characters cannot be decoded.",
      "Like reading a Japanese letter with an English dictionary.",
      "Pass an encoding when opening the file, e.g. `open(path, encoding=\"utf-8\")` or try `encoding=\"latin-1\"`.",
      "Add the correct encoding parameter when opening the file.")),
    ("ValueError", r"invalid literal for int\(\) with base \d+: (?P<v>.+)", None,
     ("Lu mengubah teks {v} jadi angka pakai int(), padahal teks itu bukan angka bulat.",
      "Kayak nyuruh kasir menghitung uang dari tulisan \"seratus\" — dia cuma paham angka.",
      "Pastikan teksnya angka murni. Pakai .strip(), float() untuk desimal, atau cek dulu dengan .isdigit().",
      "Validasi atau bersihkan nilai {v} sebelum int()."),
     ("You converted the text {v} to a number with int(), but it is not a whole number.",
      "Like asking a cashier to count money written as \"one hundred\" — they only read digits.",
      "Make sure the text is purely numeric. Use .strip(), float() for decimals, or check with .isdigit() first.",
      "Validate or clean the value {v} before calling int().")),
    ("ValueError", r"could not convert string to float: (?P<v>.+)", None,
     ("Teks {v} tidak bisa diubah jadi angka desimal pakai float().",
      "Kayak nimbang beras pakai tulisan \"sekilo\" — timbangan cuma paham angka.",
      "Pastikan teksnya angka dengan titik desimal (3.5, bukan 3,5) dan tanpa huruf/spasi.",
      "Bersihkan nilai {v} sebelum float(), misal ganti koma jadi titik."),
     ("The text {v} cannot be converted to a float.",
      "Like weighing rice using the words \"one kilo\" — the scale only reads numbers.",
      "Make sure the text uses a dot for decimals (3.5, not 3,5) with no letters or spaces.",
      "Clean the value {v} before float(), e.g. replace commas with dots.")),
    ("ValueError", r"(?:too many|not enough) values to unpack", None,
     ("Jumlah variabel di kiri tidak sama dengan jumlah nilai yang dibongkar.",
      "Kayak membagi 3 permen ke 2 anak dengan aturan satu anak satu permen.",
      "Samakan jumlah variabel dengan jumlah isi data, atau pakai `*sisa` untuk menampung kelebihannya.",
      "Samakan jumlah variabel dengan jumlah nilai yang dibongkar."),
     ("The number of variables on the left does not match the number of values being unpacked.",
      "Like handing 3 candies to 2 kids with a one-candy-per-kid rule.",
      "Match the variable count to the data length, or use `*rest` to collect extras.",
      "Match the number of variables to the number of unpacked values.")),
    ("ValueError", r"not in list", None,
     ("Nilai yang lu cari atau mau dihapus ternyata tidak ada di dalam list.",
      "Kayak mau mencoret nama dari daftar hadir, tapi namanya memang tidak tertulis di situ.",
      "Cek dulu pakai `if item in daftar:` sebelum memanggil .remove() atau .index().",
      "Tambahkan pengecekan `if item in ...:` sebelum memanggil .remove()/.index()."),
     ("The item you tried to find or remove is not in the list.",
      "Like crossing a name off a guest list when that name was never on it.",
      "Check first with `if item in items:` before calling .remove() or .index().",
      "Check `if item in ...:` before calling .remove()/.index().")),
    ("ValueError", None, None,
     ("Tipe datanya benar, tapi nilainya tidak bisa diterima oleh fungsi ini.",
      "Kayak mengisi kolom umur dengan \"kemarin\" — kolomnya benar, isinya salah.",
      "Cek nilai yang dikirim pakai print() dan pastikan sesuai format yang diminta.",
      "Validasi nilai input di baris ini sesuai pesan: {msg}."),
     ("The type is right, but the value is not acceptable for this operation.",
      "Like writing \"yesterday\" in an age field — right field, wrong content.",
      "Print the value being passed and make sure it matches the expected format.",
      "Validate the input value on this line according to: {msg}.")),
    ("AttributeError", r"module '(?P<m>[^']+)' has no attribute '(?P<name>[^']+)'", None,
     ("Modul `{m}` tidak punya `{name}`.",
      "Kayak nyari menu sate di toko roti.",
      "Cek ejaan dan dokumentasi `{m}`. Pastikan tidak ada file di proyek lu bernama `{m}.py` yang menimpa modul aslinya.",
      "Ganti `{name}` dengan atribut yang benar dari modul {m}."),
     ("The module `{m}` has no attribute `{name}`.",
      "Like looking for satay on a bakery menu.",
      "Check the spelling and docs of `{m}`. Make sure no file in your project is named `{m}.py`, shadowing the real module.",
      "Replace `{name}` with the correct attribute of module {m}.")),
    ("AttributeError", r"'NoneType' object has no attribute '(?P<name>[^']+)'", None,
     ("Lu memanggil `.{name}` pada variabel yang ternyata bernilai None (kosong).",
      "Kayak nyuruh gelas kosong buat dituang — isinya tidak ada.",
      "Cek baris sebelumnya: biasanya ada fungsi yang lupa `return`, atau hasil `.sort()`/`.append()` disimpan ke variabel.",
      "Pastikan objek tidak bernilai None sebelum memanggil `.{name}`."),
     ("You called `.{name}` on a variable whose value is None.",
      "Like trying to pour water from an empty glass.",
      "Check earlier lines: usually a function forgot `return`, or `.sort()`/`.append()` was assigned to a variable.",
      "Make sure the object is not None before calling `.{name}`.")),
    ("AttributeError", r"'(?P<t>\w+)' object has no attribute '(?P<name>[^']+)'", None,
     ("Nilai bertipe {t} tidak punya atribut/method bernama `{name}`.",
      "Kayak nyuruh kulkas buat nyetir mobil — kulkas tidak punya kemampuan itu.",
      "Cek ejaan `{name}` dan pastikan tipe datanya memang sesuai (cek pakai type() atau dir()).",
      "Ganti `{name}` dengan atribut/method yang benar untuk tipe {t}."),
     ("A value of type {t} has no attribute or method named `{name}`.",
      "Like asking a fridge to drive a car — it simply cannot.",
      "Check the spelling of `{name}` and verify the object's type with type() or dir().",
      "Replace `{name}` with a valid attribute or method for {t}.")),
    ("AttributeError", None, None,
     ("Lu mengakses atribut yang tidak dimiliki objek ini.",
      "Kayak nyari tombol rem di sepeda yang tidak punya rem.",
      "Cek tipe objek pakai type() dan daftar atributnya pakai dir().",
      "Perbaiki akses atribut di baris ini sesuai pesan: {msg}."),
     ("You accessed an attribute this object does not have.",
      "Like looking for the brake lever on a bike without brakes.",
      "Check the object type with type() and its attributes with dir().",
      "Fix the attribute access on this line according to: {msg}.")),
    ("TabError", None, None,
     ("Lu mencampur Tab dan Spasi untuk indentasi.",
      "Kayak menyusun barisan, sebagian pakai meteran cm dan sebagian pakai inci.",
      "Pakai salah satu saja, disarankan 4 spasi. Aktifkan fitur Convert Indentation to Spaces di editor.",
      "Ganti semua Tab di blok ini menjadi 4 spasi."),
     ("You mixed tabs and spaces for indentation.",
      "Like lining people up using centimeters for some and inches for others.",
      "Use only one style, preferably 4 spaces. Enable Convert Indentation to Spaces in your editor.",
      "Replace every tab in this block with 4 spaces.")),
    ("IndentationError", r"expected an indented block", None,
     ("Setelah baris yang diakhiri `:` (if, for, def, dll.), baris berikutnya harus menjorok ke dalam.",
      "Kayak menulis judul bab tanpa isi di bawahnya.",
      "Tambahkan indentasi 4 spasi pada baris setelah `:`, atau isi sementara dengan `pass`.",
      "Tambahkan indentasi 4 spasi pada isi blok setelah titik dua."),
     ("After a line ending with `:` (if, for, def, etc.), the next line must be indented.",
      "Like writing a chapter title with nothing under it.",
      "Indent the line after `:` by 4 spaces, or use `pass` as a placeholder body.",
      "Indent the block body after the colon by 4 spaces.")),
    ("IndentationError", r"unexpected indent", None,
     ("Ada baris yang menjorok ke dalam padahal tidak seharusnya.",
      "Kayak satu orang maju sendiri di barisan upacara.",
      "Hapus spasi berlebih di awal baris agar sejajar dengan baris di atasnya.",
      "Hapus indentasi berlebih di awal baris ini."),
     ("A line is indented when it should not be.",
      "Like one person stepping forward out of a straight line.",
      "Remove the extra leading spaces so it lines up with the line above.",
      "Remove the extra indentation at the start of this line.")),
    ("IndentationError", None, None,
     ("Jarak indentasi baris ini tidak sejajar dengan blok mana pun.",
      "Kayak rak buku yang satu tingkatnya miring sendiri.",
      "Samakan jumlah spasi di awal baris dengan blok tempat baris ini berada (kelipatan 4).",
      "Sejajarkan indentasi baris ini dengan bloknya."),
     ("This line's indentation does not match any surrounding block.",
      "Like one shelf of a bookcase sitting crooked.",
      "Use the same number of leading spaces as the block it belongs to (multiples of 4).",
      "Align this line's indentation with its block.")),
    ("SyntaxError", r"never closed|was not closed|unexpected EOF|EOF while scanning|unterminated|unmatched|does not match opening|incomplete input", None,
     ("Ada kurung atau tanda kutip yang tidak berpasangan (dibuka tapi tidak ditutup, atau sebaliknya).",
      "Kayak membuka payung lalu lupa menutupnya saat masuk rumah.",
      "Cek pasangan (), [], {}, dan tanda kutip \"\" atau '' di baris ini dan baris sebelumnya.",
      "Lengkapi kurung atau tanda kutip yang tidak berpasangan."),
     ("A bracket or quote is unbalanced (opened but not closed, or the other way around).",
      "Like opening an umbrella and forgetting to close it when going inside.",
      "Check matching (), [], {}, and quotes \"\" or '' on this line and the lines before it.",
      "Close the unbalanced bracket or quote.")),
    ("SyntaxError", r"forgot a comma", None,
     ("Sepertinya ada koma yang hilang di antara isi list/tuple/argumen.",
      "Kayak daftar belanja \"telur gula tepung\" tanpa pemisah — kasir bingung itu satu barang atau tiga.",
      "Tambahkan koma `,` di antara setiap item atau argumen di baris ini.",
      "Tambahkan koma yang hilang di antara item pada baris ini."),
     ("A comma seems to be missing between items or arguments.",
      "Like a shopping list \"eggs sugar flour\" with no separators — is it one item or three?",
      "Add a comma `,` between each item or argument on this line.",
      "Add the missing comma between items on this line.")),
    ("SyntaxError", r"Missing parentheses in call to 'print'", None,
     ("Di Python 3, `print` adalah fungsi sehingga isinya wajib dibungkus tanda kurung.",
      "Kayak mengirim paket tanpa kardus — kurir menolak.",
      "Bungkus isi print dengan kurung, misal `print(\"halo\")`.",
      "Tambahkan tanda kurung pada pemanggilan print()."),
     ("In Python 3, `print` is a function and requires parentheses.",
      "Like shipping an item without a box — the courier rejects it.",
      "Wrap the printed value in parentheses, e.g. `print(\"hello\")`.",
      "Add parentheses to the print() call.")),
    ("SyntaxError", r"cannot assign to", None,
     ("Bagian di sebelah kiri `=` bukan nama variabel yang bisa diisi nilai (atau maksud lu membandingkan pakai `==`).",
      "Kayak mau menempelkan label harga di hasil penjumlahan, bukan di kotaknya.",
      "Taruh nama variabel di kiri (`hasil = a + b`), atau ganti `=` menjadi `==` jika ingin membandingkan.",
      "Perbaiki sisi kiri `=` menjadi nama variabel, atau ganti `=` menjadi `==`."),
     ("The left side of `=` is not an assignable variable (or you meant `==` to compare).",
      "Like trying to stick a price tag onto a math formula instead of the box.",
      "Put the variable name on the left (`result = a + b`), or change `=` to `==` if comparing.",
      "Put a variable on the left of `=`, or replace `=` with `==`.")),
    ("SyntaxError", r"meant '=='", None,
     ("Lu memakai `=` (mengisi nilai) di dalam kondisi, padahal untuk membandingkan harus `==`.",
      "Kayak nanya \"umurmu 17?\" tapi malah menempelkan stiker angka 17 di dahinya.",
      "Ganti `=` menjadi `==` di dalam kondisi if/elif/while.",
      "Ganti = menjadi == pada kondisi ini."),
     ("You used `=` (assignment) inside a condition; comparison needs `==`.",
      "Like asking \"are you 17?\" by sticking a 17 label on someone's forehead.",
      "Replace `=` with `==` inside the if/elif/while condition.",
      "Replace = with == in this condition.")),
    ("SyntaxError", None, r"^\s*(?:if|elif|while)\b[^=]*[^=!<>:]=[^=]",
     ("Lu memakai `=` (mengisi nilai) di dalam kondisi, padahal untuk membandingkan harus `==`.",
      "Kayak nanya \"umurmu 17?\" tapi malah menempelkan stiker angka 17 di dahinya.",
      "Ganti `=` menjadi `==` di dalam kondisi if/elif/while.",
      "Ganti = menjadi == pada kondisi ini."),
     ("You used `=` (assignment) inside a condition; comparison needs `==`.",
      "Like asking \"are you 17?\" by sticking a 17 label on someone's forehead.",
      "Replace `=` with `==` inside the if/elif/while condition.",
      "Replace = with == in this condition.")),
    ("SyntaxError", r"expected ':'", None,
     ("Lu lupa menulis titik dua `:` di akhir baris if/for/while/def/class.",
      "Kayak menulis \"Daftar belanja\" tanpa titik dua — pembaca bingung kapan daftarnya dimulai.",
      "Tambahkan `:` di akhir baris tersebut.",
      "Tambahkan titik dua di akhir baris ini."),
     ("You forgot the colon `:` at the end of an if/for/while/def/class line.",
      "Like writing \"Shopping list\" without a colon — readers cannot tell where the list starts.",
      "Add `:` at the end of that line.",
      "Add a colon at the end of this line.")),
    ("SyntaxError", None, r"^\s*(?:if|elif|else|for|while|def|class|try|except|finally|with)\b[^:]*$",
     ("Lu lupa menulis titik dua `:` di akhir baris if/for/while/def/class.",
      "Kayak menulis \"Daftar belanja\" tanpa titik dua — pembaca bingung kapan daftarnya dimulai.",
      "Tambahkan `:` di akhir baris tersebut.",
      "Tambahkan titik dua di akhir baris ini."),
     ("You forgot the colon `:` at the end of an if/for/while/def/class line.",
      "Like writing \"Shopping list\" without a colon — readers cannot tell where the list starts.",
      "Add `:` at the end of that line.",
      "Add a colon at the end of this line.")),
    ("SyntaxError", None, None,
     ("Penulisan kode di baris ini melanggar aturan tata bahasa Python.",
      "Kayak kalimat yang susunan katanya kebalik — orang lain tidak paham maksudnya.",
      "Cek tanda baca, kurung, kutip, titik dua, dan ejaan kata kunci di baris ini dan baris sebelumnya.",
      "Perbaiki penulisan sintaks di baris ini sesuai pesan: {msg}."),
     ("The code on this line breaks Python's grammar rules.",
      "Like a sentence with its words scrambled — nobody understands it.",
      "Check punctuation, brackets, quotes, colons, and keyword spelling on this line and the one before.",
      "Fix the syntax on this line according to: {msg}.")),
    ("ModuleNotFoundError", r"No module named '(?P<m>[^']+)'", None,
     ("Python tidak menemukan modul `{m}`.",
      "Kayak mau pinjam buku \"{m}\" di perpustakaan, tapi bukunya belum pernah dibeli.",
      "Install dulu pakai `pip install {mroot}` (di Colab: `!pip install {mroot}`), atau cek ejaan nama modul/file .py lu.",
      "Pastikan modul {m} terinstall atau perbaiki nama import-nya."),
     ("Python could not find the module `{m}`.",
      "Like borrowing the book \"{m}\" from a library that never bought it.",
      "Install it with `pip install {mroot}` (in Colab: `!pip install {mroot}`), or check the module/file name spelling.",
      "Make sure module {m} is installed or fix the import name.")),
    ("ImportError", r"cannot import name '(?P<name>[^']+)' from '(?P<m>[^']+)'", None,
     ("Modul `{m}` ada, tapi di dalamnya tidak ada `{name}`.",
      "Kayak masuk toko yang benar tapi barang yang dicari tidak dijual di situ.",
      "Cek ejaan `{name}`, versi library, atau kemungkinan import melingkar (circular import) antar file.",
      "Perbaiki nama `{name}` yang di-import dari {m} atau hilangkan circular import."),
     ("The module `{m}` exists, but it has no `{name}`.",
      "Like entering the right shop that simply does not sell the item you want.",
      "Check the spelling of `{name}`, the library version, or a circular import between files.",
      "Fix the imported name `{name}` from {m} or remove the circular import.")),
    ("ImportError", None, None,
     ("Proses import gagal.",
      "Kayak mau colok charger tapi kabelnya putus di tengah.",
      "Cek nama modul, versi library, dan pastikan tidak ada import melingkar antar file.",
      "Perbaiki import di baris ini sesuai pesan: {msg}."),
     ("The import failed.",
      "Like plugging in a charger whose cable is broken halfway.",
      "Check the module name, library version, and look for circular imports between files.",
      "Fix the import on this line according to: {msg}.")),
    ("FileNotFoundError", None, None,
     ("File atau folder `{fname}` tidak ditemukan.",
      "Kayak disuruh ambil dokumen di laci yang ternyata kosong atau salah laci.",
      "Cek ejaan dan lokasi file. Path relatif dihitung dari folder tempat program dijalankan: {cwd}",
      "Perbaiki path `{fname}` atau pastikan file tersebut ada sebelum dibuka."),
     ("The file or folder `{fname}` was not found.",
      "Like being sent to fetch a document from a drawer that is empty or wrong.",
      "Check the file name and location. Relative paths start from the folder where the program runs: {cwd}",
      "Fix the path `{fname}` or make sure the file exists before opening it.")),
    ("IsADirectoryError", None, None,
     ("Lu mencoba membuka `{fname}` seperti file, padahal itu adalah folder.",
      "Kayak mau membaca isi lemari arsip tanpa mengambil map di dalamnya.",
      "Arahkan path ke nama file di dalam folder tersebut, bukan ke foldernya langsung.",
      "Ubah path `{fname}` agar menunjuk ke file, bukan folder."),
     ("You tried to open `{fname}` as a file, but it is a folder.",
      "Like trying to read a filing cabinet directly instead of pulling out a file inside.",
      "Point the path to a specific file inside that folder rather than the folder itself.",
      "Change `{fname}` to a file path instead of a directory.")),
    ("PermissionError", None, None,
     ("Program tidak punya izin untuk membuka atau mengubah `{fname}`.",
      "Kayak mau masuk ruangan yang pintunya dikunci khusus staf.",
      "Tutup file jika sedang dibuka aplikasi lain, cek izin folder, atau pastikan path-nya file, bukan folder.",
      "Pastikan program punya izin akses ke `{fname}` atau pakai lokasi lain."),
     ("The program has no permission to open or modify `{fname}`.",
      "Like trying to enter a staff-only room.",
      "Close the file if another app is using it, check folder permissions, or make sure the path is a file, not a folder.",
      "Ensure the program can access `{fname}` or use a different location.")),
    ("RecursionError", None, None,
     ("Fungsi memanggil dirinya sendiri terus-menerus tanpa berhenti.",
      "Kayak dua cermin yang saling berhadapan — bayangannya tidak pernah habis.",
      "Tambahkan kondisi berhenti (base case) dan pastikan setiap pemanggilan makin dekat ke kondisi itu.",
      "Tambahkan base case agar rekursi berhenti."),
     ("A function keeps calling itself without ever stopping.",
      "Like two mirrors facing each other — the reflections never end.",
      "Add a stopping condition (base case) and make sure every call moves closer to it.",
      "Add a base case so the recursion stops.")),
    ("OverflowError", None, None,
     ("Angka hasil perhitungan terlalu besar untuk ditampung.",
      "Kayak menuang air satu ember ke dalam gelas kecil.",
      "Kecilkan angkanya, pakai int biasa daripada float untuk angka besar, atau gunakan modul decimal.",
      "Batasi besar angka atau ganti tipe data agar tidak overflow."),
     ("The calculated number is too large to store.",
      "Like pouring a full bucket of water into a small glass.",
      "Use smaller numbers, prefer int over float for huge values, or use the decimal module.",
      "Limit the number size or change the data type to avoid overflow.")),
    ("AssertionError", None, None,
     ("Pengecekan `assert` gagal karena kondisinya bernilai False.",
      "Kayak satpam yang menolak tamu karena syarat masuknya tidak terpenuhi.",
      "Cek nilai variabel sebelum baris assert pakai print(), atau perbaiki kondisi yang diharapkan.",
      "Perbaiki data atau kondisi agar assert ini bernilai True."),
     ("An `assert` check failed because its condition was False.",
      "Like a guard turning away a guest who does not meet the entry rules.",
      "Print the variables before the assert, or fix the expected condition.",
      "Fix the data or condition so this assert evaluates to True.")),
    ("StopIteration", None, None,
     ("Iterator sudah habis, tidak ada data lagi untuk diambil dengan next().",
      "Kayak mengambil tisu dari kotak yang sudah kosong.",
      "Beri nilai cadangan seperti `next(it, None)` atau pakai perulangan `for` biasa.",
      "Tambahkan nilai default pada next() atau tangani akhir iterator."),
     ("The iterator is exhausted; there are no more items for next().",
      "Like pulling a tissue from an empty box.",
      "Pass a fallback value like `next(it, None)` or use a regular `for` loop.",
      "Provide a default value to next() or handle the end of the iterator.")),
]

_PIP_NAMES = {
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "PIL": "pillow",
    "bs4": "beautifulsoup4",
    "yaml": "pyyaml",
    "dotenv": "python-dotenv",
    "dateutil": "python-dateutil",
    "telegram": "python-telegram-bot",
    "discord": "discord.py",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "fitz": "pymupdf",
    "serial": "pyserial",
    "Crypto": "pycryptodome",
    "jwt": "pyjwt",
    "google": "google-genai",
}

_FALLBACK = (
    ("Terjadi {exc}: {msg}",
     "Kayak alarm mobil yang bunyi — ada yang tidak beres di baris ini, detailnya ada di pesan asli.",
     "Baca pesan asli di bawah, cek nilai variabel di baris ini pakai print(), lalu perbaiki bagian yang disebut.",
     "Perbaiki {exc} di baris ini sesuai pesan: {msg}."),
    ("{art} {exc} occurred: {msg}",
     "Like a car alarm going off — something is wrong on this line, the details are in the raw message.",
     "Read the raw message below, print the variables on this line, then fix the part it mentions.",
     "Fix the {exc} on this line according to: {msg}."),
)


def set_lang(lang):
    code = str(lang).strip().lower()
    if code not in _LABELS:
        raise ValueError('DoubleSpect.set_lang() only accepts "id" or "en"')
    _state["lang"] = code
    return code


def get_lang():
    return _state["lang"]


def set_color(enabled=None):
    _state["color"] = None if enabled is None else bool(enabled)


try:
    _SELF = str(Path(__file__).resolve())
except Exception:
    _SELF = ""

_stdlib_roots = set()
for _p in (getattr(sys, "base_prefix", ""), getattr(sys, "prefix", ""), getattr(sys, "exec_prefix", "")):
    if _p:
        _norm = _p.replace("\\", "/").lower().rstrip("/")
        _stdlib_roots.add(_norm + "/lib")
        _stdlib_roots.add(_norm + "/lib64")
try:
    _stdlib_roots.add(str(Path(traceback.__file__).resolve().parent).replace("\\", "/").lower())
except Exception:
    pass
_LIB_ROOTS = tuple(sorted(_stdlib_roots))


def _is_user_file(filename):
    if not filename:
        return False
    low = filename.replace("\\", "/").lower()
    if low.startswith("<frozen"):
        return False
    if any(part in low for part in ("site-packages", "dist-packages", "/ipython/", "/ipykernel/")):
        return False
    if low.startswith(_LIB_ROOTS):
        return False
    try:
        if _SELF and str(Path(filename).resolve()) == _SELF:
            return False
    except Exception:
        pass
    return True


def _short(filename):
    if not filename:
        return "?"
    cell = re.match(r"<ipython-input-(\d+)-", filename)
    if cell:
        return "In[{}]".format(cell.group(1))
    if "ipykernel_" in filename.replace("\\", "/"):
        shell = _get_ipython()
        num = getattr(shell, "execution_count", None) if shell is not None else None
        return "In[{}]".format(num) if num else "Cell"
    try:
        return Path(filename).name or filename
    except Exception:
        return filename


def _locate(value, tb):
    frames = []
    try:
        frames = list(traceback.extract_tb(tb)) if tb is not None else []
    except Exception:
        frames = []
    user = [f for f in frames if _is_user_file(f.filename)]
    if isinstance(value, SyntaxError) and getattr(value, "filename", None):
        code = (value.text or "").strip()
        if not code and value.lineno:
            try:
                code = traceback.linecache.getline(value.filename, value.lineno).strip()
            except Exception:
                code = ""
        return value.filename, value.lineno, code, user
    target = user[-1] if user else (frames[-1] if frames else None)
    if target is None:
        return None, None, "", user
    return target.filename, target.lineno, (target.line or "").strip(), user


def _strip_strings(code):
    return re.sub(r"(?:[rbfuRBFU]{0,2})(\"[^\"]*\"|'[^']*')", '""', code)


def _find_key_obj(code, key_val):
    if not code:
        return None
    if isinstance(key_val, str):
        esc = re.escape(key_val)
        m = re.search(r"([A-Za-z_][\w.]*)\s*\[\s*(?:\"{0}\"|'{0}')\s*\]".format(esc), code)
        if m:
            return m.group(1)
    else:
        esc = re.escape(str(key_val))
        m = re.search(r"([A-Za-z_][\w.]*)\s*\[\s*{0}\s*\]".format(esc), code)
        if m:
            return m.group(1)
    return None


def _context(value, exc, msg, filename, line, code, lang):
    ctx = {
        "exc": exc,
        "art": "An" if exc[:1].upper() in "AEIOU" else "A",
        "msg": msg,
        "file": _short(filename),
        "line": str(line) if line else "?",
        "code": code,
        "cwd": str(Path.cwd()),
    }
    bare = _strip_strings(code)
    token = r"(?:\d+(?:\.\d+)?|[A-Za-z_][\w.]*(?:\(\))?)"
    m = re.search(r"\+\s*(" + token + ")", bare) or re.search(r"(" + token + r")\s*\+", bare)
    var = m.group(1) if m else "x"
    ctx["var"] = var
    lit = re.search(r"\"([^\"]*)\"|'([^']*)'", code)
    text = (lit.group(1) if lit.group(1) is not None else lit.group(2)) if lit else ""
    body = (text if text else "... ") + "{" + var + "}"
    ctx["fstr"] = ("f'" + body + "'") if '"' in body else ('f"' + body + '"')
    obj = None
    if isinstance(value, KeyError) and value.args:
        ctx["key"] = repr(value.args[0])
        obj = _find_key_obj(code, value.args[0])
    else:
        ctx["key"] = msg
    if obj is None:
        m_obj = re.search(r"([A-Za-z_][\w.]*)\s*\[", bare)
        obj = m_obj.group(1) if m_obj else "data"
    ctx["obj"] = obj
    fname = getattr(value, "filename", None) if isinstance(value, OSError) else None
    ctx["fname"] = str(fname) if fname else msg
    return ctx


def _fill(text, ctx):
    return re.sub(r"\{(\w+)\}", lambda m: str(ctx[m.group(1)]) if m.group(1) in ctx else m.group(0), text)


def _diagnose(value, ctx, lang):
    names = [c.__name__ for c in type(value).__mro__]
    msg = ctx["msg"]
    code = ctx["code"]
    idx = 0 if lang == "id" else 1
    for exc, msg_pat, code_pat, id_text, en_text in _RULES:
        if exc not in names:
            continue
        found = None
        if msg_pat:
            found = re.search(msg_pat, msg)
            if not found:
                continue
        if code_pat and not re.search(code_pat, code or ""):
            continue
        if found:
            for k, v in found.groupdict().items():
                if v is not None:
                    ctx[k] = v.strip()
        if "t" in ctx:
            t = ctx["t"]
            ctx["tdesc"] = _TYPES[lang].get(t, "({})".format(t) if lang == "id" else "a {}".format(t))
            if t in ("int", "float"):
                ctx["val_kind"] = "angka" if lang == "id" else "the number"
            else:
                ctx["val_kind"] = "nilainya" if lang == "id" else "the value"
        if "a" in ctx and "b" in ctx:
            if "NoneType" in (ctx["a"], ctx["b"]):
                ctx["op_fix"] = (
                    "Salah satu variabel bernilai None (kosong). Cek baris sebelumnya — biasanya ada fungsi yang lupa `return`."
                    if lang == "id"
                    else "One of the values is None. Check earlier lines — usually a function forgot `return`."
                )
            elif "str" in (ctx["a"], ctx["b"]) and any(x in (ctx["a"], ctx["b"]) for x in ("int", "float")):
                ctx["op_fix"] = (
                    "Samakan tipenya dulu pakai int(), float(), atau str(). Kalau nilainya dari input(), ubah dulu ke angka pakai int()."
                    if lang == "id"
                    else "Convert them to the same type with int(), float(), or str(). If a value came from input(), wrap it in int() or float()."
                )
            else:
                ctx["op_fix"] = (
                    "Samakan tipe kedua variabel dulu pakai int(), float(), atau str() sebelum operasi ini."
                    if lang == "id"
                    else "Convert both values to the same type with int(), float(), or str() before this operation."
                )
        if "m" in ctx:
            root = ctx["m"].split(".")[0]
            ctx["mroot"] = _PIP_NAMES.get(root, root)
        return (id_text, en_text)[idx]
    return _FALLBACK[idx]


def _env(name):
    mod = sys.modules.get("os")
    try:
        return mod.environ.get(name, "") if mod is not None else ""
    except Exception:
        return ""


def _truthy(val):
    return bool(val) and str(val).strip().lower() not in ("0", "false", "no", "off")


def _use_color(stream):
    if _state.get("color") is not None:
        return _state["color"]
    if _env("NO_COLOR"):
        return False
    if _truthy(_env("FORCE_COLOR")) or _truthy(_env("CLICOLOR_FORCE")):
        return True
    if "idlelib" in sys.modules or _env("TERM") == "dumb":
        return False
    if (
        _state["ipython"] is not None
        or _get_ipython() is not None
        or _env("PYCHARM_HOSTED")
        or "debugpy" in sys.modules
    ):
        return True
    try:
        return bool(stream.isatty())
    except Exception:
        return False


def _enable_windows_ansi():
    if sys.platform != "win32" or _state.get("vt"):
        return
    _state["vt"] = True
    if any(_env(k) for k in ("WT_SESSION", "TERM_PROGRAM", "ANSICON", "PYCHARM_HOSTED")):
        return
    mod = sys.modules.get("os")
    try:
        if mod is not None:
            mod.system("")
    except Exception:
        pass


def _palette(enabled, stream=None):
    if not enabled:
        return dict.fromkeys(("red", "soft", "amber", "ivory", "gray", "bold", "reset"), "")
    base = {
        "red": _RED,
        "soft": _RED_SOFT,
        "amber": _AMBER,
        "ivory": _IVORY,
        "gray": _GRAY,
        "bold": _BOLD,
        "reset": _RESET,
    }
    if _env("COLORFGBG").rsplit(";", 1)[-1] in ("7", "15"):
        base.update(
            red="\033[38;5;124m",
            soft="\033[38;5;131m",
            amber="\033[38;5;130m",
            ivory="\033[38;5;236m",
            gray="\033[38;5;241m",
        )
        return base
    try:
        notebook = (_state["ipython"] is not None or _get_ipython() is not None) and not stream.isatty()
    except Exception:
        notebook = False
    if notebook:
        base.update(soft="\033[38;5;131m", amber="\033[38;5;137m", ivory="")
    return base


def _render(etype, value, tb, color=False, stream=None):
    lang = _state["lang"] if _state["lang"] in _LABELS else "id"
    lb = _LABELS[lang]
    c = _palette(color, stream)
    if value is None:
        value = etype()
    exc = type(value).__name__
    try:
        raw = "".join(traceback.TracebackException(type(value), value, tb).format_exception_only()).strip().splitlines()[-1]
    except Exception:
        try:
            raw = "".join(traceback.format_exception_only(type(value), value)).strip().splitlines()[-1]
        except Exception:
            raw = exc
    msg = raw.split(": ", 1)[1] if ": " in raw and raw.split(": ", 1)[0].endswith(exc) else str(value)
    if isinstance(value, SyntaxError):
        msg = value.msg or msg
    filename, line, code, user = _locate(value, tb)
    ctx = _context(value, exc, msg, filename, line, code, lang)
    meaning, analogy, fix, hint = (_fill(t, ctx) for t in _diagnose(value, ctx, lang))
    hint_word = re.search(r"Did you mean:? '?([\w.]+)'?\?", raw)
    if hint_word and hint_word.group(1) not in fix:
        fix += (" Mungkin maksud lu: `{}`." if lang == "id" else " Did you mean `{}`?").format(hint_word.group(1))
    code_part = " (`{}`)".format(code) if code else ""
    prompt = _fill(lb["prompt_tpl"], {"exc": exc, "file": ctx["file"], "line": ctx["line"], "code": code_part, "hint": hint})

    def row(label, text, tone):
        col = c[tone]
        end = c["reset"] if col else ""
        return "  {}{:<11}: {}{}".format(col, label, text, end)

    where = "({}, {} {})".format(ctx["file"], lb["line"], ctx["line"]) if filename else "({})".format(lb["unknown"])
    out = [
        "",
        "{}{}[DoubleSpect {}] {}{} {}{}{}".format(
            c["red"], c["bold"], __version__, exc, c["reset"], c["gray"], where, c["reset"]
        ),
    ]
    if code:
        out.append(row(lb["code"], code, "gray"))
    out.append(row(lb["meaning"], meaning, "soft"))
    out.append(row(lb["analogy"], analogy, "amber"))
    out.append(row(lb["fix"], fix, "ivory"))
    out.append(row(lb["prompt"], prompt, "ivory"))
    out.append(row(lb["raw"], raw, "gray"))
    steps = ["{}:{} ({})".format(_short(f.filename), f.lineno, f.name) for f in user[-5:]]
    if isinstance(value, SyntaxError) and filename and user:
        syn_step = "{}:{}".format(_short(filename), line or "?")
        if not steps[-1].startswith(syn_step):
            steps.append(syn_step)
    if len(steps) > 1:
        out.append(row(lb["trace"], " -> ".join(steps), "gray"))
    out.append("")
    return "\n".join(out)


def _emit(stream, etype, value, tb):
    stream = stream or sys.__stderr__
    if stream is None:
        return ""
    color = _use_color(stream)
    if color:
        _enable_windows_ansi()
    text = _render(etype, value, tb, color, stream)
    enc = getattr(stream, "encoding", None) or "utf-8"
    try:
        text.encode(enc)
        out = text
    except (UnicodeEncodeError, LookupError):
        out = text.replace("\u2014", "-")
        try:
            out = out.encode(enc, "replace").decode(enc, "replace")
        except LookupError:
            pass
    stream.write(out + "\n")
    try:
        stream.flush()
    except Exception:
        pass
    return text


def _hook(etype, value, tb):
    if etype is None or issubclass(etype, (KeyboardInterrupt, SystemExit, GeneratorExit)):
        (_state["prev_hook"] or sys.__excepthook__)(etype, value, tb)
        return
    try:
        _emit(sys.stderr, etype, value, tb)
    except Exception:
        sys.__excepthook__(etype, value, tb)


def _ipython_handler(shell, etype, value, tb, tb_offset=None):
    try:
        _emit(sys.stdout, etype, value, tb)
    except Exception:
        shell.showtraceback((etype, value, tb), tb_offset=tb_offset)
    return None


def _get_ipython():
    mod = sys.modules.get("IPython")
    if mod is None:
        return None
    try:
        return mod.get_ipython()
    except Exception:
        return None


def explain(exc=None):
    if exc is None:
        etype, value, tb = sys.exc_info()
    else:
        etype, value, tb = type(exc), exc, exc.__traceback__
    if etype is None:
        return ""
    return _emit(sys.stderr, etype, value, tb)


def install():
    if _state["installed"]:
        return
    if sys.excepthook is not _hook:
        _state["prev_hook"] = sys.excepthook
        sys.excepthook = _hook
    shell = _get_ipython()
    if shell is not None:
        try:
            shell.set_custom_exc((Exception,), _ipython_handler)
            _state["ipython"] = shell
            orig = getattr(shell, "showsyntaxerror", None)
            if callable(orig) and getattr(orig, "__name__", "") != "_ds_showsyntaxerror":
                _state["prev_syntax"] = orig

                def _ds_showsyntaxerror(filename=None, running_compiled_code=False):
                    etype, value, tb = sys.exc_info()
                    if etype is None:
                        return orig(filename=filename, running_compiled_code=running_compiled_code)
                    if filename and issubclass(etype, SyntaxError) and not getattr(value, "filename", None):
                        try:
                            value.filename = filename
                        except Exception:
                            pass
                    try:
                        _emit(sys.stdout, etype, value, tb)
                    except Exception:
                        return orig(filename=filename, running_compiled_code=running_compiled_code)

                shell.showsyntaxerror = _ds_showsyntaxerror
        except Exception:
            _state["ipython"] = None
    _state["installed"] = True


def uninstall():
    if not _state["installed"]:
        return
    if sys.excepthook is _hook:
        sys.excepthook = _state["prev_hook"] or sys.__excepthook__
    shell = _state["ipython"]
    if shell is not None:
        try:
            shell.set_custom_exc((), None)
        except Exception:
            pass
        if _state["prev_syntax"] is not None:
            try:
                shell.showsyntaxerror = _state["prev_syntax"]
            except Exception:
                pass
    _state["ipython"] = None
    _state["prev_syntax"] = None
    _state["installed"] = False


install()
