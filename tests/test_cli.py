"""Unit test CLI lewat subprocess (python3 -m jadwalsholat)."""

import json
import re
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# "Hari ini" menurut CLI adalah tanggal di zona jadwal (WIB untuk Jakarta).
ZONA_WIB = timezone(timedelta(hours=7))


def hari_ini_wib():
    return datetime.now(ZONA_WIB).date()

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
        self.assertEqual(data["tanggal"], hari_ini_wib().isoformat())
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
        hasil = jalankan("--kota", "cikarang")
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("cikarang", hasil.stderr)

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
                         "--tanggal", hari_ini_wib().isoformat())
        self.assertEqual(hasil.returncode, 0)
        cocok = POLA_BERIKUTNYA.search(hasil.stdout)
        self.assertIsNotNone(cocok, hasil.stdout)

    def test_berikutnya_tidak_muncul_untuk_tanggal_lain(self):
        besok = hari_ini_wib() + timedelta(days=1)
        hasil = jalankan("--kota", "jakarta",
                         "--tanggal", besok.isoformat())
        self.assertEqual(hasil.returncode, 0)
        self.assertNotIn("Berikutnya:", hasil.stdout)
        kemarin = hari_ini_wib() - timedelta(days=1)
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
        from jadwalsholat.cli import _berikutnya
        from jadwalsholat.hitung import hitung
        tanggal = hari_ini_wib()
        jadwal = hitung(tanggal, -6.173, 106.819, 7.0)
        larut = datetime(tanggal.year, tanggal.month, tanggal.day,
                         23, 0, tzinfo=ZONA_WIB)
        label, waktu, menit = _berikutnya(
            tanggal, jadwal, -6.173, 106.819, 7.0, sekarang=larut)
        self.assertEqual(label, "Subuh besok")
        besok = hitung(tanggal + timedelta(days=1), -6.173, 106.819, 7.0)
        self.assertEqual(waktu, besok["subuh"])
        self.assertGreater(menit, 60)

    def test_berikutnya_bukan_hari_ini_none(self):
        from jadwalsholat.cli import _berikutnya
        from jadwalsholat.hitung import hitung
        tanggal = hari_ini_wib() + timedelta(days=1)
        jadwal = hitung(tanggal, -6.173, 106.819, 7.0)
        # "Sekarang" adalah hari ini (WIB), sementara tanggal yang diminta
        # adalah besok -> bukan hari ini -> None.
        hari_ini = hari_ini_wib()
        pagi = datetime(hari_ini.year, hari_ini.month, hari_ini.day,
                        10, 0, tzinfo=ZONA_WIB)
        self.assertIsNone(_berikutnya(
            tanggal, jadwal, -6.173, 106.819, 7.0, sekarang=pagi))


class TestCliBulan(unittest.TestCase):
    def test_bulan_json_31_entri(self):
        hasil = jalankan("--kota", "jakarta", "--bulan", "2026-12", "--json")
        self.assertEqual(hasil.returncode, 0)
        data = json.loads(hasil.stdout)
        self.assertEqual(data["kota"], "Jakarta")
        self.assertEqual(data["bulan"], "2026-12")
        self.assertEqual(data["zona"], "WIB")
        self.assertEqual(len(data["jadwal"]), 31)
        for entri in data["jadwal"]:
            self.assertEqual(
                set(entri),
                {"tanggal", "imsak", "subuh", "terbit", "dzuhur", "ashar",
                 "maghrib", "isya"},
            )
            for nilai in entri.values():
                if nilai != entri["tanggal"]:
                    self.assertRegex(nilai, r"^\d{2}:\d{2}$")
        self.assertEqual(data["jadwal"][0]["tanggal"], "2026-12-01")
        self.assertEqual(data["jadwal"][-1]["tanggal"], "2026-12-31")

    def test_bulan_manusia_31_baris(self):
        hasil = jalankan("--kota", "jakarta", "--bulan", "2026-12")
        self.assertEqual(hasil.returncode, 0)
        baris = re.findall(r"^\s*\d{1,2}\s+\d{2}:\d{2}", hasil.stdout,
                           flags=re.MULTILINE)
        self.assertEqual(len(baris), 31)

    def test_bulan_februari_kabisat_vs_biasa(self):
        # 2028 kabisat -> 29 hari; 2026 bukan kabisat -> 28 hari.
        hasil = jalankan("--kota", "jakarta", "--bulan", "2028-02", "--json")
        self.assertEqual(hasil.returncode, 0)
        self.assertEqual(len(json.loads(hasil.stdout)["jadwal"]), 29)
        hasil = jalankan("--kota", "jakarta", "--bulan", "2026-02", "--json")
        self.assertEqual(hasil.returncode, 0)
        self.assertEqual(len(json.loads(hasil.stdout)["jadwal"]), 28)

    def test_bulan_baris_1_des_cocok_hitung(self):
        from jadwalsholat.hitung import format_waktu, hitung
        hasil = jalankan("--kota", "jakarta", "--bulan", "2026-12", "--json")
        data = json.loads(hasil.stdout)["jadwal"][0]
        jadwal = hitung(date(2026, 12, 1), -6.2088, 106.8456, 7.0)
        for nama in ("imsak", "subuh", "terbit", "dzuhur", "ashar",
                     "maghrib", "isya"):
            self.assertEqual(data[nama], format_waktu(jadwal[nama]))

    def test_bulan_tidak_valid_exit_2(self):
        for bulan in ("2026-13", "2026-00", "2026-1", "26-12", "desember"):
            hasil = jalankan("--bulan", bulan)
            self.assertEqual(hasil.returncode, 2, bulan)
            self.assertIn("bulan tidak valid", hasil.stderr)

    def test_bulan_dan_tanggal_exit_2(self):
        hasil = jalankan("--bulan", "2026-12",
                         "--tanggal", hari_ini_wib().isoformat())
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("tidak boleh dipakai bersama", hasil.stderr)


class TestCliKotaBaru(unittest.TestCase):
    def test_bandar_lampung_dua_kata(self):
        hasil = jalankan("--kota", "bandar lampung")
        self.assertEqual(hasil.returncode, 0)
        self.assertIn("Bandar Lampung", hasil.stdout)

    def test_daftar_kota_40(self):
        hasil = jalankan("--daftar-kota")
        self.assertEqual(hasil.returncode, 0)
        self.assertIn("Bandar Lampung", hasil.stdout)
        self.assertIn("Kupang", hasil.stdout)
        self.assertIn("Merauke", hasil.stdout)
        kota = [baris.strip() for baris in hasil.stdout.splitlines()
                if baris.startswith("  ")]
        self.assertEqual(len(kota), 40)


class TestCliIngatkan(unittest.TestCase):
    def test_dalam_jendela_exit_0(self):
        # Jendela 1440 menit selalu mencakup sholat berikutnya hari ini.
        hasil = jalankan("--kota", "jakarta", "--ingatkan", "--dalam", "1440")
        self.assertEqual(hasil.returncode, 0)
        self.assertRegex(hasil.stdout, r"Pengingat: \w+ \d{2}:\d{2} \(dalam ")

    def test_di_luar_jendela_exit_1(self):
        hasil = jalankan("--kota", "jakarta", "--ingatkan", "--dalam", "0")
        self.assertEqual(hasil.returncode, 1)
        self.assertRegex(hasil.stdout, r"Berikutnya: \w+ \d{2}:\d{2} \(dalam ")

    def test_dalam_negatif_exit_2(self):
        hasil = jalankan("--ingatkan", "--dalam", "-5")
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("tidak boleh negatif", hasil.stderr)

    def test_ingatkan_dengan_tanggal_atau_bulan_exit_2(self):
        hasil = jalankan("--ingatkan", "--tanggal", hari_ini_wib().isoformat())
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("hanya untuk hari ini", hasil.stderr)
        hasil = jalankan("--ingatkan", "--bulan", "2026-12")
        self.assertEqual(hasil.returncode, 2)
        self.assertIn("hanya untuk hari ini", hasil.stderr)

    def test_pengingat_dalam_jendela(self):
        from jadwalsholat.cli import _pengingat
        from jadwalsholat.hitung import format_waktu, hitung
        tanggal = hari_ini_wib()
        jadwal = hitung(tanggal, -6.2088, 106.8456, 7.0)
        ashar = jadwal["ashar"]
        dua_puluh_menit_sebelum = (
            datetime(tanggal.year, tanggal.month, tanggal.day,
                     ashar.hour, ashar.minute, tzinfo=ZONA_WIB)
            - timedelta(minutes=20))
        pesan, kode = _pengingat(
            tanggal, jadwal, -6.2088, 106.8456, 7.0, 30,
            sekarang=dua_puluh_menit_sebelum)
        self.assertEqual(kode, 0)
        self.assertIn("Pengingat: Ashar", pesan)
        self.assertIn(format_waktu(ashar), pesan)
        self.assertIn("dalam 20 mnt", pesan)

    def test_pengingat_di_luar_jendela(self):
        from jadwalsholat.cli import _pengingat
        from jadwalsholat.hitung import hitung
        tanggal = hari_ini_wib()
        jadwal = hitung(tanggal, -6.2088, 106.8456, 7.0)
        ashar = jadwal["ashar"]
        tiga_puluh_satu_menit_sebelum = (
            datetime(tanggal.year, tanggal.month, tanggal.day,
                     ashar.hour, ashar.minute, tzinfo=ZONA_WIB)
            - timedelta(minutes=31))
        pesan, kode = _pengingat(
            tanggal, jadwal, -6.2088, 106.8456, 7.0, 30,
            sekarang=tiga_puluh_satu_menit_sebelum)
        self.assertEqual(kode, 1)
        self.assertIn("Berikutnya: Ashar", pesan)
        self.assertIn("dalam 31 mnt", pesan)

    def test_pengingat_subuh_besok_bila_semua_lewat(self):
        from jadwalsholat.cli import _pengingat
        from jadwalsholat.hitung import hitung
        tanggal = hari_ini_wib()
        jadwal = hitung(tanggal, -6.2088, 106.8456, 7.0)
        larut = datetime(tanggal.year, tanggal.month, tanggal.day,
                         23, 0, tzinfo=ZONA_WIB)
        pesan, kode = _pengingat(
            tanggal, jadwal, -6.2088, 106.8456, 7.0, 400, sekarang=larut)
        self.assertEqual(kode, 0)
        self.assertIn("Pengingat: Subuh besok", pesan)
        pesan, kode = _pengingat(
            tanggal, jadwal, -6.2088, 106.8456, 7.0, 60, sekarang=larut)
        self.assertEqual(kode, 1)
        self.assertIn("Berikutnya: Subuh besok", pesan)


if __name__ == "__main__":
    unittest.main()
