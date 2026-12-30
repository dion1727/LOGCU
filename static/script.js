/* LOGCU DISKAL — menu benar-benar berpindah URL halaman, tanpa framework. */
'use strict';
const $ = id => document.getElementById(id);
const ROUTES = new Set(['/', '/login', '/registrasi', '/database', '/hash-lab', '/pengujian', '/tutorial', '/algoritma', '/tentang']);
const ALGS = {
  md5: {label:'MD5',bits:128}, sha1: {label:'SHA-1',bits:160},
  sha256: {label:'SHA-256',bits:256}, sha512: {label:'SHA-512',bits:512}
};
const DEMO = [
  ['sakura','Sakura#2026'],['akira','Akira@123'],['yuki','Yuki!456'],
  ['ren','Ren$7890'],['haru','Haru#2048']
];
const ROUTE_ORDER = ['/', '/login', '/registrasi', '/database', '/hash-lab', '/pengujian', '/tutorial', '/algoritma', '/tentang'];
const ROUTE_LABELS = ['BERANDA','LOGIN','BUAT AKUN','DATABASE','HASH LAB','PENGUJIAN','TUTORIAL','ALGORITMA','TENTANG'];
let rawDatabaseText='';
let currentRoute='/', loginAlg='sha256', dbAlg='sha256', dbCache=null, guideIndex=0, toastHandle;
const GUIDE = [
  {title:'Siapkan pengguna.',text:'Kamu boleh memakai salah satu dari 5 akun contoh, atau membuat akun baru. Untuk membuat akun, buka halaman Buat Akun.',example:'Contoh username: sakura\nContoh password: Sakura#2026\nPassword dummy — bukan password pribadi',action:'BUKA BUAT AKUN',to:'/registrasi'},
  {title:'Simpan digest.',text:'Isi username dan password, lalu klik Buat Digest & Simpan. Python menghitung MD5, SHA-1, SHA-256 dan SHA-512, lalu menulis pasangan username:digest ke setiap file .txt.',example:'password_sha256.txt\nsakura:<64 karakter HEX>\n\npassword asli TIDAK ditulis ke file ini',action:'LIHAT DATABASE',to:'/database'},
  {title:'Periksa isi database.',text:'Pilih tab MD5, SHA-1, SHA-256 atau SHA-512. Cari username dan lihat bahwa nilainya bukan password asli. File TXT juga dapat diunduh.',example:'MD5     = 32 karakter HEX\nSHA-1   = 40 karakter HEX\nSHA-256 = 64 karakter HEX\nSHA-512 = 128 karakter HEX',action:'BUKA DATABASE',to:'/database'},
  {title:'Coba login.',text:'Pilih akun contoh di bawah formulir login atau ketik username dan password milik akun yang tadi didaftarkan. Pilih algoritma. Sistem menghitung digest baru dan membandingkannya dengan database.',example:'Masukkan: sakura + Sakura#2026\nPilih SHA-256 lalu klik PERIKSA LOGIN\nHasil: LOGIN BERHASIL',action:'ISI AKUN CONTOH & LOGIN',to:'/login',sample:true},
  {title:'Uji password salah.',text:'Coba password yang berbeda untuk username yang sama. Hasil login gagal karena digest tidak sama. Jalankan juga Pengujian otomatis untuk melihat 41 pemeriksaan.',example:'Password benar  → digest cocok → VALID\nPassword salah  → digest beda  → GAGAL\nLogin tidak membutuhkan dekripsi',action:'BUKA PENGUJIAN',to:'/pengujian'}
];

async function api(url, data) {
  const opts = data===undefined ? {cache:'no-store'} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),cache:'no-store'};
  const response = await fetch(url, opts);
  let payload;
  try {payload=await response.json()} catch {throw new Error('Server tidak mengirim jawaban yang valid.');}
  if (!response.ok) throw new Error(payload.error || 'Permintaan gagal.');
  return payload;
}
function toast(message,error=false) {
  const node=$('toast'); node.textContent=message;node.classList.toggle('error',error);node.hidden=false;
  if (toastHandle) clearTimeout(toastHandle);
  toastHandle=setTimeout(()=>node.hidden=true,4300);
}
function go(path,replace=false) {
  const safe=ROUTES.has(path)?path:'/';
  if (safe!==location.pathname) history[replace?'replaceState':'pushState']({},'',safe);
  activateRoute(safe);
}
function activateRoute(path) {
  if ($('toast')) $('toast').hidden = true;
  currentRoute=ROUTES.has(path)?path:'/';
  const currentIndex=ROUTE_ORDER.indexOf(currentRoute);
  $('rail-current').textContent=String(currentIndex+1).padStart(2,'0');
  $('rail-name').textContent=ROUTE_LABELS[currentIndex];
  document.querySelectorAll('.rail-pages a').forEach((a,index)=>{a.title=`${String(index+1).padStart(2,'0')} — ${ROUTE_LABELS[index]}`;});
  document.querySelectorAll('.page').forEach(el=>{const active=el.dataset.page===currentRoute;el.classList.toggle('is-active',active);el.setAttribute('aria-hidden',String(!active));});
  document.querySelectorAll('[data-link]').forEach(el=>{const active=el.getAttribute('href')===currentRoute;el.classList.toggle('active',active);if(active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');});
  $('mobile-nav').hidden=true;$('menu-toggle').setAttribute('aria-expanded','false');
  document.title=(currentRoute==='/'?'Beranda':{'/login':'Login','/registrasi':'Buat Akun','/database':'Database','/hash-lab':'Hash Lab','/pengujian':'Pengujian','/tutorial':'Tutorial','/algoritma':'Algoritma','/tentang':'Tentang'}[currentRoute])+' — LOGCU DISKAL';
  const target=document.querySelector(`.page[data-page="${currentRoute}"]`);
  if(target) target.scrollTop=0;
  if(currentRoute==='/database')renderDatabase().catch(e=>toast(e.message,true));
  if(currentRoute==='/hash-lab')calculateHashes().catch(e=>toast(e.message,true));
  if(currentRoute==='/tutorial')renderGuide();
  if(currentRoute==='/algoritma')runAlgoDemo().catch(e=>toast(e.message,true));
}
function setLoginAlgorithm(alg) {
  if(!ALGS[alg])return;
  loginAlg=alg;
  document.querySelectorAll('#login-algos [data-algo]').forEach(b=>b.classList.toggle('selected',b.dataset.algo===alg));
  const {label,bits}=ALGS[alg];$('login-algo-note').textContent=`${label} · ${bits} bit · ${bits/4} karakter HEX`;
}
function fillDemo(name='sakura') {
  const found=DEMO.find(([user])=>user===name);
  if(!found)return;
  $('login-user').value=found[0];$('login-password').value=found[1];
  $('login-password').type='password';document.querySelectorAll('.reveal[data-reveal="login-password"]').forEach(b=>b.textContent='LIHAT');
  toast(`Akun contoh ${name} sudah diisi. Klik Periksa Login.`);
}
function makeDemoButtons() {
  for(const [name] of DEMO) {
    const btn=document.createElement('button');btn.type='button';btn.textContent=name;
    btn.addEventListener('click',()=>fillDemo(name));$('example-buttons').append(btn);
  }
}
async function login(event){
  event.preventDefault();
  const btn=$('login-submit');btn.disabled=true;btn.firstChild.textContent='MEMERIKSA LOGIN ';
  try{
    const result=await api('/api/login',{username:$('login-user').value.trim(),password:$('login-password').value,algorithm:loginAlg});
    $('login-empty').hidden=true;$('login-output').hidden=false;
    $('login-status').textContent=result.success?'COCOK / VALID':'TIDAK COCOK';
    $('result-status').textContent=result.success?'LOGIN VALID':'LOGIN GAGAL';$('result-status').classList.toggle('error',!result.success);
    $('result-title').textContent=result.success?'Login berhasil.':'Login gagal.';
    $('result-description').textContent=result.message;
    $('login-formula').textContent=`${ALGS[loginAlg].label}(password UTF-8) → ${result.calculated.length} karakter HEX → ${result.success?'sama dengan database':'tidak cocok dengan database'}`;
    $('result-calculated').textContent=result.calculated;
    $('result-stored').textContent=result.stored || 'Username tidak ditemukan di file ini.';
    $('result-comparison').textContent=result.success?'DIGEST SAMA • COCOK':'DIGEST BERBEDA • DITOLAK';
    $('result-comparison').classList.toggle('error',!result.success);
    toast(result.success?'Digest cocok. Login demo berhasil.':'Login ditolak karena digest tidak cocok.',!result.success);
  }catch(err){toast(err.message,true)}finally{btn.disabled=false;btn.firstChild.textContent='PERIKSA LOGIN '}
}
function updateStrength() {
  const p=$('register-password').value;let points=0;
  if(p.length>=8)points++;if(p.length>=12)points++;
  if(/[a-z]/.test(p)&&/[A-Z]/.test(p))points++;
  if(/[0-9]/.test(p)&&/[^\w]/.test(p))points++;
  $('strength-fill').style.width=(points*25)+'%';
  $('strength-fill').style.background=points>=3?'#1b9264':'#d92828';
  $('strength-text').textContent=p?`Indikator contoh: ${['lemah','dasar','sedang','baik','lebih kuat'][points]}. Jangan gunakan password pribadi.`:'Pilih password contoh, bukan password pribadi.';
}
async function register(event) {
  event.preventDefault();const user=$('register-user').value.trim(),password=$('register-password').value;
  const status=$('register-result');status.classList.remove('error');status.textContent='Menghitung dan menyimpan empat digest...';
  try{
    const out=await api('/api/register',{username:user,password});
    status.textContent=out.message+' Lanjut ke halaman Login untuk mencoba akun ini.';
    $('login-user').value=user;$('login-password').value=password;
    dbCache=null;await loadAccounts();toast(`Akun ${user} dibuat. Login bisa langsung dicoba.`);
    $('register-form').reset();updateStrength();
  }catch(err){status.textContent=err.message;status.classList.add('error');toast(err.message,true)}
}
function setRegisterMode(mode){
 const newUser=mode==='register';
 $('register-form').hidden=!newUser;$('change-form').hidden=newUser;
 $('mode-register').classList.toggle('selected',newUser);$('mode-change').classList.toggle('selected',!newUser);
 $('register-mode-title').textContent=newUser?'Data pengguna baru':'Perbarui password akun';
 $('register-result').textContent='';$('register-result').classList.remove('error');
}
async function updatePassword(event){
 event.preventDefault();const status=$('register-result');status.textContent='Memperbarui digest di keempat file...';status.classList.remove('error');
 try{
  const result=await api('/api/change-password',{username:$('change-user').value.trim(),old_password:$('change-old').value,new_password:$('change-new').value});
  status.textContent=result.message;dbCache=null;$('change-form').reset();toast('Digest akun sudah diganti di keempat database.');
 }catch(e){status.textContent=e.message;status.classList.add('error');toast(e.message,true)}
}
async function loadAccounts() {
  const result=await api('/api/users');$('hero-account-count').textContent=String(result.count).padStart(2,'0');
}
async function getDatabase(){if(!dbCache)dbCache=await api('/api/database');return dbCache;}
async function renderDatabase() {
  const result=await getDatabase();
  const isReal=dbAlg==='real';
  const demo=isReal?await api('/api/demo-accounts'):null;
  const rows=isReal?demo.users.map(x=>({username:x.username,digest:x.password})):result.files[dbAlg];
  $('db-filename').textContent=isReal?'password_real.txt':`password_${dbAlg}.txt`;
  $('db-demo-warning').hidden=!isReal;
  $('db-value-title').textContent=isReal?'PASSWORD DUMMY':'DIGEST (HEXADECIMAL)';
  $('db-length-title').textContent=isReal?'KETERANGAN':'PANJANG';
  $('db-raw').hidden=true;$('db-copy-raw').hidden=true;$('db-toggle-raw').textContent='LIHAT FORMAT MENTAH';
  document.querySelectorAll('#db-tabs [data-db]').forEach(b=>b.classList.toggle('selected',b.dataset.db===dbAlg));
  const needle=$('db-search').value.trim().toLowerCase();const view=rows.filter(r=>r.username.toLowerCase().includes(needle));
  const body=$('db-body');body.replaceChildren();
  for(const [index,item] of view.entries()){
    const tr=document.createElement('tr');
    for(const value of [String(index+1).padStart(2,'0'),item.username,item.digest,isReal?'CONTOH SAJA':item.digest.length+' HEX']){
      const td=document.createElement('td');td.textContent=value;tr.append(td);
    }
    body.append(tr);
  }
  if(view.length===0){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=4;td.textContent='Username tidak ditemukan.';tr.append(td);body.append(tr);}
  $('db-summary').textContent=`${view.length} DITAMPILKAN / ${rows.length} PENGGUNA`;
  rawDatabaseText=(isReal?'# DATA DUMMY UNTUK DOSEN — BUKAN PASSWORD PRIBADI\n# username:password\n':'') + rows.map(item=>`${item.username}:${item.digest}`).join('\n') + '\n';
  $('db-raw').textContent=rawDatabaseText;
}
async function downloadAll(){location.href='/api/export-all';toast('Empat file digest diunduh sebagai ZIP.');}
function downloadSubmission(){location.href='/api/export-submission';toast('Paket 5 file TXT untuk dosen sedang diunduh.');}
async function runAlgoDemo(){
 const value=$('algo-sample').value||'abc',alg=$('algo-select').value;
 const result=await api('/api/hash',{text:value,algorithm:alg});
 const bytes=new TextEncoder().encode(value);
 $('algo-out').replaceChildren();
 const heading=document.createElement('b');heading.textContent=`${ALGS[alg].label} — ${result.bits} bit / ${result.digest.length} karakter HEX`;
 const code=document.createElement('code');code.textContent=result.digest;
 const summary=document.createElement('small');summary.textContent=`Input ${value.length} karakter, ${bytes.length} byte UTF-8. Digest bukan password yang bisa didekripsi.`;
 $('algo-out').append(heading,code,summary);
}
async function calculateHashes(){
  const value=$('lab-text').value;
  const box=$('hash-results');box.replaceChildren();
  if(!value){const p=document.createElement('p');p.className='empty-text';p.textContent='Ketik sebuah teks untuk melihat digest.';box.append(p);return;}
  for(const alg of Object.keys(ALGS)){
    const data=await api('/api/hash',{text:value,algorithm:alg});
    const article=document.createElement('article');article.className='hash-item';
    const head=document.createElement('div');head.className='hash-item-head';const title=document.createElement('b');title.textContent=ALGS[alg].label;const bits=document.createElement('span');bits.textContent=`${data.bits} BIT`;head.append(title,bits);
    const code=document.createElement('code');code.textContent=data.digest;
    const foot=document.createElement('div');foot.className='hash-item-foot';const length=document.createElement('span');length.textContent=`${data.digest.length} KARAKTER HEX`;const copy=document.createElement('button');copy.type='button';copy.textContent='SALIN ↗';copy.addEventListener('click',()=>copyText(data.digest));foot.append(length,copy);
    article.append(head,code,foot);box.append(article);
  }
}
async function compareHashes(){
  const a=$('lab-text').value,b=$('compare-text').value,alg=$('compare-alg').value;
  try{const data=await api('/api/compare',{text_a:a,text_b:b,algorithm:alg});
    $('compare-out').textContent=data.identical?'SAMA — teks menghasilkan digest yang sama.':'BERBEDA — teks menghasilkan digest yang berbeda.';
    $('compare-out').style.color=data.identical?'#17774f':'#c02020';
  }catch(e){toast(e.message,true)}
}
async function runTests(){
  const btn=$('test-run');btn.disabled=true;btn.firstChild.textContent='MENGUJI ';
  try{
    const result=await api('/api/demo-test',{});
    $('test-big').replaceChildren(document.createTextNode(String(result.passed)));const denom=document.createElement('small');denom.textContent='/ '+result.total;$('test-big').append(denom);
    $('test-summary').textContent=result.passed===result.total?'Semua skenario lulus.':`${result.total-result.passed} skenario tidak lulus.`;
    $('test-description').textContent=`${result.passed} dari ${result.total} skenario lulus. Semua pemeriksaan dijalankan terhadap database yang sedang aktif.`;
    $('test-progress-fill').style.width=(result.passed/result.total*100)+'%';
    $('test-counter').textContent=`${result.total} SKENARIO`;
    const list=$('test-list');list.replaceChildren();
    for(const item of result.results){const row=document.createElement('div');row.className='test-row';const label=document.createElement('span');label.textContent=item.test;const resultLabel=document.createElement('b');resultLabel.textContent=item.passed?'LULUS':'GAGAL';resultLabel.classList.toggle('error',!item.passed);row.append(label,resultLabel);list.append(row);}
    toast(result.passed===result.total?'41 skenario pengujian lulus.':'Beberapa uji tidak lulus. Lihat rincian.',result.passed!==result.total);
  }catch(e){toast(e.message,true)}finally{btn.disabled=false;btn.firstChild.textContent='JALANKAN PENGUJIAN '}
}
async function resetDemo(){
  if(!confirm('Reset database menjadi 5 akun dummy? Semua akun tambahan dan perubahan password akan hilang.'))return;
  try{const result=await api('/api/reset-demo',{confirmation:'RESET DEMO'});dbCache=null;await loadAccounts();$('test-list').replaceChildren();$('test-big').textContent='--';$('test-summary').textContent='Database direset, jalankan uji kembali.';toast(result.message);}
  catch(e){toast(e.message,true)}
}
function renderGuide() {
  const step=GUIDE[guideIndex];
  $('guide-kicker').textContent=`LANGKAH ${String(guideIndex+1).padStart(2,'0')}`;
  $('guide-number').textContent=String(guideIndex+1).padStart(2,'0')+'.';
  $('guide-title').textContent=step.title;$('guide-desc').textContent=step.text;$('guide-example').textContent=step.example;
  $('guide-page-count').textContent=`LANGKAH ${String(guideIndex+1).padStart(2,'0')} / 05`;
  document.querySelectorAll('#guide-progress span').forEach((el,i)=>el.classList.toggle('filled',i<=guideIndex));
  const area=$('guide-action');area.replaceChildren();const btn=document.createElement('button');btn.type='button';btn.className='button button-dark';
  btn.textContent=step.action+' ↗';btn.addEventListener('click',()=>{if(step.sample)fillDemo('sakura');go(step.to)});area.append(btn);
  $('guide-prev').disabled=guideIndex===0;$('guide-prev').style.opacity=guideIndex===0?'.35':'1';
  $('guide-next').firstChild.textContent=guideIndex===4?'KEMBALI KE AWAL ':`LANJUT LANGKAH ${guideIndex+2} `;
  const outline=$('guide-outline');outline.replaceChildren();
  GUIDE.forEach((s,i)=>{const choice=document.createElement('button');choice.type='button';choice.classList.toggle('active',i===guideIndex);const n=document.createElement('span');n.textContent=String(i+1).padStart(2,'0');const label=document.createElement('span');label.textContent=s.title;choice.append(n,label);choice.addEventListener('click',()=>{guideIndex=i;renderGuide()});outline.append(choice);});
}
async function copyText(text){try{await navigator.clipboard.writeText(text);toast('Digest berhasil disalin.')}catch{toast('Salin manual: browser tidak memberi izin clipboard.',true)}}
function bind() {
  document.addEventListener('click',event=>{const link=event.target.closest('a[data-link]');if(link&&link.getAttribute('href')?.startsWith('/')){event.preventDefault();go(link.getAttribute('href'));}});
  window.addEventListener('popstate',()=>activateRoute(location.pathname));
  $('menu-toggle').addEventListener('click',()=>{const opening=$('mobile-nav').hidden;$('mobile-nav').hidden=!opening;$('menu-toggle').setAttribute('aria-expanded',String(opening));});
  document.querySelectorAll('[data-reveal]').forEach(button=>button.addEventListener('click',()=>{const input=$(button.dataset.reveal);input.type=input.type==='password'?'text':'password';button.textContent=input.type==='password'?'LIHAT':'TUTUP';}));
  document.querySelectorAll('#login-algos [data-algo]').forEach(button=>button.addEventListener('click',()=>setLoginAlgorithm(button.dataset.algo)));
  $('login-form').addEventListener('submit',login);
  $('register-form').addEventListener('submit',register);
  $('change-form').addEventListener('submit',updatePassword);
  $('mode-register').addEventListener('click',()=>setRegisterMode('register'));
  $('mode-change').addEventListener('click',()=>setRegisterMode('change'));
  $('register-password').addEventListener('input',updateStrength);
  $('copy-calculated').addEventListener('click',()=>copyText($('result-calculated').textContent));
  document.querySelectorAll('#db-tabs [data-db]').forEach(button=>button.addEventListener('click',()=>{dbAlg=button.dataset.db;renderDatabase().catch(e=>toast(e.message,true))}));
  $('db-search').addEventListener('input',()=>renderDatabase().catch(e=>toast(e.message,true)));
  $('download-single').addEventListener('click',()=>{location.href=dbAlg==='real'?'/api/download-demo':'/api/download/'+dbAlg;toast(dbAlg==='real'?'File password_real.txt (dummy) diunduh.':`File password_${dbAlg}.txt sedang diunduh.`)});
  $('db-toggle-raw').addEventListener('click',()=>{const node=$('db-raw');node.hidden=!node.hidden;$('db-copy-raw').hidden=node.hidden;$('db-toggle-raw').textContent=node.hidden?'LIHAT FORMAT MENTAH':'SEMBUNYIKAN';});
  $('db-copy-raw').addEventListener('click',()=>copyText(rawDatabaseText));
  $('export-submission').addEventListener('click',downloadSubmission);
  $('algo-try').addEventListener('click',()=>runAlgoDemo().catch(e=>toast(e.message,true)));
  $('algo-select').addEventListener('change',()=>runAlgoDemo().catch(e=>toast(e.message,true)));
  $('export-all').addEventListener('click',downloadAll);
  $('lab-run').addEventListener('click',()=>calculateHashes().catch(e=>toast(e.message,true)));
  $('lab-fill').addEventListener('click',()=>{$('lab-text').value='abc';calculateHashes().catch(e=>toast(e.message,true))});
  $('lab-clear').addEventListener('click',()=>{$('lab-text').value='';calculateHashes().catch(e=>toast(e.message,true))});
  $('compare-run').addEventListener('click',compareHashes);
  $('test-run').addEventListener('click',runTests);
  $('reset-demo').addEventListener('click',resetDemo);
  $('guide-prev').addEventListener('click',()=>{guideIndex=Math.max(guideIndex-1,0);renderGuide()});
  $('guide-next').addEventListener('click',()=>{guideIndex=(guideIndex+1)%GUIDE.length;renderGuide()});
}
bind();makeDemoButtons();activateRoute(location.pathname);loadAccounts().catch(e=>toast('Database belum siap: '+e.message,true));
