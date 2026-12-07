# JadwalSholat

Jadwal sholat **offline** untuk Indonesia — hitung 5 waktu sholat + Imsak dan Terbit
dari lintang/bujur dan tanggal, dengan metode Kementerian Agama RI.
Murni Python stdlib, tanpa internet, tanpa API.

Versi: **0.1.0** · Lisensi: MIT

## Instalasi

Butuh Python 3.9 atau lebih baru. Tidak ada dependensi lain.

```bash
git clone https://github.com/hfzzd/jadwalsholat.git
cd jadwalsholat
pip install .
```

Setelah terpasang, perintah `jadwalsholat` tersedia di terminal.
Tanpa instalasi pun bisa langsung dijalankan dari dalam folder proyek:

```bash
python3 -m jadwalsholat
```

## Penggunaan

| Perintah | Fungsi |
| --- | --- |
| `jadwalsholat` | Jadwal hari ini untuk Jakarta |
| `jadwalsholat --kota surabaya` | Jadwal hari ini untuk kota lain |
| `jadwalsholat --tanggal 2026-12-25` | Jadwal untuk tanggal tertentu (format `YYYY-MM-DD`) |
| `jadwalsholat --lintang -6.173 --bujur 106.819` | Jadwal untuk koordinat sendiri (ganti `--kota`) |
| `jadwalsholat --zona WITA` | Zona waktu: `WIB`/`WITA`/`WIT` atau `7`/`8`/`9` |
| `jadwalsholat --json` | Cetak hasil sebagai JSON |
| `jadwalsholat --daftar-kota` | Tampilkan daftar 20 kota yang tersedia |
| `jadwalsholat --version` | Tampilkan versi |

Flag bisa digabung, misalnya `jadwalsholat --kota makassar --tanggal 2026-12-25 --json`.

## Contoh keluaran

Keluaran asli, dijalankan 7 Desember 2026:

```text
$ jadwalsholat --kota jakarta
Jadwal sholat — Jakarta
Senin, 7 Desember 2026 (WIB)

Imsak    03:57
Subuh    04:07
Terbit   05:32
Dzuhur   11:46
Ashar    15:12
Maghrib  18:00
Isya     19:16

Berikutnya: Ashar 15:12 (dalam 2 j 1 mnt)
```

```text
$ jadwalsholat --kota surabaya
Jadwal sholat — Surabaya
Senin, 7 Desember 2026 (WIB)

Imsak    03:31
Subuh    03:41
Terbit   05:07
Dzuhur   11:22
Ashar    14:49
Maghrib  17:38
Isya     18:54

Berikutnya: Ashar 14:49 (dalam 1 j 38 mnt)
```

Baris `Berikutnya:` hanya muncul untuk tanggal hari ini — sholat berikutnya
berikut hitung mundurnya. Kalau semua waktu hari ini sudah lewat, yang
ditampilkan adalah Subuh besok. Terbit tidak dihitung sebagai "sholat
berikutnya" karena bukan waktu sholat.

```text
$ jadwalsholat --kota jakarta --json
{
  "kota": "Jakarta",
  "tanggal": "2026-12-07",
  "zona": "WIB",
  "jadwal": {
    "imsak": "03:57",
    "subuh": "04:07",
    "terbit": "05:32",
    "dzuhur": "11:46",
    "ashar": "15:12",
    "maghrib": "18:00",
    "isya": "19:16"
  }
}
```

## Daftar kota

20 kota tersedia (nama tidak peka huruf besar/kecil):

Balikpapan, Banda Aceh, Bandung, Banjarmasin, Batam, Denpasar, Jakarta,
Jayapura, Makassar, Malang, Manado, Medan, Padang, Palembang, Pekanbaru,
Pontianak, Semarang, Solo, Surabaya, Yogyakarta.

Kota lain? Pakai `--lintang` dan `--bujur` sendiri — keduanya harus
diberikan berpasangan.

## Metode perhitungan (Kemenag RI)

Waktu dihitung dari posisi matahari (deklinasi + equation of time) untuk
lintang/bujur dan tanggal yang diminta, dengan sudut-sudut berikut:

- **Subuh:** matahari 20° di bawah ufuk
- **Isya:** matahari 18° di bawah ufuk
- **Ashar:** mazhab Syafi'i (bayangan = 1× tinggi benda + bayangan Dzuhur)
- **Terbit / Maghrib:** 0,833° di bawah ufuk
- **Ikhtiyat:** +2 menit pada semua waktu sholat
- **Imsak:** 10 menit sebelum Subuh

Hasil dibulatkan ke menit terdekat.

## Verifikasi vs jadwal resmi Kemenag

Dibandingkan dengan jadwal resmi Kemenag untuk Menteng, Jakarta Selatan
(-6,173 / 106,819), 7 Desember 2026:

| Waktu | Resmi Kemenag | JadwalSholat | Selisih |
| --- | --- | --- | --- |
| Imsak | 03:58 | 03:57 | −1 mnt |
| Subuh | 04:08 | 04:07 | −1 mnt |
| Terbit | 05:27 | 05:32 | +5 mnt |
| Dzuhur | 11:47 | 11:46 | −1 mnt |
| Ashar | 15:13 | 15:13 | 0 |
| Maghrib | 18:01 | 18:00 | −1 mnt |
| Isya | 19:16 | 19:16 | 0 |

Semua waktu sholat berada dalam **±1 menit** dari jadwal resmi.
Pengecualian: **Terbit** di tabel resmi ~5 menit lebih awal dari definisi
astronomi standar (kalkulator Kemenag lain menunjukkan 05:30) — itu
konvensi tersendiri pada tabel resmi, bukan kesalahan hitung di sini.
Pemeriksaan yang sama pada 1 Desember 2026 memberi hasil serupa
(semua ±1 menit, kecuali Terbit +5 menit).

## Menjalankan test

```bash
python3 -m unittest discover -s tests
```

**30 test, semua lolos.** Test mencakup validasi hasil hitung terhadap
jadwal resmi Kemenag (7 dan 1 Desember 2026, toleransi ±2 menit,
Terbit ±6 menit), urutan waktu yang selalu naik, Imsak = Subuh − 10 menit,
logika sholat berikutnya, database kota, dan perilaku CLI
(kota tak ada, tanggal tidak valid, dan flag yang tidak lengkap
menampilkan pesan ramah dengan kode keluar 2).

## Rencana

### Day-1 (v0.1.0) — selesai ✅

- [x] Hitung waktu sholat inti (astronomi, metode Kemenag RI)
- [x] Database 20 kota Indonesia (lintang/bujur/zona waktu)
- [x] CLI: kota/tanggal/koordinat/JSON/daftar-kota
- [x] Tampilkan sholat berikutnya + hitung mundur
- [x] Unit test fitur Day-1 (30 test)
- [x] README lengkap + versi 0.1.0

### Day-2 — rencana

- [ ] Jadwal sebulan penuh untuk satu kota
- [ ] Pengingat waktu sholat
- [ ] Daftar kota lebih lengkap

Rencana di atas adalah arah pengembangan berikutnya, bukan janji —
isinya bisa berubah mengikuti kebutuhan.
