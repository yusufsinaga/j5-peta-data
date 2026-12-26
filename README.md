# Data peta 3D

File peta kecil (PMTiles) berisi jalan, bangunan, rel, taman, dan titik penting, dibuat otomatis sebulan sekali dari
OpenStreetMap dengan [Planetiler](https://github.com/onthegomap/planetiler). Hasilnya ada di
[Releases](../../releases/tag/peta). Skemanya `j5_peta3d.yml`.

Data © kontributor OpenStreetMap, tersedia dengan [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
Bangunan yang belum ada di sana diambil dari Google Open Buildings dan Microsoft ML Buildings lewat
[Overture Maps Foundation](https://overturemaps.org) (ODbL), dengan `bangunan_overture.py`. File berakhiran `-v2` memuat keduanya.

Wilayahnya diatur di `wilayah.json` (sekarang seluruh Pulau Jawa dan Madura). Launcher membaca daftar `wilayah-v2.json` di Releases,
jadi wilayah baru cukup ditambah di sini.
