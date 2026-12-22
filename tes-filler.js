const assert=require('assert');
const {parseKata,rencanaPotong,perintahFfmpeg}=require('./fitur-potong-filler.js');
const contoh=`[00:00.00-00:00.40] Halo
[00:00.40-00:00.80] eee
[00:00.80-00:01.20] guys
[00:01.20-00:01.60] hari
[00:01.60-00:02.00] hari
[00:02.00-00:02.40] ini
[00:05.00-00:05.50] kita
[00:05.50-00:06.00] mulai`;
assert.strictEqual(parseKata(contoh).length,8);
const r=rencanaPotong(contoh);
assert.strictEqual(r.ok,true);
assert.strictEqual(r.buang.length,2); // eee + hari pertama (diulang)
assert.ok(r.buang.some(b=>b.alasan==='filler'));
assert.ok(r.simpan.length>=2); // jeda 2.6 detik terpangkas jadi segmen baru
assert.ok(r.hematDetik>2);
assert.ok(r.cekBatas.length===r.simpan.length);
const cmd=perintahFfmpeg(r);
assert.ok(cmd.includes('afade=t=in:st=0:d=0.03')); // fade 30ms anti-pop
assert.ok(cmd.includes('concat=n='));
assert.strictEqual(rencanaPotong('').ok,false);
assert.strictEqual(parseKata('1.20 1.50 kata')[0].kata,'kata');
console.log('tes-filler 10/10 lulus');
