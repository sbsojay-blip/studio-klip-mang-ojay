// Studio Klip Mang Ojay — fitur siap gabung: potong filler & ruang kosong per kata.
// Pola dari video-use (MIT): transkrip kata bertimestamp -> EDL -> render -> cek batas potong.
// Versi Mang Ojay offline, tanpa ElevenLabs/API key: transkrip dari whisper lokal/subtitle sendiri.
// Format baris: [00:01.20-00:01.50] kata   atau   1.20 1.50 kata
'use strict';
const FILLER = new Set(['eee','ee','eh','ehm','umm','um','uh','anu','hmm','mm','yaa','gitu','kayak','eee...','eh...']);
function detik(s){ if(/^\d+(\.\d+)?$/.test(s)) return parseFloat(s);
  const p=s.split(':').map(Number); return p.length===3?p[0]*3600+p[1]*60+p[2]:p[0]*60+p[1]; }
function parseKata(teks){
  const kata=[];
  for(const baris of String(teks||'').split(/\n+/)){
    let m=baris.match(/\[([\d:.]+)-([\d:.]+)\]\s*(.+)/) || baris.match(/^([\d:.]+)\s+([\d:.]+)\s+(.+)/);
    if(!m) continue;
    const awal=detik(m[1]), akhir=detik(m[2]);
    for(const w of m[3].trim().split(/\s+/)) kata.push({awal,akhir,kata:w});
  }
  return kata;
}
function rencanaPotong(teks, opsi={}){
  const jedaMaks = opsi.jedaMaks ?? 0.8;      // ruang kosong di atas ini dipangkas
  const sisaJeda = opsi.sisaJeda ?? 0.15;     // napas alami yang dipertahankan
  const kata = parseKata(teks);
  if(!kata.length) return {ok:false,alasan:'Transkrip kata bertimestamp kosong. Pakai whisper lokal atau subtitle sendiri, jangan mengarang.',buang:[],simpan:[]};
  const buang=[], simpanKata=[];
  kata.forEach((k,i)=>{
    const bersih=k.kata.toLowerCase().replace(/[.,!?]/g,'');
    const ulang = i+1<kata.length && kata[i+1].kata.toLowerCase().replace(/[.,!?]/g,'')===bersih && bersih.length>2;
    if(FILLER.has(bersih)) buang.push({...k,alasan:'filler'});
    else if(ulang) buang.push({...k,alasan:'salah mulai / kata diulang'});
    else simpanKata.push(k);
  });
  // gabung kata tersimpan jadi segmen, pangkas jeda panjang
  const simpan=[];
  for(const k of simpanKata){
    const last=simpan[simpan.length-1];
    if(last && k.awal-last.akhir<=jedaMaks) last.akhir=Math.max(last.akhir,k.akhir);
    else simpan.push({awal:Math.max(0,k.awal-(simpan.length?sisaJeda:0)),akhir:k.akhir});
  }
  const durasiAsli=kata[kata.length-1].akhir-kata[0].awal;
  const durasiSimpan=simpan.reduce((a,s)=>a+(s.akhir-s.awal),0);
  return {ok:true,buang,simpan,hematDetik:+(durasiAsli-durasiSimpan).toFixed(2),
    cekBatas:simpan.map((s,i)=>`Batas potong ${i+1}: dengar di ${s.awal.toFixed(2)}s dan ${s.akhir.toFixed(2)}s — tidak ada bunyi pop/kata terpotong.`)};
}
function perintahFfmpeg(rencana, masukan='masuk.mp4', keluaran='hasil-bersih.mp4'){
  if(!rencana.ok) return '';
  const filter=rencana.simpan.map((s,i)=>
    `[0:v]trim=${s.awal.toFixed(2)}:${s.akhir.toFixed(2)},setpts=PTS-STARTPTS[v${i}];`+
    `[0:a]atrim=${s.awal.toFixed(2)}:${s.akhir.toFixed(2)},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.03,afade=t=out:st=${Math.max(0,s.akhir-s.awal-0.03).toFixed(2)}:d=0.03[a${i}]`).join(';');
  const gabung=rencana.simpan.map((_,i)=>`[v${i}][a${i}]`).join('')+`concat=n=${rencana.simpan.length}:v=1:a=1[v][a]`;
  return `ffmpeg -i ${masukan} -filter_complex "${filter};${gabung}" -map "[v]" -map "[a]" -c:v libx264 -c:a aac ${keluaran}`;
}
if(typeof module!=='undefined') module.exports={parseKata,rencanaPotong,perintahFfmpeg,FILLER};
