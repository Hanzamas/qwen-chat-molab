# Qwen Chat RP di molab

Notebook [marimo](https://marimo.io) untuk chat dan roleplay panjang (sampai 512K/1M token) di GPU
[molab](https://molab.marimo.io): kartu (tokoh, persona, dunia, skenario, gaya, GM), Studio untuk menyusun kartu
sambil ngobrol, memory berlingkup, buku fakta, dunia yang tetap berjalan, dan compaction yang tidak melupakan detail.

**Buka di molab:** https://molab.marimo.io/github/Hanzamas/qwen-chat-molab/blob/main/qwen_chat_molab.py

## Cara pakai

1. Nyalakan GPU lewat *notebook specs*, lalu **Run all**.
2. Klik **Install** (sekali per sesi: vLLM, llama.cpp, Camoufox, Playwright).
3. Pilih model dan konteks, klik **Start**, tunggu status `READY`.
4. Ngobrol di jendela chat paling bawah. Model juga bisa diganti dari dalam chat (laci → Model).

Isi workspace molab hilang saat notebook mati. Isi token di sel **Backup ke Hugging Face** (repo dataset private,
backup otomatis tiap beberapa menit kalau ada perubahan), atau pakai tombol **Simpan / Muat** di chat.

## Model

| preset | backend | konteks | catatan |
|---|---|---|---|
| Qwen4 35B-A3B OBLITERATED FP8 + multilingual fix | vLLM nightly | 1M native | MTP, KV NVFP4, LoRA LPF v3.1 digabung ke `lm_head` |
| Qwen4 35B-A3B Unbound v1.2 FP8 | vLLM nightly | 1M native | post-train RP dan creative writing (nokeepai), MTP, KV NVFP4, tanpa LoRA LPF (bersih-bahasa bawaan; belum dites di GPU) |
| Qwen4 35B-A3B AtomicChat Uncensored 1.8 FP8 + multilingual fix | vLLM nightly | 1M native | uncensored paling banyak dipakai, folder `fp8/` repo-nya, MTP, LoRA LPF (belum dites di GPU; kartunya: validasi runtime belum) |
| Qwen4 35B-A3B StyleTune Q8_0 + multilingual fix | llama.cpp | 1M native | MTP dari GGUF-nya sendiri, 4 slot, LoRA LPF v3.1 (`--lora`) |
| Qwen4 35B-A3B dealignai UNCENSORED Q8_0 + multilingual fix | llama.cpp | 1M native | abliterasi, drafter MTP terpisah, 4 slot, LoRA LPF (belum dites di GPU) |
| Mistral 5 Nano 95B-A7B Heretic MXFP4 | vLLM nightly upstream (a6768a2, resep vLLM) | 1M native | 95B MoE (6,7B aktif), uncensored (0/24 tolak di 8 bahasa), MTP 3 draft, reasoning low/high/max; vLLM dipasang otomatis di venv sendiri saat pertama start, tanpa patch; driver < R595 di RTX PRO 6000: expert lewat Humming (belum dites di GPU) |
| Mistral 5 Nano 95B-A7B Uncensored (OpenUncensored) MXFP4 | vLLM nightly upstream (a6768a2, resep vLLM) | 1M native | sama, abliterasi OpenUncensored (2-3/100 tolak, MMLU 86,7% vs 88,3%) (belum dites di GPU) |
| Mistral 5 Nano 95B-A7B Abliterated (kitaniai) MXFP4 | vLLM nightly upstream (a6768a2, resep vLLM) | 1M native | abliterasi rank-6 tanpa fine-tune (1/64 tolak, GSM8K 98,7% vs 97,3%) (belum dites di GPU) |
| Qwen4 35B-A3B RP-Uncensored v4 Q8_0 | llama.cpp | 1M native | build RP master-is-six, 3 shard, drafter MTP 4-bit, tanpa LoRA LPF; klaim benchmark dari pembuatnya sendiri (belum dites di GPU) |
| Qwen4 35B-A3B HauhauCS Uncensored Balanced Q8_K_P | llama.cpp | 1M native | uncensored (0/465 tolak menurut pembuatnya, disarankan untuk RP panjang), MTP Desember dari GGUF-nya, 4 slot, tanpa LoRA LPF (belum dites di GPU) |

Semua bobot dikunci ke revisi commit Hugging Face, llama.cpp ke tag rilis, paket Python ke versi tertentu.
Kalau MTP/drafter membuat server gagal start, server otomatis dijalankan ulang tanpa MTP.

## Fitur

- **Kartu berbasis skema**: enam jenis kartu + status; field didefinisikan skema JSON yang bisa diedit di UI, tanpa
  ubah kode. Impor/ekspor `qcard`, impor SillyTavern V2/V3 (JSON/PNG). Versi per kartu, lore dan garis waktu di kartu Dunia.
- **Studio**: model menyusun kartu bersama kamu (lengkapi, cek konsistensi dan anakronisme, riset, uji adegan, uji suara,
  wawancara), lalu **Mulai RP**.
- **Prompt dirakit otomatis** dan dibekukan per epoch (cache awet); semua yang berubah tiap giliran ditempel sementara di
  pesan terakhir.
- **Dunia yang hidup**: jam dunia, dadu (RNG kode, hasil tampil di chat), statistik yang berubah per jam, garis waktu,
  agenda NPC, batas pengetahuan, world tick saat diam/AFK (default 1 jam nyata = 1 jam cerita).
- **Format game** (opsional per kartu GM): panel status dan panel Dunia dihitung kode, pilihan sebagai kartu yang bisa
  diklik, tombol lompat waktu. Panjang narasi diacak dalam rentang kartu Gaya dan dicek setelah selesai.
- **Memory**: lingkup user / kartu / cerita / chat, `memory_update`, catatan + undo, 10 memory relevan per giliran,
  pencarian hybrid BM25 + embedding (Qwen3-Embedding-4B) lalu Qwen3-Reranker. Recall otomatis tiap giliran
  dari adegan (pemain, tokoh, tempat, utas), adegan lama yang sudah di-compact, bank suara tokoh, utas yang tertidur.
- **Buku fakta + anti-halusinasi**: `fact_lookup`, `wiki_search`/`wiki_read` (Wikipedia API), web search Camoufox,
  pemeriksa fakta (mati / latar belakang / ketat).
- **Papan catatan + pemeriksa kecil**: penjaga kontinuitas, fakta, dan tokoh jalan di slot belakang dengan konteks
  kecil, menulis catatan yang dibaca narator giliran berikutnya. Rencana GM opsional, detektor pengulangan + DRY,
  jejak per giliran.
- **Konsistensi**: aturan dunia dicek kode tiap giliran (tokoh mati/absen bicara, barang, waktu, rahasia bocor), cek
  sumber kebenaran saat diam, `/koreksi` untuk membetulkan catatan dunia, papan cerita, relasi bertipe, dan bench
  konsistensi (giliran asli + fakta tanam + juri) untuk mengukurnya di model asli.
- **Compaction**: buang thinking/lampiran lama dulu, lalu simpan memory, ringkasan per potongan ~100K token
  (sampai 32K token per potongan), cek nama yang hilang, kronik bertingkat. Pesan asli tetap bisa dibaca ulang.
- **Pohon pesan**: jawab ulang + geser versi, edit, lanjutkan, hapus, cabang, pin, bab, pencarian di semua chat,
  lanjut di chat baru, ekspor MD/HTML/EPUB, group chat (narator GM atau satu tokoh per balasan).
- **Mode belajar bahasa**: terjemahan disembunyikan, klik dialog untuk penjelasan, kosakata + flashcard.
- **UI**: gaya ChatGPT, tema ikut marimo, scroll yang tidak menarik balik saat kamu membaca ke atas, thinking yang bisa
  digulung dan dibuka penuh, responsif di layar sempit.

## Pengembangan

Kode notebook dibangun dari sel-sel di `dev/cells/` (satu file = satu sel):

```
python dev/build.py          # tulis ulang qwen_chat_molab.py dan core/qcm_core.json
python -m pytest tests       # tes dengan server OpenAI palsu (tanpa GPU)
```

Notebook dibagi dua karena molab tidak mau mengunduh notebook sebesar semua sel: `qwen_chat_molab.py` cuma berisi
sel UI (~110 KB), sisanya ada di `core/qcm_core.json` (~1,6 MB). Sel "Load the core" di notebook mengunduh file itu
dari GitHub pada commit yang dipatok dan mengecek sha256-nya. Kalau inti berubah: commit sel + `core/qcm_core.json`,
jalankan `dev/build.py` lagi (notebook sekarang menunjuk commit itu), lalu commit notebook-nya.

Rencana lengkap ada di `dev/PLAN.md`.

## Belum dites di GPU

Semua tes jalan dengan server palsu. Uji pertama di molab:

1. Run all → Install (vLLM nightly dari wheel commit `df69cd93`) → pilih **Qwen4 35B-A3B OBLITERATED FP8 + multilingual
   fix · vLLM**, konteks 1M → Start → cek log: "Merge the LoRA into lm_head" selesai, `GPU KV cache size`, MTP jalan.
2. Laci → Model: ganti ke **Qwen4 35B-A3B StyleTune Q8_0 + multilingual fix · llama.cpp** → cek log: `--lora`,
   MTP dari GGUF-nya diterima, VRAM muat untuk 1M × 4 slot.
3. Cek log reranker (`--reranking`, port +4) dan header status: reranker siap.
   Lalu tab Cerita → Bench konsistensi → 150 giliran → Start, dan bandingkan angkanya antar preset.
4. Studio → susun satu cerita kecil → Mulai RP dengan kartu GM format game → kirim beberapa giliran.
5. Compact manual di chat yang sudah panjang → cek ringkasan dan "Lihat prompt".
