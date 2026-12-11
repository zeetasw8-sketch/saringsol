# SaringSol — Solana Long-Tail Token Due-Diligence Agent

Trader ritel sering kena token rug di Solana karena tidak tahu mana yang aman.
SaringSol: tempel mint address → agent kumpulkan data CoinGecko onchain +
cross-check Solana RPC → skor risiko deterministik 0–100 (PASS / WATCH / AVOID)
→ memo Bahasa Indonesia di mana **setiap angka punya sitasi** (endpoint +
timestamp). Token masuk watchlist dan dipantau; alert Telegram bila muncul
peringatan keras.

> Live demo & video demo: tautan ditambahkan sebelum submit (15 Des 2026).

## Screenshot (data live)

Analisis live BONK (`DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`),
11 Des 2026 — skor 77,6/100 PASS, sitasi endpoint + timestamp berlabel
`[live]`, termasuk peringatan keras yang memang terdeteksi saat itu
(data CoinGecko tidak cocok dengan Solana RPC):

![Hasil analisis live BONK: skor 77,6/100 PASS dengan sitasi live](docs/screenshots/03-analyze-live-bonk.png)

## Screenshot (DEMO_MODE, fixture)

![Halaman utama SaringSol](docs/screenshots/01-home.png)

![Hasil analisis demo: skor 86,9/100 PASS dengan sitasi fixture](docs/screenshots/02-analyze-demo.png)

## Setup

```bash
git clone <repo-url>
cd saringsol
pip install -r requirements.txt
cp .env.example .env   # isi COINGECKO_API_KEY dengan key kamu sendiri
uvicorn app.main:app --reload
# buka http://127.0.0.1:8000
```

Tanpa API key (fixture terekam, dilabeli jelas sebagai fixture):

```bash
DEMO_MODE=1 uvicorn app.main:app
```

Tes rubrik skor:

```bash
python3 -m unittest discover -s tests
```

## How CoinGecko API is used

Base `https://pro-api.coingecko.com/api/v3`, key dari env `COINGECKO_API_KEY`,
dikirim server-side sebagai header `x-cg-pro-api-key` — tidak pernah ke
frontend atau repo.

| Kebutuhan | Endpoint |
|---|---|
| Screen pool Solana (likuiditas, volume, umur, checks) | `/onchain/pools/megafilter?networks=solana` (Analyst+) |
| Pool baru / trending | `/onchain/networks/solana/new_pools`, `/trending_pools` |
| Token info: GT score, mint/freeze authority, holders | `/onchain/networks/solana/tokens/{mint}/info` |
| Market data + top pools | `/onchain/networks/solana/tokens/{mint}?include=top_pools` |
| Konsentrasi holder | `/onchain/networks/solana/tokens/{mint}/top_holders` (Analyst+) |
| Harga cepat batch watchlist | `/onchain/simple/networks/solana/token_price/{mints}` |
| Isi wallet user | `/onchain/wallets/{address}/balances?networks=solana` |

Catatan: `no_honeypot` megafilter tidak didukung di Solana — dipakai
`checks=good_gt_score` + mint/freeze authority + distribusi holder.

## How Solana is used

1. Validasi mint address base58 (32 byte) sebelum analisis.
2. Cross-check mint account via JSON-RPC `getAccountInfo` (mint/freeze
   authority, supply) terhadap CoinGecko Token Info — ketidakcocokan ditandai.
3. Phantom wallet connect + sign message untuk watchlist personal —
   tanpa transaksi, tanpa private key.
4. Wallet balances via CoinGecko untuk menilai eksposur user.
5. Semua data onchain dari network `solana`.

## Rubrik skor (deterministik, `app/scorer.py`)

- Likuiditas pool utama (reserve USD, rasio reserve/FDV): 25
- Konsentrasi holder (top-10 %, dev %): 20
- Authority (mint/freeze renounced, cocok RPC): 20
- GT Score CoinGecko: 15
- Volume 24 jam & umur pool: 10
- Stabilitas harga 24 jam: 10

Verdict: ≥70 PASS, 45–69 WATCH, <45 AVOID. Peringatan keras terpisah:
likuiditas <$5k, top-1 holder >40%, freeze authority aktif + holder
terkonsentrasi, data CoinGecko ≠ RPC. LLM (opsional) hanya menulis memo dari
fakta terstruktur — angka tidak pernah dikarang; tanpa LLM key memo template
tetap jalan.

## Kejujuran & batasan

- Dibangun 1–15 Des 2026 selama Superteam Long Tail hackathon, track AI Agents.
- `DEMO_MODE=1` memakai fixture tersanitasi yang dilabeli "fixture" — bukan
  hasil live. Angka contoh tidak dikarang di README/video.
- Bukan nasihat finansial. Skor adalah heuristik transparan, bukan jaminan aman.
- API key demo tidak disediakan; pakai key CoinGecko kamu sendiri.

Data by [CoinGecko API](https://www.coingecko.com/en/api).
