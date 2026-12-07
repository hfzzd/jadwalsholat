"""Unit test hitung waktu sholat (metode Kemenag RI).

Validasi utama: hasil hitung untuk Menteng, Jakarta (-6,173/106,819)
dibandingkan dengan jadwal resmi Kemenag (via MUI Jakarta Selatan).
Toleransi: ±2 menit untuk 5 waktu sholat + Imsak, ±6 menit untuk Terbit
(Terbit di tabel resmi memakai konvensi tersendiri, ~5 menit lebih awal
dari definisi astronomi standar — lihat docstring hitung.py).
"""

import unittest
from datetime import date, time

from jadwalsholat.hitung import (
    NAMA_WAKTU,
    format_waktu,
    hitung,
    sholat_berikutnya,
)

# Jadwal resmi Kemenag, Menteng Jakarta: (imsak, subuh, terbit, dzuhur,
# ashar, maghrib, isya) sebagai (jam, menit).
RESMI = {
    date(2026, 12, 7): (
        (3, 58), (4, 8), (5, 27), (11, 47), (15, 13), (18, 1), (19, 16),
    ),
    date(2026, 12, 1): (
        (3, 56), (4, 6), (5, 25), (11, 45), (15, 10), (17, 58), (19, 13),
    ),
}

LINTANG_MENTENG = -6.173
BUJUR_MENTENG = 106.819


def _selisih_menit(a, b):
    """Selisih absolut dua datetime.time dalam menit."""
    return abs((a.hour * 60 + a.minute) - (b.hour * 60 + b.minute))


class TestHitungVsResmi(unittest.TestCase):
    def test_cocok_jadwal_resmi_kemenag(self):
        for tanggal, resmi in RESMI.items():
            with self.subTest(tanggal=tanggal):
                jadwal = hitung(tanggal, LINTANG_MENTENG, BUJUR_MENTENG, 7.0)
                for nama, (jam, menit) in zip(NAMA_WAKTU, resmi):
                    toleransi = 6 if nama == "terbit" else 2
                    self.assertLessEqual(
                        _selisih_menit(jadwal[nama], time(jam, menit)),
                        toleransi,
                        f"{nama} {tanggal}: hitung "
                        f"{format_waktu(jadwal[nama])} vs resmi "
                        f"{jam:02d}:{menit:02d}",
                    )

    def test_urutan_waktu_selalu_naik(self):
        for tanggal in (date(2026, 12, 7), date(2026, 12, 1),
                        date(2026, 6, 21), date(2026, 1, 15)):
            with self.subTest(tanggal=tanggal):
                jadwal = hitung(tanggal, LINTANG_MENTENG, BUJUR_MENTENG, 7.0)
                menit = [jadwal[n].hour * 60 + jadwal[n].minute
                         for n in NAMA_WAKTU]
                self.assertEqual(menit, sorted(menit))

    def test_imsak_sepuluh_menit_sebelum_subuh(self):
        for tanggal in (date(2026, 12, 7), date(2026, 12, 1),
                        date(2026, 6, 21)):
            with self.subTest(tanggal=tanggal):
                jadwal = hitung(tanggal, LINTANG_MENTENG, BUJUR_MENTENG, 7.0)
                imsak = jadwal["imsak"].hour * 60 + jadwal["imsak"].minute
                subuh = jadwal["subuh"].hour * 60 + jadwal["subuh"].minute
                self.assertEqual(subuh - imsak, 10)

    def test_semua_kunci_hadir(self):
        jadwal = hitung(date(2026, 12, 7), LINTANG_MENTENG, BUJUR_MENTENG, 7.0)
        self.assertEqual(tuple(jadwal), NAMA_WAKTU)
        for nama in NAMA_WAKTU:
            self.assertIsInstance(jadwal[nama], time)

    def test_lintang_bujur_di_luar_rentang(self):
        with self.assertRaises(ValueError):
            hitung(date(2026, 12, 7), 91.0, 106.819, 7.0)
        with self.assertRaises(ValueError):
            hitung(date(2026, 12, 7), -6.173, 181.0, 7.0)


class TestFormatWaktu(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_waktu(time(4, 7)), "04:07")
        self.assertEqual(format_waktu(time(18, 0)), "18:00")


class TestSholatBerikutnya(unittest.TestCase):
    def setUp(self):
        self.jadwal = hitung(date(2026, 12, 7), LINTANG_MENTENG,
                             BUJUR_MENTENG, 7.0)

    def test_sebelum_imsak(self):
        self.assertEqual(
            sholat_berikutnya(self.jadwal, time(3, 0))[0], "imsak")

    def test_setelah_subuh_lewati_terbit(self):
        # 04:30: Subuh sudah lewat; berikutnya Dzuhur, bukan Terbit.
        nama, waktu = sholat_berikutnya(self.jadwal, time(4, 30))
        self.assertEqual(nama, "dzuhur")
        self.assertEqual(waktu, self.jadwal["dzuhur"])

    def test_siang_hari(self):
        nama, _ = sholat_berikutnya(self.jadwal, time(12, 0))
        self.assertEqual(nama, "ashar")

    def test_setelah_isya_tidak_ada(self):
        self.assertIsNone(sholat_berikutnya(self.jadwal, time(20, 0)))

    def test_tepat_di_waktu_sholat(self):
        # Tepat saat Dzuhur: Dzuhur sudah "sekarang", berikutnya Ashar.
        nama, _ = sholat_berikutnya(self.jadwal, self.jadwal["dzuhur"])
        self.assertEqual(nama, "ashar")


if __name__ == "__main__":
    unittest.main()
