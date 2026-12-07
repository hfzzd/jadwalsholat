"""Unit test CLI lewat subprocess (python3 -m jadwalsholat)."""

import json
import re
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

POLA_BERIKUTNYA = re.compile(
    r"Berikutnya: (Imsak|Subuh|Dzuhur|Ashar|Maghrib|Isya)( besok)? "
    r"\d{2}:\d{2} \(dalam (\d+ j \d+ mnt|\d+ mnt)\)"
)


def jalankan(*args):
    return subprocess.run(
        [sys.executable, "-m", "jadwalsholat", *args],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )


class TestCliDasar(unittest.TestCase):
    def test_version(self):
        hasil = jalankan("--version")
        self.assertEqual(hasil.returncode, 0)
        self.assertIn("0.1.0", hasil.stdout)

    def test_json_terparse(self):
        hasil = jalankan("--kota", "jakarta", "--json")
        self.assertEqual(hasil.returncode, 0)
        data = json.loads(hasil.stdout)
        self.assertEqual(data["kota"], "Jakarta")
        self.assertEqual(data["tanggal"], date.today().isoformat())
        self.assertEqual(data["zona"], "WIB")
        self.assertEqual(
            set(data["jadwal"]),
            {"imsak", "subuh", "terbit", "dzuhur", "ashar", "maghrib", "isya"},
        )
        for nilai in data["jadwal"].values():
            self.assertRegex(nilai, r"^\d{2}:\d{2}$")

    def test_daftar_kota(self):
        hasil = jalankan("--daftar-kota")
        self.assertEqual(hasil.returncode, 0)
        self.assertIn("Jakarta", hasil.stdout)
        self.assertIn("Jayapura", hasil.stdout)

    def test_kota_tak_ada_exit_2(self):
        hasil = jalankan("--kota", "bogor")
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("bogor", hasil.stderr)

    def test_lintang_tanpa_bujur_exit_2(self):
        hasil = jalankan("--lintang", "-6.2")
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("berpasangan", hasil.stderr)

    def test_tanggal_tidak_valid_exit_2(self):
        hasil = jalankan("--tanggal", "2026-13-40")
        self.assertEqual(hasil.returncode, 2)
        hasil = jalankan("--tanggal", "7-des-2026")
        self.assertEqual(hasil.returncode, 2)

    def test_koordinat_sendiri(self):
        hasil = jalankan("--lintang", "-6.173", "--bujur", "106.819")
        self.assertEqual(hasil.returncode, 0)
        self.assertIn("Subuh", hasil.stdout)


class TestCliBerikutnya(unittest.TestCase):
    def test_berikutnya_muncul_untuk_hari_ini(self):
        hasil = jalankan("--kota", "jakarta",
                         "--tanggal", date.today().isoformat())
        self.assertEqual(hasil.returncode, 0)
        cocok = POLA_BERIKUTNYA.search(hasil.stdout)
        self.assertIsNotNone(cocok, hasil.stdout)

    def test_berikutnya_tidak_muncul_untuk_tanggal_lain(self):
        besok = date.today() + timedelta(days=1)
        hasil = jalankan("--kota", "jakarta",
                         "--tanggal", besok.isoformat())
        self.assertEqual(hasil.returncode, 0)
        self.assertNotIn("Berikutnya:", hasil.stdout)
        kemarin = date.today() - timedelta(days=1)
        hasil = jalankan("--kota", "jakarta",
                         "--tanggal", kemarin.isoformat())
        self.assertEqual(hasil.returncode, 0)
        self.assertNotIn("Berikutnya:", hasil.stdout)


class TestCliFormatHitungMundur(unittest.TestCase):
    def test_format(self):
        from jadwalsholat.cli import _format_hitung_mundur
        self.assertEqual(_format_hitung_mundur(25), "dalam 25 mnt")
        self.assertEqual(_format_hitung_mundur(59), "dalam 59 mnt")
        self.assertEqual(_format_hitung_mundur(60), "dalam 1 j 0 mnt")
        self.assertEqual(_format_hitung_mundur(205), "dalam 3 j 25 mnt")

    def test_berikutnya_subuh_besok_bila_semua_lewat(self):
        from datetime import time
        from jadwalsholat.cli import _berikutnya
        from jadwalsholat.hitung import hitung
        tanggal = date.today()
        jadwal = hitung(tanggal, -6.173, 106.819, 7.0)
        label, waktu, menit = _berikutnya(
            tanggal, jadwal, -6.173, 106.819, 7.0, sekarang=time(23, 0))
        self.assertEqual(label, "Subuh besok")
        besok = hitung(tanggal + timedelta(days=1), -6.173, 106.819, 7.0)
        self.assertEqual(waktu, besok["subuh"])
        self.assertGreater(menit, 60)

    def test_berikutnya_bukan_hari_ini_none(self):
        from datetime import time
        from jadwalsholat.cli import _berikutnya
        from jadwalsholat.hitung import hitung
        tanggal = date.today() + timedelta(days=1)
        jadwal = hitung(tanggal, -6.173, 106.819, 7.0)
        self.assertIsNone(_berikutnya(
            tanggal, jadwal, -6.173, 106.819, 7.0, sekarang=time(10, 0)))


if __name__ == "__main__":
    unittest.main()
