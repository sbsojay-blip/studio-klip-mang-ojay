const fs=require('fs');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const js=html.match(/<script>([\s\S]*)<\/script>/)[1];
const m={exports:{}}; new Function('module','exports',js)(m,m.exports);
const e=m.exports;
let lulus=0,gagal=0;
function cek(nama,kondisi){ if(kondisi){lulus++;console.log('LULUS',nama);}else{gagal++;console.log('GAGAL',nama);} }

// Tahap 1 Klip Viral
const transkrip=[
 '00:00:05 Selamat datang kembali di podcast ini',
 '00:01:10 Rahasia terbesar yang tidak pernah diceritakan orang adalah kesalahan ini',
 '00:03:20 Kenapa 90 persen orang gagal dan rugi juta-jutaan?',
 '00:05:00 Cara gratis yang wajib dicoba pertama kali',
 '00:07:30 Obrolan biasa saja tanpa hook',
 '00:09:00 Fakta mengejutkan bukti untung 3 miliar'
].join('\n');
let a=e.analisa(transkrip,3,60,'rahasia');
cek('tahap1 memilih 3 klip',!a.error&&a.klip.length===3);
cek('tahap1 urut waktu',a.klip[0].mulai<a.klip[1].mulai&&a.klip[1].mulai<a.klip[2].mulai);
cek('tahap1 hook rahasia terpilih',a.klip.some(k=>k.hook.toLowerCase().includes('rahasia')));
cek('tahap1 transkrip kosong ditolak',!!e.analisa('',5,60,'').error);
let cmd=e.perintahPotong('https://www.youtube.com/watch?v=abc',a.klip,'speed');
cek('tahap1 perintah yt-dlp segmen',cmd.includes('yt-dlp --download-sections'));
cek('tahap1 perintah ffmpeg vertikal',cmd.includes('1080:1920'));

// Tahap 2 Clip Motion
let mo=e.buatInstruksi({milik:true,sumber:'https://www.youtube.com/watch?v=abc',mulai:'01:10',selesai:'02:10',musik:'music.wav',vol:18,gaya:'L01',brief:'promo kopi',bahasa:'Indonesia',font:'Montserrat'});
cek('tahap2 instruksi tanpa error',!mo.error&&mo.durasi===60);
cek('tahap2 ducking musik ada',mo.teks.includes('sidechaincompress'));
cek('tahap2 template L01 disebut',mo.teks.includes('Kinetic Typography'));
cek('tahap2 tanpa milik ditolak',!!e.buatInstruksi({milik:false,sumber:'x',mulai:'0:10',selesai:'0:40'}).error);
cek('tahap2 rentang terbalik ditolak',!!e.buatInstruksi({milik:true,sumber:'x',mulai:'2:00',selesai:'1:00'}).error);

// Tahap 3 Gaya Klip
let g=e.buatResep('highlight','tiktok','Rahasia hemat pupuk','pupuk, sawit',true);
cek('tahap3 resep tanpa error',!g.error&&g.platform==='TikTok');
cek('tahap3 cover huruf besar',g.cover==='RAHASIA HEMAT PUPUK');
cek('tahap3 caption hashtag topik',g.caption.includes('#pupuk')&&g.caption.includes('#sawit'));
cek('tahap3 ffmpeg takarir',g.ffmpeg.includes('subtitles=takarir.srt'));
let gg=e.buatResep('gaming','shorts','Main bareng','game',true);
cek('tahap3 gaming split 38/62',gg.ffmpeg.includes('vstack'));
cek('tahap3 tanpa milik ditolak',!!e.buatResep('highlight','tiktok','x','',false).error);

// Tahap 4 Batch Shorts
let b=e.rencanaBatch(60,2,60,'TikTok','manual',true,0);
cek('tahap4 60 menit jadi 7 klip 4 hari',b.ok&&b.jumlah===7&&b.hari===4);
let b2=e.rencanaBatch(60,2,60,'TikTok','manual',true,5);
cek('tahap4 memakai jumlah klip tahap1',b2.jumlah===5&&b2.hari===3);
cek('tahap4 tanpa milik ditolak',e.rencanaBatch(60,2,60,'TikTok','manual',false).ok===false);
cek('tahap4 API diperingatkan berbayar',e.rencanaBatch(60,2,60,'TikTok','api',true).otakTeks.includes('berbayar'));

// Paket lengkap saling melengkapi
let p=e.buatPaket({milik:true,sumber:'https://www.youtube.com/watch?v=abc',transkrip:transkrip,
 jumlah:3,durasiKlip:60,catatan:'rahasia',gayaPotong:'capcut',musik:'music.wav',vol:18,
 templateMotion:'L03',brief:'klip podcast',bahasa:'Indonesia',font:'Montserrat',
 gayaKlip:'podcast',platformKlip:'reels',judul:'',topik:'bisnis, rahasia',
 durasiVideo:60,perHari:2,platformBatch:'Instagram Reels',otak:'manual'});
cek('paket tanpa error',!p.error);
cek('paket berisi 4 tahap',p.teks.includes('TAHAP 1 MOMEN')&&p.teks.includes('TAHAP 2 MOTION')&&p.teks.includes('TAHAP 3 GAYA')&&p.teks.includes('TAHAP 4 JADWAL'));
cek('paket motion memakai rentang klip terkuat',p.teks.includes('klip terkuat '+e.fmt(p.terkuat.mulai)));
cek('paket judul gaya dari hook terkuat',p.resep.cover===p.terkuat.hook.toUpperCase().slice(0,60));
cek('paket jadwal memakai jumlah klip tahap1',p.batch.jumlah===3);
cek('paket tanpa milik ditolak',!!e.buatPaket({milik:false,transkrip:transkrip}).error);
cek('fetch render hanya ke tunnel VPS, tanpa API key tertanam',html.includes("alamat.url+'/render/")&&html.includes('tanpa secret di kode aplikasi ini')&&!html.includes('btnKirimAgent'));
cek('menu tahap 1-5 tidak tampil di permukaan',!html.includes('data-tahap')&&!html.includes('>1 Momen<')&&!html.includes('Pengaturan lanjutan')&&html.includes('<summary>🍳 Dapur AI (opsional)</summary>'));
cek('paket berisi pelengkap AutoClip',p.teks.includes('PELENGKAP AUTOCLIP')&&p.teks.includes('Smart reframing'));
cek('footer MIT + repo studio-klip-mang-ojay',html.includes('lisensi MIT')&&html.includes('https://github.com/sbsojay-blip/studio-klip-mang-ojay"')&&html.includes('>github.com/sbsojay-blip/studio-klip-mang-ojay</a>')&&!html.includes('repo sementara Private'));
cek('preset Speed/CapCut/Cinematic ada',['Speed Clip','CapCut Style','Cinematic Pro'].every(x=>html.includes(x)));
// Deteksi link otomatis lintas platform
const H='https://';
let d1=e.deteksiLink(H+'www.youtube.com/watch?v=abc123&t=1m30s');
cek('deteksi YouTube video+ID+waktu',d1.platform==='YouTube'&&d1.id==='abc123'&&d1.mulaiDetik===90&&d1.platformBatch==='YouTube Shorts');
let d2=e.deteksiLink(H+'www.youtube.com/shorts/xyz789');
cek('deteksi YouTube Shorts',d2.jenis==='Shorts'&&d2.id==='xyz789'&&d2.gayaSaran==='highlight');
let dYt=e.deteksiLink(H+'youtu.be/DVcdgR9_CV0?si=2UPdGSgp37q2O8X8');
cek('deteksi youtu.be DVcdgR9_CV0 catatan dikenali',dYt.platform==='YouTube'&&dYt.jenis==='video'&&dYt.id==='DVcdgR9_CV0'&&dYt.host==='youtu.be'&&dYt.catatan.includes('Platform YouTube dikenali')&&!dYt.catatan.includes('tidak dikenali')&&!e.teksDeteksi(dYt).includes('tidak dikenali'));
let d3=e.deteksiLink('Lihat video ini '+H+'vt.tiktok.com/ZSGabc123/ seru!');
cek('deteksi TikTok link pendek dari teks tempel',d3.platform==='TikTok'&&d3.jenis==='link pendek'&&d3.id==='ZSGabc123'&&d3.url===H+'vt.tiktok.com/ZSGabc123/');
let d4=e.deteksiLink(H+'www.tiktok.com/@mangojay/video/7300000000000000001');
cek('deteksi TikTok video+akun+ID',d4.jenis==='video'&&d4.pengguna==='@mangojay'&&d4.id==='7300000000000000001');
let d5=e.deteksiLink(H+'www.instagram.com/reel/Cabc123XYZ/');
cek('deteksi Instagram Reels',d5.platform==='Instagram'&&d5.jenis==='Reels'&&d5.id==='Cabc123XYZ'&&d5.platformBatch==='Instagram Reels');
let d6=e.deteksiLink(H+'www.facebook.com/reel/1234567890');
cek('deteksi Facebook Reels',d6.platform==='Facebook'&&d6.jenis==='Reels'&&d6.platformBatch==='Facebook Reels');
let d7=e.deteksiLink(H+'x.com/mangojay/status/1700000000000000001');
cek('deteksi X status+akun',d7.platform==='X'&&d7.id==='1700000000000000001'&&d7.pengguna==='@mangojay');
let d8=e.deteksiLink(H+'www.threads.net/@mangojay/post/Cxyz123');
cek('deteksi Threads postingan',d8.platform==='Threads'&&d8.id==='Cxyz123');
let d9=e.deteksiLink(H+'s.snackvideo.com/p/123456789');
cek('deteksi SnackVideo',d9.platform==='SnackVideo'&&d9.id==='123456789');
let d10=e.deteksiLink(H+'vimeo.com/123456789');
cek('deteksi Vimeo+gaya sinema',d10.platform==='Vimeo'&&d10.id==='123456789'&&d10.gayaSaran==='sinema');
let d11=e.deteksiLink(H+'clips.twitch.tv/AwkwardClipName');
cek('deteksi Twitch klip+gaming',d11.platform==='Twitch'&&d11.jenis==='klip'&&d11.gayaSaran==='gaming');
let d12=e.deteksiLink(H+'rumble.com/v2abcde-judul-video-saya.html');
cek('deteksi Rumble+ID+judul slug',d12.platform==='Rumble'&&d12.id==='v2abcde'&&d12.judulSaran==='Judul video saya');
let d13=e.deteksiLink(H+'www.bilibili.com/video/BV1abc123XYZ');
cek('deteksi Bilibili BV',d13.platform==='Bilibili'&&d13.id==='BV1abc123XYZ');
let d14=e.deteksiLink(H+'drive.google.com/file/d/1AbC_dEf-123/view?usp=sharing');
cek('deteksi Google Drive file+ID',d14.platform==='Google Drive'&&d14.id==='1AbC_dEf-123');
let d15=e.deteksiLink(H+'contoh.com/media/video-promo-saya.mp4');
cek('deteksi file langsung mp4',d15.platform==='File langsung'&&d15.jenis.includes('video')&&d15.judulSaran==='Video promo saya');
let d16=e.deteksiLink(H+'situs-umum.example/artikel/berita-hari-ini');
cek('deteksi situs umum jujur',d16.platform==='Situs umum'&&d16.jenis==='halaman web');
let d17=e.deteksiLink('video-saya-sendiri.mp4');
cek('deteksi file lokal',d17.platform==='File lokal'&&d17.jenis==='file video');
cek('deteksi teks tanpa link ditolak jujur',e.deteksiLink('halo apa kabar').platform==='Belum dikenali');
cek('teks deteksi menyebut gerbang milik dan batas DRM',e.teksDeteksi(d3).includes('checkbox milik/berlisensi')&&e.teksDeteksi(d3).includes('DRM'));
cek('paket berisi sumber terdeteksi',p.teks.includes('SUMBER TERDETEKSI OTOMATIS')&&p.teks.includes('YouTube'));
cek('UI deteksi otomatis ada',html.includes('hasilDeteksi')&&html.includes('dari mana saja'));
// Bonus tahap 1: potong filler per kata (pola video-use, offline)
const kataTeks=['[00:00.00-00:00.40] eee','[00:00.50-00:01.00] jadi','[00:01.10-00:01.60] jadi','[00:01.70-00:02.20] begini','[00:04.00-00:04.60] lanjut'].join('\n');
let rf=e.rencanaPotongFiller(kataTeks);
cek('filler eee dibuang',rf.ok&&rf.buang.some(b=>b.kata==='eee'&&b.alasan==='filler'));
cek('filler kata diulang dibuang',rf.buang.some(b=>b.alasan.includes('diulang')));
cek('filler jeda panjang dipangkas jadi 2 segmen',rf.simpan.length===2&&rf.hematDetik>1);
cek('filler perintah ffmpeg fade 30ms',e.perintahFfmpegFiller(rf).includes('afade=t=in:st=0:d=0.03'));
cek('filler transkrip kosong ditolak jujur',!e.rencanaPotongFiller('').ok);
cek('filler di kode agent tanpa formulir tampil',typeof e.rencanaPotongFiller==='function'&&!html.split('<script>')[0].includes('btnFiller'));

// Audit tim: keamanan perintah, validasi, deteksi varian, filler tepi
let cmdJahat=e.perintahPotong("https://www.youtube.com/watch?v=x';rm -rf ~;'",a.klip,'speed');
cek('quote shell link jahat tidak memecah perintah',cmdJahat.includes("'\\''")&&!cmdJahat.includes('"https://'));
cek('parseWaktu 99:99 ditolak',e.parseWaktu('99:99')===null&&e.parseWaktu('-1:00')===null);
cek('analisa jumlah negatif tidak crash',!e.analisa(transkrip,-3,60,'').error);
cek('analisa SRT diterima',!e.analisa('1\n00:00:05,000 --> 00:00:09,000\nRahasia terbesar terbongkar\n',2,60,'').error);
cek('hook batas kata: ruang bukan uang',e.analisa('00:00:05 ruang tamu yang luas sekali untuk keluarga besar kami',1,60,'').klip[0].skor<2);
cek('deteksi link tanpa skema',e.deteksiLink('youtube.com/watch?v=abc123').platform==='YouTube');
cek('deteksi IG user/reel',e.deteksiLink(H+'www.instagram.com/mangojay/reel/Cabc/').jenis==='Reels');
cek('deteksi X i/web/status',e.deteksiLink(H+'x.com/i/web/status/123').id==='123');
cek('deteksi Threads /t/',e.deteksiLink(H+'www.threads.net/t/Cxyz').jenis==='postingan');
cek('deteksi FB grup + fbreels',(()=>{let d=e.deteksiLink(H+'www.facebook.com/groups/123/posts/456');return d.jenis==='postingan grup'&&d.platformKlip==='fbreels';})());
cek('deteksi Rumble kanal bukan video',e.deteksiLink(H+'rumble.com/c/KanalSaya').jenis==='kanal');
cek('host spoof snackvideo ditolak',e.deteksiLink(H+'snackvideo.evil.example/p/1').platform!=='SnackVideo');
cek('paket sumber profil ditolak',!!e.buatPaket({milik:true,sumber:H+'www.instagram.com/mangojay/',transkrip:transkrip}).error);
cek('resep fbreels + hashtag bersih',(()=>{let r=e.buatResep('highlight','fbreels','Judul','#pupuk, a/b',true);return r.platform==='Facebook Reels'&&r.caption.includes('#pupuk')&&!r.caption.includes('##')&&r.caption.includes('#ab');})());
cek('warna ASS kuning jadi BGR',e.warnaAss('#FFE600')==='00E6FF'&&e.buatResep('highlight','tiktok','x','',true).ffmpeg.includes('PrimaryColour=&H00E6FF&'));
cek('gaming ada takarir',gg.ffmpeg.includes('subtitles=takarir.srt'));
cek('batch klipDetik NaN ditolak',e.rencanaBatch(60,2,NaN,'TikTok','manual',true).ok===false);
cek('batch kapasitas video pendek',e.rencanaBatch(1,2,60,'TikTok','manual',true,30).jumlah===1);
cek('filler semua filler ditolak',!e.rencanaPotongFiller('[00:00.00-00:00.40] eee\n[00:00.50-00:00.90] umm').ok);
cek('filler multi-kata bagi rata',(()=>{let r=e.rencanaPotongFiller('[00:00.00-00:03.00] halo eee dunia');return r.ok&&r.buang.length===1&&r.simpan.length>=1;})());
cek('UI salin+aria+label for ada',html.includes('aria-live')&&html.includes('for="sumber"')&&html.includes('salinTeks'));

cek('profil TikTok/FB ditolak sebagai bukan video',e.deteksiLink(H+'www.tiktok.com/@mangojay').jenis==='profil'&&e.deteksiLink(H+'www.facebook.com/mangojay').jenis==='profil');
cek('sumber halaman/dokumen ditolak',!!e.sumberDitolak(H+'www.youtube.com/')&&!!e.sumberDitolak(H+'docs.google.com/document/d/abc/edit'));

// Bonus tahap 3: pembicara aktif + subtitle naik kelas + B-roll (pola Studio Maliki)
let nk=e.rencanaNaikKelas('Rahasia hemat yang wajib dicoba','rahasia, hemat','pixabay',true);
cek('naik kelas gerak mulut + yang ketawa tidak disorot',!nk.error&&nk.teks.includes('gerak mulut')&&nk.teks.includes('ketawa'));
cek('naik kelas kamera pindah bingkai lompat',nk.teks.includes('shot change')&&nk.teks.includes('ruang kosong'));
cek('naik kelas kata penting hijau ASS',nk.teks.includes('kata penting hijau')||nk.teks.includes('Kata penting hijau'));
cek('naik kelas emoji + judul pembuka',nk.emoji.length>0&&nk.teks.includes('Judul pembuka 2 detik'));
cek('naik kelas B-roll Pixabay kunci sendiri jangan tempel',nk.teks.includes('Pixabay')&&nk.teks.includes('jangan tempel kunci'));
cek('naik kelas tanpa milik ditolak, tanpa formulir tampil',!!e.rencanaNaikKelas('x','','sendiri',false).error&&!html.split('<script>')[0].includes('btnNaikKelas'));
cek('B-roll zoompan d=1 bukan d=150',nk.teks.includes(':d=1:')&&!nk.teks.includes(':d=150:'));
cek('paket berisi pembicara aktif + subtitle naik kelas',p.teks.includes('Pembicara aktif')&&p.teks.includes('Subtitle naik kelas'));


// Tahap 5 jasa & lisensi (pola 5 repo gratis @aishift.id)
let j1=e.buatPenawaranJasa({jenis:'klip',jumlah:10,harga:50000,klien:'Podcast Kopi'});
cek('jasa klip total harga benar',j1.total===500000&&j1.teks.includes('Rp500.000')&&j1.teks.includes('MIT'));
let j2=e.buatPenawaranJasa({jenis:'massal',jumlah:70,harga:10000,ukuranTim:'besar'});
cek('jasa massal perusahaan >3 stop lisensi Remotion',j2.peringatan&&j2.teks.includes('STOP DULU')&&j2.teks.includes('bukan MIT'));
let j3=e.buatPenawaranJasa({jenis:'sosmed',jumlah:30,harga:0});
cek('jasa sosmed AGPL + harga tidak dikarang',j3.teks.includes('AGPL-3.0')&&j3.teks.includes('belum diisi'));
cek('jasa website OpenHands MIT otak sendiri',e.buatPenawaranJasa({jenis:'website',jumlah:1,harga:1}).teks.includes('OpenHands'));
cek('jasa novel MuMu GPL',e.buatPenawaranJasa({jenis:'novel',jumlah:1,harga:1}).teks.includes('GPL-3.0'));
cek('paket lengkap berisi tahap 5 jasa',p.teks.includes('TAHAP 5 JASA'));
cek('fungsi jasa di kode agent tanpa formulir tampil',typeof e.buatPenawaranJasa==='function'&&!html.split('<script>')[0].includes('btnJasa'));


// Perpustakaan Maliki: paket siap posting + gaya baru (pola nonkomersial, orisinal)
let sp=e.rencanaSiapPosting({milik:true,judul:'Rahasia hemat pupuk',topik:'pupuk, sawit',jumlah:5,durasiVideo:90,subtitle:'off',rasio:'45',transkrip:transkrip});
cek('siap posting sampul+unggahan per klip',!sp.error&&sp.teks.includes('klip-NN-sampul.jpg')&&sp.teks.includes('klip-NN-unggahan.txt'));
cek('siap posting geser batas 1 detik render satu klip',sp.teks.includes('per 1 detik')&&sp.teks.includes('klip itu saja'));
cek('siap posting subtitle OFF judul tetap',sp.subtitleOff&&sp.teks.includes('Subtitle OFF')&&sp.teks.includes('judul pembuka tetap'));
cek('siap posting rasio 4:5 + loudness -14 LUFS',sp.rasio45&&sp.teks.includes('1080x1350')&&sp.teks.includes('-14 LUFS'));
cek('siap posting video >40 analisa per bagian + cache',sp.teks.includes('>40')&&sp.teks.includes('per bagian')&&sp.teks.includes('tidak diunduh ulang'));
cek('siap posting konten suara WAV+SRT + lisensi nonkomersial',sp.teks.includes('WAV + subtitle SRT')&&sp.teks.includes('dilarang dijual lagi'));
cek('cek klaim angka karangan ditolak',!e.cekKlaimJudul('Untung 777 juta sebulan',transkrip).ok);
cek('cek klaim judul tanpa angka lulus',e.cekKlaimJudul('Rahasia hemat pupuk',transkrip).ok);
cek('siap posting tanpa milik ditolak, tanpa formulir tampil',!!e.rencanaSiapPosting({milik:false}).error&&!html.split('<script>')[0].includes('btnSiapPosting'));
cek('gaya baru limebox/hookneon/serif/kertas/split',!e.buatResep('limebox','tiktok','x','',true).error&&!e.buatResep('hookneon','tiktok','x','',true).error&&!e.buatResep('serifelegan','tiktok','x','',true).error&&!e.buatResep('kertassobek','tiktok','x','',true).error&&e.buatResep('splitpodcast','tiktok','x','',true).ffmpeg.includes('vstack'));
cek('paket berisi paket siap posting',p.teks.includes('Paket siap posting'));

// Hasilkan video langsung di HP: upload, preview, potong 9:16, preview hasil, unduh
let rv=e.validasiRentangVideo(2,8,20);
cek('video HP rentang valid',!rv.error&&rv.durasi===6);
cek('video HP rentang terbalik ditolak',!!e.validasiRentangVideo(8,2,20).error);
cek('video HP selesai dipangkas durasi',e.validasiRentangVideo(18,99,20).selesai===20);
let bBlur=e.hitungBingkai916(1280,720,'blur',720,1280);
cek('video HP blur gambar utuh 720 lebar',Math.round(bBlur.depan.w)===720&&Math.round(bBlur.depan.h)===405&&bBlur.latar.h===1280);
let bCrop=e.hitungBingkai916(1280,720,'crop',720,1280);
cek('video HP crop penuh 9:16',Math.round(bCrop.depan.h)===1280&&bCrop.depan.w>720);
cek('video HP mime MP4 didahulukan',e.ekstensiEkspor(e.pilihMimeEkspor(()=>true))==='mp4');
cek('video HP mime WebM bila MP4 tak didukung',e.pilihMimeEkspor(m=>m.includes('webm')).includes('webm'));
cek('video HP nama hasil bersih + ekstensi',e.namaFileHasil('SK hasil/ku.mp4','video/webm')==='SK-hasil-ku.webm');
cek('UI video HP upload+preview sumber+hasil+unduh',html.includes('id="fileVideo"')&&html.includes('id="videoSumber"')&&html.includes('id="videoHasil"')&&html.includes('Preview hasil — putar dulu sebelum unduh')&&html.includes('id="btnUnduhHasil"'));
cek('UI video jujur yt-dlp VPS DRM render MP4',html.includes('yt-dlp VPS')&&html.includes('DRM')&&html.includes('Hasil render VPS berupa MP4'));
cek('render berat di VPS bukan HP',html.includes("alamat.url+'/render'")&&html.includes('HP tidak merender')&&html.includes('Render Manual di VPS')&&!html.includes("$('btnRenderHp').onclick=async function(){\n  if(sedangRender)return;\n  if(!videoSumber.src)"));
cek('render VPS upload progress poll preview download',html.includes('xhr.upload.onprogress')&&html.includes("'/render/'+jobRenderVps+'/file'")&&html.includes('preview hasil siap diputar sebelum download'));
cek('preview hasil streaming anti-blank durasi panjang',html.includes('streaming, durasi panjang tidak membebani HP')&&html.includes('vHasil.onloadeddata')&&html.includes("new Blob([blob],{type:'video/mp4'})")&&!html.includes('var blob=await respFile.blob()'));

// Alur link -> preview embed -> AI momen -> clip preview + unduh
let embYt=e.embedDariLink(e.deteksiLink(H+'youtu.be/DVcdgR9_CV0?si=x'),'studio-klip.pages.dev');
cek('embed YouTube preview resmi',embYt.src.includes('youtube-nocookie.com/embed/DVcdgR9_CV0'));
let embTt=e.embedDariLink(e.deteksiLink(H+'www.tiktok.com/@a/video/7300000000000000001'),'studio-klip.pages.dev');
cek('embed TikTok vertikal',embTt.src.includes('tiktok.com/embed/v2/7300000000000000001')&&embTt.vertikal);
let embIg=e.embedDariLink(e.deteksiLink(H+'www.instagram.com/reel/ABC123xyz/'),'studio-klip.pages.dev');
cek('embed Instagram Reels',embIg.src.includes('instagram.com/reel/ABC123xyz/embed'));
cek('link pendek TikTok tanpa embed jujur',e.embedDariLink(e.deteksiLink(H+'vt.tiktok.com/ZSGabc/'),'x')===null);
cek('UI alur preview link + AI klip',html.includes('id="previewLink"')&&html.includes('Preview link — tonton dulu di sini')&&html.includes('id="btnAiKlip"')&&html.includes('🤖 AI Buat Clip'));
cek('UI AI jujur link platform diambil yt-dlp VPS',html.includes('Link platform milik/berlisensi diambil yt-dlp di VPS'));

// Satu pintu: agent AI lokal, lima tahap di pengaturan lanjutan
cek('satu pintu tombol AI Buat Clip + status agent',html.includes('id="btnAiKlip"')&&html.includes('id="statusAgent"')&&html.includes('Agent Pendeteksi')&&html.includes('Agent Pembuat Clip'));
cek('lima tahap bukan formulir utama, dapur AI tertutup di atas AI Buat Clip',html.includes('id="pengaturanLanjutan"')&&html.indexOf('id="panelSorotan"')<html.indexOf('id="pengaturanLanjutan"')&&html.indexOf('id="pengaturanLanjutan"')<html.indexOf('id="btnAiKlip"')&&!html.includes('id="pengaturanLanjutan" open'));
cek('agent jujur lokal bukan cloud',html.includes('Analisis sorotan ringan berjalan di perangkat ini')&&html.includes('rendering berat di VPS LightVela pemilik'));
let je=e.pilihJendelaEnergi([0,0,1,1,1,0,0],1.5,0.5);
cek('agent momen energi memilih jendela terhidup',je.mulai===1&&je.selesai===2.5);

// Style DNA + Brand (tutorial AI video editor Fuad Makarim)
let sd=e.buatStyleDNA({referensi:H+'www.youtube.com/shorts/aaa\n'+H+'www.youtube.com/shorts/bbb\n'+H+'www.youtube.com/shorts/ccc',namaBrand:'Mang Ojay',penonton:'pemula, santai',jamPosting:'16:00',starterStyle:'Pixel Tales',labelAi:true,kontenAnak:false});
cek('style dna 3 referensi cukup',sd.cukupReferensi&&sd.jumlahReferensi===3);
cek('style dna 16 elemen',sd.elemen===16&&sd.teks.includes('16 ELEMEN')&&sd.teks.includes('Tempo potongan'));
cek('style dna terukur vs tebakan jujur',sd.teks.includes('TERUKUR')&&sd.teks.includes('TEBAKAN (wajib dicek ulang'));
cek('style dna 3 gerbang approve',sd.teks.includes('Gerbang 1 NASKAH')&&sd.teks.includes('Gerbang 2 STORYBOARD')&&sd.teks.includes('Gerbang 3 VIDEO FINAL'));
cek('style dna loudness -14 LUFS + brand diingat',sd.teks.includes('-14 LUFS')&&sd.teks.includes('Mang Ojay')&&sd.teks.includes('maks 1 video/hari/brand'));
let sd1=e.buatStyleDNA({referensi:H+'www.youtube.com/shorts/aaa'});
cek('style dna 1 referensi diperingatkan',!sd1.cukupReferensi&&sd1.teks.includes('satu video bisa kebetulan'));
cek('UI style dna satu pintu opsional',html.includes('id="styleDnaBrand"')&&html.includes('id="btnStyleDna"')&&html.indexOf('id="pengaturanLanjutan"')<html.indexOf('id="styleDnaBrand"')&&html.indexOf('id="styleDnaBrand"')<html.indexOf('id="btnAiKlip"'));
// Guideline angka (video Style DNA Fuad: 2,3 kata/detik, ~3 hard cut, biru makna oranye aksi)
let sdAngka=e.buatStyleDNA({referensi:'',tempoKata:2.3,hardCut:3,warnaMakna:'#2563EB',warnaAksi:'#F97316'});
cek('guideline angka masuk teks',sdAngka.teks.includes('GUIDELINE ANGKA')&&sdAngka.teks.includes('2.3 kata/detik')&&sdAngka.teks.includes('3 hard cut')&&sdAngka.angka.warnaMakna==='#2563eb');
cek('guideline angka bawaan aman',e.angkaGuideline({tempoKata:99,hardCut:-5,warnaMakna:'merah'}).tempoKata===2.3&&e.angkaGuideline({}).hardCut===3);
let kons=e.cekKonsistensiStyle({teks:'satu dua tiga empat lima enam tujuh delapan sembilan sepuluh sebelas',durasiDetik:5,tempoKata:2.3,hardCut:3});
cek('cek konsistensi tempo terukur',kons.terukur&&kons.tempoAktual===2.2&&kons.konsisten&&kons.teks.includes('konsisten dengan guideline'));
let konsLambat=e.cekKonsistensiStyle({jumlahKata:10,durasiDetik:10,tempoKata:2.3});
cek('cek konsistensi lambat terdeteksi',konsLambat.terukur&&!konsLambat.konsisten&&konsLambat.teks.includes('lebih lambat'));
cek('cek konsistensi tanpa transkrip jujur',!e.cekKonsistensiStyle({}).terukur&&e.cekKonsistensiStyle({}).teks.includes('belum terukur'));
cek('UI guideline angka tanpa menu baru',html.includes('id="tempoKata"')&&html.includes('id="hardCut"')&&html.indexOf('id="tempoKata"')>html.indexOf('id="styleDnaBrand"')&&html.includes('guideline angka dibaca di awal sesi'));

// Satu tempat masuk profesional: tempel link + insert video satu bar, preview sesudahnya
cek('satu bar masuk tempel+insert',html.includes('id="barMasuk"')&&html.includes('id="btnInsertVideo"')&&html.indexOf('id="fileVideo"')<html.indexOf('id="sumber"')&&html.indexOf('id="sumber"')<html.indexOf('id="hasilDeteksi"'));
cek('preview sesudah bar sebelum AI',html.indexOf('id="barMasuk"')<html.indexOf('id="kotakPreviewLink"')&&html.indexOf('id="kotakPreviewLink"')<html.indexOf('id="btnAiKlip"')&&html.indexOf('id="videoSumber"')<html.indexOf('id="btnAiKlip"'));
cek('tidak ada upload terpisah kedua',html.split('id="fileVideo"').length===2&&!html.includes('Upload video dari HP (atau tempel link di atas)'));
cek('seret file ke bar diterima',html.includes('terimaFileMasuk')&&html.includes("barMasuk.addEventListener('drop'"));

// Agent sorotan: dipilih vs dilewati + alasan/skor + clip terbaik
let trSorot='00:00 Oke lanjut ke bagian berikutnya saja\n00:10 Rahasia terbesar yang wajib diketahui, 90 persen orang gagal di sini\n00:40 Kemudian kita ngobrol santai dulu ya\n01:20 Cara gratis ini ternyata berhasil dan untung besar';
let rSorot=e.analisa(trSorot,2,15,'');
let aSorot=e.analisaSorotan(trSorot,rSorot.klip,'');
cek('sorotan terpilih ada alasan+skor',aSorot.sorotan.length===2&&aSorot.sorotan.every(k=>k.skor>0&&k.alasan.length>3));
cek('clip terbaik ditandai agent',aSorot.sorotan.some(k=>k.terbaik)&&aSorot.ringkasan.includes('clip terbaik'));
cek('bagian dilewati ada alasan',aSorot.dilewati.length>=1&&aSorot.dilewati.every(d=>d.alasan.length>3&&d.selesai>d.mulai));
cek('UI panel sorotan',html.includes('id="panelSorotan"')&&html.includes('SOROTAN TERPILIH')&&html.includes('BAGIAN DILEWATI'));

cek('teks duplikat ambigu hilang',!html.includes('Upload video dari HP')&&!html.includes('Belum ada video dipilih')&&!html.includes('tidak ada file dipilih')&&!html.includes('petunjukMasuk">Satu tempat saja'));
cek('satu tombol AI Buat Clip',html.split('id="btnAiKlip"').length===2);

cek('btnMuatLink hanya file video langsung',html.includes("d.jenis==='file video langsung'")&&!html.includes("d.jenis==='file video'"));
cek('tampilan padat profesional',html.includes('linear-gradient')&&html.includes('id="kotakHasil"')&&html.includes('#btnAiKlip{background:linear-gradient'));

cek('urutan layout pemilik',html.indexOf('id="barMasuk"')<html.indexOf('id="kotakPreviewLink"')&&html.indexOf('id="kotakPreviewLink"')<html.indexOf('id="pilihStyle"')&&html.indexOf('id="pilihStyle"')<html.indexOf('id="panelSorotan"')&&html.indexOf('id="panelSorotan"')<html.indexOf('id="btnAiKlip"')&&html.indexOf('id="btnAiKlip"')<html.indexOf('id="kotakHasil"')&&html.indexOf('id="videoHasil"')<html.indexOf('id="btnUnduhHasil"'));
cek('pilih style chip di atas',html.includes('id="pilihStyle"')&&html.includes('data-gaya="highlight"')&&html.indexOf('id="pilihStyle"')<html.indexOf('id="btnAiKlip"'));

// Agent suara + gerak antar-frame
let av=e.pilihSorotanAV([0.01,0.01,0.9,0.95,0.02,0.02],[0.001,0.001,0.08,0.09,0.002,0.002],1,2,6);
cek('sorotan AV jendela suara+gerak terkuat',av.terbaik.mulai===2&&av.terbaik.skorSuara>80&&av.terbaik.skorGerak>80);
cek('sorotan AV dilewati skor+alasan',av.dilewati.length===2&&av.dilewati.every(d=>d.alasan.includes('kalah skor')));
let avGerakSaja=e.pilihSorotanAV([],[0,0,0.1,0.1],1,2,4);
cek('sorotan gerak saja tanpa suara',avGerakSaja.terbaik.mulai===2&&avGerakSaja.terbaik.skorGerak>80);
cek('UI skor suara gerak',html.includes('Skor suara')&&html.includes('Skor gerak')&&html.includes('analisaGerakVideo'));

// Agent lebih pintar: transkripsi browser + gabungan transkrip/suara/gerak + agent sendiri/VPS
let gab=e.gabungSorotan({transkrip:'00:00 Oke lanjut saja\n00:10 Rahasia terbesar wajib diketahui 90 persen gagal\n00:40 Ngobrol santai biasa',
 klipTranskrip:e.analisa('00:00 Oke lanjut saja\n00:10 Rahasia terbesar wajib diketahui 90 persen gagal\n00:40 Ngobrol santai biasa',2,15,'').klip,
 energi:[0.01,0.01,0.9,0.95,0.02,0.02],gerak:[0.001,0.001,0.08,0.09,0.002,0.002],langkah:5,durasiKlip:15,jumlah:2,durasiVideo:60});
cek('gabungan sorotan transkrip+suara+gerak ada skor komponen',!!gab&&gab.terbaik.skorTranskrip!==null&&gab.terbaik.skorSuara!==null&&gab.terbaik.skorGerak!==null&&gab.terbaik.sumberSkor.length===3);
cek('gabungan sorotan terbaik hook kuat',gab.terbaik.hook.toLowerCase().includes('rahasia'));
cek('gabungan dilewati alasan kalah skor gabungan',gab.dilewati.every(d=>d.alasan.includes('kalah skor gabungan')));
cek('alamat agent https tunnel diterima',e.validasiAlamatAgent(H+'nama-acak.trycloudflare.com/clip').ok&&e.validasiAlamatAgent(H+'nama-acak.trycloudflare.com/clip').tunnel);
cek('alamat agent localhost diterima',e.validasiAlamatAgent('http://localhost:8791/clip').ok);
cek('alamat agent http publik ditolak',!e.validasiAlamatAgent('http://vps.example.com/clip').ok);
cek('alamat agent token di alamat ditolak',!e.validasiAlamatAgent(H+'nama-acak.trycloudflare.com/clip?token=abc').ok&&!e.validasiAlamatAgent(H+'user:pass@nama-acak.trycloudflare.com/clip').ok);
let payloadAgent=e.buatPayloadAgent({sumber:'video.mp4',transkrip:'00:10 Rahasia',sorotan:gab.sorotan,dilewati:gab.dilewati,style:'podcast'});
cek('payload agent sendiri tanpa secret',payloadAgent.tugas==='analisa-sorotan-studio-klip'&&!JSON.stringify(payloadAgent).toLowerCase().includes('api_key')&&payloadAgent.sorotanLokal.length>=1);
let jawabAgent=e.parseJawabanAgent('```json\n{"mulai":70,"selesai":130,"hook":"Rahasia","alasan":"hook+suara+gerak"}\n```');
cek('jawaban agent JSON dipakai',jawabAgent.mulai===70&&jawabAgent.selesai===130&&jawabAgent.hook==='Rahasia');
cek('jawaban agent rentang rusak ditolak',!!e.parseJawabanAgent('{"mulai":130,"selesai":70}').error&&!!e.parseJawabanAgent('bukan json').error);
cek('format transkrip suara browser',e.formatTranskripSuara([{t:5,teks:'Halo dunia'},{t:70,teks:'Rahasia besar'}]).includes('00:01:10 Rahasia besar'));
cek('dukungan transkripsi browser jujur',e.dukunganTranskripsiBrowser({webkitSpeechRecognition:function(){}})&&!e.dukunganTranskripsiBrowser({}));
cek('UI transkripsi browser + render VPS satu tools, tanpa tombol salin/kirim agent',html.includes('id="btnTranskripsiBrowser"')&&html.includes('id="agentSendiri"')&&!html.includes('btnSalinTugasAgent')&&!html.includes('btnKirimAgent')&&!html.includes('jawabanAgent')&&html.indexOf('id="btnAiKlip"')<html.indexOf('id="kotakHasil"')&&html.indexOf('id="pengaturanLanjutan"')<html.indexOf('id="agentSendiri"')&&html.indexOf('id="agentSendiri"')<html.indexOf('id="btnAiKlip"'));
cek('UI agent VPS tunnel publik amal + token pemilik selamanya',html.includes('Cloudflare Quick Tunnel')&&html.includes('gratis untuk umum (amal) tanpa token')&&html.includes('5 render per hari per alamat IP')&&html.includes('statusKuotaRender')&&html.includes('tokenPemilik')&&html.includes('1 token untuk selamanya')&&html.includes('studioKlipTokenPemilik')&&html.includes('TANPA BATAS')&&html.includes('btnBuatTokenPemilik')&&html.includes('Buat token pemilik selamanya')&&html.includes("'/pair'")&&html.includes('crypto.getRandomValues')&&!html.includes('btnPairAgent'));
cek('alamat agent quick tunnel diterima',e.validasiAlamatAgent(H+'nama-acak.trycloudflare.com/clip').ok&&e.validasiAlamatAgent(H+'nama-acak.trycloudflare.com/clip').tunnel);
cek('UI skor gabungan transkrip suara gerak',html.includes('transkrip + suara + gerak')&&html.includes('Skor gabungan')&&html.includes('tampilSorotanGabungan'));
cek('dapur AI tertutup di atas AI Buat Clip',html.includes('🍳 Dapur AI')&&html.indexOf('id="panelSorotan"')<html.indexOf('id="pengaturanLanjutan"')&&html.indexOf('id="pengaturanLanjutan"')<html.indexOf('id="styleDnaBrand"')&&html.indexOf('id="aturManual"')<html.indexOf('id="btnAiKlip"')&&html.indexOf('id="btnAiKlip"')<html.indexOf('id="videoHasil"')&&html.indexOf('id="videoHasil"')<html.indexOf('id="btnUnduhHasil"'));
cek('permukaan utama urutan pemilik bar-preview-stylevoice-sorotan-dapurAI-AI-hasil-download',html.indexOf('id="barMasuk"')<html.indexOf('id="videoSumber"')&&html.indexOf('id="videoSumber"')<html.indexOf('id="pilihStyle"')&&html.indexOf('id="kotakVoiceOver"')<html.indexOf('id="panelSorotan"')&&html.indexOf('id="panelSorotan"')<html.indexOf('id="pengaturanLanjutan"')&&html.indexOf('id="pengaturanLanjutan"')<html.indexOf('id="btnAiKlip"')&&html.indexOf('id="btnAiKlip"')<html.indexOf('id="kotakHasil"')&&html.indexOf('id="kotakTranskripCepat"')>html.indexOf('id="pengaturanLanjutan"'));

// Deteksi gerak per bagian: diam lalu bergerak harus berubah skornya
let gerakDiamLaluGerak=e.gabungSorotan({transkrip:'',klipTranskrip:[],energi:[],
 gerak:[0,0,0,0,0,0,0.09,0.09,0.09,0.09,0.09,0.09],langkah:1,durasiKlip:6,jumlah:3,durasiVideo:12});
cek('gerak per bagian banyak jendela bukan satu',gerakDiamLaluGerak.jendelaAV.length>=4);
cek('skor gerak berubah diam ke bergerak',gerakDiamLaluGerak.jendelaAV[0].skorGerak===0&&gerakDiamLaluGerak.jendelaAV[gerakDiamLaluGerak.jendelaAV.length-1].skorGerak>80);
cek('sorotan terpilih karena gerak di bagian bergerak',gerakDiamLaluGerak.terbaik.mulai>=5&&gerakDiamLaluGerak.terbaik.alasan.includes('sorotan terpilih karena gerak tertinggi'));
cek('UI skor gerak per bagian antar-frame anti-macet',html.includes('SKOR GERAK PER BAGIAN')&&html.includes('sampel tersebar di seluruh video')&&html.includes('batas aman analisis 45 detik')&&html.includes('sorotan terpilih karena gerak tertinggi'));

cek('layout pemilik preview lalu setting style lalu sorotan lalu AI lalu hasil download',
 html.indexOf('id="barMasuk"')<html.indexOf('id="kotakPreviewLink"')&&
 html.indexOf('id="videoSumber"')<html.indexOf('id="pilihStyle"')&&
 html.includes('🎨 Setting style clip')&&
 html.indexOf('id="pilihStyle"')<html.indexOf('id="panelSorotan"')&&
 html.indexOf('id="panelSorotan"')<html.indexOf('id="btnAiKlip"')&&
 html.indexOf('id="btnAiKlip"')<html.indexOf('id="kotakHasil"')&&
 html.indexOf('id="videoHasil"')<html.indexOf('id="btnUnduhHasil"'));

cek('insert video label native for fileVideo',html.includes('<label class="ikonMasuk" id="btnInsertVideo" for="fileVideo"'));
cek('accept video diperluas ekstensi',html.includes('accept="video/*,.mp4,.mov,.m4v,.webm,.mkv,.3gp,.avi"'));
cek('insert ulang file sama nilai direset',html.includes("$('fileVideo').addEventListener('click',function(){this.value='';});"));
cek('preview insert umpan balik langsung',html.includes('Video masuk: ')&&html.includes('Memuat preview'));
// Rombak efektif sederhana: permukaan hanya alur utama, dapur tanpa formulir tampil
const permukaan=html.split('<script>')[0];
cek('permukaan tanpa resep/bonus/paket/jadwal/jasa/pelengkap',!['Resep render','Bonus tahap','Paket Siap Posting','Jadwal Batch','Penawaran Jasa','Paket Lengkap Sekali Jalan','Pelengkap AutoClip','btnGaya','btnBatch','btnJasa','btnPaket','tahap1','tahap5'].some(x=>permukaan.includes(x)));
cek('urutan permukaan satu bar-preview-style-sorotan-AI-hasil-download',
 permukaan.indexOf('id="barMasuk"')<permukaan.indexOf('id="videoSumber"')&&
 permukaan.indexOf('id="videoSumber"')<permukaan.indexOf('id="pilihStyle"')&&
 permukaan.indexOf('id="pilihStyle"')<permukaan.indexOf('id="panelSorotan"')&&
 permukaan.indexOf('id="panelSorotan"')<permukaan.indexOf('id="btnAiKlip"')&&
 permukaan.indexOf('id="btnAiKlip"')<permukaan.indexOf('id="videoHasil"')&&
 permukaan.indexOf('id="videoHasil"')<permukaan.indexOf('id="btnUnduhHasil"'));
cek('fungsi dapur tetap di kode agent',typeof e.buatPaket==='function'&&typeof e.buatResep==='function'&&typeof e.rencanaBatch==='function'&&html.includes('var dapur={'));
// Voice over AI natural dari transkrip/subtitle
const suaraContoh=[
 {name:'eSpeak Indonesian Robot',lang:'id-ID',localService:true},
 {name:'Google Bahasa Indonesia',lang:'id-ID',localService:false},
 {name:'Microsoft Damayanti Online (Natural) - Indonesian',lang:'id-ID',localService:false},
 {name:'English Natural',lang:'en-US',localService:false}
];
cek('vo suara natural Indonesia dipilih bukan robot',e.pilihSuaraTerbaik(suaraContoh).name.includes('Natural')&&e.skorSuaraNatural(suaraContoh[2])>e.skorSuaraNatural(suaraContoh[0]));
cek('vo urutan suara natural di depan',e.urutSuaraNatural(suaraContoh)[0].name.includes('Damayanti')&&e.labelSuaraNatural(suaraContoh[2]).includes('natural'));
let segVo=e.segmenVoiceOver('00:00 Pembuka biasa\n00:10 Rahasia terbesar wajib diketahui\n00:20 Cara gratis ini berhasil\n01:00 Penutup lain',10,30,'');
cek('vo segmen transkrip rentang clip',segVo.length===2&&segVo[0].offset===0&&segVo[1].offset===10&&segVo[0].teks.includes('Rahasia'));
cek('vo teks subtitle SRT bersih',e.teksVoiceOver('1\n00:00:10,000 --> 00:00:14,000\nHalo <b>dunia</b>\n',10,20,'')==='Halo dunia');
cek('vo cadangan hook bila transkrip kosong',e.teksVoiceOver('',0,10,'Hook cadangan')==='Hook cadangan');
cek('vo tempo nyaman dibatasi',e.tempoVoiceOver('satu dua tiga empat lima',10)>=0.82&&e.tempoVoiceOver(Array(100).fill('kata').join(' '),10)<=1.18);
cek('UI vo padat di setting style bawah preview',html.indexOf('id="videoSumber"')<html.indexOf('id="pilihStyle"')&&html.indexOf('id="pilihStyle"')<html.indexOf('id="kotakVoiceOver"')&&html.indexOf('id="kotakVoiceOver"')<html.indexOf('id="panelSorotan"')&&html.includes('id="voSuara"')&&html.includes('id="btnDengarVo"')&&html.includes('Dengar contoh suara'));
cek('UI vo jujur natural dan batas file',html.includes('paling natural')&&html.includes('bukan asal robot')&&html.includes('disintesis TTS di VPS')&&html.includes('suaraMode:modeSuaraHasil')&&html.includes('voMasukFile'));
cek('vo masuk render terjadwal ducking',html.includes('segmenSubtitle:segmenSubtitleHasil')&&html.includes('speechSynthesis'));
// Progress analisis + rendering persentase terlihat
cek('UI progress analisis rendering persen',html.includes('id="kotakProgres"')&&html.includes('id="progresAnalisis"')&&html.includes('id="persenAnalisis"')&&html.includes('id="progresRender"')&&html.includes('id="persenRender"')&&html.includes('id="detailProgres"'));
cek('progress analisis suara gerak bertahap',html.includes('setProgresAnalisis(14')&&html.includes('menghitung energi suara bagian')&&html.includes('membaca gerak antar-frame')&&html.includes('setProgresAnalisis(100'));
cek('progress rendering VPS persen sampai selesai',html.includes('xhr.upload.onprogress')&&html.includes('setProgresRender(100')&&html.includes('rendering VPS selesai')&&!html.includes("$('progresRender').hidden=true"));
// Voice Jawa medok Ngapak perempuan diutamakan
const suaraJawaContoh=[
 {name:'Microsoft Damayanti Online (Natural) - Indonesian',lang:'id-ID',localService:false},
 {name:'Google Bahasa Indonesia Perempuan',lang:'id-ID',localService:false},
 {name:'Suara Jawa Ngapak Perempuan',lang:'jv-ID',localService:true},
 {name:'Javanese Male Natural',lang:'jv-ID',localService:false},
 {name:'eSpeak Javanese Robot',lang:'jv',localService:true}
];
cek('vo Jawa medok Ngapak perempuan dipilih',e.pilihSuaraTerbaik(suaraJawaContoh).name.includes('Ngapak Perempuan')&&e.adalahSuaraJawaMedok(suaraJawaContoh[2])&&e.adalahSuaraPerempuan(suaraJawaContoh[2]));
cek('vo label Jawa medok perempuan',e.labelSuaraNatural(suaraJawaContoh[2]).includes('Jawa medok')&&e.labelSuaraNatural(suaraJawaContoh[2]).includes('perempuan'));
cek('UI vo Jawa medok bukan halus kaku pilihan preview',html.includes('Jawa medok Ngapak perempuan')&&html.includes('bukan Jawa halus kaku')&&html.includes('id="voSuara"')&&html.includes('Dengar contoh suara')&&html.includes('kie contoh voice over'));
// AI penerjemah voice + subtitle pilihan bahasa
cek('tebak bahasa Indonesia Inggris Jawa',e.tebakBahasaTeks('Saya tidak bisa datang karena uang')==='id'&&e.tebakBahasaTeks('The secret you never knew')==='en'&&e.tebakBahasaTeks('Inyong ora bisa teka soale dhuwit')==='jv');
let medok=e.terjemahJawaMedokLokal('Saya tidak bisa datang sekarang karena uang saya belum ada');
cek('terjemah Jawa medok Ngapak lokal',medok.includes('Inyong ora bisa')&&medok.includes('saiki')&&medok.includes('dhuwit')&&medok.includes('urung'));
cek('balik Jawa medok ke Indonesia',e.balikJawaMedokKeIndonesia('Inyong ora bisa teka saiki').toLowerCase().includes('saya tidak bisa'));
let srtTerjemah=e.formatSubtitleSrt([{offset:0,teks:'Halo lur'},{offset:2.5,teks:'Kie rahasiane'}],5);
cek('subtitle hasil SRT timestamp',srtTerjemah.includes('00:00:00,000 --> 00:00:02,500')&&srtTerjemah.includes('Kie rahasiane'));
cek('subtitle aktif mengikuti waktu clip',e.pilihSubtitleAktif([{offset:0,teks:'Awal'},{offset:3,teks:'Berikutnya'}],3.2)==='Berikutnya');
const suaraInggrisContoh=[
 {name:'Suara Jawa Ngapak Perempuan',lang:'jv-ID',localService:true},
 {name:'English Female Natural',lang:'en-US',localService:false},
 {name:'Microsoft Damayanti Online (Natural) - Indonesian',lang:'id-ID',localService:false}
];
cek('vo mengikuti bahasa tujuan Inggris perempuan natural',e.pilihSuaraTerbaik(suaraInggrisContoh,'en').name.includes('English Female'));
cek('UI penerjemah padat style voice pilihan bahasa',html.indexOf('id="kotakVoiceOver"')<html.indexOf('id="bahasaAsal"')&&html.indexOf('id="bahasaTujuan"')<html.indexOf('id="btnTerjemahVo"')&&html.includes('Bahasa tujuan voice + subtitle')&&html.includes('Jawa medok / Ngapak'));
cek('penerjemah browser lokal jujur batas',html.includes("'Translator' in window")&&html.includes('Translator.availability')&&html.includes('downloadprogress')&&html.includes('bukan hasil terjemahan')&&html.includes('paket bahasa'));
cek('subtitle dan voice hasil mengikuti bahasa tujuan',html.includes('segmenSubtitleHasil')&&html.includes('segmenSubtitle:segmenSubtitleHasil')&&html.includes('btnUnduhSubtitle')&&html.includes('formatSubtitleSrt(segmenSubtitleHasil.map'));
cek('contoh suara mengikuti bahasa pilihan',e.contohSuaraBahasa('en').startsWith('Hello')&&e.contohSuaraBahasa('ar').includes('مرحبًا')&&e.contohSuaraBahasa('ja').includes('こんにちは')&&e.contohSuaraBahasa('jv').includes('kie contoh'));
const semuaSuaraContoh=[
 {name:'English Female Natural',lang:'en-US',localService:false},
 {name:'Suara Jawa Ngapak Perempuan',lang:'jv-ID',localService:true},
 {name:'Microsoft Damayanti Online (Natural) - Indonesian',lang:'id-ID',localService:false},
 {name:'Google Bahasa Indonesia',lang:'id-ID',localService:false},
 {name:'Arabic Female',lang:'ar-SA',localService:true}
];
let grupSuara=e.kelompokSuara(semuaSuaraContoh,'en');
cek('semua suara TTS terkelompok Jawa Natural bahasa',grupSuara.reduce((n,g)=>n+g.suara.length,0)===semuaSuaraContoh.length&&grupSuara[0].label.includes('Jawa medok')&&grupSuara.some(g=>g.label.includes('Natural'))&&grupSuara.some(g=>g.label.includes('Arab')));
cek('UI semua suara optgroup dengar tiap pilihan',html.includes("document.createElement('optgroup')")&&html.includes('suara TTS HP/browser terbaca dan ditampilkan semua')&&html.includes('dengarContohSuara()')&&html.includes('Contoh suara pilihan ini langsung diputar'));
cek('daftar bahasa dunia dan daerah Indonesia',e.daftarBahasaDunia().length>=180&&['jv','su','ace','ban','bjn','bug','mad','min','ar','zh','sw','uk','fil'].every(k=>e.daftarBahasaDunia().includes(k)));
cek('deteksi aksara bahasa dunia',e.tebakBahasaTeks('Привіт, це приклад голосу')==='uk'&&e.tebakBahasaTeks('Γεια σας αυτό είναι παράδειγμα')==='el'&&e.tebakBahasaTeks('שלום זה مثال')==='he'&&e.tebakBahasaTeks('বাংলা ভাষার উদাহরণ')==='bn');
cek('deteksi logat daerah dan bahasa nasional',e.tebakBahasaTeks('Abdi hoyong hatur nuhun mangga punten')==='su'&&e.tebakBahasaTeks('Inyong karo rika ora arep bae')==='jv'&&e.tebakBahasaTeks('Gracias, hola, esto es para ti')==='es');
cek('UI bahasa terdeteksi dan tujuan tampil',html.includes('id="bahasaTerdeteksi"')&&html.includes('Bahasa terdeteksi:')&&html.includes('Bahasa tujuan:')&&html.includes('Semua bahasa dunia')&&html.includes('Bahasa daerah Indonesia')&&html.includes('LanguageDetector AI bawaan browser'));
cek('audit anti-macet progress di atas status agent',html.indexOf('id="kotakProgres"')<html.indexOf('id="statusAgent"')&&html.includes('batas aman 12 detik')&&html.includes('file besar, analisis suara penuh dilewati')&&html.includes('Agent Momen: gerak antar-frame'));
cek('audit transkripsi tidak menghapus lama dan muat link timeout',html.includes('tanpa menghapus transkrip lama')&&html.includes('Video belum termuat dalam 15 detik'));

cek('hapus tulisan bar reset preview hasil status centang',html.includes('function resetSemuaDariAwal()')&&html.includes("if(!$('sumber').value.trim())resetSemuaDariAwal();")&&html.includes("videoSumber.removeAttribute('src')")&&html.includes("videoSumber.hidden=true")&&html.includes("$('kotakHasil').hidden=true")&&html.includes("$('milik').checked=false")&&html.includes("fileTerpilihHp=null")&&html.includes("$('fileVideo').value=''")&&html.includes("$('panelSorotan').innerHTML=''"));
cek('versi bersih tanpa bekas lama dan anti-cache',html.includes('<title>Studio Klip Mang Ojay — AI Buat Clip</title>')&&html.includes('audit-2026-12-22-download-terjemah-subtitle')&&html.includes('Cache-Control')&&!html.includes('Momen, Motion, Gaya, Jadwal, Jasa Jadi Satu')&&!html.includes('Bonus tahap')&&!html.includes('Agent menunggu')&&!html.includes('menunggu giliran analisis'));
cek('audit download hasil lintas-origin paksa attachment',html.includes("'unduh=1&nama='")&&html.includes('Content-Disposition'));
cek('audit insert file bukan video ditolak jujur',html.includes('bukan video, jadi tidak di-insert'));
cek('audit terjemahan anti-macet batas waktu fallback asli',html.includes('batasWaktuJanji')&&html.includes('belum siap dalam 25 detik')&&html.includes('tidak boleh memblokir AI Buat Clip')||html.includes('batasWaktuJanji')&&html.includes('25 detik'));
cek('audit subtitle offset segmen tidak hilang NaN',html.includes('s.offset!=null')&&html.includes('subtitle benar-benar dibakar VPS')&&html.includes('segmenMentah')&&html.includes('slice(0,200)'));
cek('perbaikan XSS panel sorotan escapeHtml',html.includes('function escapeHtml')&&html.includes('escapeHtml(k.hook)')&&html.includes('escapeHtml(hasil.ringkasan)'));
cek('perbaikan VO terkirim ke agent',html.includes('suaraMode:modeSuaraHasil')&&html.includes('segmenVo:segmenSubtitleHasil')&&html.includes('bahasaVo:'));
cek('perbaikan token pemilik Bearer bukan token agent URL',html.includes("'Authorization':'Bearer '")&&html.includes('status.fileSig')&&!html.includes('X-Studio-Token')&&!html.includes('id="tokenAgent"')&&!html.includes('tokenQueryAgent'));
cek('perbaikan polling retry dan resume job',html.includes('gagalJaringan')&&html.includes('studioKlipJobRender')&&html.includes('lanjutkanJobRenderTersimpan')&&html.includes('20*60*1000'));
cek('perbaikan analisis suara stereo',html.includes('buf.numberOfChannels')&&html.includes('kanal[c2][i+j]'));
cek('perbaikan subtitle tidak tumpang tindih',html.includes('segmenMentah[i+1].mulai')&&html.includes('s.mulai+4'));
cek('perbaikan style chip manual tidak ditimpa saran',html.includes('diubahManual.gayaKlip?dapur.gayaKlip'));
cek('perbaikan reset bar abort upload dan cancel VPS',html.includes('xhrUploadVps.abort()')&&html.includes("'/cancel'")&&html.includes('headerTokenPemilik()'));
cek('perbaikan gerak timeout tidak baca frame lama',html.includes('gagalBaca=true;resolve()')&&html.includes('if(gagalBaca){gerak.push(0);sebelum=null;}'));
let segPolos=e.segmenVoiceOver('Kalimat pertama yang cukup panjang untuk dipecah. Kalimat kedua menyusul sesudahnya! Kalimat ketiga menutup transkrip polos ini.',0,30,'');
cek('perbaikan transkrip polos dipecah per kalimat',segPolos.length>=2&&segPolos[1].offset>segPolos[0].offset);
// Render dari link platform: link YouTube pemberian hanya dites
// deteksi/alur, tanpa klaim lisensi dan tanpa mengunduh isinya.
let linkPemberian=e.linkBisaRender('https://youtu.be/cR-qOKL_GiM?si=mRM5SJZgsH_66ksb');
cek('link YouTube pemberian terdeteksi satu video bisa render VPS',
  !!linkPemberian&&linkPemberian.platform==='YouTube'&&linkPemberian.id==='cR-qOKL_GiM');
cek('link profil playlist tidak bisa render',
  e.linkBisaRender('https://www.youtube.com/@contoh')===null&&
  e.linkBisaRender('https://www.youtube.com/playlist?list=PL123')===null);
cek('alur link checkbox milik ke render-link yt-dlp VPS',
  html.includes("alamat.url+'/render-link'")&&
  html.includes('milik:true,url:deteksiSumberLink.url,opsi:opsi')&&
  html.includes('yt-dlp VPS mengambil potongan link')&&
  html.includes('dataCek.renderLink!==true'));
cek('tidak ada klaim lama link tidak bisa dirender',
  !html.includes('link saja tidak bisa dirender')&&
  !html.includes('link platform tidak bisa diekstrak browser'));
console.log(lulus+'/'+(lulus+gagal)+' lulus');
process.exit(gagal?1:0);
