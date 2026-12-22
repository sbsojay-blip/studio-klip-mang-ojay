// Tes regresi SapuBug Studio Klip — kunci riwayat bug pemilik.
// Setiap bug yang diperbaiki SapuBug wajib menambah cek di sini.
// Jalankan: node tes-regresi-bug.js
const fs = require('fs');
const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
const agent = fs.readFileSync(__dirname + '/agent-vps/studio_klip_agent.py', 'utf8');
const dokumen = fs.readFileSync(__dirname + '/AGENT-BUG-STUDIO-KLIP.md', 'utf8');
let lulus = 0, gagal = 0;
function cek(nama, kondisi) {
  if (kondisi) { lulus++; console.log('LULUS', nama); }
  else { gagal++; console.log('GAGAL', nama); }
}
const idx = s => html.indexOf(s);

// Insert video sendiri dari HP (bug: tidak bisa insert)
cek('insert label native for fileVideo', html.includes('id="btnInsertVideo" for="fileVideo"'));
cek('insert accept video luas', html.includes('accept="video/*,.mp4,.mov,.m4v,.webm,.mkv,.3gp,.avi"'));

// Hapus tulisan bar = reset semua (bug: video tidak hilang)
cek('reset bar mengosongkan preview hasil centang',
  html.includes('function resetSemuaDariAwal()') &&
  html.includes("videoSumber.removeAttribute('src')") &&
  html.includes("$('kotakHasil').hidden=true") &&
  html.includes("$('milik').checked=false") &&
  html.includes("$('fileVideo').value=''"));

// Bekas versi lama + anti-cache (bug: masih ada bekas sebelumnya)
cek('tanpa bekas lama dan anti-cache',
  html.includes('<title>Studio Klip Mang Ojay — AI Buat Clip</title>') &&
  html.includes('Cache-Control') &&
  !html.includes('Momen, Motion, Gaya, Jadwal, Jasa Jadi Satu') &&
  !html.includes('Bonus tahap') &&
  !html.includes('Agent menunggu'));

// Layout dikunci pemilik + Dapur AI di atas tombol
cek('layout bar preview style sorotan dapur AI hasil download',
  idx('id="barMasuk"') < idx('id="videoSumber"') &&
  idx('id="videoSumber"') < idx('id="pilihStyle"') &&
  idx('id="pilihStyle"') < idx('id="panelSorotan"') &&
  idx('id="panelSorotan"') < idx('id="pengaturanLanjutan"') &&
  idx('id="pengaturanLanjutan"') < idx('id="btnAiKlip"') &&
  idx('id="btnAiKlip"') < idx('id="videoHasil"') &&
  idx('id="videoHasil"') < idx('id="btnUnduhHasil"'));
cek('permukaan tanpa menu dapur lama',
  !['Resep render', 'Paket Siap Posting', 'Jadwal Batch', 'Penawaran Jasa',
    'Paket Lengkap Sekali Jalan', 'Pelengkap AutoClip'].some(x => html.includes(x)));

// Progress analisis + rendering persentase, anti-macet menunggu
cek('progress persen analisis rendering terlihat',
  html.includes('id="kotakProgres"') && html.includes('id="persenAnalisis"') &&
  html.includes('id="persenRender"') && idx('id="kotakProgres"') < idx('id="statusAgent"'));
cek('analisis anti-macet batas suara dan watchdog',
  html.includes('batas aman 12 detik') && html.includes('Agent Momen: gerak antar-frame'));

// Render di VPS bukan HP (keputusan pemilik: kasihan HP-nya)
cek('render menolak HP tanpa agent VPS',
  html.includes('Render tidak dikerjakan di HP') &&
  html.includes('/render/') && html.includes('xhr.upload.onprogress'));
cek('agent VPS bind localhost saja',
  agent.includes('HOST = "127.0.0.1"') && agent.includes('"8791"'));

// Preview hasil anti-blank streaming (bug: hasil putar blank, durasi panjang)
cek('preview hasil streaming file Range bukan blob penuh',
  html.includes("+'/file'") && html.includes('vHasil.onloadeddata'));
cek('agent VPS HEAD dan Range 206',
  agent.includes('def do_HEAD') && agent.includes('status = 206') &&
  agent.includes('Accept-Ranges') && agent.includes('Content-Range'));

// Voice Jawa medok + penerjemah bahasa mengikuti pilihan
cek('voice Jawa medok Ngapak perempuan',
  html.includes('Jawa medok Ngapak perempuan') && html.includes('id="voSuara"') &&
  html.includes('Dengar contoh suara'));
cek('penerjemah deteksi bahasa dan tujuan tampil',
  html.includes('id="bahasaTerdeteksi"') && html.includes('Bahasa tujuan:') &&
  html.includes('id="btnTerjemahVo"'));

// Download hasil
cek('download hasil SK bisa diubah',
  html.includes('id="btnUnduhHasil"') && html.includes('namaFileHasil') &&
  html.includes('id="namaHasil"'));

// Dokumen agent bug itu sendiri lengkap
cek('dokumen SapuBug jobdesk cara panggil tes regresi',
  dokumen.includes('SapuBug') && dokumen.includes('## Jobdesk') &&
  dokumen.includes('## Cara panggil') && dokumen.includes('tes-regresi-bug.js') &&
  dokumen.includes('studio-klip-mang-ojay') && dokumen.includes('rename/akses Muse/Public/push') && dokumen.includes('MIT'));

// Tombol AI Buat Clip bermasalah (2026-12-22): error tidak boleh diam,
// alamat lama non-tunnel tidak menimpa tunnel bawaan, 401/403 dijelaskan.
cek('tombol AI Buat Clip error tertangkap dan ditampilkan',
  html.includes('jalankanAiKlip().catch') &&
  html.includes('AI Buat Clip gagal: '));
cek('alamat lama non-tunnel tidak menimpa tunnel bawaan',
  html.includes('trycloudflare\\.com/.test(_alamatTersimpan)'));
cek('render 401 403 token dijelaskan agent lama',
  html.includes('token pemilik tidak cocok')&&html.includes('mode publik 5x/hari'));

// Teks Dapur AI lama (2026-12-22): tidak boleh ada lagi jalur privat lama,
// placeholder lama, atau tombol salin/kirim agent yang membingungkan.
cek('Dapur AI tanpa teks jalur privat lama',
  !/Tailscale|hermes-wb|nama-tailnet|tailnet/i.test(html));
cek('Dapur AI tunnel amal terisi + token pemilik opsional',
  html.includes('value="https://regulations-discovered-bobby-ethernet.trycloudflare.com/clip"') &&
  html.includes('gratis untuk umum (amal) tanpa token') &&
  html.includes('Token pemilik (opsional, 1 token untuk selamanya'));
cek('tunnel lama tersimpan dimigrasikan ke tunnel baru',
  html.includes("_alamatTersimpan==='https://heel-insurance-scored-relaxation.trycloudflare.com/clip'") &&
  html.includes("_alamatTersimpan==='https://injection-connector-switched-observe.trycloudflare.com/clip'") &&
  html.includes("_alamatTersimpan==='https://basic-residence-works-vegas.trycloudflare.com/clip'") &&
  html.includes("localStorage.setItem('studioKlipAlamatAgent','https://regulations-discovered-bobby-ethernet.trycloudflare.com/clip')"));
cek('tombol salin/kirim agent yang tidak kepakai sudah dihapus',
  !html.includes('btnSalinTugasAgent') && !html.includes('btnKirimAgent') &&
  !html.includes('jawabanAgent') && !html.includes('btnPakaiJawabanAgent'));

// Perbaikan zip pemilik digabung 2026-12-22 tanpa regresi amal/tunnel:
// VO VPS, ASS 200 segmen, cancel semua tahap, polling/resume, anti-XSS,
// CSP, file HMAC; yang ditolak: jalur privat lama, token agent di URL,
// panel salin/kirim agent, antrean lebih dari satu, batas amal longgar.
const headers = fs.readFileSync(__dirname + '/_headers', 'utf8');
cek('merge VO disintesis VPS masuk file',
  html.includes('suaraMode:modeSuaraHasil') && html.includes('segmenVo:segmenSubtitleHasil') &&
  agent.includes('_sintesis_vo') && agent.includes('espeak-ng') && agent.includes('flite'));
cek('merge audio terkeras dan peringatan bisu',
  agent.includes('_pilih_audio') && agent.includes('volumedetect') &&
  agent.includes('tidak punya stream audio') && html.includes('status.peringatan'));
cek('merge subtitle ASS maks 200 tidak tumpang tindih',
  agent.includes('_tulis_ass') && agent.includes('[:200]') &&
  html.includes('segmenMentah[i+1].mulai'));
cek('merge cancel semua tahap dan abort upload reset bar',
  agent.includes('_job_update_aktif') && agent.includes('_job_dibatalkan(job_id)') &&
  html.includes('xhrUploadVps.abort()'));
cek('merge polling retry resume job sesudah reload',
  html.includes('gagalJaringan>20') && html.includes('lanjutkanJobRenderTersimpan'));
cek('merge anti-XSS dan CSP security headers',
  html.includes('function escapeHtml') &&
  headers.includes('Content-Security-Policy') &&
  headers.includes('X-Content-Type-Options: nosniff') &&
  headers.includes('Referrer-Policy'));
cek('merge suara semua kanal dan gerak timeout jujur',
  html.includes('buf.numberOfChannels') && html.includes('gagalBaca=true;resolve()'));
cek('merge style manual menang atas saran link',
  html.includes('diubahManual.gayaKlip?dapur.gayaKlip'));
cek('merge file hasil HMAC dan token pemilik Bearer saja',
  agent.includes('def tanda_file(') && agent.includes('fileSig') &&
  html.includes('status.fileSig') && !html.includes('X-Studio-Token') &&
  !agent.includes('X-Studio-Token') && !html.includes('tokenQueryAgent'));
cek('merge batas amal tetap satu antrean 100MB 3menit 5hari',
  agent.includes('satu antrean render sedang jalan') &&
  agent.includes('"STUDIO_KLIP_MAX_UPLOAD_MB", "100"') &&
  agent.includes('"STUDIO_KLIP_MAX_DURASI_CLIP_DETIK", "180"') &&
  agent.includes('"STUDIO_KLIP_RATE_RENDER_PER_HARI", "5"') &&
  !agent.includes('MAKS_ANTRE'));

cek('render macet 0% dilarang: preflight tunnel gagal cepat jujur',
  html.includes("mengecek tunnel VPS sebelum upload") &&
  html.includes("tunnel VPS tidak menjawab dalam 12 detik"));
cek('render macet dilarang: watchdog stall upload 25 detik + heartbeat',
  html.includes('upload ke VPS macet: tidak ada data terkirim selama 25 detik') &&
  html.includes('detakUpload'));
cek('render macet dilarang: polling status timeout 15 detik',
  html.includes('ctrlPoll') && html.includes('15000'));
cek('render 0% selalu berketerangan tahap/alasan',
  html.includes('menunggu analisis sorotan selesai') &&
  html.includes('render belum jalan — insert file video'));
cek('agent terima prefiks /clip/ dari app cache lama',
  agent.includes('_normalkan_jalur') && agent.includes('startswith("/clip/")'));

// Render dari link platform (pemilik menegaskan harus bisa, 2026-12-22):
// checkbox milik -> POST /render-link -> yt-dlp VPS -> ffmpeg VPS ->
// preview/download yang sama; kuota amal/token pemilik tidak berubah.
cek('render link endpoint dan alur yt-dlp ke ffmpeg',
  html.includes("alamat.url+'/render-link'") &&
  agent.includes('def tangani_render_link_post') &&
  agent.includes('def _render_link_job') &&
  agent.includes('"--download-sections"') &&
  agent.includes('_render_job(job_id, sumber, opsi_render)'));
cek('render link host tertutup anti-SSRF dan tanpa login cookie',
  agent.includes('HOST_LINK_IZIN') &&
  agent.includes('def validasi_url_link') &&
  !agent.includes('--cookies') &&
  !agent.includes('cookies-from-browser'));
cek('render link progres unduh lalu render tidak mundur',
  agent.includes('status="mengunduh"') &&
  agent.includes('_persenAwal=45') &&
  html.includes('yt-dlp VPS mengunduh potongannya'));
cek('render link kuota amal dan token pemilik tetap',
  agent.includes('def tangani_render_link_post') &&
  agent.includes('rate_ok("render", RATE_RENDER_PER_HARI, 86400)') &&
  html.includes('headerTokenPemilik()'));

console.log(lulus + '/' + (lulus + gagal) + ' lulus');
process.exit(gagal ? 1 : 0);
