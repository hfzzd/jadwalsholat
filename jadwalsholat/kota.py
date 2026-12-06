"""Database kota Indonesia: nama -> (lintang, bujur, zona_waktu).

Koordinat adalah titik pusat kota (perkiraan, cukup untuk jadwal sholat
yang berubah <1 menit dalam radius puluhan kilometer). Zona waktu dalam
jam dari UTC: WIB 7, WITA 8, WIT 9.
"""

KOTA = {
    "jakarta": (-6.2088, 106.8456, 7.0),
    "bandung": (-6.9175, 107.6191, 7.0),
    "surabaya": (-7.2575, 112.7521, 7.0),
    "medan": (3.5952, 98.6722, 7.0),
    "semarang": (-6.9667, 110.4167, 7.0),
    "yogyakarta": (-7.7956, 110.3695, 7.0),
    "solo": (-7.5755, 110.8243, 7.0),
    "malang": (-7.9666, 112.6326, 7.0),
    "palembang": (-2.9909, 104.7566, 7.0),
    "padang": (-0.9471, 100.4172, 7.0),
    "pekanbaru": (0.5071, 101.4478, 7.0),
    "banda aceh": (5.5483, 95.3238, 7.0),
    "batam": (1.1300, 104.0529, 7.0),
    "pontianak": (-0.0263, 109.3425, 7.0),
    "makassar": (-5.1477, 119.4327, 8.0),
    "denpasar": (-8.6705, 115.2126, 8.0),
    "balikpapan": (-1.2379, 116.8529, 8.0),
    "banjarmasin": (-3.3194, 114.5908, 8.0),
    "manado": (1.4748, 124.8428, 8.0),
    "jayapura": (-2.5337, 140.7181, 9.0),
}

NAMA_ZONA = {7.0: "WIB", 8.0: "WITA", 9.0: "WIT"}


def cari_kota(nama):
    """Cari kota berdasarkan nama (tidak peka huruf besar/kecil).

    Returns:
        (nama_resmi, lintang, bujur, zona_waktu) atau None bila tidak ada.
    """
    kunci = " ".join(nama.strip().lower().split())
    for resmi, (lintang, bujur, zona) in KOTA.items():
        if kunci == resmi:
            return resmi, lintang, bujur, zona
    return None


def daftar_kota():
    """Daftar nama kota yang tersedia, terurut abjad."""
    return sorted(KOTA)
