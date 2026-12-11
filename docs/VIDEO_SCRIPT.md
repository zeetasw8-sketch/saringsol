# Script Video Demo SaringSol (≤3 menit)

Target: 2:30–2:50. Rekam layar 1280×720 atau lebih, suara narasi Bahasa
Indonesia (subtitle Inggris bila sempat). Semua angka dibaca dari layar
saat rekaman — jangan hafalkan angka dari script ini, data live berubah.

Persiapan sebelum rekam:

- Server jalan mode live: `uvicorn app.main:app` (key di `.env`, jangan
  tampilkan `.env` atau terminal yang memuat key di layar).
- Siapkan mint BONK `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
  di clipboard, plus satu mint token kecil dari `/scan` bila ingin contoh
  WATCH/AVOID (cek dulu sebelum rekam, jangan mengarang hasilnya).
- Tutup tab/notifikasi pribadi. Zoom browser 110–125% agar teks terbaca.

## 0:00–0:25 — Masalah

Layar: halaman utama SaringSol.

Narasi: "Trader ritel di Solana sering kena token rug karena tidak tahu
mana yang aman. SaringSol adalah agent due-diligence: tempel mint address,
agent kumpulkan data CoinGecko onchain, cross-check ke Solana RPC, lalu
beri skor risiko 0 sampai 100 — PASS, WATCH, atau AVOID — dengan memo
Bahasa Indonesia di mana setiap angka punya sitasi."

## 0:25–1:20 — Analisis live

Layar: tempel mint BONK, klik **Analisis**, tunggu hasil, scroll memo
perlahan.

Narasi: "Ini data live, bukan fixture — lihat label live dan timestamp di
sitasi. Skornya [baca skor dan verdict dari layar]. Komponennya:
likuiditas pool utama, konsentrasi top-10 holder, mint dan freeze
authority, GT Score CoinGecko, volume dan umur pool, stabilitas harga.
Rubriknya deterministik di `app/scorer.py` — bukan tebakan LLM. LLM, kalau
dipakai, hanya menulis memo dari fakta terstruktur; angkanya tidak pernah
dikarang."

Bila peringatan keras muncul di layar, sebutkan apa adanya: "Agent juga
menandai peringatan keras secara terpisah — misalnya di sini [baca flag
dari layar]. Itu disengaja: ketidakcocokan data ditampilkan, bukan
disembunyikan."

## 1:20–1:55 — Scan pool & watchlist

Layar: buka `/scan` (JSON pool baru Solana), lalu kembali ke UI; tunjukkan
tombol Connect Phantom (klik hanya bila wallet demo siap — sign message,
tanpa transaksi).

Narasi: "Agent juga memindai pool Solana baru sendiri lewat megafilter
dan new_pools CoinGecko, jadi kandidat long-tail datang dari agent, bukan
cuma dari tempelan user. Token bisa masuk watchlist dan dipantau berkala;
alert Telegram terkirim bila muncul peringatan keras. Phantom hanya untuk
sign message watchlist personal — tidak ada transaksi, tidak ada private
key."

## 1:55–2:30 — Cara kerja & kejujuran

Layar: README bagian "How CoinGecko API is used" dan "How Solana is used",
scroll singkat. Tunjukkan screenshot live di README.

Narasi: "Di balik layar: CoinGecko Pro API untuk token info, top pools,
top holders, dan harga; Solana JSON-RPC `getAccountInfo` untuk cross-check
mint dan freeze authority. Tanpa API key, `DEMO_MODE=1` menjalankan fixture
terekam yang dilabeli jelas sebagai fixture — bukan hasil live. SaringSol
dibangun selama Superteam Long Tail hackathon, 1 sampai 15 Desember 2026."

## 2:30–2:45 — Penutup

Layar: halaman utama, atribusi CoinGecko terlihat.

Narasi: "SaringSol: saring dulu, baru FOMO. Data by CoinGecko API. Bukan
nasihat finansial — skor adalah heuristik transparan, bukan jaminan aman."

## Checklist sebelum upload

- [ ] Durasi ≤3:00, audio jelas, teks layar terbaca.
- [ ] Tidak ada API key, `.env`, atau data pribadi di frame mana pun.
- [ ] Angka yang disebut narasi sama dengan yang terlihat di layar.
- [ ] Atribusi "Data by CoinGecko API" terlihat.
- [ ] Link video ditambahkan ke README dan form submit sebelum
      15 Des 2026 23:59 UTC.
