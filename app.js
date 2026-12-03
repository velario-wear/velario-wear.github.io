{
// ===== Sozlamalar =====
const ADMIN_USER = 'saidamin005';            // buyurtmalar shu Telegram foydalanuvchiga boradi
const CHANNEL = 'velario_wear';               // mahsulotlar olinadigan kanal
const PAGE = 24;                              // bir martada ko'rsatiladigan mahsulotlar soni
// =======================
const ADMIN = 'https://t.me/' + ADMIN_USER;
const $ = s => document.querySelector(s);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let P = [], kind = 'all', brand = 'Barchasi', q = '', sort = 'new', shown = PAGE, cart = [];
try { cart = JSON.parse(localStorage.getItem('vw_cart2') || '[]') } catch (e) {}
const save = () => { try { localStorage.setItem('vw_cart2', JSON.stringify(cart)) } catch (e) {} };
function toast(t){const e=$('#toast');e.textContent=t;e.classList.add('on');clearTimeout(toast.h);toast.h=setTimeout(()=>e.classList.remove('on'),2200)}
const priceTxt = x => x.p == null ? 'Narxi: adminda' : '$' + x.p + (x.multi ? ' dan' : '');
const postUrl = (id) => `https://t.me/${CHANNEL}/${id}`;
const byId = id => P.find(x => x.id === id);
const plus = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M12 5v14M5 12h14"/></svg>';
const play = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4v16l13-8z"/></svg>';

// ---- ma'lumot yuklash ----
async function load(){
  try{
    const r = await fetch('data/products.json?t=' + Math.floor(Date.now()/600000));
    const d = await r.json();
    P = (d.items || []).filter(x => x.img && x.img.length);
    if (d.updated && d.updated !== 'test') {
      const t = new Date(d.updated);
      $('#upd').textContent = 'Telegram kanal bilan avtomatik yangilanadi · oxirgi: ' + t.toLocaleString('uz-UZ',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
    }
  }catch(e){ $('#grid').innerHTML = '<div class="empty">Mahsulotlarni yuklab bo‘lmadi. Sahifani yangilang.</div>'; return }
  hero(); kinds(); chips(); grid(); renderCart(); fromHash();
}

function brands(){
  const m = {};
  P.forEach(x => { m[x.b] = (m[x.b] || 0) + 1 });
  return Object.entries(m).sort((a,b) => (a[0]==='Boshqa') - (b[0]==='Boshqa') || b[1]-a[1]);
}
function hero(){
  const top = P.filter(x => !x.v).slice(0, 3);
  ['a','b','c'].forEach((k,i) => { const x = top[i]; const el = $('#h'+k); if (x && el) el.innerHTML = `<img src="${esc(x.img[0])}" alt=""><span class="price">${esc(priceTxt(x))}</span>` });
  const B = brands().map(b => b[0]).filter(b => b !== 'Boshqa').slice(0, 8);
  $('#strip').innerHTML = Array(4).fill(B.map(b => `<span>${esc(b)}</span><span class="o">✦</span>`).join('') + '<span>Original</span><span class="o">✦</span>').join('');
  $('#heroBrands').textContent = B.slice(0, 4).join(', ');
}

// ---- katalog ----
function list(){
  let L = P.filter(x => (brand === 'Barchasi' || x.b === brand) && (kind === 'all' || x.t === kind || (x.t === 'mix' && kind !== 'acc')));
  if (q) { const s = q.toLowerCase().replace(/^#/, ''); L = L.filter(x => (x.b + ' ' + x.n + ' ' + x.id).toLowerCase().includes(s)) }
  const pv = x => x.p == null ? Infinity : x.p;
  if (sort === 'asc') L = [...L].sort((a,b) => pv(a) - pv(b));
  if (sort === 'desc') L = [...L].sort((a,b) => (b.p == null ? -1 : b.p) - (a.p == null ? -1 : a.p));
  return L;
}
const KINDS = [['all','Hammasi'],['shoe','Oyoq kiyim'],['cloth','Kiyim'],['acc','Aksessuar']];
function kinds(){
  const has = P.some(x => x.t);
  $('#kinds').hidden = !has;
  if (!has) return;
  $('#kinds').innerHTML = KINDS.map(([k,l]) => { const n = k === 'all' ? P.length : P.filter(x => x.t === k || (x.t === 'mix' && k !== 'acc')).length; return n ? `<button data-k="${k}" aria-selected="${k===kind}">${l}</button>` : '' }).join('');
}
$('#kinds').addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (!b) return; kind = b.dataset.k; shown = PAGE; kinds(); grid() });
function chips(){
  $('#chips').innerHTML = [['Barchasi', P.length], ...brands()].map(([b,n]) =>
    `<button class="chip${b==='Barchasi'?'':' brandchip'}" aria-pressed="${b===brand}" data-c="${esc(b)}">${esc(b)}<small>${n}</small></button>`).join('');
}
function card(x, i){
  const isNew = x.d && (Date.now() - new Date(x.d)) < 3*864e5;
  return `<article class="card" data-id="${x.id}" tabindex="0" role="button" aria-label="${esc(x.b)}, ${esc(priceTxt(x))}">
   <div class="pic">${isNew ? '<span class="badge hot">Yangi</span>' : ''}${x.v ? `<span class="vbadge">${play}</span>` : `<span class="dots">${x.img.length} foto</span>`}
   <img src="${esc(x.img[0])}" alt="${esc(x.b)}" loading="${i < 8 ? 'eager' : 'lazy'}" referrerpolicy="no-referrer">${x.img[1] ? `<img class="alt" src="${esc(x.img[1])}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ''}</div>
   <div class="info"><span class="brand">kod #${x.id}</span><h3>${esc(x.b)}</h3>${x.n ? `<span class="n">${esc(x.n)}</span>` : ''}
   <div class="row"><span class="price"${x.p == null ? ' style="font-size:15px"' : ''}>${esc(priceTxt(x))}</span><button class="add" aria-label="Tanlash">${plus}</button></div></div></article>`;
}
function grid(){
  const L = list();
  $('#grid').innerHTML = L.length ? L.slice(0, shown).map(card).join('') : '<div class="empty">Hech narsa topilmadi. Boshqa so‘z bilan qidirib ko‘ring.</div>';
  $('#moreWrap').style.display = L.length > shown ? '' : 'none';
  $('#moreBtn').textContent = `Yana ko‘rsatish (${L.length - shown} ta qoldi)`;
}
$('#chips').addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (!b) return; brand = b.dataset.c; shown = PAGE; chips(); grid(); $('#katalog').scrollIntoView({behavior:'smooth'}) });
let qt; $('#q').addEventListener('input', e => { clearTimeout(qt); qt = setTimeout(() => { q = e.target.value.trim(); shown = PAGE; grid() }, 200) });
$('#sort').addEventListener('change', e => { sort = e.target.value; shown = PAGE; grid() });
$('#moreBtn').addEventListener('click', () => { shown += PAGE; grid() });
$('#grid').addEventListener('click', e => { const c = e.target.closest('[data-id]'); if (c) openP(+c.dataset.id) });
$('#grid').addEventListener('keydown', e => { if (e.key === 'Enter') { const c = e.target.closest('[data-id]'); if (c) openP(+c.dataset.id) } });

// ---- o'lchamlar ----
const SHOE = ['36','37','38','39','40','41','42','43','44','45','46'];
const CLOTH = ['S','M','L','XL','XXL'];
const isCloth = x => /kurtka|jaket|jiletka|triko|futbolka|shim|puxovik|kofta|hudi|худи|куртк|трико|футбол|штан|кепк|kepka|panama|finka|финк/i.test(x.n || '');
function sizeRow(arr){ return `<div class="sizes">${arr.map(z => `<button data-sz="${z}" aria-pressed="false">${z}</button>`).join('')}</div>` }
const ACC = ['Universal'];
function sizeBlock(x){
  const t = x.t || (isCloth(x) ? 'cloth' : '');
  const other = `<button class="szother" data-szother>Boshqa o‘lcham yozish</button><input class="sizein" id="sizeIn" placeholder="Masalan: 2XL yoki 47" autocomplete="off" maxlength="20" hidden>`;
  if (t === 'shoe') return `<div id="sz">${sizeRow(SHOE)}${other}</div>`;
  if (t === 'cloth') return `<div id="sz">${sizeRow(CLOTH)}${other}</div>`;
  if (t === 'acc') return `<div id="sz">${sizeRow(ACC.concat(CLOTH.slice(0,4)))}${other}</div>`;
  const cloth = t !== 'mix' && isCloth(x);
  return `<div id="sz"><div class="sztabs" role="tablist"><button data-sztab="shoe" aria-selected="${!cloth}">Oyoq kiyim</button><button data-sztab="cloth" aria-selected="${cloth}">Kiyim</button></div>
   <div data-szpane="shoe"${cloth ? ' hidden' : ''}>${sizeRow(SHOE)}</div><div data-szpane="cloth"${cloth ? '' : ' hidden'}>${sizeRow(CLOTH)}</div>${other}</div>`;
}
let selSize = '';

// ---- mahsulot oynasi ----
let cur = null, selImg = 0, selQty = 1;
function openP(id){
  cur = byId(id); if (!cur) return; selImg = 0; selQty = 1; selSize = '';
  const many = cur.img.length > 1;
  $('#modal').innerHTML = `<button class="x" data-close aria-label="Yopish">×</button>
  <div class="gal"><div class="main"><img id="mImg" src="${esc(cur.img[0])}" alt="${esc(cur.b)}" referrerpolicy="no-referrer"></div>
   ${many ? `<div class="thumbs">${cur.img.map((s,i) => `<button data-img="${i}" aria-current="${i===0}" aria-label="Rasm ${i+1}"><img src="${esc(s)}" alt="" loading="lazy" referrerpolicy="no-referrer"></button>`).join('')}</div>` : ''}
   ${cur.v ? `<a class="btn dark" href="${postUrl(cur.id)}" target="_blank" rel="noopener">${play} Videoni Telegramda ko‘rish</a>` : ''}</div>
  <div class="det"><span class="brand">${esc(cur.b)} · kod #${cur.id}</span><h3 id="mTitle">${esc(cur.b)}</h3><span class="price"${cur.p == null ? ' style="font-size:22px"' : ''}>${esc(priceTxt(cur))}</span>
   ${cur.n ? `<p class="n">${esc(cur.n)}</p>` : ''}<p>Original · kargo orqali yetkaziladi</p>
   ${many ? `<div><div class="lbl">Rang / model</div><p class="pick" id="pick">Kerakli rang qaysi rasmda bo‘lsa, o‘sha rasmni bosing. Tanlangan: <b>1-rasm</b></p></div>` : ''}
   <div><div class="lbl">O‘lcham</div>${sizeBlock(cur)}<div class="hint" style="margin-top:6px">Mavjudligini admin tasdiqlaydi</div></div>
   <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap"><div class="qty"><button data-q="-1" aria-label="Kamaytirish">−</button><span id="mq">1</span><button data-q="1" aria-label="Ko‘paytirish">+</button></div>
   <button class="btn dark" id="toCart" style="flex:1">Savatchaga qo‘shish</button></div>
   <div class="warn" id="warn"></div>
   <a class="btn tg" href="${ADMIN}" style="width:100%">Savol berish — adminga yozish</a>
   <a class="tglink" href="${postUrl(cur.id)}" target="_blank" rel="noopener">Telegram kanalda ko‘rish →</a>
  </div>`;
  open('#modal');
  if (location.hash !== '#p' + id) history.replaceState(null, '', '#p' + id);
}
$('#modal').addEventListener('click', e => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.dataset.img !== undefined) {
    selImg = +t.dataset.img; $('#mImg').src = cur.img[selImg];
    t.parentElement.querySelectorAll('button').forEach(b => b.setAttribute('aria-current', b === t));
    const pk = $('#pick'); if (pk) pk.innerHTML = `Kerakli rang qaysi rasmda bo‘lsa, o‘sha rasmni bosing. Tanlangan: <b>${selImg+1}-rasm</b>`;
  }
  if (t.dataset.sz) { selSize = t.dataset.sz; document.querySelectorAll('#sz [data-sz]').forEach(b => b.setAttribute('aria-pressed', b === t)); const si = $('#sizeIn'); si.hidden = true; si.value = ''; $('#warn').textContent = '' }
  if (t.dataset.sztab) { document.querySelectorAll('[data-sztab]').forEach(b => b.setAttribute('aria-selected', b === t)); document.querySelectorAll('[data-szpane]').forEach(p => p.hidden = p.dataset.szpane !== t.dataset.sztab) }
  if (t.dataset.szother !== undefined) { const si = $('#sizeIn'); si.hidden = false; si.focus(); selSize = ''; document.querySelectorAll('#sz [data-sz]').forEach(b => b.setAttribute('aria-pressed', 'false')) }
  if (t.dataset.q) { selQty = Math.max(1, Math.min(9, selQty + (+t.dataset.q))); $('#mq').textContent = selQty }
  if (t.id === 'toCart') {
    const s = selSize || $('#sizeIn').value.trim();
    if (!s) { $('#warn').textContent = 'O‘lchamni tanlang'; return }
    const ex = cart.find(c => c.id === cur.id && c.s === s && c.i === selImg);
    ex ? ex.q += selQty : cart.push({ id: cur.id, s, i: selImg, q: selQty });
    save(); renderCart(); closeAll(); toast('Savatchaga qo‘shildi ✓');
  }
});
$('#modal').addEventListener('input', e => { if (e.target.id === 'sizeIn') $('#warn').textContent = '' });

// ---- savatcha ----
const lineSum = (x, c) => x.p == null ? 0 : x.p * c.q;
const total = () => cart.reduce((s,c) => { const x = byId(c.id); return s + (x ? lineSum(x,c) : 0) }, 0);
function renderCart(){
  cart = cart.filter(c => byId(c.id));
  const n = cart.reduce((s,c) => s + c.q, 0); const cn = $('#cnt'); cn.textContent = n; cn.classList.toggle('on', n > 0);
  $('#bar').classList.toggle('on', n > 0); $('#barBtn').textContent = `Savatcha · ${n} ta · $${total()}`;
  $('#items').innerHTML = cart.length ? cart.map((c,i) => { const x = byId(c.id); return `<div class="it"><img src="${esc(x.img[c.i] || x.img[0])}" alt="" referrerpolicy="no-referrer"><div><b>${esc(x.b)} · #${x.id}</b><small>${x.img.length > 1 ? (c.i+1) + '-rasm · ' : ''}O‘lcham: ${esc(c.s)}</small><div class="qty"><button data-i="${i}" data-d="-1" aria-label="Kamaytirish">−</button><span>${c.q}</span><button data-i="${i}" data-d="1" aria-label="Ko‘paytirish">+</button></div></div><span class="price" style="font-size:18px">${x.p == null ? '—' : '$' + lineSum(x,c)}</span></div>` }).join('') : '<div class="empty">Savatcha bo‘sh.<br>Katalogdan mahsulot tanlang.</div>';
  $('#total').textContent = '$' + total() + (cart.some(c => byId(c.id).p == null) ? ' +' : ''); $('#done').classList.remove('on');
}
$('#items').addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (!b) return; const c = cart[+b.dataset.i]; c.q += +b.dataset.d; if (c.q < 1) cart.splice(+b.dataset.i, 1); save(); renderCart() });
$('#checkout').addEventListener('click', async () => {
  if (!cart.length) { toast('Avval mahsulot tanlang'); return }
  const base = location.origin + location.pathname.replace(/index\.html$/, '');
  const lines = cart.map((c,i) => { const x = byId(c.id); const pid = (x.pl && x.pl[c.i]) || x.id;
    return `${i+1}. ${x.b} (kod #${x.id})\n   Narx: ${priceTxt(x)} · O‘lcham: ${c.s} · ${c.q} ta${x.p != null ? ' — $' + lineSum(x,c) : ''}\n   Rasm${x.img.length > 1 ? ` (${c.i+1}-rasm)` : ''}: ${postUrl(pid)}\n   Sahifa: ${base}#p${x.id}` });
  const txt = `Assalomu alaykum! Saytdan buyurtma:\n\n${lines.join('\n\n')}\n\nJami: $${total()}${cart.some(c => byId(c.id).p == null) ? ' (+ narxi adminda bo‘lganlari)' : ''}\n\nIsmim: \nTelefon: \nManzil: `;
  $('#orderText').value = txt; $('#done').classList.add('on');
  let ok = false; try { await navigator.clipboard.writeText(txt); ok = true } catch (e) {}
  if (ok) { toast('Buyurtma nusxalandi — adminga joylang'); setTimeout(() => { window.location.href = ADMIN + '?text=' + encodeURIComponent(txt) }, 900) }
});

// ---- oynalar ----
function open(id){ $('#veil').classList.add('on'); $(id).classList.add('on'); document.body.style.overflow = 'hidden' }
function closeAll(){ ['#veil','#modal','#drawer'].forEach(s => $(s).classList.remove('on')); document.body.style.overflow = ''; if (/^#p\d+$/.test(location.hash)) history.replaceState(null, '', location.pathname) }
$('#cartBtn').onclick = () => open('#drawer'); $('#barBtn').onclick = () => open('#drawer');
$('#veil').onclick = closeAll;
document.addEventListener('click', e => { if (e.target.closest('[data-close]')) closeAll() });
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeAll() });
function fromHash(){ const m = location.hash.match(/^#p(\d+)$/); if (m && byId(+m[1])) openP(+m[1]) }
window.addEventListener('hashchange', fromHash);
document.querySelectorAll('a[data-admin]').forEach(a => { a.href = ADMIN; a.textContent = a.dataset.admin === 'name' ? '@' + ADMIN_USER : a.textContent });
try { $('#yr').textContent = new Date().getFullYear() } catch (e) {}
load();
}
