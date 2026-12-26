# ATLAS Nuclear System

Program simulasi peluncuran nuklir *United States of Atlas*, berjalan di terminal.

![Konsol operator](assets/client-console.png)

## Konsep

Program ini terdiri dari dua aplikasi:

| Aplikasi | Dipakai oleh | Tugas |
|---|---|---|
| `atlas-server` | Admin (satu orang) | Membuat Gold Codes, memverifikasi, mengunci, dan memantau |
| `atlas-client` | Operator (pemain) | Login, memasukkan PAL code, menentukan target, meluncurkan |

`atlas-server` saat ini belum dipublikasikan.

### Alur Program

1. Setiap hari server membuat **kartu Gold Codes** ("The Biscuit") berisi satu challenge dan 4 response code. Hanya satu baris yang aktif.
2. Admin menghafal nomor baris aktif (ditampilkan sekali), lalu membagikan kartu dan nomor baris kepada operator tepercaya.
3. Operator login dengan callsign, menerima challenge, dan menjawab dengan response dari baris aktif.
4. Operator yang sah mendapat **PAL code** 12 digit sekali pakai.
5. Setelah PAL diterima, warhead dipersiapkan bertahap. Operator menentukan target.
6. Saat status `READY`: `launch`, lalu `CONFIRM`. Animasi peluncuran muncul di layar.

### Aturan

- Salah 3 kali (Gold atau PAL, dihitung gabungan) mengunci komputer itu sampai pukul 00.00 waktu server.
- Hanya **satu peluncuran per hari** untuk semua operator. Login tetap bisa setelahnya.
- Restart server tidak mengganti kartu atau menghapus kunci.

## Tangkapan layar

| Login operator | Konsol admin |
|---|---|
| ![Login](assets/client-login.png) | ![Server](assets/server-monitoring.png) |

![Ledakan](assets/boom.png)

## Mulai cepat

Butuh Python 3.10 atau lebih baru.

```bash
python install.py
```

Di Windows gunakan `py install.py`. Petunjuk lengkap:

- [Panduan operator](atlas-client/README.md)
- Panduan admin: `atlas-server/README.md` (tersedia jika folder server ada)

## Struktur

```
atlas-nuclear-system/
├── install.py      instalasi satu perintah
├── assets/         tangkapan layar
├── atlas-client/   aplikasi operator + modul bersama
└── atlas-server/   aplikasi admin
```

Server memakai `protocol.py`, `scene.py`, dan `terminal.py` dari `atlas-client`, jadi kedua folder harus bersebelahan.

## Kredit

Alamat target berasal dari data peta © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
