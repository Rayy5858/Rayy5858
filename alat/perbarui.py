"""Memperbarui gambar/statistik.svg dari data publik GitHub.

Dijalankan otomatis setiap hari oleh .github/workflows/statistik.yml.
Hanya memakai pustaka bawaan Python. Kalau GitHub gagal dihubungi, gambar lama dibiarkan.
"""
import html
import json
import os
import urllib.request
from pathlib import Path

NAMA = "Rayy5858"
AKAR = Path(__file__).resolve().parent.parent
HURUF = json.loads((AKAR / "alat/huruf.json").read_text(encoding="utf-8"))
LATAR, TEKS, TEKS_KEDUA = "#1C3528", "#F7FCF2", "#B9D8AC"
# Bahasa teratas mendapat warna paling terang, sisanya makin redup.
URUTAN_WARNA = ["#D3EBC4", "#79AC78", "#4F7F5B", "#3F6B4C", "#355B41", "#2E5039"]


def ambil(alamat):
    kepala = {"Accept": "application/vnd.github+json", "User-Agent": "kartu-statistik"}
    if os.environ.get("GITHUB_TOKEN"):
        kepala["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + alamat, headers=kepala), timeout=30) as r:
        return json.load(r)


def teks(isi, x, y, ukuran, warna, judul=False):
    skala, rapat = ukuran / 100, -2 if ukuran >= 80 else 0
    hasil, geser = "", 0
    for h in isi:
        bentuk, lebar = HURUF.get(str(ord(h)), HURUF["63"])
        if bentuk:
            hasil += f'<path transform="translate({geser:.1f})" d="{bentuk}"/>'
        geser += lebar + rapat
    tepi = f' stroke="{warna}" stroke-width="4.5" stroke-linejoin="round"' if judul else ""
    return f'<g transform="translate({x:.1f} {y}) scale({skala:.3f})" fill="{warna}"{tepi}>{hasil}</g>'


def data():
    repo = [r for r in ambil(f"/users/{NAMA}/repos?per_page=100") if not r["fork"]]
    bahasa = {}
    for r in repo:
        if r["name"] != NAMA:  # repo profil ini sendiri tidak dihitung
            for nama, ukuran in ambil(f"/repos/{NAMA}/{r['name']}/languages").items():
                bahasa[nama] = bahasa.get(nama, 0) + ukuran
    return {
        "commit": ambil(f"/search/commits?q=author:{NAMA}&per_page=1")["total_count"],
        "repo": len(repo),
        "bintang": sum(r["stargazers_count"] for r in repo),
        "pr": ambil(f"/search/issues?q=author:{NAMA}+type:pr&per_page=1")["total_count"],
        "bahasa": sorted(bahasa.items(), key=lambda b: -b[1]),
    }


def kartu(d):
    angka = [("Commit", d["commit"]), ("Repo publik", d["repo"]), ("Bahasa dipakai", len(d["bahasa"])), ("Bintang", d["bintang"]), ("Pull request", d["pr"])]
    angka = [(n, v) for n, v in angka if v]  # yang masih nol muncul sendiri begitu ada isinya
    isi = ""
    for i, (nama, nilai) in enumerate(angka):
        x = 64 + i * (1152 // max(len(angka), 3))
        isi += teks(nama, x, 84, 32, TEKS_KEDUA) + teks(f"{nilai:,}".replace(",", "."), x, 176, 88, TEKS, True)

    jumlah = sum(u for _, u in d["bahasa"]) or 1
    isi += '<clipPath id="b"><rect x="64" y="232" width="1152" height="24" rx="8"/></clipPath><g clip-path="url(#b)">'
    x, legenda, ket = 64.0, "", []
    for i, (nama, ukuran) in enumerate(d["bahasa"][:6]):
        lebar, warna = 1152 * ukuran / jumlah, URUTAN_WARNA[i]
        isi += f'<rect x="{x:.1f}" y="232" width="{max(lebar - 4, 1):.1f}" height="24" fill="{warna}"/>'
        x += lebar
        persen = f"{100 * ukuran / jumlah:.1f}%".replace(".", ",")
        kx, ky = 64 + (i % 3) * 384, 320 + (i // 3) * 56
        legenda += f'<rect x="{kx}" y="{ky - 22}" width="24" height="24" rx="8" fill="{warna}"/>' + teks(f"{nama} {persen}", kx + 40, ky, 32, TEKS if i == 0 else TEKS_KEDUA)
        ket.append(f"{nama} {persen}")
    tinggi = 368 + (56 if len(d["bahasa"]) > 3 else 0)
    judul = "Statistik GitHub: " + ", ".join(f"{n} {v}" for n, v in angka) + ". Bahasa terbanyak: " + ", ".join(ket) + "."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 {tinggi}" width="1280" height="{tinggi}" role="img" aria-labelledby="t">'
            f'<title id="t">{html.escape(judul)}</title><rect width="1280" height="{tinggi}" rx="24" fill="{LATAR}"/>{isi}</g>{legenda}</svg>'), judul


if __name__ == "__main__":
    svg, judul = kartu(data())
    (AKAR / "gambar/statistik.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(judul)
