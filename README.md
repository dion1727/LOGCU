<div align="center">
  <img src="static/favicon.svg" width="60" alt="Ikon LOGCU DISKAL">
  <h1>LOGCU DISKAL</h1>
  <p><strong>Praktikum fungsi hash dan verifikasi login</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-cc1024?logo=python&logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/Backend-Standard%20Library-202020" alt="Pustaka standar Python">
    <img src="https://img.shields.io/badge/Frontend-HTML%20%2F%20CSS%20%2F%20JS-202020" alt="HTML, CSS dan JavaScript">
    <img src="https://img.shields.io/badge/Storage-TXT-cc1024" alt="Penyimpanan TXT">
  </p>
  <p><a href="#mulai">Mulai</a> · <a href="#galeri">Galeri</a> · <a href="#alur-login">Alur login</a> · <a href="#pengujian">Pengujian</a> · <a href="#data-lokal">Data lokal</a></p>
</div>

![Beranda LOGCU DISKAL dengan singa penjaga, lingkaran merah dan sakura](docs/screenshots/beranda.webp)

Apa yang dibandingkan saat kamu menekan **Periksa Login**? LOGCU memperlihatkan dua nilai berdampingan. Yang pertama berasal dari kata sandi yang baru diketik, sedangkan yang kedua dibaca dari file akun. Keduanya berupa *digest*, yaitu hasil fungsi hash.

Coba gunakan akun demo yang sama dengan empat algoritma berbeda. Kamu bisa melihat bagaimana panjang digest berubah dan mengikuti setiap langkah verifikasi.

> [!IMPORTANT]
> Gunakan hanya akun dan kata sandi fiktif. Aplikasi praktikum ini menampilkan digest dan menyediakan unduhan data. Keempat algoritma dipakai langsung tanpa *salt*. Jangan gunakan LOGCU untuk autentikasi produksi.

## Mulai

Siapkan **Python 3.10 atau lebih baru** dan browser. Seluruh dependensi server tersedia di pustaka standar Python.

**Windows** — klik dua kali `JALANKAN_LOGCU_DISKAL.bat` atau buka terminal di folder proyek dan jalankan:

```powershell
py -3 app.py
```

**macOS dan Linux**

```bash
python3 app.py
```

Browser akan membuka [127.0.0.1:8786](http://127.0.0.1:8786/). Biarkan terminal terbuka selama praktikum. Jika port tersebut sedang dipakai, jalankan `python3 app.py 8787` atau `py -3 app.py 8787` di Windows. Tekan **Ctrl+C** untuk berhenti.

### Latihan pertama

1. Di **Login**, klik akun contoh **sakura**. Aplikasi mengisi formulir secara otomatis.
2. Pilih **SHA-256**, klik **Periksa Login**, lalu bandingkan digest masukan dengan digest tersimpan.
3. Ubah satu karakter pada kata sandi contoh dan ulangi pemeriksaan. Perhatikan bagian yang berubah pada jejak verifikasi.
4. Buka **Hash Lab** untuk membandingkan dua teks. Di **Algoritma**, coba teks yang sama dengan keempat pilihan hash.

## Galeri

| Login dan verifikasi | Registrasi dan ganti kata sandi |
| :--- | :--- |
| [![Form login dengan pilihan empat algoritma](docs/screenshots/login.webp)](docs/screenshots/login.webp) | [![Registrasi dan penjelasan data tersimpan](docs/screenshots/registrasi.webp)](docs/screenshots/registrasi.webp) |
| **Database akun demo** | **Tutorial lima langkah** |
| [![Daftar digest lima akun bawaan](docs/screenshots/database.webp)](docs/screenshots/database.webp) | [![Panduan interaktif dengan akun latihan](docs/screenshots/tutorial.webp)](docs/screenshots/tutorial.webp) |

### Empat fungsi hash

![Halaman algoritma dengan simulasi masukan abc](docs/screenshots/algoritma.webp)

| Algoritma | Panjang digest | Karakter heksadesimal | File lokal |
| :--- | ---: | ---: | :--- |
| MD5 | 128 bit | 32 | `password_md5.txt` |
| SHA-1 | 160 bit | 40 | `password_sha1.txt` |
| SHA-256 | 256 bit | 64 | `password_sha256.txt` |
| SHA-512 | 512 bit | 128 | `password_sha512.txt` |

Setiap karakter heksadesimal mewakili empat bit. Itu sebabnya digest SHA-256 sepanjang 256 bit tampil sebagai 64 karakter, berapa pun panjang teks masukannya.

## Alur login

Saat registrasi, LOGCU menghitung keempat digest dari satu kata sandi dan menyimpan satu baris `username:digest` di tiap file. Saat login, aplikasi hanya membaca file untuk algoritma yang dipilih.

```mermaid
flowchart TD
    A[Form login] --> B[Hitung digest dari kata sandi UTF-8]
    A --> C[Cari username di file algoritma terpilih]
    B --> D{Akun ditemukan dan digest cocok?}
    C --> D
    D -->|Ya| E[Login demo berhasil]
    D -->|Tidak| F[Login demo ditolak]
    classDef accent fill:#cd1024,color:#fff,stroke:#a80b1b
    class A accent
```

[hash_core.py](hash_core.py) memakai `hashlib` untuk menghitung digest dan `hmac.compare_digest` untuk membandingkannya. Proses ini tidak memerlukan dekripsi.

## Data lokal

Saat pertama dijalankan, [app.py](app.py) membuat empat file dalam `database/` dari lima akun simulasi. Jika hanya sebagian file tersedia, aplikasi berhenti agar data yang tersisa tidak tertimpa. Pulihkan file yang hilang dari cadangan sebelum menjalankan ulang.

- **Database** menyediakan pencarian nama pengguna, tampilan TXT mentah, unduhan satu file, serta ekspor empat file digest.
- **Paket 5 File Dosen** menambahkan `password_real.txt` yang dibuat dari lima akun fiktif bawaan. File tersebut tidak menyertakan kata sandi akun yang kamu daftarkan.
- **Periksa ekspor sebelum membagikannya.** Keempat file digest mencakup semua akun lokal, termasuk akun tambahan. Jika kata sandi demo diubah, daftar contoh tetap memakai nilai awal.

> [!WARNING]
> Tombol **Reset Demo** dan skrip `generate_hash_files.py` mengganti seluruh database dengan lima akun awal. Salin folder database ke lokasi pribadi terlebih dahulu jika ingin mempertahankan akun tambahan.

[.gitignore](.gitignore) mengecualikan database, hasil ekspor, konfigurasi lokal, dan laporan pribadi. Tidak perlu membuat file `.env`.

## Pengujian

Jalankan `JALANKAN_PENGUJIAN.bat` di Windows atau gunakan perintah berikut dengan interpreter Python yang sama dengan aplikasi:

```bash
python -m unittest discover -s tests -v
```

Paket ini lulus **19 tes otomatis**. Salah satunya memeriksa **41 skenario** pada data awal, terdiri dari 5 akun × 4 algoritma × 2 kondisi kata sandi, ditambah 1 pemeriksaan konsistensi daftar pengguna. Kamu juga bisa menjalankan 41 skenario tersebut melalui menu **Pengujian**.

- [Tes fungsi dan API](tests/test_logcu.py) mencakup login, registrasi, penggantian kata sandi, dan ekspor.
- [Tes inisialisasi](tests/test_startup.py) memeriksa pembuatan database, penyimpanan akun setelah restart, dan penanganan file yang hilang.
- [Antarmuka](static/index.html) menggunakan [CSS](static/style.css) dan [JavaScript](static/script.js) tanpa proses build.
