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

console.log(lulus + '/' + (lulus + gagal) + ' lulus');
process.exit(gagal ? 1 : 0);
