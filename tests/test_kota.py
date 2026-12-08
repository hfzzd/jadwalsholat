"""Unit test database kota Indonesia."""

import unittest

from jadwalsholat.kota import KOTA, cari_kota, daftar_kota


class TestCariKota(unittest.TestCase):
    def test_nama_persis(self):
        nama, lintang, bujur, zona = cari_kota("jakarta")
        self.assertEqual(nama, "jakarta")
        self.assertAlmostEqual(lintang, -6.2088)
        self.assertAlmostEqual(bujur, 106.8456)
        self.assertEqual(zona, 7.0)

    def test_case_insensitive(self):
        self.assertIsNotNone(cari_kota("Jakarta"))
        self.assertIsNotNone(cari_kota("JAKARTA"))
        self.assertIsNotNone(cari_kota("jAkArTa"))
        self.assertEqual(cari_kota("Banda Aceh")[0], "banda aceh")
        self.assertEqual(cari_kota("BANDA ACEH")[0], "banda aceh")

    def test_spasi_berlebih(self):
        self.assertIsNotNone(cari_kota("  jakarta  "))
        self.assertEqual(cari_kota("banda   aceh")[0], "banda aceh")

    def test_kota_tak_ada(self):
        self.assertIsNone(cari_kota("cikarang"))
        self.assertIsNone(cari_kota(""))
        self.assertIsNone(cari_kota("jakart"))

    def test_semua_kota_punya_zona_valid(self):
        self.assertEqual(len(KOTA), 40)
        for nama, (_, _, zona) in KOTA.items():
            with self.subTest(kota=nama):
                self.assertIn(zona, (7.0, 8.0, 9.0))

    def test_zona_per_kota(self):
        self.assertEqual(cari_kota("makassar")[3], 8.0)
        self.assertEqual(cari_kota("denpasar")[3], 8.0)
        self.assertEqual(cari_kota("jayapura")[3], 9.0)
        self.assertEqual(cari_kota("medan")[3], 7.0)

    def test_zona_kota_baru(self):
        self.assertEqual(cari_kota("kupang")[3], 8.0)
        self.assertEqual(cari_kota("mataram")[3], 8.0)
        self.assertEqual(cari_kota("merauke")[3], 9.0)
        self.assertEqual(cari_kota("ambon")[3], 9.0)
        self.assertEqual(cari_kota("bogor")[3], 7.0)

    def test_nama_dua_kata_kota_baru(self):
        self.assertEqual(cari_kota("bandar lampung")[0], "bandar lampung")
        self.assertEqual(cari_kota("BANDAR LAMPUNG")[0], "bandar lampung")
        self.assertEqual(cari_kota("banda aceh")[0], "banda aceh")


class TestDaftarKota(unittest.TestCase):
    def test_empat_puluh_kota_terurut(self):
        kota = daftar_kota()
        self.assertEqual(len(kota), 40)
        self.assertEqual(kota, sorted(kota))
        self.assertIn("jakarta", kota)
        self.assertIn("jayapura", kota)


if __name__ == "__main__":
    unittest.main()
