"""Antarmuka baris perintah `jadwalsholat`.

Contoh:
    jadwalsholat                      # hari ini, Jakarta
    jadwalsholat --kota bandung
    jadwalsholat --kota makassar --tanggal 2026-12-25
    jadwalsholat --kota jakarta --bulan 2026-12
    jadwalsholat --ingatkan                  # pengingat bila sholat dekat
    jadwalsholat --ingatkan --dalam 10       # jendela pengingat 10 menit
    jadwalsholat --lintang -7.79 --bujur 110.36 --zona 7
    jadwalsholat --kota surabaya --json
    jadwalsholat --daftar-kota
"""

import argparse
import calendar
import json
import sys
from datetime import date, datetime, timedelta, timezone

from . import __version__
from .hitung import NAMA_WAKTU, format_waktu, hitung, sholat_berikutnya
from .kota import NAMA_ZONA, cari_kota, daftar_kota

LABEL_WAKTU = {
    "imsak": "Imsak",
    "subuh": "Subuh",
    "terbit": "Terbit",
    "dzuhur": "Dzuhur",
    "ashar": "Ashar",
    "maghrib": "Maghrib",
    "isya": "Isya",
}

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)

ZONA_NAMA = {"wib": 7.0, "wita": 8.0, "wit": 9.0}


def _tanggal_indonesia(tanggal):
    return (
        f"{HARI[tanggal.weekday()]}, {tanggal.day} "
        f"{BULAN[tanggal.month - 1]} {tanggal.year}"
    )


def _bulan_valid(teks):
    """'YYYY-MM' -> (tahun, bulan); format lain ditolak."""
    try:
        tahun_teks, bulan_teks = teks.split("-")
        if len(tahun_teks) != 4 or len(bulan_teks) != 2:
            raise ValueError
        tahun, bulan = int(tahun_teks), int(bulan_teks)
        date(tahun, bulan, 1)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"bulan tidak valid: {teks} (pakai format YYYY-MM, mis. 2026-12)"
        )
    return tahun, bulan


def _tanggal_valid(teks):
    try:
        return date.fromisoformat(teks)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"tanggal tidak valid: {teks} (pakai format YYYY-MM-DD)"
        )


def _zona_valid(teks):
    rendah = teks.strip().lower()
    if rendah in ZONA_NAMA:
        return ZONA_NAMA[rendah]
    try:
        zona = float(teks)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"zona tidak valid: {teks} (pakai WIB/WITA/WIT atau 7/8/9)"
        )
    if zona not in (7.0, 8.0, 9.0):
        raise argparse.ArgumentTypeError(
            f"zona tidak valid: {teks} (Indonesia hanya WIB 7, WITA 8, WIT 9)"
        )
    return zona


def _buat_parser():
    parser = argparse.ArgumentParser(
        prog="jadwalsholat",
        description=(
            "Jadwal sholat offline untuk Indonesia "
            "(metode Kemenag RI: Subuh 20°, Isya 18°, Ashar Syafi'i)."
        ),
    )
    parser.add_argument("--kota", default="jakarta",
                        help="nama kota (bawaan: jakarta)")
    parser.add_argument("--lintang", type=float,
                        help="lintang sendiri (ganti --kota)")
    parser.add_argument("--bujur", type=float,
                        help="bujur sendiri (ganti --kota)")
    parser.add_argument("--zona", type=_zona_valid, default=None,
                        help="zona waktu: WIB/WITA/WIT atau 7/8/9")
    parser.add_argument("--tanggal", type=_tanggal_valid, default=None,
                        help="tanggal YYYY-MM-DD (bawaan: hari ini)")
    parser.add_argument("--bulan", type=_bulan_valid, default=None,
                        help="jadwal sebulan: YYYY-MM (mis. 2026-12)")
    parser.add_argument("--ingatkan", action="store_true",
                        help="pengingat sholat berikutnya hari ini "
                             "(exit 0 bila sudah dekat, 1 bila belum)")
    parser.add_argument("--dalam", type=int, default=30,
                        help="jendela pengingat dalam menit (bawaan: 30)")
    parser.add_argument("--json", action="store_true",
                        help="cetak hasil sebagai JSON")
    parser.add_argument("--daftar-kota", action="store_true",
                        help="tampilkan daftar kota yang tersedia")
    parser.add_argument("--version", action="version",
                        version=f"jadwalsholat {__version__}")
    return parser


def _format_hitung_mundur(menit):
    """Selisih menit -> 'dalam 25 mnt' atau 'dalam 3 j 25 mnt'."""
    if menit < 60:
        return f"dalam {menit} mnt"
    return f"dalam {menit // 60} j {menit % 60} mnt"


def _berikutnya(tanggal, jadwal, lintang, bujur, zona, sekarang=None):
    """(label, waktu, selisih_menit) sholat berikutnya, atau None.

    Hanya untuk tanggal hari ini (dalam zona jadwal); bila ``tanggal``
    bukan hari ini -> None. Bila semua waktu hari ini sudah lewat,
    berikutnya adalah Subuh besok (label 'Subuh besok', dihitung dari
    jadwal besok). ``sekarang`` (datetime, untuk test) harus berada
    dalam zona yang sama dengan jadwal; bawaan: jam sekarang di zona itu.
    """
    if sekarang is None:
        sekarang = datetime.now(timezone(timedelta(hours=zona)))
    if tanggal != sekarang.date():
        return None
    jam_sekarang = sekarang.time().replace(tzinfo=None)
    hasil = sholat_berikutnya(jadwal, jam_sekarang)
    if hasil is not None:
        nama, waktu = hasil
        label = LABEL_WAKTU[nama]
    else:
        besok = hitung(tanggal + timedelta(days=1), lintang, bujur, zona)
        waktu = besok["subuh"]
        label = "Subuh besok"
    menit = (waktu.hour * 60 + waktu.minute) - (
        jam_sekarang.hour * 60 + jam_sekarang.minute
    )
    if menit < 0:
        menit += 24 * 60
    return label, waktu, menit


def _pengingat(tanggal, jadwal, lintang, bujur, zona, dalam, sekarang=None):
    """(pesan, exit_code) pengingat sholat berikutnya hari ini.

    Bila sholat berikutnya jatuh dalam ``dalam`` menit -> pesan pengingat
    yang ramah dan exit 0; bila belum waktunya -> info sholat berikutnya
    + hitung mundur dan exit 1. Bila semua waktu hari ini lewat, yang
    diingatkan adalah Subuh besok (lihat :func:`_berikutnya`).
    ``sekarang`` (datetime, untuk test) harus berada dalam zona jadwal.
    """
    label, waktu, menit = _berikutnya(
        tanggal, jadwal, lintang, bujur, zona, sekarang=sekarang)
    if menit <= dalam:
        return (f"Pengingat: {label} {format_waktu(waktu)} "
                f"({_format_hitung_mundur(menit)})"), 0
    return (f"Berikutnya: {label} {format_waktu(waktu)} "
            f"({_format_hitung_mundur(menit)})"), 1


def _tampil_manusia(nama_lokasi, tanggal, zona, jadwal, berikutnya=None):
    print(f"Jadwal sholat — {nama_lokasi}")
    print(f"{_tanggal_indonesia(tanggal)} ({NAMA_ZONA[zona]})")
    print()
    for nama in NAMA_WAKTU:
        print(f"{LABEL_WAKTU[nama]:<8} {format_waktu(jadwal[nama])}")
    if berikutnya is not None:
        label, waktu, menit = berikutnya
        print()
        print(f"Berikutnya: {label} {format_waktu(waktu)} "
              f"({_format_hitung_mundur(menit)})")


def _tampil_json(nama_lokasi, tanggal, zona, jadwal):
    print(json.dumps({
        "kota": nama_lokasi,
        "tanggal": tanggal.isoformat(),
        "zona": NAMA_ZONA[zona],
        "jadwal": {nama: format_waktu(jadwal[nama]) for nama in NAMA_WAKTU},
    }, indent=2, ensure_ascii=False))


def _tampil_bulan_manusia(nama_lokasi, tahun, bulan, zona, daftar):
    print(f"Jadwal sholat sebulan — {nama_lokasi}")
    print(f"{BULAN[bulan - 1]} {tahun} ({NAMA_ZONA[zona]})")
    print()
    print("Tgl  Imsak Subuh Terbit Dzuhur Ashar Maghrib  Isya")
    for tanggal, jadwal in daftar:
        waktu = " ".join(format_waktu(jadwal[nama]) for nama in NAMA_WAKTU)
        print(f"{tanggal.day:>2}   {waktu}")


def _tampil_bulan_json(nama_lokasi, tahun, bulan, zona, daftar):
    print(json.dumps({
        "kota": nama_lokasi,
        "bulan": f"{tahun:04d}-{bulan:02d}",
        "zona": NAMA_ZONA[zona],
        "jadwal": [
            {
                "tanggal": tanggal.isoformat(),
                **{nama: format_waktu(jadwal[nama]) for nama in NAMA_WAKTU},
            }
            for tanggal, jadwal in daftar
        ],
    }, indent=2, ensure_ascii=False))


def main(argv=None):
    parser = _buat_parser()
    args = parser.parse_args(argv)

    if args.daftar_kota:
        print("Kota yang tersedia:")
        for nama in daftar_kota():
            print(f"  {nama.title()}")
        print()
        print("Untuk kota lain, pakai --lintang dan --bujur sendiri.")
        return 0

    if args.lintang is not None or args.bujur is not None:
        if args.lintang is None or args.bujur is None:
            print("Salah: --lintang dan --bujur harus dipakai berpasangan.",
                  file=sys.stderr)
            return 2
        if args.kota != "jakarta":
            print("Salah: --kota tidak boleh dipakai bersama --lintang/--bujur.",
                  file=sys.stderr)
            return 2
        lintang, bujur = args.lintang, args.bujur
        zona = args.zona if args.zona is not None else 7.0
        nama_lokasi = f"{lintang}, {bujur}"
    else:
        hasil = cari_kota(args.kota)
        if hasil is None:
            print(f"Salah: kota '{args.kota}' tidak ada di database.",
                  file=sys.stderr)
            print("Lihat daftar kota dengan: jadwalsholat --daftar-kota",
                  file=sys.stderr)
            return 2
        nama, lintang, bujur, zona_kota = hasil
        zona = args.zona if args.zona is not None else zona_kota
        nama_lokasi = nama.title()

    if args.bulan is not None and args.tanggal is not None:
        print("Salah: --bulan tidak boleh dipakai bersama --tanggal.",
              file=sys.stderr)
        return 2

    if args.ingatkan and (args.tanggal is not None or args.bulan is not None):
        print("Salah: --ingatkan hanya untuk hari ini, tidak boleh dipakai "
              "bersama --tanggal/--bulan.", file=sys.stderr)
        return 2
    if args.dalam < 0:
        print("Salah: --dalam tidak boleh negatif.", file=sys.stderr)
        return 2

    # "Hari ini" dalam zona jadwal, bukan jam lokal mesin (mesin bisa UTC).
    tanggal = args.tanggal or datetime.now(
        timezone(timedelta(hours=zona))).date()

    if args.bulan is not None:
        tahun, bulan = args.bulan
        jumlah_hari = calendar.monthrange(tahun, bulan)[1]
        try:
            daftar = [
                (date(tahun, bulan, hari),
                 hitung(date(tahun, bulan, hari), lintang, bujur, zona))
                for hari in range(1, jumlah_hari + 1)
            ]
        except ValueError as exc:
            print(f"Salah: {exc}", file=sys.stderr)
            return 2
        if args.json:
            _tampil_bulan_json(nama_lokasi, tahun, bulan, zona, daftar)
        else:
            _tampil_bulan_manusia(nama_lokasi, tahun, bulan, zona, daftar)
        return 0

    try:
        jadwal = hitung(tanggal, lintang, bujur, zona)
    except ValueError as exc:
        print(f"Salah: {exc}", file=sys.stderr)
        return 2

    if args.ingatkan:
        pesan, kode = _pengingat(
            tanggal, jadwal, lintang, bujur, zona, args.dalam)
        print(pesan)
        return kode

    if args.json:
        _tampil_json(nama_lokasi, tanggal, zona, jadwal)
    else:
        berikutnya = _berikutnya(tanggal, jadwal, lintang, bujur, zona)
        _tampil_manusia(nama_lokasi, tanggal, zona, jadwal, berikutnya)
    return 0


if __name__ == "__main__":
    sys.exit(main())
