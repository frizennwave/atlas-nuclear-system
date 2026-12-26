# ATLAS Client (Operator Terminal)

Aplikasi client untuk program ATLAS Nuclear System. Client hanya menampilkan dan mengirim input. Semua verifikasi dilakukan server milik admin.

## Konsep

1. **Login:** isi alamat server dan callsign, tekan `GET CHALLENGE`, lalu jawab dengan response code dari baris aktif kartu Gold Codes.
2. **Konsol:** tiga panel.

| Panel | Isi |
|---|---|
| 1. Operator | Callsign, akses, jatah peluncuran, PAL code |
| 2. Launch Console | Terminal tempat mengetik perintah |
| 3. PAL / Warhead | Status kunci, tahap persiapan, target dan alamat |

3. **Peluncuran:** `pal` → `target` → tunggu `READY` → `launch` → `CONFIRM`.

Kartu dan nomor baris aktif kamu dapat langsung dari admin.

![Konsol](../assets/client.png)

## Instalasi

Butuh Python 3.10+, koneksi ke server admin, dan [Tailscale](https://tailscale.com/download) jika beda komputer. Dari dalam folder `atlas-client`:

```bash
python install.py
```

Di Windows: `py install.py`.

## Menjalankan

```bash
.venv/bin/python client.py --host 100.x.x.x
```

Di Windows: `.venv\Scripts\python client.py --host 100.x.x.x`.

| Opsi | Default | Keterangan |
|---|---|---|
| `--host` | `127.0.0.1` | Alamat server (bisa juga diubah di layar login) |
| `--port` | `5000` | Port server |

Minta admin membagikan komputernya lewat Tailscale dan memberi alamat `100.x.x.x`. Jika server ada di komputer yang sama, `--host` tidak perlu.

## Perintah

| Perintah | Fungsi |
|---|---|
| `pal <kode>` | Memasukkan PAL code |
| `target <nama>` atau `target <lat>, <lon>` | Menentukan target |
| `launch` | Meluncurkan (status harus `READY`) |
| `status` | Melihat fase |
| `clear`, `help` | Bersihkan layar, bantuan |
| `logout`, `exit` | Keluar akun, tutup aplikasi |

Contoh: `target Kota Meridian` atau `target -6.1754, 106.8272`. Untuk koordinat, server menampilkan alamat tingkat wilayah, tanpa nama jalan atau nomor rumah.

Tekan `ESC` untuk menutup animasi peluncuran.

## Pemecahan masalah

| Pesan | Penyebab |
|---|---|
| `Cannot reach server` | Server belum `start`, alamat salah, Tailscale mati, atau firewall |
| `LOCKED until 00:00` | Sudah salah 3 kali |
| `PAL already used` | `logout`, lalu login lagi untuk PAL baru |
| `Today's launch has been used` | Tunggu sampai pukul 00.00 |

## Isi folder

| Berkas | Fungsi |
|---|---|
| `client.py` | Aplikasi operator |
| `protocol.py` | Format pesan, durasi, warna, tema (dipakai juga oleh server) |
| `scene.py` | Animasi peluncuran (dipakai juga oleh server) |
| `terminal.py` | Komponen terminal (dipakai juga oleh server) |
| `install.py` | Instalasi |

## Pengaturan kecepatan

- `SPEED` di `terminal.py`: proses perintah.
- `TIME_SCALE` di `protocol.py`: persiapan dan peluncuran. Nilai di server dan client harus sama.

Angka `2.0` berarti dua kali lebih lambat.
