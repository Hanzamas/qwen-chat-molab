# Rencana Qwen Chat untuk RP

Status: rencana, belum ada kode. Repo target: `Hanzamas/qwen-chat-molab`.

Tujuan: chat RP panjang (sampai 512K/1M token) yang konsisten, membumi, tidak melupakan detail,
reproducible, dengan UI bersih gaya ChatGPT. Semua fitur yang dibahas masuk.

---

## 0. Prinsip yang mengikat semua tahap

1. **Generik, bukan khusus satu cerita.** Tidak ada genre, zaman, bahasa, atau aturan cerita yang ditanam di
   kode. WW1, dialog Jerman, gore, dan sejenisnya hanya isi kartu. Fantasi, sci-fi, modern, atau sejarah
   lain cukup memakai kartu yang berbeda.
2. **Disiplin cache prompt.** Bagian atas prompt hanya berubah saat compaction atau saat kamu menekan
   "terapkan sekarang". Semua yang berubah tiap giliran ditempel sementara di pesan user terakhir dan
   tidak disimpan ke riwayat. Ada tes otomatis yang memastikan awal prompt identik antar giliran.
3. **Tugas sampingan memakai awal prompt yang sama.** Impersonate, analisis bahasa, update status, world
   tick, pemeriksa fakta, dan simpan memory sebelum compaction dikirim sebagai prompt chat ditambah satu
   pesan instruksi di akhir. Hasilnya tidak masuk riwayat. Dengan begitu cache tidak tergusur, termasuk di
   llama.cpp yang hanya punya satu slot (`-np 1`).
4. **Tidak ada yang hardcoded untuk kartu.** Semua jenis kartu didefinisikan oleh skema JSON yang disimpan
   sebagai data. Form UI, prompt, importer, dan exporter dibangkitkan dari skema.
5. **Yang bisa dihitung, dihitung kode.** Waktu dunia, dadu, statistik yang berubah per jam, dan peristiwa
   bertanggal dihitung kode, bukan diputuskan model. Ini melawan kecenderungan model berpihak ke pemain.
6. **Fakta nyata tidak boleh dikarang.** Fakta dunia nyata yang tidak pasti dicari dulu, disimpan di buku
   fakta dengan sumber, dan diperiksa setelah jawaban.
7. **Database selalu bisa dimuat.** Migrasi berurutan dengan `PRAGMA user_version`, jadi backup lama
   tetap bisa dibuka oleh versi baru.
8. **Reproducible.** Semua versi dikunci dan setiap jawaban mencatat setelan yang menghasilkannya.
9. **Gagal dengan jelas.** Tidak ada error yang diam: compaction kosong, server mati, search gagal,
   semuanya tampil di UI.

---

## 1. Arsitektur

**Satu notebook mandiri.** Semua kode ada di sel-sel `qwen_chat_molab.py`. Tidak ada lagi unduhan
`qwen_chat_app.py` saat jalan dan tidak ada patch teks. Yang diunduh hanya binary llama.cpp, vLLM, dan bobot
model. Cara pakai: **Run all → Install (sekali per sesi) → pilih model → Start → ngobrol.**

Sel dikelompokkan per bagian (kode tetap terpisah rapi walau satu file):

| kelompok sel | isi |
|---|---|
| Setelan | path, port, preset model (sampler, konteks, YaRN, MTP), versi yang dikunci |
| Kontrol | tombol Install, pilih model, Start/Stop, status server, monitor GPU |
| Backup | field token HF, repo private, Backup sekarang / Pulihkan terbaru |
| Store | skema SQLite + migrasi |
| Server | start/stop vLLM, llama.cpp, embedder (dipakai sel Kontrol dan widget) |
| Prompt | perakit prompt otomatis dari kartu + aturan cache |
| Compaction | simpan memory dulu, ringkasan per potongan, kronik bertingkat |
| Memory | memory berlingkup, buku fakta, recall, embedding hybrid |
| Kartu | skema semua jenis kartu (JSON sebagai data), render, impor/ekspor, versi |
| Studio | menyusun kartu sambil ngobrol dengan model |
| Dunia | jam dunia, dadu, statistik, garis waktu, agenda NPC, batas pengetahuan, world tick |
| RP | OOC, slash command, deteksi pengulangan, frasa terlarang, penjaga format, panjang balasan |
| Fakta | `wiki_search` / `wiki_read`, web search Camoufox, buku fakta, pemeriksa fakta |
| Tools | definisi + eksekusi semua tool model |
| Belajar | mode belajar bahasa, kosakata, flashcard |
| UI | ESM + CSS widget, ikon Lucide (SVG inline), marked + DOMPurify (disimpan di sel) |
| Widget | glue anywidget, chat ditampilkan |

Tes tetap di luar notebook (repo `tests/`): notebook diimpor lewat `app.run()` seperti tes benchmark, lalu
diuji dengan server OpenAI palsu. UI dites lewat `tests/ui/harness.html` dengan model palsu.

---

## 2. Model data (ringkas)

Semua tersimpan di satu file SQLite, ikut Simpan/Muat dan backup HF.

| tabel | isi |
|---|---|
| `chats` | judul, `story_id`, `kind` (rp / studio / group), setelan per chat (sampler, thinking, panjang, author's note, mode pemeriksa fakta), `head_id` |
| `messages` | pohon: `parent_id`, `role`, `content`, `reasoning`, `ooc`, `pinned`, `status` (final / partial), `meta` (model, quant, sampler, seed, ctx, YaRN, durasi, token, pilihan yang ditawarkan, target panjang dan hasil hitungannya) |
| `stories` | cerita lintas chat: kartu yang dipakai (dunia, skenario, gaya, GM, persona, tokoh), buku cerita (canon), "jangan pernah lupa", **jam dunia** |
| `chapters` | penanda bab: `chat_id`, `message_id`, judul |
| `summaries` | ringkasan per potongan: rentang pesan, `level` (potongan / era), node pohon tempat ringkasan berlaku |
| `canon_snapshot` | prompt beku per epoch chat |
| `card_schemas` | skema per jenis kartu (JSON), versi |
| `cards` / `card_versions` | kartu: `type` (character / persona / world / scenario / style / gm), data JSON, avatar, riwayat versi |
| `lore_entries` | lore milik kartu Dunia: jenis (tempat / faksi / benda / peristiwa / istilah / dll., dari skema), judul, kata kunci, isi, `core` |
| `facts` | **buku fakta**: `world_card_id`, klaim, URL + judul sumber, tanggal dicek, keyakinan, status (terverifikasi / diperdebatkan / belum terverifikasi), tag |
| `timeline` | peristiwa bertanggal milik kartu Dunia (nyata atau fiksi), dipicu jam dunia |
| `chat_cards` | tautan chat ↔ kartu: peran (utama / samping / persona), versi yang dipakai |
| `char_status` | status dinamis per tokoh per cerita: field dari skema (lokasi, pakaian, mood, luka, hubungan, rencana saat ini, statistik angka + laju per jam) |
| `status_events` | perubahan status per pesan: field, delta/nilai, alasan; status sekarang = putar ulang di jalur aktif |
| `world_events` | kejadian di luar layar: waktu dunia, isi, `known_to`, sudah diketahui/ditampilkan atau belum |
| `dice_log` | setiap lemparan: kejadian, peluang, hasil RNG, pesan terkait |
| `memories` | `scope` (user / card / story / chat), `card_id`, `story_id`, `chat_id`, `kind` (fakta / inti ringkasan), `updated` |
| `memory_log` | catatan setiap save/update/forget oleh model, untuk tombol undo |
| `vectors` | embedding float16 per (jenis, id), untuk pencarian hybrid |
| `vocab` | kosakata bahasa target + jadwal flashcard |
| `attachments` | gambar, video, file (sudah ada) |

Semua tabel teks yang perlu dicari punya indeks FTS5.

Pohon pesan menjadi dasar untuk reroll/geser versi, edit, dan cabang. Nomor `#` di tool riwayat adalah
posisi pada jalur aktif. Ringkasan hanya dipakai kalau node tempatnya masih ada di jalur aktif, jadi
mengedit pesan lama otomatis membatalkan ringkasan yang sudah basi.

---

## 3. Susunan prompt (dirakit otomatis)

Kamu tidak menulis system prompt sendiri. Kolom system prompt manual tetap ada di pengaturan lanjutan.

```
[system: beku per epoch]
  aturan dasar app
  kartu Gaya (prosa, sudut pandang, bahasa, panjang, frasa terlarang)
  kartu GM (realisme, kekejaman, dadu, aturan konsekuensi, checklist thinking, aturan fakta)
  kartu Persona
  kartu Dunia (field inti + lore core=true)
  kartu Skenario
  kartu inti tokoh di cerita ini (field core=true)
  memory lingkup user + kartu (dipendekkan)
  buku cerita (snapshot) + "jangan pernah lupa"
  momen tersemat (pesan yang di-pin dan sudah masuk wilayah ringkasan, disalin persis)
  kronik: ringkasan era (lama) + ringkasan potongan (baru)
[riwayat: pesan setelah titik ringkasan, jalur aktif saja]
[pesan user terakhir + blok sementara, tidak disimpan]
  jam dunia sekarang + peristiwa garis waktu yang jatuh tempo
  kejadian di luar layar yang kini bisa diketahui pemain
  perubahan kartu / buku cerita sejak snapshot
  status tokoh yang muncul di adegan (termasuk statistik yang sudah dihitung kode)
  detail kartu tokoh yang muncul (field core=false yang relevan)
  lore yang terpicu kata kunci + fakta relevan dari buku fakta + 10 memory teratas (hybrid)
  author's note, target panjang giliran ini (paragraf × kalimat), "hindari frasa X",
  giliran bicara (group chat)
```

Epoch baru dimulai saat compaction atau "terapkan sekarang". Hanya di titik itu cache dibangun ulang.

---

## 4. Kartu berbasis skema

### Enam jenis kartu

| kartu | isi | dipakai ulang |
|---|---|---|
| **Tokoh** | identitas, penampilan, sifat (skala), tujuan/ketakutan/rahasia, gaya bicara + 3-5 contoh kalimat, riwayat, relasi, batasan, **agenda: tujuan, rencana, rutinitas**, pesan pembuka alternatif | di banyak cerita |
| **Persona** | siapa "aku": nama, peran, penampilan, latar, apa yang boleh dan tidak boleh diputuskan model untukmu | ya |
| **Dunia** | zaman/tempat, teknologi, politik/faksi, kehidupan sehari-hari, bahasa, istilah, **apakah berbasis dunia nyata** (untuk aturan fakta), **lore** (`lore_entries`), **garis waktu** (`timeline`), **definisi statistik** (mis. lapar/lelah/moral, atau mana/stamina untuk fantasi) | di banyak cerita |
| **Skenario** | premis, situasi awal, konflik dan taruhan, alur yang direncanakan, adegan pembuka, tanggal/jam dunia awal, kartu yang dipakai | per cerita |
| **Gaya** | sudut pandang, bahasa narasi, aturan dialog/terjemahan (mis. dialog Jerman + terjemahan Indonesia), panjang balasan, tingkat detail kekerasan, tempo, **frasa terlarang**, "jangan bicara atas nama aku", "jangan menceramahi" | sebagai preset |
| **GM (narator)** | tingkat realisme dan kekejaman, aturan konsekuensi, kapan memakai dadu, perilaku NPC, kejadian acak, skala waktu saat AFK, frekuensi world tick, aturan fakta, checklist thinking | sebagai preset, bisa dicampur dengan Gaya mana pun |

### Skema sebagai data
Setiap field adalah satu entri di skema jenis kartunya:

```json
{"key": "speech_samples", "label": "Contoh kalimat khas", "section": "Gaya bicara",
 "type": "list", "core": true, "visibility": "model", "max_items": 5,
 "help": "3-5 kalimat persis seperti tokoh ini bicara"}
```

- `type`: `text`, `longtext`, `list`, `scale` (1-5 dengan label), `tags`, `select`, `table`
  (misalnya relasi: nama / hubungan / catatan), `number` (+ `rate_per_hour` untuk statistik), `datetime`, `image`.
- `core`: `true` masuk prompt beku; `false` jadi detail yang ditempel saat relevan atau dibaca model lewat
  `card_read`.
- `visibility`: `model` (masuk prompt), `secret` (masuk prompt, disembunyikan di UI saat RP),
  `ui` (catatan untukmu, tidak pernah masuk prompt).
- Menambah field = mengedit skema di editor skema UI atau mengimpor file skema. Tidak ada perubahan kode.
- Kartu menyimpan data sebagai JSON bebas per `key`. Field yang tidak dikenal skema tetap disimpan.
- Skema bawaan: `character.v1`, `persona.v1`, `world.v1`, `scenario.v1`, `style.v1`, `gm.v1`, ditambah skema
  `status.v1` untuk status dinamis tokoh. Isinya netral, tidak terikat genre.

### Kartu dipisah dari status cerita
Kartu berisi hal yang tetap. Yang berubah selama main disimpan di status cerita dan tidak pernah mengubah
kartu: jam dunia, lokasi, luka, perlengkapan, statistik, hubungan antar tokoh, rencana NPC saat ini, rahasia
yang sudah terungkap, status alur, kejadian di luar layar, kronik.

### Format file
`{"format": "qcard", "version": 1, "type": "...", "schema": {...}, "data": {...}, "lore": [...],
"timeline": [...], "facts": [...], "memories": [...], "avatar": "<b64>"}`.
Kartu Dunia ikut membawa lore, garis waktu, dan buku faktanya. Importer satu arah menerima JSON/PNG
SillyTavern V2/V3 lewat tabel mapping (juga data). Ekspor V2 opsional.

### Memory per kartu
| lingkup | contoh | dipakai di |
|---|---|---|
| `user` | preferensi RP-mu | semua chat |
| `card` | perkembangan identitas tokoh yang berlaku di semua cerita | semua chat yang memakai kartu itu |
| `story` | kejadian, janji, rahasia yang terungkap | chat dalam cerita yang sama |
| `chat` | detail sementara | chat itu saja |

- Model memilih lingkup saat menyimpan; default `story`.
- Recall hanya mengambil `user` + kartu yang ada di chat + cerita aktif + chat aktif, jadi kejadian satu
  cerita tidak bocor ke cerita lain.
- "Jadikan bagian karakter": fakta `story` bisa dipromosikan ke `card`, menghasilkan versi kartu baru.

### Versi
Setiap simpan membuat versi. Chat memakai versi saat dimulai. Kartu yang diedit ditawarkan ke chat lama
saat compaction berikutnya.

### Studio (menggantikan workshop kartu)
Chat jenis `studio`: kiri obrolan, kanan tab per kartu yang dibangkitkan dari skema.
1. Kamu membuka dengan bebas (premis, genre, siapa kamu, tokoh yang kamu mau).
2. Model bertanya per putaran (dunia → persona → tokoh → skenario → gaya → GM), mengusulkan isi, dan mengisi
   kartu lewat `card_draft_update(jenis, key, isi)`. Kamu setuju, minta ganti, atau edit langsung di form.
3. Alat bantu:
   - **Lengkapi yang kosong.**
   - **Cek konsistensi antar kartu**; untuk dunia berbasis dunia nyata juga **cek anakronisme**.
   - **Riset**: model memakai `wiki_search` / `wiki_read` / `web_search` / `visit`, hasilnya masuk buku
     fakta dan lore dengan sumber.
   - **Uji adegan**: satu paragraf pembuka dengan Gaya + GM yang dipilih.
   - **Uji suara tokoh** (3 situasi) dan **wawancara tokoh**.
   - **Variasi per field** (geser), **isi penampilan dari gambar** (mmproj), **rapikan dari teks bebas**.
4. **Mulai RP**: cerita + chat baru dibuat, dengan pilihan pesan pembuka.
- Di tengah RP: `/studio` atau `((ubah: ...))` → model memperbarui kartu atau status cerita lewat tool.
  Berlaku di epoch berikutnya, atau langsung lewat "terapkan sekarang".
- Thinking tinggi di Studio; chat RP memakai level per chat.

---

## 5. Realisme dan dunia yang hidup

Model cenderung berpihak ke pemain, mengejar drama, dan membiarkan dunia diam saat kamu diam. Penanganannya
dua lapis: aturan tertulis di kartu, dan mekanisme di kode. Semuanya generik dan diatur lewat kartu GM.

### Aturan tertulis
- **Gaya:** detail konkret dan indrawi, reaksi proporsional, tanpa superlatif, cara bicara sesuai latar,
  daftar frasa terlarang.
- **GM:** tanpa plot armor untuk pemain maupun NPC, aksi bisa gagal, luka dan tindakan punya akibat, setiap
  aksi makan waktu, NPC tidak memuja pemain, NPC bisa menolak, berbohong, salah paham, dan bertindak sendiri.
- **Checklist di thinking** sebelum menjawab: masuk akal? akibatnya? NPC ini tahu apa? waktu yang lewat?
  ada yang lebay? ada fakta nyata yang belum pasti?

### Mekanisme di kode
1. **Jam dunia.** Status cerita menyimpan tanggal dan jam dunia. Model melaporkan waktu yang lewat lewat
   `world_advance(menit, ringkasan)`.
2. **Dadu nyata.** `roll(kejadian, peluang)`: peluang ditetapkan model, hasil dari RNG kode. **Hasil
   ditampilkan di chat** sebagai catatan kecil dan dicatat di `dice_log`.
3. **Agenda NPC.** Tujuan, rencana, dan rutinitas di kartu tokoh; rencana yang sedang dijalankan di status
   cerita, diperbarui model lewat tool.
4. **Batas pengetahuan.** Setiap kejadian dicatat dengan `known_to`. NPC hanya bertindak berdasarkan yang
   mereka tahu.
5. **Statistik berjalan sendiri.** Field `number` dengan `rate_per_hour` dihitung kode setiap jam dunia maju.
6. **Garis waktu.** Peristiwa bertanggal di kartu Dunia (nyata atau fiksi) terjadi saat jam dunia sampai,
   siap atau tidak siap pemainnya.

### Dunia tetap jalan saat kamu AFK
- **World tick**: tugas sampingan "waktu maju X; apa yang dilakukan tokoh lain di luar layar; apa yang
  terjadi di dunia?" Hasilnya masuk `world_events` dengan waktu dan `known_to`, tidak ke system prompt.
- Kejadian ditempel sementara saat relevan atau saat pemain bisa mengetahuinya (kabar, surat, kembali ke lokasi).
- Saat GPU diam, tick jalan otomatis (misalnya tiap 15-30 menit, diatur di kartu GM). Begitu kamu mengetik,
  tick dibatalkan. Saat kembali, muncul ringkasan "Selama kamu pergi: …".
- **Skala waktu default: 1 jam nyata = 1 jam cerita.** Bisa diganti di kartu GM (berhenti, atau skala lain).
- Biaya: GPU terpakai per tick (sekitar 1-2K token output). Konteks tidak membengkak karena kejadian disimpan
  di database dan ikut diringkas saat compaction.

---

## 6. Format RP terstruktur dan panjang balasan

Format dipilih di kartu GM: **prosa** (narasi saja) atau **game** (narasi + panel + pilihan). Prinsipnya:
**model hanya menulis narasi; status, dunia, dan pilihan dikerjakan kode atau tugas sampingan dan tidak
masuk riwayat.** Dengan begitu model tidak bisa menyalin blok lama, dan konteks tidak habis untuk blok yang
diulang tiap giliran.

### Panel status (dihitung kode)
- Field dari skema status + definisi statistik kartu Dunia (contoh WG: energi, lapar, hidrasi, mandi, wangi,
  saku, level bahasa, reputasi per kelompok, umur, tinggi; cerita lain bisa HP, mana, peluru, dll.).
- Model melaporkan perubahan lewat `status_update({field: delta atau nilai, "alasan": "..."})`; statistik
  dengan `rate_per_hour` turun/naik otomatis saat jam dunia maju.
- Setiap perubahan disimpan sebagai event yang menempel ke pesan (`status_events`). Status sekarang = putar
  ulang event di jalur aktif, jadi reroll, edit, dan cabang otomatis mengembalikan status.
- Tampil sebagai panel tetap di atas chat (atau sidebar kanan): tanggal, jam, lokasi, nomor giliran, bar
  statistik, perubahan ditandai +/− dengan alasan saat disorot. Ke model hanya dikirim status ringkas di blok
  sementara.

### Panel Dunia (dirakit kode)
- Tanggal/jam dari jam dunia; cuaca dari tabel iklim kartu Dunia + RNG yang di-seed dengan cerita + tanggal
  (hasilnya sama kalau diulang); berita dan gosip dari `world_events`. Yang baru ditandai, yang sudah
  ditampilkan tidak diulang. Panel bisa dilipat.
- **Tombol lompat waktu** (daftar durasi dari kartu GM, contoh 2 jam / 3 jam / 1 hari / 1 minggu / 1 bulan):
  kode memajukan jam, menghitung statistik, menjalankan world tick untuk periode itu, lalu model menulis
  narasi transisi singkat (apa yang kamu lakukan, apa yang terjadi).

### Pilihan (tugas sampingan)
- Dibuat setelah narasi selesai, dengan awal prompt yang sama (cache aman); disimpan di `meta` pesan, tidak
  masuk riwayat.
- Aturan dari kartu GM (default): 1-3 masalah per giliran, 3-5 pilihan per masalah; pertanyaan 1-2 kalimat
  panjang yang menjelaskan situasi dan ketegangannya dengan detail konkret; pilihan 1-2 kalimat panjang berisi
  tindakan dan niat/caranya, tanpa membocorkan hasil.
- Variasi: kode mengirim pilihan 3-5 giliran terakhir sebagai daftar "jangan ulangi"; pilihan yang terlalu
  mirip dibuang (cek kemiripan); tiap set wajib berisi kategori berbeda (sosial, fisik/aksi, berisiko, memakai
  barang/skill, memajukan agenda NPC); pilihan harus spesifik ke situasi; temperature tugas ini sedikit lebih
  tinggi dari narasi.
- Kode mengecek jumlah kalimat; yang tidak sesuai dibuat ulang.
- "Bebas" tidak jadi pilihan karena kolom ketik selalu ada. Frekuensi pilihan diatur di kartu GM (selalu /
  kadang-kadang / tidak pernah).
- UI: kartu selebar kolom; klik = kirim, ikon pensil = masukkan ke kolom ketik untuk diedit dulu.

### Panjang narasi
- Field kartu Gaya (generik): paragraf `[5, 10]`, kalimat per paragraf `[5, 10]`, gaya kalimat "panjang,
  deskripsi dan dialog tokoh dirangkai dalam satu kalimat", porsi dialog (misalnya 30-50%).
- **Variasi oleh kode:** tiap giliran kode mengacak target di dalam rentang dan menempelkannya ke blok
  sementara ("Giliran ini: 7 paragraf, 6-9 kalimat per paragraf").
- Checklist thinking: susun kerangka per paragraf dulu (aksi, dialog, reaksi NPC, detail dunia), baru tulis.
- **Dicek setelah selesai:** kode menghitung paragraf dan kalimat (dengan pengecualian kutipan dan singkatan).
  Kurang → otomatis "lanjutkan" dengan instruksi menambah paragraf. Lebih → dibiarkan, dicatat.
- Anti bertele-tele: tiap paragraf wajib memajukan sesuatu, tidak mengulang isi giliran sebelumnya; detektor
  pengulangan dan frasa terlarang tetap jalan.
- **Jangan bertindak untukmu:** narasi berhenti di titik kamu harus merespons dan tidak melanjutkan aksimu
  melebihi yang kamu tulis (aturan kartu GM + pemeriksa di penjaga format).
- Preset panjang pendek / sedang / panjang = preset rentang ini; "panjang" = 5-10 × 5-10.
- Biaya: ~1.000-4.000 token per balasan, `max_tokens` minimal ~6K + jatah thinking, ~30-100 detik per balasan
  di 40 tok/s (lebih cepat dengan MTP), 512K penuh setelah ~120-150 giliran.

---

## 7. Fakta dan anti-halusinasi

Berlaku untuk dunia yang ditandai berbasis dunia nyata. Untuk dunia fiksi, pemeriksaan yang sama dipakai untuk
konsistensi terhadap lore dan buku cerita.

1. **Fakta nyata vs fiksi.** Nama NPC karangan dan kejadian kecil boleh dikarang. Fakta dunia nyata yang
   spesifik (tanggal, satuan, senjata, pangkat, geografi, seragam, prosedur, harga) wajib akurat. Kalau tidak
   pasti: cari dulu. Jangan pernah mengarang angka, nama, atau tanggal nyata. Kalau tidak ketemu: narasi dibuat
   umum + catatan OOC kecil "belum terverifikasi".
2. **Checklist thinking** memuat pertanyaan "ada fakta nyata yang belum pasti?" Qwen3.8 dan Gemma 4 bisa
   memanggil tool di tengah thinking.
3. **Buku fakta di SQLite** (`facts`, FTS + vektor): klaim, sumber, tanggal dicek, keyakinan, status. Model
   memakai `fact_lookup` dulu sebelum search, dan `fact_save` setelah menemukan sesuatu. Fakta milik kartu
   Dunia, jadi dipakai ulang di semua cerita dengan dunia yang sama, ikut ekspor kartu Dunia dan ikut backup.
4. **Riset di Studio**: topik inti dunia diriset di awal, jadi saat RP jarang perlu search di tengah adegan.
5. **Pemeriksa fakta otomatis**: setelah jawaban, tugas sampingan memilah klaim "fakta nyata" vs "fiksi", lalu
   klaim yang tidak ada di buku fakta atau lore dicek. Mode per chat:
   - mati;
   - **latar belakang (default)**: jawaban tampil dulu, kalau salah muncul ⚠ + koreksi + sumber;
   - ketat: jawaban baru tampil setelah dicek (tambah ~10-60 detik).
6. **Sumber lebih andal**: `wiki_search` / `wiki_read` lewat API Wikipedia (bahasa dipilih otomatis atau dari
   kartu Dunia), tanpa key dan tanpa CAPTCHA. Web search Camoufox tetap ada; browsernya dibiarkan menyala di
   antara pencarian supaya cepat.
7. **Sumber ditampilkan** di panel catatan / OOC, tidak di dalam narasi. Chat biasa (bukan RP) tetap
   mencantumkan URL di jawaban.

Batasan: lapisan ini menekan halusinasi fakta nyata dengan kuat, tapi tidak menjamin 100%.

---

## 8. Tahap kerja

Setiap tahap selesai dengan tes lokal lulus, commit, dan push. Tes GPU di Molab dilakukan olehmu di
akhir tiap tahap (saya tidak bisa mengakses sandbox).

### Tahap 0 — Fondasi
- [x] Semua kode masuk ke sel notebook (lihat bagian 1); unduhan `qwen_chat_app.py` dan semua patch teks dihapus.
- [x] Semua patch lama dibawa ke kode, tidak ada yang hilang: Camoufox + browser stealth, selector Google
      yang diperbaiki, DuckDuckGo dibuang, sampler per model, kwargs Gemma + Qwen (`enable_thinking`,
      `reasoning_effort`, `preserve_thinking`), tombol Compact manual, `dedupe_parens`, aturan bahasa
      (dipindah jadi isi kartu Gaya default), lampiran (gambar, video, PDF, docx, xlsx, pptx, zip).
- [x] Preset model di sel Setelan: Dark-Gemistry Q8/Q6, Qwen3.8 27B heretic-ara Q8, 40B Build2, Huihui 27B
      (vLLM). Default 512K, temperature 1.0, thinking xhigh, MTP untuk Qwen, YaRN sampai 1M untuk Qwen,
      YaRN 512K eksperimental + peringatan untuk Gemma, KV fp8 saat YaRN di vLLM.
- [x] Dark-Gemistry 31B di vLLM 0.32.0 (`Gemma4ForConditionalGeneration` didukung) — kode siap, belum diuji di GPU:
      - Dua pilihan bobot: `hoborific/Gemma-4-Dark-Gemistry-31B-W8A16-FP8` (~33GB, quant komunitas) atau BF16
        asli `Nimbz/Gemma-4-Dark-Gemistry-31B` + `--quantization fp8` (unduh ~65GB).
      - `--tool-call-parser gemma4 --reasoning-parser gemma4`, kwargs `enable_thinking`, sampler card
        Dark-Gemistry (temp 1.0, top_k 0, top_p 0.95, min_p 0.05), maks 262K tanpa YaRN, KV fp8, prefix caching.
      - lm_head StyleTune ikut termuat (`tie_word_embeddings: false`, `lm_head.weight` di index). Dicek saat
        tes: bandingkan gaya jawaban dengan versi GGUF untuk prompt dan seed yang sama.
      - **MTP nyala** pakai drafter resmi `google/gemma-4-31B-it-assistant` (0.47B, BF16, tidak di-gate):
        `--speculative-config '{"model": "google/gemma-4-31B-it-assistant", "num_speculative_tokens": N}'`.
        Drafter dilatih untuk Gemma 4 31B asli, jadi percepatannya di Dark-Gemistry bisa lebih kecil; hasil
        jawaban tidak berubah. N dipilih dari tingkat penerimaan di metrik vLLM.
      - Belum terbukti: memori KV Gemma 4 di 262K pada vLLM.
- [x] (belum diuji di GPU) MTP Gemma di llama.cpp: preset Dark-Gemistry GGUF memakai GGUF drafter assistant (`--spec-type draft-mtp`
      + file drafter). Flag persisnya dicek di versi llama.cpp yang dikunci.
- [x] Cegah konteks meluap: perkirakan token pesan baru (karakter/3 + 1500 per gambar) sebelum melewati
      pengukuran token.
- [x] Kunci versi: llama.cpp per tag rilis, model HF per revisi commit, dependency Python.
- [x] Migrasi `user_version`; impor database lama (skema sekarang) ke skema baru.
- [x] Server OpenAI palsu + tes dasar (stream, tool call, tokenize).
- [x] **Bug:** `max_context()` dibaca ulang setiap Start / setiap giliran.
- [x] Header menampilkan model yang sedang jalan; pesan error tidak lagi menyebut "vLLM" untuk llama.cpp.
- [x] Hasil tool lama dipangkas dari prompt (aslinya tetap di database).
- [x] Metadata per pesan (model, quant, sampler, seed, ctx, YaRN).
- [x] Lihat prompt: prompt persis + jumlah token per bagian.
- [x] Pulih dari crash: jawaban parsial disimpan berkala (`status=partial`) dan bisa dilanjutkan.
- [x] Antrian pesan saat model masih menjawab.
- [x] `wiki_search` / `wiki_read` (API Wikipedia); browser Camoufox dibiarkan menyala di antara pencarian.
- [x] Sel backup: field token HF (tersembunyi, hanya di memori kernel; kalau kosong pakai env `HF_TOKEN`),
      repo private, jeda, "Backup sekarang", "Pulihkan terbaru"; hanya jalan kalau ada perubahan; snapshot
      via SQLite backup API; simpan N terakhir. Token tidak pernah ditulis ke database, disk, atau backup.

### Tahap 1 — UI baru + RP dasar
- [x] UI gaya ChatGPT: sidebar (cari, cerita → chat, status backup, Simpan/Muat), bar atas (model + quant +
      konteks, level thinking, indikator konteks, jam dunia, ikon Compact / Studio / Pengaturan), laci
      pengaturan dengan tab Chat | Cerita | Memory | Sampler | Backup.
- [x] Pesan: bubble kanan untukmu, jawaban model selebar kolom; tombol saat kursor di atas: salin, edit,
      jawab ulang, lanjutkan, hapus, ‹ 1/3 ›; tool tampil sebagai chip; titik compaction jadi garis pemisah
      yang bisa diklik.
- [x] Kolom ketik bentuk pil: lampiran, chip author's note, tombol kirim/stop bundar.
- [x] Responsif di layar sempit (sidebar jadi laci).
- [x] Ikon Lucide inline, renderer markdown sendiri + DOMPurify 3.2.4 disimpan di sel (bukan marked: span dialog dan avatar pembicara bergantung pada renderer sendiri), tema ikut dark/light marimo.
- [x] Tipografi RP: 16px, jarak baris 1.7, maks ~72 karakter; terjemahan dalam kurung setelah dialog bahasa
      target ditampilkan redup dan miring (aturannya dari kartu Gaya).
- [x] **Scroll:** berhenti menempel saat kamu menggulung ke atas (wheel/sentuh/keyboard), menempel lagi
      hanya di dasar atau lewat tombol; gulungan buatan widget tidak dihitung; `overscroll-behavior: contain`.
- [x] **Thinking:** kotak hanya mengikuti teks baru selama kamu belum menggulung di dalamnya; tombol
      "ikuti" dan "tampilkan penuh"; tidak lagi menutup otomatis (pengaturan: terbuka / tertutup /
      tertutup setelah selesai); durasi + token; thinking lama tetap bisa dibaca dan dicari walau sudah
      dibuang dari prompt.
- [x] Render bertahap: pesan ditambahkan, bukan digambar ulang; 150 pesan terakhir + "muat sebelumnya".
- [x] Pohon pesan: reroll + geser versi, edit, lanjutkan, hapus, cabang dari sini + pohon cabang.
- [x] Ganti nama chat.
- [x] Per chat: slider sampler (default dari card model, tombol reset, seed, max_tokens), author's note, panjang
      balasan, level thinking (dikunci saat chat dibuat).
- [x] OOC `((...))` / `/ooc`: dipisah dari cerita, tidak masuk ringkasan, tidak dibalas sebagai tokoh.
- [x] Slash command: `/ooc`, `/note`, `/reroll`, `/continue`, `/bab`, `/ingat <kata>`, `/impersonate`, `/studio`.
- [x] Penanda bab + daftar isi.
- [x] Pin pesan.
- [x] Cari di semua chat dari UI, loncat ke pesan.
- [x] Komponen UI format game: panel status tetap (bar statistik, +/− dengan alasan), panel Dunia yang bisa
      dilipat, kartu pilihan selebar kolom (klik kirim / pensil edit), tombol lompat waktu.

### Tahap 2 — Kartu dan Studio
- [x] Enam jenis kartu + skema status, semua sebagai data; editor skema; form yang dibangkitkan dari skema.
- [x] Perpustakaan kartu per jenis, avatar, versi.
- [x] Kartu Dunia dengan lore (`lore_entries`), garis waktu (`timeline`), definisi statistik, tanda berbasis
      dunia nyata.
- [x] Perakit prompt otomatis dari kartu (bagian 3); kolom system prompt manual pindah ke pengaturan lanjutan.
- [x] Tautan cerita/chat ↔ kartu; kartu inti beku, detail ditempel saat tokoh muncul; `card_read`.
- [x] Impor/ekspor `qcard` (kartu Dunia membawa lore, garis waktu, buku fakta); importer SillyTavern V2/V3
      (JSON + PNG) via mapping.
- [x] Studio (semua fitur di bagian 4), termasuk riset ke buku fakta dan cek anakronisme.
- [x] `/studio` dan `((ubah: ...))` di tengah RP, berlaku di epoch berikutnya atau lewat "terapkan sekarang".
- [x] Pilih pesan pembuka saat chat baru dibuat.
- [x] Lore terpicu kata kunci dari 2 pesan terakhir.

### Tahap 3 — Memory, buku fakta, compaction
- [x] Buku cerita (canon) per cerita + snapshot beku + perubahan sementara. Batas ukuran supaya prompt tetap
      ramping: profil user + memory lingkup user ~2K token, buku cerita ~12K token, kartu inti ~1-1.5K per tokoh.
- [x] Compaction tahap 1 yang sudah ada tetap dipakai: di 90% konteks, thinking dan lampiran giliran lama
      dibuang dulu; kalau sudah di bawah 60%, berhenti tanpa meringkas. 3 giliran user terakhir selalu utuh.
- [x] Status tokoh (skema `status.v1`), diperbarui model lewat tool, ditempel sementara.
- [x] Daftar "jangan pernah lupa".
- [x] Memory berlingkup (user / card / story / chat), `memory_update`, dedup yang mengembalikan kandidat,
      catatan memory + undo.
- [x] Buku fakta: tabel `facts` + FTS, `fact_lookup`, `fact_save`, fakta relevan ditempel sementara.
- [x] 10 memory teratas sementara (FTS dulu; hybrid di tahap 7): stopword ID/DE/EN, minimal 2 kata cocok,
      maksimal 500 karakter per memory, lewati yang sudah ada di snapshot, entri ringkasan tidak ikut.
- [x] Compaction: simpan memory dulu → ringkasan per potongan ~100K token (bab jadi batas potongan) →
      cek nama yang hilang → kronik bertingkat.
      - Budget per potongan `min(32768, ctx/16)`: 512K dan 1M → 32K, 262K → 16K. `max_tokens` = budget +
        jatah thinking, karena thinking tetap nyala supaya kwargs sama.
      - Kronik maksimal ~25% konteks (512K → ~128K). Kalau lewat, potongan paling lama dipadatkan jadi era.
      - Request ringkasan memakai `tools` + kwargs yang sama dan `tool_choice: "none"`.
      - Ringkasan kosong = error yang tampil.
- [x] Format ringkasan: dibuka `## Inti` (maksimal ~200 kata), lalu tujuan dan preferensi, tokoh dan status,
      kronologi per rentang `#` (dengan jam dunia), fakta/angka/nama, kutipan penting (dialog disalin persis),
      urusan belum selesai. Hanya bagian Inti yang masuk memory; ringkasan lengkap tetap di `summaries`.
- [x] Pesan yang di-pin disalin persis ke "momen tersemat" saat masuk wilayah ringkasan.
- [x] Lanjutkan di chat baru (cerita yang sama, kronik + 2-3 giliran terakhir).
- [x] Baca lintas chat: `history_read(chat_id, ...)`, `summary_read(chat_id)`.
- [x] Hapus chat membersihkan memory lingkup chat, snapshot, dan salinan ringkasan.

### Tahap 4 — Realisme dan dunia yang hidup
- [x] Skema `gm.v1` dan `style.v1` lengkap dengan aturan realisme, frasa terlarang, dan checklist thinking.
- [x] Jam dunia + `world_advance`.
- [x] Dadu: `roll(kejadian, peluang)`, RNG kode, hasil tampil di chat, `dice_log`.
- [x] Agenda NPC (tujuan, rencana, rutinitas) + update rencana lewat tool.
- [x] Batas pengetahuan: `known_to` di kejadian dan rahasia; hanya yang diketahui tokoh yang ditempel untuknya.
- [x] Statistik `number` + `rate_per_hour` dihitung kode setiap jam dunia maju.
- [x] Garis waktu dipicu jam dunia.
- [x] World tick saat GPU diam + batal saat kamu mengetik + ringkasan "Selama kamu pergi"; skala default
      1 jam nyata = 1 jam cerita, diatur di kartu GM.
- [x] Format RP terstruktur (bagian 6), pilihan format prosa / game di kartu GM:
      - panel status dihitung kode + `status_update` + `status_events` yang mengikuti pohon pesan;
      - panel Dunia: jam, cuaca dari tabel iklim + RNG ber-seed, berita/gosip dari `world_events`;
      - lompat waktu: jam maju → statistik → world tick → narasi transisi;
      - pilihan sebagai tugas sampingan: jumlah masalah/pilihan, 1-2 kalimat panjang, daftar "jangan ulangi",
        cek kemiripan, kategori wajib, cek jumlah kalimat, frekuensi dari kartu GM.

### Tahap 5 — Kualitas, fakta, bahasa
- [x] Deteksi pengulangan (n-gram di beberapa balasan terakhir) → author's note sementara "hindari frasa X".
- [x] Deteksi frasa terlarang dari kartu Gaya.
- [x] Panjang narasi: target acak dalam rentang kartu Gaya tiap giliran, hitung paragraf + kalimat setelah
      selesai, kurang → lanjutkan otomatis; preset pendek / sedang / panjang (panjang = 5-10 × 5-10); `max_tokens`
      default mengikuti preset (panjang ≥ ~6K + jatah thinking).
- [x] Pemeriksa "jangan bertindak untukmu": tandai narasi yang melanjutkan aksi atau ucapan pemain melebihi
      yang ditulis, tawarkan reroll.
- [x] Penjaga format: narasi pindah bahasa, terjemahan dobel, dialog bahasa target terpecah → perbaiki
      otomatis (yang aman) atau tawarkan reroll.
- [x] Pemeriksa fakta otomatis dengan mode mati / latar belakang (default) / ketat; ⚠ + koreksi + sumber.
- [x] Mode belajar bahasa (bahasa target dari kartu Gaya): terjemahan tersembunyi sampai disorot, klik
      kalimat untuk tata bahasa + kosakata (tugas sampingan dengan awal prompt yang sama), daftar kosakata,
      flashcard dengan jadwal ulang.

### Tahap 6 — Ganti model, group chat, ekspor
- [x] Ganti model dari widget: daftar preset, Start/Stop, status READY, reset konteks + sampler. Peringatan:
      ganti model berarti seluruh konteks diproses ulang (bisa beberapa menit di 400K token).
- [x] Group chat: banyak kartu tokoh.
      - **Default: mode narator GM.** Satu balasan bisa berisi beberapa tokoh; model (sebagai GM) memutuskan
        siapa yang bereaksi berdasarkan agenda, posisi, dan batas pengetahuan tiap tokoh. Satu kali generate
        per giliran, cache tetap aman.
      - Paksa pembicara: klik avatar atau tulis `@nama`, berlaku untuk giliran itu saja.
      - Mode opsional "satu tokoh per balasan": model memilih pembicara berikutnya, tiap tokoh generate sendiri
        (lebih lambat karena beberapa kali generate per giliran).
      - Avatar dan nama tokoh ditampilkan per bagian balasan.
- [x] Ekspor cerita ke Markdown / HTML / EPUB tanpa OOC dan thinking, dengan bab.

### Tahap 7 — Embedding dan uji ingatan
- [x] Embedder **Qwen3-Embedding-0.6B** (keputusan; 4B tetap bisa dipilih di Setelan) lewat `llama-server --embedding --pooling last` di port +3.
      Binary llama.cpp dipasang otomatis juga di mode vLLM; `--gpu-memory-utilization` vLLM turun dari 0.94 ke
      0.92 saat embedder aktif; query memakai awalan instruksi sesuai card Qwen3-Embedding.
- [x] Vektor float16 di tabel SQLite, pencarian numpy, gabung dengan BM25 lewat RRF (k=60); fallback FTS.
- [x] Yang di-embed: memory, buku cerita, lore, buku fakta, kartu, ringkasan, kejadian dunia, potongan pesan
      (~400 token, overlap 80). Embed ulang otomatis setelah Muat.
- [x] Tombol uji ingatan: pertanyaan otomatis tentang detail awal cerita, dinilai terhadap arsip mentah.
- [x] Compaction otomatis saat diam, mulai di 75% (giliran chat sendiri memadatkan di 90%), dengan progres token
      dan batal bersih saat kamu mengirim pesan.

### Tahap 8 — Kontinuitas tokoh dan cerita
Celah yang ditemukan setelah v2 jalan, diurutkan dari dampak terbesar. "Dicek di kode" = sudah dipastikan
dengan membaca kodenya.

**Cabang dan chat**
- [x] Memory dan buku cerita ikut cabang (dicek di kode). Tabel `memories` tidak menyimpan `message_id`, dan
      `canon_set` juga tidak; status dan kejadian dunia sudah ikut cabang. Setelah reroll, swipe, atau edit, fakta
      dari cabang yang dibuang masih terbaca. Perbaikan: simpan posisi cabang di setiap memory dan perubahan buku
      cerita, saring menurut jalur aktif seperti kejadian dunia.
- [x] Dua chat dari cerita yang sama tidak saling mencemari. Buku cerita dan memory `story` disimpan per cerita;
      dua jalan alternatif di dua chat membaca fakta satu sama lain.

**Ingatan per tokoh**
- [x] Buku cerita tetap satu: kebenaran objektif cerita, hanya narator yang tahu semuanya.
- [x] Setiap tokoh punya ingatan sendiri, termasuk tokohmu. Isinya apa yang ia tahu atau yakini. Tiap catatan:
      - jenis: fakta, rahasia, pendapat, perasaan ke seseorang, janji, salah paham;
      - sumber: lihat sendiri, diberi tahu oleh siapa, gosip;
      - benar/keliru dibanding buku cerita (tokoh bisa percaya hal yang salah, dibohongi, gosip melenceng);
      - jam dunia dan posisi di cabang;
      - bobot penting.
- [x] Cara pengetahuan masuk:
      - menyaksikan: kejadian di adegan otomatis masuk ke ingatan semua tokoh yang hadir (sekarang model harus
        ingat menulis `known_to` sendiri);
      - diberi tahu: model mencatat "A memberi tahu B soal X", termasuk kalau isinya bohong;
      - gosip: saat dunia berjalan, kabar menyebar antar NPC di tempat yang sama dan `known_to` ikut bertambah;
      - compaction: saat bagian lama diringkas, siapa-tahu-apa ikut diambil (sekarang ringkasan hanya sudut
        pandang narator).
- [x] Kehadiran tokoh ditentukan dari lokasi yang sama di status (dicek di kode). Sekarang `present_characters`
      hanya memasukkan tokoh pertama plus tokoh yang namanya disebut di pesanmu atau balasan terakhir; NPC yang
      hadir tapi tidak disebut kehilangan status dan pengetahuannya di giliran itu.
- [x] Tiap giliran, tokoh yang hadir mendapat ingatan yang paling relevan (kemiripan isi + bobot penting), bukan
      5 kejadian terakhir (dicek di kode). Narator diberi aturan: tokoh hanya bertindak berdasarkan isi kepalanya.
- [x] Pengetahuan tokohmu dicatat terpisah dari pengetahuanmu sebagai pemain, supaya tokohmu tidak "tahu"
      rahasia yang tidak pernah ia pelajari di cerita.
- [x] Memory tidak bocor ke NPC: memory punya pemilik dan daftar siapa yang tahu.
- [x] Lore rahasia punya daftar siapa yang tahu, supaya tidak terbaca semua NPC begitu kata kuncinya muncul.
- [x] Memory `card` (ikut ke semua cerita) tetap ada, hanya untuk hal yang benar lintas cerita.
- [x] UI: di kartu tokoh, dalam cerita, tab Ingatan untuk melihat, mengedit, dan menghapus, dengan sumber dan
      tanda "keliru".
- [x] Usulan perubahan kartu: setiap epoch atau compaction, model mengusulkan perubahan kartu (hubungan yang
      berubah, sifat yang bergeser); kamu yang menyetujui.

**Keadaan dunia dan tokoh**
- [x] Pemeriksa keadaan setelah tiap giliran, di latar seperti cek fakta (dicek di kode: waktu hanya maju kalau
      model memanggil `world_advance`, status hanya berubah kalau model memanggil `status_update`). Ia membaca
      narasi lalu mengisi yang terlupa: waktu berlalu, makan, luka, barang berpindah tangan; ditambah perkiraan
      waktu minimum per giliran dari panjang adegan.
- [x] Waktu berlaku juga untuk NPC: luka sembuh setelah sekian jam, mood mereda, jadwal rutin tokoh menentukan di
      mana ia berada menurut jam dunia. Sekarang laju per jam hanya untuk statistik pemain.
- [x] Keadaan tokoh yang eksplisit: hidup, mati, pergi, ditahan.
- [x] Daftar lokasi dengan waktu tempuh di kartu Dunia; jam dunia maju sesuai perjalanan.
- [x] Riwayat hubungan antar tokoh: skor plus alasan setiap perubahan, ditampilkan di panel. Sekarang sikap cuma
      teks bebas.
- [x] Bobot penting untuk memory, supaya di cerita 1 juta token detail remeh tidak menyingkirkan fakta penting
      saat pemanggilan 10 teratas.

**Cek kontinuitas**
- [x] Tugas sampingan seperti cek fakta, dengan mode ketat yang menulis ulang balasan. Menangkap:
      - NPC yang tahu hal yang tidak ada di ingatannya / `known_to`-nya;
      - tokoh yang muncul padahal sedang di lokasi lain;
      - tokoh yang sudah mati tapi bicara;
      - narasi yang tidak mengikuti hasil dadu.
- [x] Pengecekan suara NPC di latar: gaya bicara dibandingkan dengan contoh ucapan di kartunya; ditandai kalau
      melenceng.

**Panel dan dadu**
- [x] Panel "Tokoh lain" hanya menampilkan yang bisa diamati tokohmu (lokasi, raut wajah) (dicek di kode: sekarang
      menampilkan semua status NPC termasuk rencana, sikap, dan apa yang mereka tahu). Tampilan lengkap di balik
      tombol mode GM.
- [x] Dadu berbasis skill (dicek di kode: peluang sekarang ditentukan model sendiri). Kartu persona dan tokoh diberi
      skill dan atribut; peluang dihitung kode dari skill, tingkat kesulitan, dan pengubah seperti luka atau lelah.

**Benang cerita**
- [x] Daftar benang cerita di buku cerita: janji, misteri, petunjuk, utang, dendam. Tiap benang punya status
      terbuka/selesai dan tenggat di jam dunia; GM diingatkan kalau ada benang yang lama atau jatuh tempo. Sekarang
      "Alur yang direncanakan" di skenario cuma teks.
- [x] Janji temu ("ketemu jam 7 di Odeonsplatz") dicatat sebagai benang bertenggat; saat dunia berjalan, akibatnya
      ikut terjadi (NPC menunggu, kesal, pergi).

**Selesai (Tahap 8.1-8.8).** Catatan pelaksanaan: ingatan per tokoh disimpan di tabel `knowledge` (bukan memory dengan daftar pemilik) dan tabnya ada di Cerita, bukan di kartu; pengecekan suara NPC jadi bagian cek kontinuitas; luka sembuh dan suasana hati mereda lewat world tick, bukan timer pasti.

**Urutan kerja:** cabang untuk memory/buku cerita → ingatan per tokoh + kehadiran dari lokasi → pemeriksa keadaan
→ panel → cek kontinuitas → benang cerita → dadu berbasis skill → sisanya.

### Review kedua — perbaikan celah (selesai, belum dites di GPU)

Lima pemeriksa (data, engine, konkurensi, UI, kualitas RP). Yang berupa bug diperbaiki; yang berupa fitur baru
dicatat di bawah sebagai usulan.

- [x] Data: id pesan/chat tidak pernah dipakai ulang; hapus pesan/chat ikut membersihkan pengetahuan tokoh, benang,
      hubungan, perubahan buku cerita, memory, dan vektornya; "lanjut di chat baru" menyalin keadaan sehingga tidak
      bergantung pada chat lama; catatan "menunggu epoch" dan lupa/ubah memory mengikuti cabang; edit manual di UI
      berlaku untuk seluruh chat (tidak hilang saat reroll); Lanjutkan pada balasan lama ikut membawa efek gilirannya.
- [x] Engine: pesan OOC tidak lagi diperlakukan sebagai giliran cerita; group satu-tokoh memberi instruksi pembicara
      di setiap putaran, 1-3 paragraf, dan pemeriksaan per bagian tokoh; tulis ulang mode ketat berhenti setelah
      menulis ulang dan memakai hasil dadu yang sama; satu penerjemah nama untuk semua tool ("Lotte", "pemain", nama
      persona); lokasi awal skenario masuk ke status; benang yang sama tidak dibuka dua kali; kehadiran menurut tempat
      (bukan potongan kata); tugas sampingan memakai setelan thinking yang sama dengan chat (prefix sama, cache kena);
      compaction menyisakan ±25% konteks sebagai giliran utuh dan epoch baru tetap dibuat kalau gagal di tengah.
- [x] Konkurensi: loop diam tidak bisa kehilangan sinyal batal atau berjalan saat Load; hapus chat menunggu tugas
      latar; compaction diam tanpa kemajuan menunggu 10 menit; waktu AFK tidak dimajukan dua kali.
- [x] UI: perintah tidak hilang saat kernel sibuk (nomor urut + ack); dialog berisi tautan tidak bisa menyuntik
      atribut; pilihan embedder menampilkan yang berjalan dan minta konfirmasi sebelum ganti; tab Cerita ikut cabang
      aktif; teks yang sedang diketik tidak tertimpa; avatar per kartu; tombol Mode GM selalu ada; daftar bab urut.
- [x] Kualitas RP: aturan yang bertentangan dirapikan (Persona boleh mengizinkan, tokoh tahu isi kartunya sendiri,
      penanda rahasia, cara roll); target panjang kalah dari titik berhenti; pilihan ditulis sebagai "Aku …" dan hanya
      di balasan terakhir; frasa berulang dihindari bergulir (kecuali contoh ucapan kartu); Studio melihat semua field.

**Fitur dari usulan review kedua (selesai, belum dites di GPU):**
- [x] Cek pembuka berulang: lima kata pertama balasan dibandingkan dengan empat giliran sebelumnya (tiga kata awal
      sama, tiga kata isi sama, dua kata awal sama dengan dua giliran terakhir, atau kata pertama sama dengan empat
      giliran terakhir). Balasannya diberi tanda, dan tiga giliran berikutnya diminta memulai dengan cara lain.
- [x] Aturan Gaya tambahan tidak ditulis ke kartu: form Gaya punya tombol "Tambah saran aturan" yang memasukkan
      empat saran ke kolom Aturan tambahan; kamu ubah atau hapus dulu, lalu Simpan sendiri.
- [x] Default panjang 4-7 × 4-7 kalimat dan AFK mati (skala 0). Kartu "Gaya RP default" dan "GM membumi" yang masih
      memakai nilai lama ikut pindah sekali (versi lama tetap bisa dipulihkan); nilai yang sudah kamu ubah tidak disentuh.
- [x] Thinking live tertutup di chat cerita; sekali kamu buka, balasan berikutnya ikut terbuka. Beberapa panggilan
      tool dalam satu balasan dilipat jadi satu baris ("3 alat …").
- [x] Hapus ingatan tokoh hanya berlaku di cabang aktif (sejak pesan pemain terakhir, jadi reroll balasan tidak
      memunculkannya lagi) dan bisa dipulihkan dari daftar "Dilupakan di cabang ini". Laci menyimpan teks yang sedang
      diketik saat digambar ulang; selama kursor di kolom, gambar ulang menunggu sampai fokus pindah.

### Review ketiga — RP yang buyar dan tidak natural (selesai, belum dites di GPU)

- [x] Catatan sistem tiap giliran jadi latar, bukan daftar: baris pembuka "acuan konsistensi, bukan daftar yang harus
      disebut"; benang cerita hanya yang mendesak atau terkait adegan (+jumlah sisanya); perasaan tanpa angka, alasan
      hanya kalau baru; detail kartu penuh saat tokoh masuk adegan, selama ia tetap di adegan hanya ketakutan, relasi,
      dan pengetahuannya. Catatan ditaruh di awal pesan, tulisan pemain paling akhir ([Pesan pemain]).
- [x] Status basi: mood dan rencana yang dicatat lama (2 dan 6 jam waktu dunia) diberi umur "bisa sudah berubah";
      pemeriksa keadaan memperbarui mood/rencana yang berubah atau mereda.
- [x] Panjang: target berupa jumlah kalimat total; ucapan tokoh boleh jadi paragraf pendek; instruksi kerangka per
      paragraf dibuang. Tambal paragraf hanya untuk balasan di bawah separuh target dan tidak berakhir dengan pertanyaan
      atau ucapan tokoh (titik serah).
- [x] Dunia di luar layar bergerak di latar setiap 4 jam waktu dunia (GM: "Dunia di luar layar bergerak tiap", 0 = mati);
      tokoh di adegan pemain tidak diubah; pesan baru menghentikannya dan ia diulang nanti. Lompat waktu dan AFK
      menghitung rentang yang sama, jadi tidak dobel.
- [x] Kejadian dunia dan garis waktu baru dianggap diketahui pemain kalau balasan menyebutnya (atau setelah 3 kali
      ditawarkan); sebelumnya langsung hilang walau tidak diceritakan.
- [x] Narator fokus bercerita: kalau pemeriksa keadaan aktif, prompt epoch baru menyerahkan pengetahuan tokoh,
      hubungan, dan benang cerita ke pemeriksa. Chat lama ikut setelah epoch berikutnya (compaction/Terapkan sekarang).
- [x] Cache: pemeriksa keadaan, world tick, dan flush compaction mengirim daftar tool lengkap chat (yang boleh dipakai
      dibatasi di sisi engine), jadi prefix prompt sama dengan giliran dan riwayat tidak diproses ulang.

### Pamor dan momen kenalan (selesai, belum dites di GPU)

- [x] Field Pamor (bintang / terkenal / dikenal di lingkungannya / biasa) dan "Dikenal karena" di kartu Tokoh dan Persona.
- [x] Pemeran besar (lebih dari 12 tokoh): hanya bintang dan terkenal yang kartu intinya di system prompt; sisanya satu
      baris di "Tokoh lain", dan kartu intinya ikut catatan sistem saat tokoh itu muncul atau disebut.
- [x] "Dikenal umum": nama, peran, dan reputasi tokoh bintang/terkenal (dan tokoh pemain kalau ia terkenal) diketahui
      semua orang walau belum kenalan; detail pribadi dan rahasia tidak.
- [x] Momen kenalan: tokoh di adegan yang belum punya ingatan "kenalan" atau ingatan yang menyebut nama pemain diberi
      tanda "belum tercatat kenal" (tidak tahu nama pemain kecuali diperkenalkan; kartu/cerita yang menyatakan sudah
      kenal tetap berlaku). Pemeriksa keadaan mencatat pertemuan pertama (kind "kenalan": tahu nama atau belum, kesan
      pertama, cara bertemu) dan relasi awal. Per chat dan per cabang.
- [x] Usulkan pamor: model membaca kartu tokoh cerita per 10 kartu dan mengusulkan pamor + "dikenal karena"; tabel bisa
      diubah lalu Simpan semua (versi kartu baru, bisa dipulihkan). Batas saran bintang 5, terkenal 10 (ditandai kalau lewat).
- [x] Tab Cerita: "Top tokoh (pamor)" dan "Atur semua". World tick mendahulukan agenda tokoh paling dikenal dan
      menjadikan mereka bahan gosip.

---

## 9. Tes

- Tes unit dengan server OpenAI palsu: stream, tool call, crash di tengah jawaban, antrian.
- **Tes stabilitas prefix:** awal prompt identik antar giliran dalam satu epoch, termasuk setelah tugas
  sampingan (world tick, pemeriksa fakta, impersonate).
- Tes compaction: potongan, budget, ringkasan kosong, pin, bab, cek nama.
- Tes migrasi: database dari versi sekarang dimuat dan dipakai.
- Tes kartu: skema → form → prompt untuk keenam jenis, field tidak dikenal tetap ada, impor V2/V3, ekspor
  kartu Dunia membawa lore/garis waktu/fakta.
- Tes dunia: jam maju → statistik dihitung, garis waktu terpicu, `known_to` dihormati, dadu memakai RNG.
- Tes fakta: `fact_lookup` sebelum search, `fact_save` setelah search, mode pemeriksa fakta.
- Tes format game: status diputar ulang dengan benar setelah reroll / edit / cabang; lompat waktu menghitung
  statistik dan memicu world tick; cuaca sama untuk cerita + tanggal yang sama; pilihan yang mirip dibuang;
  penghitung paragraf/kalimat (termasuk kutipan dan singkatan); narasi kurang panjang memicu lanjutkan.
- Tes riwayat: blok status, dunia, dan pilihan tidak pernah masuk riwayat prompt.
- Tes generik: cerita contoh non-WW1 (misalnya fantasi) jalan tanpa perubahan kode.
- UI: `tests/ui/harness.html` dengan model palsu, screenshot desktop + mobile di browser bawaan.
- Smoke test GPU di Molab tiap akhir tahap (olehmu), dengan daftar langkah yang saya siapkan.

---

## 10. Risiko

| risiko | penanganan |
|---|---|
| Ringkasan per potongan lambat (32K × 4 potongan: ~25-55 menit di 512K) | compaction saat diam, progress di UI, bisa dibatalkan |
| Ganti model / edit pesan lama / "terapkan sekarang" membuat konteks diproses ulang | peringatan di UI sebelum aksi |
| Balasan panjang (5-10 × 5-10) makan waktu dan konteks: ~30-100 detik, 512K penuh setelah ~120-150 giliran | MTP, compaction saat diam, panel/pilihan tidak masuk riwayat |
| Balasan panjang cenderung bertele-tele atau bertindak untuk pemain | aturan kartu GM, detektor pengulangan/frasa, pemeriksa "jangan bertindak untukmu" |
| World tick, pilihan, dan pemeriksa fakta memakai GPU | hanya saat diam / latar belakang, dibatalkan saat kamu mengetik |
| Search kena CAPTCHA | Wikipedia API dulu, Camoufox sebagai cadangan, buku fakta sebagai cache |
| VRAM tidak cukup untuk LLM + embedder | vLLM turun ke 0.92 saat embedder aktif; embedder 0.6B hanya ~1GB |
| Template chat model berbeda (Gemma vs Qwen) membaca kwargs berbeda | kwargs per preset, dites lewat "Lihat prompt" |
| Skala pekerjaan besar | tahap kecil, masing-masing bisa dipakai sendiri |

---

## 11. Di luar rencana ini

- Memasukkan 40B Build2 ke notebook benchmark (`rp_ab_test_molab.py`, repo melebsdbs) dengan thinking nyala.
- Preset gembrain-31b-heretic: diusulkan, belum diminta.
- Varian Dark-Gemistry (@base / @vendor / @vendor-prompt) melawan Qwen abliterated di benchmark: diusulkan, belum diminta.
- Suara untuk dialog (TTS): diusulkan, tidak ikut kamu pilih.
- Membuat gambar: dibuang atas permintaanmu.

## 12. Keputusan

- Group chat: default mode narator GM (model memilih siapa yang bereaksi), bisa dipaksa lewat avatar / `@nama`.
- Embedder: Qwen3-Embedding-0.6B.
- Tidak ada keputusan yang masih terbuka.

### Compaction, bahasa Inggris, dan level bahasa target (selesai, belum dites di GPU)

- [x] Compaction memakai ukuran prompt giliran berikutnya yang sebenarnya (total server ikut menghitung thinking yang
      dibuang prompt berikutnya). Jalan di 80%, atau lebih awal kalau prompt + ruang jawaban (thinking + teks) lewat
      95% konteks. Chat grup cukup menyisakan 1 pesan pemain utuh. Kalau tidak bisa jalan, ada pemberitahuan alasannya.
- [x] Narasi bahasa Inggris dipaksa: bahasa narasi disebut tiap giliran; balasan yang jelas berbahasa lain ditulis ulang
      sekali. Ringkasan, catatan pemeriksa, dan kejadian dunia ikut bahasa narasi. Kartu Gaya default pindah ke English
      dengan terjemahan bahasa Inggris (sekali, hanya kalau nilainya masih default lama).
- [x] Level bahasa target tokoh pemain: baris skill di Persona (misalnya "Bahasa Jerman, 55") + poin dari bermain
      (+1 menulis bahasa itu, +2/+0,5 roll berhasil/gagal, +3 per minggu waktu dunia). Level A1-C1 menentukan panjang dan
      kerumitan ucapan tokoh lain; SEMUA kalimat selalu diterjemahkan. Ucapan terlalu pendek atau tanpa terjemahan
      ditandai dan 3 giliran berikutnya diingatkan. Dadu memakai level yang sudah naik; naik level diumumkan.
- [x] "Lihat arti" dalam bahasa Inggris.
- [x] Tampilan aplikasi dalam bahasa Inggris: tombol, tab, form kartu (label skema), toast, status, pemberitahuan, kontrol
      notebook. Nilai data tetap (fakta, bintang, "2 jam", dll.) dan ditampilkan dengan label Inggris. Perintah /chapter,
      /remember, /check ditambahkan di samping /bab, /ingat, /cek. Instruksi ke model tetap bahasa Indonesia.

### Balasan rusak dan rollback (selesai, belum dites di GPU)

- [x] Teks pemanggilan alat yang bocor (`<|"|>`, `nama:alat{…}`, JSON hasil alat) dibuang dari balasan kalau narasinya
      utuh; kalau tidak ada narasi yang tersisa, balasan dianggap rusak.
- [x] Pengulangan tanpa henti (kata atau pola yang sama ≥12 kali berturut-turut, angka diabaikan) dihentikan saat
      sedang ditulis.
- [x] Rollback: balasan rusak jadi cabang samping (efek alatnya ikut hilang dari cabang aktif), lalu ditulis ulang
      sekali dengan suhu ≤0,7 dan frequency_penalty 0,4. Rusak lagi: berhenti dengan pesan error dan tombol Retry.
- [x] Batas alat: 10 per putaran, 20 per giliran; lebih dari itu tidak dijalankan dan giliran di-rollback.
- [x] Balasan dobel: narasi lengkap + alat pencatat saja = giliran selesai; narasi yang hampir sama di putaran
      berikutnya menggantikan salinan lama.
- [x] Tulis ulang bahasa berhenti setelah 2 kali gagal berturut-turut (cukup tanda).
- [x] Pemanggilan alat yang Gemma tulis sebagai teks dalam formatnya sendiri (`[awalan:]nama{kunci:nilai}` dengan `<|"|>`)
      di-parse dan dijalankan seperti pemanggilan normal (hanya alat yang tersedia, argumen asing dibuang); gema hasil
      alat (`value:…`) dibuang tanpa dijalankan. Suhu Gemma tetap sesuai preset (batas 0,85 dibatalkan).

### Bahasa natural, terjemahan hover, dan instruksi model berbahasa Inggris (selesai, belum dites di GPU)

- [x] Semua instruksi ke model dalam bahasa Inggris (aturan RP, catatan tiap giliran, pemeriksa, ringkasan, Studio,
      hasil alat). Parser membaca bentuk lama dan baru (catatan, ringkasan "## Inti"/"## Core", baris pending, penanda
      pemeriksa), jadi data dan prompt beku lama tetap jalan.
- [x] Blok "Language and voice" di paling atas prompt cerita: narasi bahasa novel dalam bahasa narasi, dialog bahasa
      lisan/jalanan sesuai hubungan tokoh, terjemahan lisan yang natural, Jerman lisan (doch, mal, halt), larangan tanda
      tulisan AI. Mengalahkan instruksi kartu yang bertentangan; instruksi itu ditampilkan sebagai peringatan di tab
      Story (tidak diubah).
- [x] Pemeriksa tanda tulisan AI di narasi Inggris (kata dan frasa usang, "not X but Y", em dash, rentetan fragmen,
      daftar tiga, panjang kalimat seragam): balasan diberi tanda dan 3 giliran berikutnya diingatkan. Daftar diadaptasi
      dari avoid-ai-writing, humanizer, stop-slop, antislop (semua MIT).
- [x] Terjemahan Jerman → Inggris tampil saat hover/tap (bisa dimatikan). Versi Indonesia per paragraf (narasi bahasa
      novel, dialog bahasa jalanan, register per tokoh) dibuat di latar untuk balasan terbaru, atau saat paragraf
      ditunjuk / tombol terjemahan ditekan; yang masih kaku ditulis ulang sekali. Field Style "Indonesian translation
      style". Pengaturan: di latar / saat diminta / mati.
- [x] "Word order": potongan kalimat berwarna menurut fungsi, terjemahan harfiah, dan urutannya dalam bahasa Inggris
      dan Indonesia natural; disimpan per kalimat.

### Speech-to-text lokal dengan Whisper (selesai, belum dites di GPU)

- [x] Sel `04b_stt.py` (`STT`): faster-whisper 1.2.1 + ctranslate2 4.8.5 dipasang hanya saat diminta (perintah
      `stt_install`), ke Python kernel dengan cara yang sama seperti `PIP_PINS`; venv vLLM tidak disentuh. Pin
      huggingface_hub aplikasi ikut di perintah pip supaya tidak bergeser. Di mesin GPU yang belum punya
      `libcublas.so.12`, `nvidia-cublas-cu12` 12.9.1.4 ikut dipasang dan dimuat lewat path lengkap (CTranslate2 membukanya
      saat jalan; wheel-nya tanpa cuDNN). Notebook tetap jalan tanpa paket ini (import baru terjadi saat dimuat).
- [x] Model default `small` multibahasa (revisi HF dikunci), diunduh oleh faster-whisper sendiri ke `~/models/whisper`.
      `QCHAT_STT_MODEL` mengganti model, `QCHAT_STT_DEVICE=cpu|cuda` memaksa perangkat.
- [x] Aturan VRAM: CUDA float16 hanya kalau `min(VRAM bebas, 6% kartu)` ≥ kebutuhan model (small 1,3 GB) + cadangan
      2 GB. 6% = bagian yang tidak diambil vLLM (`--gpu-memory-utilization` 0,94), jadi vLLM yang dinyalakan belakangan
      tetap muat. Selain itu CPU int8. GPU yang gagal saat pemanasan (1 detik hening) jatuh ke CPU; alasannya ada di
      `note`.
- [x] Perintah `stt(b64, mime, lang, purpose, ref)`: rekaman webm/opus/ogg/wav/mp4 di-decode dari memori (PyAV bawaan
      faster-whisper), petunjuk bahasa de/en/id, VAD nyala, beam 2 di GPU / 1 di CPU, suhu 0. Jalan di thread, satu
      transkripsi sekaligus, batas 25 MB. Jawaban aux `stt` `{text, lang, purpose, ref}`; error jadi toast. Kalau paket
      sudah terpasang tapi model belum dimuat di kernel ini, perintah pertama memuatnya (tidak pernah memasang sendiri).
- [x] Info server (`server`) mendapat `stt: {state, device, model, error, note}`; state missing / installing / ready /
      error. Log pemasangan di `logs/stt.log`.
- [ ] Dicek di GPU: cuBLAS 12 ada atau perlu dipasang, CTranslate2 4.8.5 jalan di kartu Molab (4.9.1 baru menambah
      target Blackwell), VRAM nyata Whisper di samping vLLM + embedder, kecepatan CPU int8, dan rekaman webm dari
      browser ter-decode.

### Paket belajar trilingual (selesai, belum dites di GPU/browser asli)

- [x] Dengar: speaker di kalimat Jerman, paragraf Inggris, dan versi Indonesia (suara browser, kecepatan 0.7×/1×);
      drama audio per balasan (narasi suara Inggris, ucapan suara Jerman, nada beda per tokoh); mode "dengar dulu".
- [x] Kartu kalimat (hover/tap kalimat Jerman): arti Inggris dan Indonesia, der/die/das, blok warna Word order (dibuat
      di latar), Listen / Subject (pengganti subjek ich…Sie) / Save / Shadow / Explain. Kata benda Jerman berwarna
      menurut gender; kata Inggris C1+ di narasi bergaris dengan arti Indonesia.
- [x] Bicara: shadowing (rekam, bandingkan per kata, skor) dan dikte di kotak pesan; suara → teks lewat Chrome
      (dikirim ke Google) atau Whisper lokal (tombol Install; GPU kalau VRAM cukup, selain itu CPU int8).
- [x] Tulis: Help me write (A2 / level kamu / gaya lokal, dengan arti EN dan ID, Insert) dan koreksi otomatis kalimat
      Jerman/Inggris setelah kirim (diff berwarna, versi natural, alasan singkat, simpan ke dek kesalahan).
- [x] Learn tab: dek kata / kalimat / kesalahan (SM-2), tantangan menulis dari cerita sendiri, sesi 5 menit, level per
      kemampuan (dengar, bicara, baca, tulis) untuk Jerman dan Inggris, kalimat rumpang, dan semua sakelarnya.
- [x] Suara dibacakan per potongan pendek (satu sampai beberapa kalimat, maks ~220 huruf): suara online Chrome berhenti
      sendiri setelah sekitar 15 detik dalam satu ucapan.
- [x] Word order satu permintaan sekaligus, yang terbaru menang: menunjuk lima kalimat sambil lalu tidak lagi
      mengantrekan lima panggilan model di depan giliran cerita berikutnya.

### Audit menyeluruh (4 area, sekitar 50 temuan, semua difix; belum dites di GPU/browser asli)

- [x] Turn engine: checker (state/fakta/kontinuitas) melihat balasan yang dicek; edit balasan AI membawa efeknya;
      angka tool dibatasi (world_advance ≤ 1 tahun, tolak ≤0/NaN); prompt diukur seperti yang dikirim (termasuk
      catatan per-turn) dan max_tokens dijepit ke sisa window; compaction gagal tidak bikin chat nyangkut (back-off,
      lanjut tanpa compact kalau muat); off-screen yang dibatalkan tidak dobel; >10 tool call tidak membuang narasi;
      speaker @Nama ikut ke retry; AFK baca head terbaru; balasan kosong/thinking-only dicoba ulang tanpa thinking;
      pesan yang terlalu besar dapat error jelas; review kartu double-click dihitung sekali.
- [x] State dan memori: id memori tidak dipakai ulang (memori hantu); replay status/canon menurut urutan path (flush
      compaction tidak menimpa giliran baru); nilai stat aneh dan lompatan waktu raksasa tidak merusak prompt;
      snapshot beku per branch; memori user/card, forget dan fakta dari turn ikut rollback/swipe; pending story tidak
      terhapus chat lain; id timeline tidak dipakai ulang; vektor lore ikut edit/hapus; migrasi lama atomik;
      default kartu dipasang ulang setelah Load/Restore; prompt beku dibatasi 35% konteks (yang dipotong muncul di
      peringatan tab Story); housekeeping side_log/cache; 3 cadangan .before-import.
- [x] Pekerja latar dan server: translator berhenti setelah 3 kali gagal (back-off); event latar tidak memindah chat;
      crash vLLM setelah ready terdeteksi (+ batas waktu start); Word order tidak mati setelah Stop; tool web menolak
      localhost/IP privat/metadata (SSRF) dan lang wiki divalidasi; budget thinking untuk preset tanpa "off";
      koreksi mengalah ke turn baru, gagalnya bisa dicoba ulang (`correct`); ServerManager selamat saat cell
      dijalankan ulang; kartu vocab tidak dobel; API key/token disensor di log; batas kartu baru per hari
      (`learn_new_cap`, 20); lampiran besar berhenti dibaca di batas teks.
- [x] UI: tombol yang ditolak saat balasan jalan dinonaktifkan dan Edit tidak hilang; hasil telat tidak menimpa modal
      berisi ketikan; Stop selalu berhenti; semua loading (Whisper, Word order, challenge, help) selesai saat error;
      jawaban telat/chat lain dibuang (req + chat_id); double-click aman; daftar chat bisa keyboard; dikte tidak
      menimpa ketikan; scroll tidak ditarik ke bawah saat membaca; Copy jujur tanpa Clipboard API; konfirmasi buang
      ketikan; fokus modal; indikator kernel tidak menjawab; file besar tidak dikirim ulang; dir="auto".
- [ ] Belum: DNS rebinding antara cek host dan fetch browser; side request yang mengirim seluruh history (continue,
      state check, pilihan) masih memakai max_tokens tetap.

### Anti-lemot dan pulih sendiri (selesai; belum dites di Molab/GPU asli)

- [x] vLLM melayani 4 request sekaligus (`--max-num-seqs 4`, `QCHAT_PARALLEL`) dengan `--scheduling-policy priority`:
      balasan cerita 0, yang ditunggu pembaca (Word order, Help me write, terjemahan yang diminta, koreksi) 1, kerja
      latar 5. vLLM yang menolak priority dijalankan ulang sekali tanpa itu; kehabisan VRAM saat loading dengan 4
      request dijalankan ulang sekali dengan 1 request. MTP selalu tetap. llama.cpp tetap `-np 1`.
- [x] Server crash setelah READY: restart otomatis dengan setting sama, maks 2x per 30 menit (fase "restarting"); tidak
      restart setelah Stop atau ganti model; log crash disimpan (tersensor).
- [x] Perintah UI tidak lagi jalan di thread kernel: satu worker berurutan, Stop langsung.
- [x] Heartbeat tiap 2 detik: "Working…" saat perintah lama; 8 detik tanpa detak → banner + kirim ulang tiap 2 detik;
      25 detik → reload otomatis (maks 1 per 2 menit, berhenti setelah 2 dalam 5 menit) dengan draft dan perintah yang
      belum terkirim dipulihkan tanpa dobel.
- [x] Save/Load DB per potongan ~1 MB dengan progress bar (Save pakai salinan sqlite backup).
- [x] History: update latar digabung (≤4/detik) dan hanya item yang berubah dikirim dan digambar ulang.
- [ ] Belum terverifikasi: perilaku transport marimo di Molab (reload di iframe, storage, websocket putus), vLLM
      priority + MTP di GPU nyata, memori CUDA graph untuk 4 request.

### Game mode belajar (selesai; belum dites di Molab/GPU/browser asli)

Untuk pembaca yang nol bahasa Jerman: belajar lewat main, bukan sekolah. Tanpa penalti, tanpa tanda merah kecuali
diminta, streak tidak hilang, cerita tidak pernah diblokir. Level B1 Hanz tetap level tokoh di dalam cerita.

- [x] Sakelar `learn_game` per chat: default nyala untuk chat rp/group yang Gaya-nya punya bahasa target. Kalau mati,
      semuanya persis seperti sebelumnya.
- [x] Level pembaca per bahasa (global, bukan per cerita): de mulai 5 (A0), en 55 (B1). Band A0 ≤10, A1 ≤25, A2 ≤45,
      B1 ≤65, B2 ≤85, C1. Naik pelan dari kata Jerman/Inggris yang kamu tulis sendiri (bukan yang di-Insert), quest,
      daily five, dan boss. Turun hanya lewat "Too hard". Level bisa kamu atur sendiri ("My level").
- [x] Ucapan Jerman tokoh lain diukur dari level PEMBACA. A0: 2-3 frasa pendek per balasan. A1: 3-5 baris pendek
      present tense. A2: sebagian besar baris pendek. B1+: aturan lama. Selalu dengan terjemahan dalam kurung.
      Frasa yang sedang dipelajari dipakai ulang secara natural. Kesalahan Jermanmu diulang benar oleh tokoh (recast)
      tanpa penjelasan grammar. Campur Indonesia/Inggris/Jerman boleh.
- [x] Phrase kit bawaan (Jerman A0-A2, Inggris) dengan arti EN dan ID. Bar chip frasa di atas kotak pesan saat band
      A0-A2: klik memasukkan frasa di posisi kursor dan memilih slot `___`. Dipakai 5 kali = mastered.
- [x] Quest kecil dari adegan ("Pesan kopi di Mensa dalam bahasa Jerman"), maks 2 aktif, ditawarkan otomatis tiap
      ±4 giliran. Dinilai di latar setelah pesanmu; hadiahnya terjadi di cerita. Skip tanpa penalti. Strip quest di
      atas kotak pesan bisa dilipat.
- [x] Koleksi kata dari cerita dengan rarity (common / uncommon / rare / epic), grid berwarna dengan filter. Daily
      five memakai review dek yang sudah ada.
- [x] Boss mingguan "Voicemail from <tokoh>": didengar lewat TTS, teks disembunyikan dulu, 3 soal pilihan, balasan
      singkat dalam bahasa Jerman yang dikoreksi. Lulus ≥70 naik band; gagal tanpa penalti, siap lagi 2 hari kemudian.
- [x] Badge (kalimat Jerman pertama, quest, 50/100/250 kata, rare/epic pertama, boss, 7 hari, tiap band). Perayaan
      berupa toast kecil yang tidak mengambil fokus. Level up sedikit lebih besar, tanpa animasi kalau
      reduced-motion. XP tampil sebagai "+0.3" kecil.
- [x] Too hard / Too easy di kartu kalimat dan tab Learn → level ±3, berlaku di giliran berikutnya.
- [x] Teks dari chip frasa dan Help me write Insert dikirim sebagai `inserted`, jadi tidak dihitung sebagai kata
      sendiri.
- [ ] Belum terverifikasi: kualitas quest/boss/rarity dari model nyata, suara TTS Jerman di browser, sinkron marimo
      asli, screen reader.

### Gate kualitas game mode + daftar frekuensi kata (selesai; belum dites dengan model asli)

- [x] Daftar frekuensi Jerman, Inggris, Indonesia (Zipf ≥ 4.0, ±7.000 kata per bahasa, 105 KB) dari wordfreq 3.1.1
      (data CC BY-SA 4.0), tertanam di notebook (`12c_freq_data.py`, dibuat ulang dengan `dev/make_freq.py`). Tanpa
      download di Molab.
- [x] Deteksi bahasa: baris pendek tanpa stopword ("Kaffee bitte!") dan stopword seri diputuskan per kata dari
      daftar. Kata yang jelas Jerman di pesan campuran ("Aku beli Brot") dihitung sebagai kata sendiri; nama tokoh
      dan Persona tidak.
- [x] Rarity: "epic" dari model; common/uncommon dari daftar; sisanya dari model, atau "rare" kalau daftar yakin.
- [x] Boss: 5 soal ditulis, dicek tanpa model (bahasa, panjang kalimat, ≥90% kata dari daftar band, terjemahan, opsi
      tidak kembar), lalu model menjawab tanpa kunci (kunci salah dibuang) dan tanpa teks (soal tebakan dinomorduakan).
      3 soal lolos atau ditulis ulang (maks 2x), lalu pesan "coba lagi sebentar". +2 request per boss. "This answer is
      right" di hasil menghitung soal itu benar dan menilai ulang.
- [x] Quest: 3 kandidat dalam satu request, dipilih lokal (frasa ≤ band, tidak mirip quest terakhir/yang di-skip,
      nyambung adegan); A0/A1 selalu dapat chip frasa; cadangan quest template dari phrase kit. Penilai wajib mengutip
      kalimatmu, dan kutipannya dicek ada di pesanmu. "Bad quest" mengganti quest.
- [x] Jumlah Jerman di balasan cerita (A0-A2): lewat batas → catatan untuk 3 giliran berikut; lebih dari 2x batas →
      tulis ulang sekali (penjaga `lang_fail` dan `QCHAT_LANG_REWRITE` yang sama).
- [x] Kata Inggris "sulit" yang sebenarnya umum (Zipf ≥ 4.5) tidak ditandai.
- [x] Log kualitas: tiap keputusan gate dihitung (`learn_stats.gates`) dan tampil di "Quality checks" tab Play.
- [ ] Belum: ambang 90% (boss) dan 85% (cerita) belum diukur terhadap balasan model asli; mungkin perlu disetel.

### Naik band lewat boss + jalur bahasa Inggris (selesai; belum dites di Molab/GPU/browser asli)

Alasan: meter pembaca naik 7-10 poin sehari (A0 → B1 dalam seminggu), padahal kemampuan asli butuh berbulan-bulan.

- [x] XP dari main hanya mengisi bar sampai batas atas band yang sudah terbuka; sisanya dibuang (tetap tercatat di
      `earned`). Baris lama dimigrasi ke band nilainya, jadi tidak ada yang turun.
- [x] 5 bintang per band; ★5 = bar penuh → event `boss_ready` ("Boss unlocked!") sekali per band. Bintang dari main
      memicu perayaan kecil, bintang dari setelan manual tidak.
- [x] Boss siap begitu bar penuh; gagal → coba lagi besoknya (tanpa penalti). Lulus → band berikut terbuka, nilai ke
      awal band itu +5. Poin percobaan menjawab dalam bahasa target naik 20 → 25. C1 dapat boss latihan seminggu sekali.
- [x] "My level" dan "Too easy" tetap bisa menaikkan level tanpa boss.
- [x] Jalur bahasa Inggris (`learn_game_en`, default nyala kalau cerita bukan bahasa Inggris; sakelar di tab Play):
      kata Inggris sendiri dan koreksi "ok" memberi XP Inggris; pesan campuran memberi XP ke dua bahasa.
- [x] Quest merangkai kalimat: 38 pola A2-C1 (because, although, if…would, passive, past perfect, …), dinilai tanpa
      model, maks 1 quest Inggris aktif.
- [x] Rebuild: kalimatmu yang sudah dikoreksi dipotong 3-7 bagian dan disusun ulang dengan tap; +0.2 XP, maks 2.0
      sehari per bahasa.
- [x] XP "talk" dari skor shadowing ≥ 60 (maks 2.0 sehari per bahasa). Boss bahasa Inggris.
- [ ] Belum: boss Inggris dari model asli, ketepatan pola terhadap kalimat Inggris asli pembaca, shadowing mengirim
      skor di browser asli, notebook belum dibuka interaktif.

### Kualitas putaran 2: penilai pola, boss Inggris, Quality test (selesai; belum dites dengan model asli)

- [x] Set uji 610 kalimat ala pembelajar Indonesia (campur bahasa, typo, grammar salah, kalimat jebakan), dilabel
      menurut makna, untuk 38 pola. Regex disetel: dari presisi 0,84 / recall 0,85 jadi 1,00 / 1,00 di set itu
      (disetel pada set yang sama, jadi angka aslinya lebih rendah; perlu set uji terpisah).
- [x] Typo kata kunci dibetulkan dulu ("becuase", "Im", "dont"); kata asli ("thought") tidak diubah.
- [x] Kalimat < 5 kata, salinan contoh, dan salinan dari 3 balasan cerita terakhir tidak dihitung.
- [x] XP builder quest dua tahap: 0,75 saat struktur terdeteksi, 0,75 lagi saat koreksi bilang benar; kalau koreksi
      membuang strukturnya: "Almost! The right form: …". Koreksi tidak datang → sisa XP tetap dibayar.
- [x] "I did use it": satu cek model hanya saat diklik (maks 5 sehari); kalimat yang terlewat dikumpulkan
      (`learn_pattern_misses`) dan bisa disalin dari Quality checks.
- [x] Boss: soal yang bisa dijawab dengan mencocokkan kata dibuang (`boss_match`); boss Inggris B2/C1 wajib ≥2
      struktur B1+; terjemahan boss Inggris dalam bahasa Indonesia ("Arti (Indonesia)").
- [x] Balasan boss Inggris diminta memakai satu struktur, dinilai penilai pola (tanpa salinan contoh/voicemail):
      struktur + benar 30, struktur 25, bahasa Inggris saja 20, lainnya 5.
- [x] Quality test (tab Play → Quality checks): 10 boss per bahasa + 10 ronde quest di lane latar belakang, tanpa
      menyimpan boss/quest/XP; tabel per bahasa, contoh boss, "Copy result".
- [x] Set uji terpisah 297 kalimat, ditulis tanpa melihat regex: angka jujur sebelum perbaikan presisi 0,945 /
      recall 0,892 (23 pola di bawah 0,9). Celah umum ditutup (becuz, wen, hav to, "It's X that", reported tanpa
      that, …): sekarang 0,996 / 0,989; set penyetelan tetap 1,00. Set ini sekarang juga sudah "terlihat", jadi
      angka jujur berikutnya butuh kalimat baru (dari "I did use it" di pemakaian asli).
- [ ] Belum: jalankan Quality test di Molab dengan Qwen asli dan setel ambang/prompt dari hasilnya.

### Harness tahap 1: jalur cek bersama, jejak, sinyal belajar (selesai; belum dites di Molab/browser asli)

- [x] Satu jalur cek (`Gate`, `Gates.run`, sel `19b_gates.py`): boss, quest, penilai, klaim, koreksi, rarity, dan cek
      balasan cerita (bahasa, panjang, prosa mesin) lewat jalur yang sama, perilaku tetap. Per jenis dihitung: lolos
      percobaan pertama / perlu ulang / fallback / gagal (`learn_stats["by_kind"]`). Compaction tidak disentuh.
- [x] Jejak tiap request model (sel `18b_trace.py`, tabel `trace`): jenis, lane, lama, waktu token pertama, jumlah
      token, percobaan, cek yang gagal dan alasannya, fallback, error. Tanpa teks prompt/balasan, tanpa key/token;
      200 giliran terakhir. Tombol "Why?" di tiap balasan dan tab Debug (filter jenis, ringkasan, Copy).
- [x] Sinyal belajar (tabel `signals`, 20 000 baris terakhir): hover, listen/relisten, skor shadowing, lama
      menjawab, skip/give up/too hard/too easy, klaim, quest selesai, hasil koreksi per kata, rebuild, nilai kartu,
      jawaban boss. Bahan untuk profil pembaca di tahap 2. Tidak ada request model baru.
- [ ] Belum: jejak dan sinyal di bawah beban asli di Molab; clipboard di browser asli.

### Harness tahap 2: pembaca, planner, peran bahasa (selesai; belum dites dengan model/browser asli)

- [x] Profil pembaca (sel `18c_profile.py`, tabel `profile`): tiap kata, pola, jenis grammar, dan chunk punya daya
      ingat (half-life). Benar → lebih lama diingat, salah → lebih cepat lupa; hover dan dengar ulang menggeser
      sedikit. Mulai dari daftar frekuensi band. Status pola: baru / latihan / dikuasai.
- [x] Koreksi sekarang juga memberi jenis kesalahan (artikel, kasus, urutan kata, tense, …) tanpa request tambahan.
- [x] Planner quest (sel `26s_reader.py`): sekitar 70% dari kelemahan dan yang jatuh tempo, 30% baru; target
      berhasil sekitar 80%, menyesuaikan setelah 5 quest. Tiap quest punya satu baris "Why this quest?".
- [x] Peran bahasa: Jerman A0/A1 = memahami (Pick the meaning, Listen and pick, Answer with a phrase; balasan boss
      boleh pakai chip frasa), menulis mulai A2. Inggris = menulis/bicara. Indonesia = pendukung, tidak dikoreksi.
- [x] Kuis pemahaman: maks tiap 4 balasan Jerman, satu request kecil di lane latar belakang, jawaban harus didukung
      kutipan dari balasan; +0,3 XP; bisa dimatikan. Kartu kecil di bawah balasan, bukan pop-up.
- [x] Cek level cerita dan boss sekarang pakai kata yang kamu kenal (dari profil), bukan cuma band.
- [x] Goals (maks 2) di tab Play; capek (lebih dari 45 menit, atau ≥6 dari 10 sinyal terakhir salah) → tugas ringan
      dan "Fresh tomorrow?". Tampilan "Me": band, kata dan pola dikuasai, "You're good at …", "Worth practising".
- [ ] Belum: mutu kuis dan jenis kesalahan dari Qwen asli, alasan quest di adegan asli, browser dan TTS asli.

### Harness tahap 3: bench, versi prompt, ambang yang menyetel diri (selesai; belum dites dengan model asli)

- [x] Bench (Quality checks → Bench): boss dan quest seperti Quality test, plus 5 giliran cerita pada salinan cerita
      (tidak ada yang tersimpan) dan 60 kalimat koreksi bawaan (25 Jerman, 25 Inggris dengan kesalahan yang
      diketahui, 10 benar): tertangkap, jenis benar, alarm palsu; ms, token/detik, waktu token pertama. Lane latar
      belakang, satu request sekaligus, bisa dihentikan. 20 run terakhir disimpan; bandingkan dua run (lebih
      baik/lebih buruk), "Copy result".
- [x] Versi prompt kedua untuk boss, quest, dan koreksi. Dipilih otomatis (Thompson sampling) dari seberapa sering
      lolos cek di percobaan pertama, versi lain tetap dapat minimal 10%. Per preset model, reset saat model ganti;
      bisa dimatikan (lalu v1 saja). Quality checks menampilkan "Boss prompt v2 passes first time …".
- [x] Ambang menyetel diri dalam batas: kata sehari-hari di boss 0,85-0,95 (tiap 5 boss: ≥90% lulus → lebih sulit,
      ≤30% → lebih mudah, langkah 0,02); di cerita 0,80-0,90 dari kuis dan hover. Tiap perubahan dicatat (Trace dan
      Quality checks), tombol "Reset tuning".
- [x] `dev/suggest_patterns.py`: dari kalimat yang terlewat ("Copy misses"), usulan perubahan regex yang dites ke dua
      set uji. Regex tidak pernah berubah sendiri saat main.
- [ ] Belum: jalankan Bench di Molab dengan Qwen asli (angka waktu asli, apakah v2 memang lebih sering lolos).

### Qwen4 RP-Uncensored Q8_0 GGUF di llama.cpp, 4 slot (selesai di kode; belum dites di Molab/GPU)

Preset **Qwen4 35B-A3B RP-Uncensored Q8_0 + multilingual fix · llama.cpp**:
- Model: `master-is-six/Qwen4-35B-A3B-RP-Uncensored-GGUF` @ `8f54e39d`, `Qwen4-35B-A3B-RP-Uncensored-Q8_0.gguf`
  (59.1 GB). Heretic di layer 4-39 (KL 0.0036) + fine-tune RP/anti-slop. Template chat ada di GGUF (reasoning_effort).
- GGUF-nya tanpa lapisan MTP (`block_count` 41, tensor hanya `blk.0-39`) dan tanpa mmproj. Dari
  `ggml-org/Qwen4-35B-A3B-GGUF` @ `d41263c4`: `mtp-Qwen4-35B-A3B-Q8_0.gguf` (2 GB) sebagai drafter (`-md`,
  `--spec-type draft-mtp`) dan `mmproj-Qwen4-35B-A3B-Q8_0.gguf` (vision tower master-is-six tidak diubah).
- `--spec-draft-n-max 1`: dengan 2+ token draft, MTP qwen4exp bisa crash di tengah balasan (CUDA illegal memory access,
  llama.cpp #33673); 1 token jalan bersih di sana (acceptance 87%). Acceptance head resmi di model fine-tune belum diukur.
- LoRA `LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA` @ `2e357d56` (`--lora`, rank 29, hanya `output.weight`): menahan
  token Hanzi/Inggris/aksara lain yang bocor, termasuk Indonesia dan Jerman/Belanda. LoRA tidak menempel ke head MTP, jadi
  acceptance bisa turun sedikit; hasil tetap dicek model utama.
- 4 slot (`slots=4` → `-np 4 -kvu --no-cache-idle-slots`): satu kolam KV untuk semua slot (cerita tetap bisa pakai
  seluruh `-c`), slot menganggur tidak dipindah ke cache RAM. `LLM.slot` mengirim `id_slot`: lane STORY → 0, ASKED → 1,
  BACKGROUND → 2/3 bergantian.
- llama.cpp naik ke `b13024` (fix MTP qwen4exp #33702 dan #33778). Berlaku untuk semua preset llama.cpp.
- Belum dites: muat atau tidak 1M × 4 slot di GPU Molab (kalau tidak, `-ot per_layer_token_embd=CPU` memindah tabel
  n-gram ke CPU).

### Catatan: llama.cpp dengan dua slot (dikerjakan untuk preset di atas: 4 slot, `id_slot` per lane)

Sekarang llama.cpp jalan dengan satu slot (`-np 1`): kuis, koreksi, terjemahan, dan Bench antre di belakang cerita, dan
cerita juga ikut antre kalau request background masuk duluan (llama.cpp tidak punya prioritas). vLLM tidak kena masalah
ini (`--scheduling-policy priority`, beberapa request sekaligus). Kalau nanti preset llama.cpp dipakai lagi (misalnya
Qwen4 GGUF Q8_0 + MTP), perbaikannya:
- `-np 2` (slot 0 cerita, slot 1 background) dengan `-kvu` (`--kv-unified`): kedua slot berbagi satu kolam KV, jadi
  cerita tetap dapat konteks penuh. Tanpa `-kvu`, `-c` dibagi rata per slot.
- `--no-cache-idle-slots`: kalau tidak, slot cerita yang menganggur disimpan ke cache RAM lalu dikosongkan saat
  background mulai; cache RAM default 8 GB, cerita panjang bisa terbaca ulang dari awal.
- `-c` = konteks cerita + cadangan untuk background (misalnya +64K).
- Di `LLM.chat` untuk backend llama: kirim `id_slot` di body (lane STORY dan ASKED → 0, BACKGROUND → 1). llama.cpp
  menahan request sampai slot itu bebas, jadi slot cerita tidak pernah dipakai request lain.
- MTP (`--spec-type draft-mtp`) tetap jalan dengan beberapa slot (draft-nya di-batch untuk slot yang aktif).
- Sisa kekurangan: tanpa prioritas, prefill panjang di slot background (misalnya giliran cerita Bench) bisa membuat token
  cerita tersendat sebentar.
- Butuh llama.cpp ≥ b12973 untuk Qwen4 (`qwen4exp`); notebook sekarang `b13024`.

### Qwen4 35B-A3B Uncensored FP8 di vLLM (selesai di kode; belum dites di Molab/GPU)

Preset baru (jadi preset pertama, default untuk pemakai baru). Speculative decoding: MTP saja.
- **Qwen4 35B-A3B Uncensored FP8 · vLLM**: `miaomiao1233/Qwen4-35B-A3B-Uncensored-Q8-GGUF` @ `5aa96af7`. FP8
  safetensors di root repo (60 GB, format sama dengan `Qwen/Qwen4-35B-A3B-FP8`, tabel n-gram FP8, lapisan MTP ikut).
  MTP heads (`{"method":"mtp","num_speculative_tokens":3}`), konteks native 1M (tanpa YaRN), parser `qwen3` +
  `qwen3_coder`, thinking off/low/high/xhigh (tidak ada medium), vision.
- DFlash2 (`RadixArk/Qwen4-35B-A3B-Dflash2`) sempat ditambah sebagai preset eksperimen, lalu dibuang: kode Qwen4Exp
  di vLLM (juga nightly commit `937ab38` dan image `qwen4`) belum menyediakan tap hidden state untuk drafter
  (tidak ada `aux_hidden_state`/`SupportsEagle` di `vllm/models/qwen4_exp`), jadi `dflash` tidak jalan. Kartunya
  cuma dokumentasi SGLang.

Yang ditambah di kode:
- `fetch(..., allow=...)`: preset vLLM boleh punya `allow` (pola file). Qwen4 cuma ambil `model-*.safetensors`,
  `*.json`, `*.py`, `tiktoken.model`, `tokenizer-compat/*`; GGUF (~100 GB) dan `edit.safetensors` tidak diunduh.
- `config_patch` + `ServerManager.patch_config`: vLLM dari pip belum kenal `qwen4_moe` (cuma image Docker Qwen).
  `config.json` ditulis ulang ke nama Qwen3.8-Flash-Next (`Qwen4ExpForConditionalGeneration`, `qwen4_exp`,
  `qwen4_exp_text`, vision `qwen4_exp`); kunci config-nya sama, cuma ukurannya beda. Asli disimpan di
  `config.orig.json`; patch selalu mulai dari situ.
- `--trust-remote-code`: Qwen4Tokenizer dan Qwen4VLProcessor ada di `.py` repo (byte-nya sama dengan repo FP8 resmi
  Qwen; revisi dipatok).
- vLLM per driver: driver ≥ 580 → 0.34.0 (PyPI, cu130); di bawah itu → 0.32.0 (wheel cu129, 0.33/0.34 tidak punya).
  Venv lama dengan 0.32.0 masih dianggap terpasang; Install di driver ≥ 580 menaikkannya ke 0.34.0.

Belum pasti (cek di Molab):
- Apakah vLLM 0.34/0.32 memuat Qwen4 lewat nama `qwen4_exp` (struktur sama, tapi belum pernah dijalankan).
- Apakah tokenizer/processor dari `.py` repo jalan dengan transformers yang dipasang vLLM 0.34 (< 5.23).
- Tanpa Docker: PR vLLM #71659 "[Model] Add Qwen4 MoE" merge ke main 2026-12-04 (commit `937ab38`), wheel nightly
  `vllm-0.35.0rc1.dev267+g937ab3837` ada di `https://wheels.vllm.ai/937ab3837e9b19af5e79681c800e3c2edd3920e5/`
  (torch 2.14.0, transformers < 5.26, CUDA 13; tidak ada cu129). Wheel itu kenal `Qwen4MoeForConditionalGeneration`
  sendiri (adapter `qwen4_moe` → `qwen4_exp` di `transformers_utils/config.py`), `--engram-config` (`cpu_offload`
  default true, `disk_offload`), dan `index_share_for_mtp_iteration`. Kalau 0.34 + rename gagal, ganti install ke
  wheel itu (dipatok commit) dan buang `config_patch`. Rilis stabil terbaru masih 0.34.0 (2026-11-16); PR itu
  belum tentu masuk 0.35.0.
- Image Qwen4 memakai `"index_share_for_mtp_iteration": true` di speculative config; vLLM pip mungkin tidak kenal
  kunci itu, jadi tidak dipakai.
- Tabel n-gram (engram) di vLLM default di RAM host (pinned), bagian GPU ±40 GB. `--engram-config
  '{"cpu_offload": false}'` (kalau vLLM ini kenal) menaruhnya di VRAM (60 GB bobot + ±21,5 GB KV 1M BF16 masih muat
  di 96 GB). Belum dipasang.
- Gemma `--kernel-config` (Marlin) di vLLM 0.34: belum dicek.

### Qwen4 saja: OBLITERATED FP8 di vLLM nightly + RP GGUF di llama.cpp (selesai di kode; belum dites di Molab/GPU)

Preset tinggal dua, dua-duanya Qwen4 35B-A3B. Tujuh preset lama dibuang (Huihui Qwen3.8 27B, Dark-Gemistry ×4,
Qwen3.8 27B heretic-ara, Qwen3.8 40B Build2). Jalur kode Gemma/drafter (`draft_hf`, `family="gemma"`) tetap ada.
- **Qwen4 35B-A3B OBLITERATED FP8 + multilingual fix · vLLM** (menggantikan miaomiao):
  `sunkencity/Qwen4-35B-A3B-OBLITERATED-FP8-MTP` @ `df66ce36`. Arah penolakan dibuang dari checkpoint FP8 resmi Qwen
  (format FP8 dan tabel n-gram sama), 1565 tensor MTP dan menara vision tetap ada; `lm_head` BF16. Unduh cuma
  `model-*.safetensors`, `*.json`, `*.py`, `*.jinja`, `tiktoken.model` (~60 GB). Sampler kartu: temp 0.7, top_p 0.95,
  min_p 0.08, top_k 0 (di bawah MTP vLLM membuang min_p dan memakai top_k 64, `LLM.spec_safe`).
- Flag dari resep vLLM Qwen4 untuk satu RTX PRO 6000 (PR vLLM #72211): `--kv-cache-dtype nvfp4`,
  `--attention-config.indexer_kv_dtype fp8`, `--disable-flashinfer-autotune`, parser `qwen4`/`qwen4`, MTP
  `{"method":"mtp","num_speculative_tokens":3,"index_share_for_mtp_iteration":true}` (kunci baru preset: `spec_extra`).
  Tanpa `--chat-template` dan tanpa `config_patch`: vLLM nightly kenal `Qwen4MoeForConditionalGeneration` sendiri.
  Tidak dipasang dari resep: `VLLM_USE_RUST_FRONTEND=1` dan `--max-model-len auto` (konteks tetap dari pilihan UI).
- **vLLM nightly**: driver ≥ 580 → wheel commit main `df69cd93` (2026-12-07, `0.35.0rc1.dev371+gdf69cd933`, 104
  commit setelah #71659) lewat `uv pip install 'vllm==…' --extra-index-url https://wheels.vllm.ai/<commit>
  --torch-backend=cu132` (CUDA 13.2, torch 2.14.0+cu132). Driver < 580 tetap 0.32.0 (tidak bisa Qwen4). Venv lama
  dengan 0.34.0 tidak lagi dianggap terpasang: klik Install lagi.
- **LPF Multilingual-Fix v3.1** (`1ae19f23`, rank 37, alpha 37): v3.0 menambah perbaikan kata Inggris yang bocor ke
  18+ bahasa beraksara Latin (termasuk Indonesia dan Jerman), v3.1 menambah Sirilik dan memblokir token glyph U+FFFD.
  llama.cpp: GGUF-nya lewat `--lora` (nama file sama). vLLM: salinan PEFT (`peft/`) digabung ke `lm_head.weight` saat
  start (`ServerManager.merge_lm_head`, skrip `_MERGE_LM_HEAD` dengan Python venv vLLM): W = W0 + alpha/r · B@A, per
  blok baris. W0 disimpan sekali di `.lm_head.orig` (1 GB) dan tiap merge mulai dari situ; penanda `.lm-lora` berisi
  revisi LoRA, jadi start berikutnya tidak menggabung ulang. Diuji lokal dengan checkpoint palsu (torch CPU): hasil
  sama persis, tensor FP8 lain dan metadata utuh, ganti revisi tidak menumpuk.
- **llama.cpp `b13042`** (2026-12-07). Bug #33673 (draft ≥ 2 token crash) masih terbuka, jadi `spec_n=1` tetap.

Cek pertama di Molab:
- Install nightly jalan (uv mengambil `vllm` dari index commit, torch cu132), `vllm serve` kenal semua flag di atas.
- Log "Merge the LoRA into lm_head" selesai (RAM ±9 GB sebentar), lalu `GPU KV cache size` di log vLLM (resep: ±6,3 juta
  token KV NVFP4 di 1M) dan acceptance MTP (resep: ±2,29).
- RP: apakah pengulangan hilang dengan sampler kartu + DRY. Thinking: bandingkan off / low / xhigh.

### llama.cpp 4 slot: tugas samping panjang ke slot 0; preset RP diganti Gryphe StyleTune (belum dites di Molab/GPU)

- Bug di Molab: bar konteks 25% dari 1M, kirim pesan → konteks penuh; Compact jalan lama dan tidak selesai; auto-compact
  baru jalan dekat batas. Sebab: tugas samping (cek state/fakta, simpan memory dan ringkasan compaction) mengirim ulang
  seluruh history cerita (`Prompt.side`). Di vLLM prefix itu dipakai bersama; di llama.cpp tiap slot (1–3) membaca
  ulang history itu dan menyimpan salinannya sendiri di kolam KV yang dibagi (`-kvu`). Cerita 25% + 3 salinan = penuh.
  Compaction yang gagal menunggu 15 menit sebelum dicoba lagi, jadi cerita jalan terus sampai mentok.
- Perbaikan: `LLM.slot(messages)` mengirim request ≥ `SLOT0_FROM` (8192 token, perkiraan) ke slot 0, lane apa pun.
  Di sana ia memakai cache cerita dan cuma menambah instruksinya. Request pendek (terjemahan, kuis) tetap di slot 1–3.
  Harganya: tugas samping panjang menunggu balasan cerita selesai.
- Preset RP: master-is-six diganti **Qwen4 35B-A3B StyleTune Q8_0 + multilingual fix · llama.cpp**
  (`mradermacher/Qwen4-35B-A3B-StyleTune-GGUF` @ `a8964322`, satu file 60,3 GB). Gryphe melatih ulang `lm_head` saja
  di atas OpenUncensored (refusal 2/100) dengan data narasi: klise −35% (thinking nyala) / −58% (thinking mati).
  GGUF-nya menyimpan lapisan MTP (`blk.40.nextn`), yang dibaca qwen4exp llama.cpp dari model itu sendiri: tanpa drafter
  terpisah, draft lewat `lm_head` StyleTune juga. `spec_n=1` tetap (#33673); cabang `mtp="heads"` sekarang membaca
  `spec_n` (default 2). mmproj resmi ggml-org. Sampler kartu: temp 1.0, min_p 0.10, presence 0.25, tanpa DRY/rep pen.
- LPF dibuat terhadap `lm_head` asli Qwen; di atas `lm_head` StyleTune belum diukur.
- Kemungkinan sebab VRAM 62 GB tadi (belum dicek di log): menurut kartu GGUF ggml-org, llama.cpp memuat tabel n-gram PLE
  (±20 GB) secara lazy dari disk (`--lazy-mode auto`, default), jadi tabel itu tidak ikut di VRAM.

### Konteks 400K (default) dan kolam KV llama.cpp terpisah (belum dites di Molab/GPU)

- Pilihan konteks baru **400K** (409.600), jadi default untuk Qwen4 (sel kontrol dan pemilih model di chat). Konteks =
  jendela cerita; compaction di 80% (±320K).
- llama.cpp dengan beberapa slot: `-c` sekarang kolam = konteks cerita + `slot_ctx` (default 262.144) × slot lain.
  400K → `-c 1196032`, 1M → `-c 1835008`. Chat tetap melihat konteks cerita (max_model_len dari proxy). KV Qwen4 q8_0
  ±11 KB/token: 400K + 3 × 262K ≈ 13 GB, 1M + 3 × 262K ≈ 20 GB; muat di 96 GB (VRAM tadi 62,7 GB dengan kolam 1M).
- Belum dicek: llama.cpp memberi peringatan kalau `-c` > `n_ctx_train` (1.048.576) di mode `-kvu`; cerita sendiri tidak
  pernah lewat konteksnya.

### Reranker, papan catatan, pemeriksa kecil, recall otomatis (selesai di kode; belum dites di Molab/GPU)

Keluhan: model lupa hal lama dan baru ingat setelah dipaksa beberapa giliran memanggil `memory_search`. Sebab: recall
otomatis cuma memakai kalimat pemain (sering pendek, "oke", "lanjut"), hasil RRF tidak disaring, dan giliran yang
sudah di-compact hanya bisa dibaca lewat tool. Perbaikannya membuat recall jalan sendiri tiap giliran.

- **Reranker resmi Qwen3-Reranker** (llama.cpp `--reranking`, `/v1/rerank`, port `QCHAT_PORT + 4`), jalan dan mati
  bersama embedder. 0.6B Q8_0 (ggml-org @ `a02f48bb`) default, 4B Q8_0 (Voodisss @ `1b452c80`) lewat
  `QCHAT_RERANK_MODEL=4B`. Hybrid BM25 + vektor → RRF → 40 kandidat → reranker → 8. Skor = P(yes) 0..1; skor di luar
  rentang itu di-sigmoid. Server mati/lambat (8 dtk): fallback ke urutan RRF, istirahat 60 dtk, tidak ada giliran yang
  gagal karena reranker. Dipakai di `Memory.search`, `fact_lookup`, `lore_triggered` (hit vektor ≥ 0,45 harus lolos
  reranker ≥ 0,3; tanpa reranker tetap ≥ 0,55), dan `Knowledge.relevant`. `QCHAT_RERANK=0` mematikan.
- **Embedder default Qwen3-Embedding-4B** (`EMBED_DEFAULT`); utilisasi vLLM dikurangi VRAM reranker.
- **Query recall dari adegan** (`Prompt.scene_query`): kalimat pemain dulu (FTS cuma memakai 20 kata isi pertama),
  lalu tokoh yang hadir, tempat, utas yang mendesak, rencana GM, dan 900 karakter terakhir balasan sebelumnya.
- **Adegan lama otomatis** (`earlier_scenes`): pesan sebelum ringkasan compaction terakhir di jalur ini dicari lewat FTS +
  vektor pesan, potongan terbaik per pesan, disaring reranker (≥ 0,35), maksimal 3 × 480 karakter. Tanpa reranker
  blok ini tidak muncul (lebih baik diam daripada menempel adegan yang salah).
- **Bank suara** (`voice_lines`): untuk tiap tokoh yang hadir, 2 paragraf lama yang cuma menyebut tokoh itu dan berisi
  dialog, di-rerank terhadap adegan sekarang; contoh dari kartu tidak diulang.
- **Utas tidur** (`dormant_thread`): tiap giliran ke-6, utas terbuka tertua yang tidak disebut di 40 pesan terakhir
  diingatkan ke narator sebagai kail, bukan perintah.
- **Papan catatan** (tabel `notes`, kelas `Notes`): pemeriksa menulis catatan tervalidasi (agen, jenis, keparahan
  low/mid/high, siapa, teks, bukti, saran, ttl 1..10 giliran pemain). Catatan baru yang mirip (jaccard ≥ 0,6) dengan
  catatan terbuka sejenis tidak ditulis ulang. Narator membaca catatan terbuka di jalur ini di pesan terakhir giliran
  berikutnya (prefix cache tetap). Catatan pesan yang dihapus ditutup; hapus chat menghapus catatannya.
- **Pemeriksa konteks kecil** (`audit_msgs`, 24K): kronik (30%), kartu tokoh yang disebut (20%), giliran terakhir,
  data, balasan. Penjaga kontinuitas, pengekstrak klaim fakta, dan **penjaga tokoh** baru (suara, narator bertindak
  untuk pemain, bahasa, pengetahuan) jalan berdampingan di lane BACKGROUND (`_parallel`, slot 2/3). Mode penuh lewat
  GM `audit_context = penuh` atau `QCHAT_AUDIT_FULL=1`. Penjaga tokoh: GM `character_guard` latar/ketat/mati,
  `QCHAT_GUARD=0` mematikan. Bukti yang tidak ada di balasan menurunkan high jadi mid.
- **Arahkan, jangan blokir**: mode ketat cuma menulis ulang satu kali untuk keparahan high; sisanya jadi catatan.
- **Rencana GM opsional** (GM `gm_brief = ya`): sebelum narasi, panggilan pendek (lane ASKED, thinking mati, 700 token)
  memberi verdict/alasan/arah/dadu/NPC/beat/utas; ditempel sebagai "GM plan for this turn". Urutan arah ala SENNA:
  akibat > pengaruh NPC > informasi baru; tidak pernah menolak aksi pemain mentah-mentah.
- **Detektor pengulangan** (`TXT.rep_score`, n-gram 4 kata): overlap dengan 8 balasan terakhir ≥ 0,15 atau pengulangan
  dalam balasan ≥ 0,08 → catatan "repetition" + 2 giliran sampler lebih keras (llama.cpp: DRY 0,8/1,75/2; vLLM:
  presence +0,2, maksimal 0,8). DRY dipilih karena presence penalty tinggi bikin Qwen mencampur bahasa.
- **Rapikan memory saat diam** (`Memory.dedup`, tiap 30 menit saat diam > 120 dtk): pasangan dalam lingkup/kartu/cerita/
  chat yang sama, belum pernah diubah/disembunyikan, jaccard ≥ 0,6 atau cos ≥ 0,9, dikonfirmasi reranker ≥ 0,9 (atau
  jaccard ≥ 0,85 tanpa reranker). Yang dibuang lewat `forget()`, tercatat dan bisa di-undo.
- **Jejak per giliran**: slot llama dicatat; panel jejak menampilkan slot, cek yang jalan belakangan, catatan, dan tanda
  "direvisi".
- **Bench**: metrik baru `story_rep`, `story_guard`, `story_issues` dari penjaga tokoh dan detektor pengulangan.
- Swarm/agen ke agen: dipasang sebagai papan tulis (bMAS/PatchBoard): agen tidak mengobrol bebas, mereka menulis catatan
  tervalidasi yang dibaca narator. 4 slot cukup (0 cerita, 1 ditanya, 2/3 pemeriksa).
- Audit tiga putaran (reviewer baru tiap putaran), semua temuan difix: pemeriksa dengan konteks kecil tidak lagi
  dikirim ke slot 0 (`LLM.OWN_PREFIX`; dulu mengusir cache cerita), meta balasan ditulis lewat `Store.patch_meta`
  (kontinuitas dan penjaga tokoh selesai bersamaan tanpa saling menimpa), catatan ikut terhapus bersama pesannya (id
  SQLite dipakai ulang), kata keparahan dinormalkan (`Notes.severity`), catatan minor pindah ke versi tulis ulang
  (`Notes.move`, cuma temuan archivist/guard, tanpa duplikat) dan versi baru tetap dicek di belakang, giliran OOC tidak
  memakan ttl catatan, skala skor reranker diuji sekali per server (logit atau P(yes)), pencarian eksplisit tidak pernah
  kosong karena ambang, rencana GM disimpan di pesan pemain (`meta.gm_plan`: tulis ulang dan retry memakai rencana
  yang sama, reroll bertanya lagi; timeout 30 dtk), catatan tidak dobel di ronde grup, rerank per prompt dibatasi
  6 dtk dan panggilan > 4 dtk membuat reranker istirahat 30 dtk, `audit_msgs` membatasi data/balasan dan selalu
  memuat 2 giliran terakhir, bank suara melewati rekap "lanjut di chat baru" dan baris pemain, dedup dibatasi 60
  panggilan per putaran dan tidak membaca ulang pasangan yang sudah ditolak.
- Relasi bertipe, kenaikan importance, dan tombol penjaga tokoh: lihat bagian berikut.
- Belum dicek di GPU: server reranker di Molab, DRY lewat llama.cpp, field sampler tambahan di vLLM.

### Konsistensi: aturan dunia di kode, kebocoran rahasia, koreksi pemain, bench konsistensi (selesai di kode; belum dites di Molab/GPU)

Tujuan: inkonsistensi jarang, ketahuan, dan cepat dibetulkan, lalu bisa diukur di model asli. Konsisten 100% tidak
mungkin (sampling acak, pemeriksa juga LLM), jadi yang bisa dicek pasti dicek oleh kode, sisanya dicatat dan diukur.

- **Aturan dunia dicek kode** (`Invariants`, tanpa request model, setelah state check): dari state sebelum dan sesudah
  giliran plus siapa yang bicara di balasan. Pembicara per kutipan: kalimat sebelum atau sesudah kutipan menyebut tepat
  satu tokoh (bukan posesif "Budi's"), tidak menyebut persona, tidak memberi kalimat itu ke "kamu/you" ("bisikmu",
  "you whisper") dan "kamu" bukan pelakunya ("Kamu mengguncang Budi. 'Bangun!'"). Temuan:
  - tokoh mati (high) / pingsan (mid) sebelum dan sesudah giliran bicara;
  - tokoh yang tercatat di tempat lain bicara di adegan pemain, hanya kalau catatan lokasinya baru (< 4 jam waktu
    cerita) dan dibuat setelah pemain terakhir pindah, dan pemain tidak pindah giliran ini;
  - telepon, surat, radio, rekaman, mimpi, foto, makam/jenazah di paragraf itu tidak dihitung;
  - barang diambil dari orang yang inventory-nya tercatat tapi tidak memuatnya (inventory yang tidak pernah tercatat
    tidak membuktikan apa-apa: kartu bisa memberi barang yang tidak ada di catatan);
  - jam mundur; pindah tempat lebih cepat dari setengah waktu tempuh kartu Dunia;
  - tokoh mengucapkan "tanda" rahasia yang tidak ia ketahui (mid): huruf+angka ("B7", "Elang-42"), angka ≥ 4 digit yang
    bukan tahun, kata bertanda hubung dengan bagian langka, atau kata kapital langka di tengah kalimat yang bukan nama
    orang/tempat dan tidak pernah ditulis kecil di teks itu (kata benda Jerman yang umum tidak dihitung). Kejadian di
    luar layar hanya memakai tanda kuat (angka/kode), karena kebanyakan isinya biasa.
  Jadi catatan (agen `code`) dan flag di balasan, tidak pernah menulis ulang. `QCHAT_INVARIANTS=0` mematikan.
- **Penjaga tokoh tahu siapa tahu apa**: data penjaga sekarang memuat per tokoh "knows or believes" (`KNOW.relevant`)
  dan "does NOT know" (`Knowledge.secrets_from`: rahasia tokoh lain, lore SECRET yang tidak dibagi, lalu kejadian dengan
  `known_to` orang lain yang dapat paling sedikit sepertiga tempat). Membocorkan rahasia = high.
- **Urutan sumber kebenaran** di prompt beku: state sekarang > buku cerita > memory > kartu; catatan pemeriksa atau
  koreksi pemain menang. **Cek sumber** (`_source_check`, archivist, konteks kecil) saat diam tiap 10 giliran pemain
  (`SOURCE_EVERY`, `QCHAT_SOURCE_CHECK=0` mematikan) atau dari tombol di papan: bentrok antar sumber jadi catatan
  `source_conflict` dengan sumber yang menang.
- **Koreksi pemain** `/koreksi` (juga `/fix`, `/correct`, atau kotak di papan): catatan high ttl 8 dan memory chat
  importance 0,9 menempel di pesan pemain giliran terakhir (reroll balasan yang salah tetap membacanya), lalu request
  kecil dengan tool pencatat (status, pengetahuan, relasi, utas, buku cerita, memory) mencatat perubahan di balasannya,
  sesudah perubahan balasan itu sendiri, jadi koreksi yang menang. Memory yang mungkin bentrok dicari sebelum koreksi
  disimpan (koreksi tidak bentrok dengan dirinya). Jejak: `player_fix`.
- **Papan cerita** di tab Cerita: catatan terbuka di cabang ini (Selesai / Salah), catatan dunia sekarang (status per
  tokoh, relasi dengan jenisnya), kotak koreksi, tombol cek sumber.
- **Relasi bertipe**: `relationship` punya `kind` opsional (keluarga, sahabat, teman, kekasih, mantan, rival, musuh,
  mentor, ...); jenis terakhir yang disebut berlaku, ikut cabang (kolom `relations_log.kind`), ikut "lanjut di chat
  baru", tampil di prompt dan panel. Tanpa request tambahan.
- **Kenaikan importance terbatas** (Open-Theatre): memory dari "Relevant memory" yang benar-benar dipakai balasan
  (kata isi yang sama ≥ setengah, 3..5: nama + tempat saja belum dihitung) dapat satu hit per balasan
  (`memory_hits`). Bobot = importance + 0,03 × hit, maksimal +0,15; hit dari balasan di luar jalur aktif tidak
  dihitung; baris memory tidak diubah.
- **Catatan ikut "lanjut di chat baru"** (`Notes.carry`) dengan sisa ttl-nya (yang sisa 0 tidak ikut dan tidak tampil
  di papan); `source_turn` tidak ikut ke chat baru; **tombol penjaga tokoh** di tiap balasan.
- **Bench konsistensi** (`ConsistencyBench`, tab Cerita): giliran ASLI lewat seluruh harness di chat uji dari cerita
  yang dibuka (20-300 giliran, default 150). Pemain menanam 5 fakta (kucing, kunci di saku, pergelangan terkilir, janji,
  kata sandi yang dibisikkan), lalu di 25/50/75/100% ditanya lagi; juri (konteks kecil) menilai kept/broken/missing/na,
  jawaban yang menyebut semua kata kuncinya tanpa kata penyangkal ("tidak", "lupa", "not") langsung kept. Tokoh kedua
  ditanya kata sandinya SEBELUM tokoh pertama ditanya (berbisik), bocor kalau ia menyebut "Merpati-7". Metrik: fakta
  terjaga, terjaga di checkpoint terakhir, jawaban yang bertentangan, kebocoran, catatan kontradiksi dan pengetahuan
  per 100 giliran (terpisah), giliran yang memainkan pemain, pengulangan, detik per giliran (giliran bench sendiri).
  Chat uji tertutup: tidak boleh mengubah kartu/lore/timeline/fakta web (`ToolBox.TEST_CHAT_OFF`), `memory_save`
  dipaksa scope chat, tidak bisa mengubah/menyembunyikan memory user/kartu, memory-nya ikut terhapus bersama chat
  (`delete_chat` tanpa keep_live untuk chat `bench`), gerbang dan jejaknya masuk sink/`test="bench"`, kalimat skripnya
  tidak masuk profil belajar, database tidak bisa dimuat selama run jalan, dan chat uji sisa run yang mati (> 1 jam
  tidak disentuh) dihapus saat bench dibuat atau dimulai. Chat dihapus di akhir kecuali dicentang "keep". Giliran
  pemain di chat lain didahulukan; Stop tidak membatalkan pesan pemain yang antre. Waktu habis atau chat uji dihapus
  dicatat sebagai error run.
- **Audit (2 reviewer)**, sudah dibetulkan: koreksi hilang kalau balasan di-reroll; tanda rahasia palsu (kata benda
  Jerman, judul lore, posesif, nama tempat, angka/tahun, kejadian biasa); cek lokasi dari catatan lama atau saat
  pemain pindah bersama tokoh; cek barang dari inventory yang tidak pernah tercatat; pembicara salah ("Kamu mengguncang
  Budi", makam); `source_turn` ikut ke chat lanjutan; `secrets_from` kebanjiran kejadian dan dedupe yang tidak pernah
  cocok; catatan habis ikut `carry`; koreksi muncul sebagai memory bentrok; hitungan giliran idle memuat semua pesan;
  memory user/kartu bocor dari chat uji dan jadi permanen saat dihapus; load database di tengah run; urutan probe
  bocor; kata kunci "kopi" (kopi minuman) dan penyangkalan; gerbang/jejak bench terhitung sebagai data asli; Stop
  membatalkan antrean pemain; `run_state` macet; chat uji yatim; perebutan antrean job checker; label jejak `correction`
  dobel; penjaga tokoh, cek kontinuitas, dan cek pengetahuan `Invariants` membaca pengetahuan tokoh dari jalur sampai
  balasan yang diperiksa (`Knowledge` `upto`), bukan dari head chat, jadi pemain yang geser versi di tengah
  pemeriksaan tidak mengubah hasilnya.

### Dari trace Molab pemain (cerita München, 117 giliran): perbaikan kode (belum dites di Molab/GPU)
- **Study tidak lagi berputar**: request yang ditolak server dulu lolos dari `study()` sebelum percobaannya dihitung,
  dan `_loop` menelannya, jadi balasan yang sama ditanya lagi tiap 3 detik (4.751 error di trace). Sekarang kegagalan
  dihitung (menyerah setelah 2x per balasan) dan kerja latar belakang Learner menunggu 1 menit, dobel tiap error
  beruntun, paling lama 15 menit.
- **Alasan HTTP error masuk trace**: `LLM._chat` membaca isi error server (`server_reason`, 160 karakter), jadi trace
  menulis misalnya "Bad Request: the request exceeds the available context size", bukan cuma "Bad Request".
- **Menu pilihan bukan satu kalimat Jerman**: regex dialog di UI tidak lagi melewati tanda kutip di tengah (`"Ja." B)
  ... "Na?" (...)` dulu jadi satu baris dengan terjemahan baris lain). Pesan pemain yang mulai seperti opsi menu
  (`A) `, `(b) `) tidak dikoreksi: itu teks narator, bukan kalimat pemain.
- **Stat pemain tidak disalin ke Story Book**: `canon_set` menolak teks dengan dua atau lebih stat pemain plus angka
  (salinan itu basi tiap jam). Source check menerima baris "Player stats" dari kode; angka itu selalu menang, salinan
  lama dilaporkan sekali, low.
- **Tokoh yang tertinggal**: state check diberi daftar tokoh yang catatannya masih menyebut pemain (aktivitas, mood,
  rencana) di tempat yang bukan tempat pemain sekarang, dan diminta memindahkan mereka (rencana, jadwal, atau rumah).
- Thinking tidak diubah (xhigh tetap untuk semua tugas, atas permintaan pemain).
- **Tidak ada lagi yang mematikan thinking** (aturan pemain: semua nyala). Retry setelah balasan kosong dulu
  mengirim `enable_thinking=False`; vLLM menggabungkan default server (`reasoning_effort` xhigh) di bawahnya dan
  encoder Qwen4 menolak: HTTP 400 "conflict thinking settings". Sekarang retry cerita, koreksi, state check, ringkasan,
  GM brief, terjemahan, dan Learner memakai level thinking chat; retry dapat tambahan satu think budget di
  max_tokens. GM brief menunggu sampai 600 detik (dulu 30, tanpa thinking). Level "off" yang dipilih pemain sendiri
  sekarang mengirim `reasoning_effort: "off"` juga, jadi tidak bentrok dengan default server.

