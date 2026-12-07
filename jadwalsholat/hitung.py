"""Hitung waktu sholat dari posisi matahari (metode Kemenag RI).

Algoritma standar (ala PrayTimes): dari tanggal dan lintang/bujur, hitung
deklinasi matahari dan equation of time, lalu sudut jam untuk tiap waktu.

Parameter metode Kemenag RI:
- Subuh saat matahari 20° di bawah ufuk, Isya 18° di bawah ufuk
- Ashar mazhab Syafi'i (faktor bayangan 1)
- Terbit/Maghrib saat pusat matahari 0,833° di bawah ufuk
- Ikhtiyat (kehati-hatian) +2 menit untuk semua waktu
- Imsak = Subuh - 10 menit

Catatan verifikasi (7 Des 2026, Menteng -6,173/106,819 vs jadwal resmi
Kemenag via MUI Jakarta Selatan): Subuh/Dzuhur/Ashar/Maghrib/Isya cocok
dalam ±1 menit, Imsak ±1 menit. Terbit di tabel resmi (05:27) ~5 menit
lebih awal dari definisi astronomi standar (05:30-05:32, sesuai kalkulator
Kemenag lain seperti azkar.me/halaltrip) — tabel resmi memakai konvensi
Terbit tersendiri; nilai di sini memakai definisi astronomi standar.

Hanya memakai modul ``math`` dan ``datetime`` dari stdlib — tanpa internet.
"""

import math
from datetime import date, time

# --- Parameter metode Kemenag RI -------------------------------------------
SUDUT_SUBUH = 20.0
SUDUT_ISYA = 18.0
SUDUT_TERBIT = 0.833  # juga dipakai Maghrib (matahari terbenam)
FAKTOR_ASHAR_SYAFII = 1.0
IKHTIYAT_MENIT = 2
IMSAK_MENIT_SEBELUM_SUBUH = 10

NAMA_WAKTU = ("imsak", "subuh", "terbit", "dzuhur", "ashar", "maghrib", "isya")

# Waktu yang dihitung sebagai "sholat berikutnya": Imsak + 5 waktu sholat.
# Terbit bukan waktu sholat, jadi tidak pernah menjadi "berikutnya".
WAKTU_SHOLAT = ("imsak", "subuh", "dzuhur", "ashar", "maghrib", "isya")


def _normalisasi_sudut(derajat):
    """Normalisasi sudut ke [0, 360)."""
    return derajat % 360.0


def _normalisasi_jam(jam):
    """Normalisasi jam ke [0, 24)."""
    return jam % 24.0


def _posisi_matahari(hari_julian):
    """Kembalikan (deklinasi, equation of time) matahari dalam derajat dan jam.

    Rumus standar dari almanak (dipakai juga oleh PrayTimes/NOAA).
    """
    d = hari_julian - 2451545.0
    g = _normalisasi_sudut(357.529 + 0.98560028 * d)  # anomali rata-rata
    q = _normalisasi_sudut(280.459 + 0.98564736 * d)  # bujur rata-rata
    bujur = _normalisasi_sudut(
        q + 1.915 * math.sin(math.radians(g)) + 0.020 * math.sin(math.radians(2 * g))
    )
    kemiringan = 23.439 - 0.00000036 * d  # kemiringan sumbu bumi
    ra = _normalisasi_jam(
        math.degrees(
            math.atan2(
                math.cos(math.radians(kemiringan)) * math.sin(math.radians(bujur)),
                math.cos(math.radians(bujur)),
            )
        )
        / 15.0
    )
    deklinasi = math.degrees(
        math.asin(
            math.sin(math.radians(kemiringan)) * math.sin(math.radians(bujur))
        )
    )
    eqt = q / 15.0 - ra  # jam; dinormalisasi ke [-12, 12)
    eqt = (eqt + 12.0) % 24.0 - 12.0
    return deklinasi, eqt


def _sudut_jam(sudut_matahari, lintang, deklinasi):
    """Sudut jam (derajat) saat matahari berada pada ketinggian tertentu.

    ``sudut_matahari`` positif = di bawah ufuk (mis. 20 untuk Subuh).
    """
    lintang_rad = math.radians(lintang)
    deklinasi_rad = math.radians(deklinasi)
    cos_h = (
        -math.sin(math.radians(sudut_matahari))
        - math.sin(lintang_rad) * math.sin(deklinasi_rad)
    ) / (math.cos(lintang_rad) * math.cos(deklinasi_rad))
    if cos_h < -1.0 or cos_h > 1.0:
        raise ValueError(
            "matahari tidak pernah mencapai sudut "
            f"{sudut_matahari}° pada lintang {lintang}° di tanggal ini"
        )
    return math.degrees(math.acos(cos_h))


def _jam_ke_waktu(jam):
    """Jam desimal (0-24) -> datetime.time, dibulatkan ke menit terdekat."""
    menit_total = int(math.floor(_normalisasi_jam(jam) * 60.0 + 0.5))
    return time(menit_total // 60 % 24, menit_total % 60)


def hitung(tanggal, lintang, bujur, zona_waktu=7.0):
    """Hitung jadwal sholat untuk satu tanggal dan satu lokasi.

    Args:
        tanggal: datetime.date yang dihitung.
        lintang: derajat, negatif = selatan (Jakarta: -6,21).
        bujur: derajat, positif = timur (Jakarta: 106,85).
        zona_waktu: selisih jam dari UTC (WIB 7, WITA 8, WIT 9).

    Returns:
        dict {nama_waktu: datetime.time} dengan kunci
        imsak, subuh, terbit, dzuhur, ashar, maghrib, isya.

    Raises:
        ValueError: bila lintang/bujur di luar rentang, atau matahari
            tidak mencapai sudut yang diminta (tidak terjadi di Indonesia).
    """
    if not -90.0 <= lintang <= 90.0:
        raise ValueError(f"lintang {lintang} di luar rentang -90..90")
    if not -180.0 <= bujur <= 180.0:
        raise ValueError(f"bujur {bujur} di luar rentang -180..180")
    if not isinstance(tanggal, date):
        raise ValueError("tanggal harus datetime.date")

    # Hari Julian pada tengah hari lokal (deklinasi paling mewakili hari itu).
    hari_julian = tanggal.toordinal() + 1721424.5 + (12.0 - zona_waktu) / 24.0
    deklinasi, eqt = _posisi_matahari(hari_julian)

    # Transit (tengah hari matahari) dalam jam waktu setempat.
    transit = 12.0 - eqt + zona_waktu - bujur / 15.0

    def waktu(sudut, sesudah_transit):
        jam = transit + (
            _sudut_jam(sudut, lintang, deklinasi) / 15.0
            if sesudah_transit
            else -_sudut_jam(sudut, lintang, deklinasi) / 15.0
        )
        return jam

    # Ashar Syafi'i: bayangan = 1x tinggi benda + bayangan saat transit.
    sudut_ashar = math.degrees(
        math.atan(1.0 / (FAKTOR_ASHAR_SYAFII + math.tan(math.radians(abs(lintang - deklinasi)))))
    )

    mentah = {
        "subuh": waktu(SUDUT_SUBUH, sesudah_transit=False),
        "terbit": waktu(SUDUT_TERBIT, sesudah_transit=False),
        "dzuhur": transit,
        "ashar": transit + _sudut_jam(-sudut_ashar, lintang, deklinasi) / 15.0,
        "maghrib": waktu(SUDUT_TERBIT, sesudah_transit=True),
        "isya": waktu(SUDUT_ISYA, sesudah_transit=True),
    }
    # Ikhtiyat +2 menit untuk semua waktu, lalu bulatkan ke menit.
    hasil = {
        nama: _jam_ke_waktu(jam + IKHTIYAT_MENIT / 60.0)
        for nama, jam in mentah.items()
    }
    # Imsak = Subuh - 10 menit (dari waktu Subuh yang sudah ber-ikhtiyat).
    subuh_menit = hasil["subuh"].hour * 60 + hasil["subuh"].minute
    imsak_menit = (subuh_menit - IMSAK_MENIT_SEBELUM_SUBUH) % (24 * 60)
    hasil["imsak"] = time(imsak_menit // 60, imsak_menit % 60)
    return {nama: hasil[nama] for nama in NAMA_WAKTU}


def format_waktu(waktu):
    """datetime.time -> 'HH:MM'."""
    return f"{waktu.hour:02d}:{waktu.minute:02d}"


def sholat_berikutnya(jadwal, sekarang):
    """Sholat berikutnya setelah jam ``sekarang``.

    Args:
        jadwal: dict hasil :func:`hitung`.
        sekarang: datetime.time jam sekarang.

    Returns:
        (nama, waktu) sholat berikutnya (Imsak + 5 waktu sholat; Terbit
        dilewati karena bukan waktu sholat), atau None bila semua waktu
        hari ini sudah lewat.
    """
    for nama in WAKTU_SHOLAT:
        if jadwal[nama] > sekarang:
            return nama, jadwal[nama]
    return None
