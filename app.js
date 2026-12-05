'use strict';
const D = window.YT_DATA || { videos: [], shorts: [] };
const CH = D.channels || {}, CK = {}; // channel pages: by channel name / by key
for (const n in CH) CK[CH[n].key] = { ...CH[n], channel: n };
const cha = name => CH[name] ? ` data-ch="${CH[name].key}"` : '';
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const rnd = n => Math.floor(Math.random() * n);
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = rnd(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const I = (n, s = 24) => `<svg class="i" width="${s}" height="${s}" viewBox="0 0 24 24"><path d="${ICON[n]}"/></svg>`;
const I18 = n => `<svg class="i" width="18" height="18" viewBox="0 0 18 18"><path d="${ICON18[n]}"/></svg>`;
const ic = (n, c = '') => `<span class="ms ${c}">${n}</span>`; // Material Symbols: settings dialog + fake player only

/* ---------- formatting (matches youtube.com zh-TW) ---------- */
const cut = x => x >= 10 ? String(Math.floor(x)) : String(Math.floor(x * 10) / 10);
const num = n => n >= 1e8 ? cut(n / 1e8) + '億' : n >= 1e4 ? cut(n / 1e4) + '萬' : String(n);
const subsFmt = n => n >= 1e4 ? parseFloat((n / 1e4).toPrecision(3)) + '萬' : String(n);
function ago(ts) {
  if (!ts) return '';
  const d = (Date.now() / 1000 - ts) / 86400;
  if (d >= 365) return Math.floor(d / 365) + ' 年前';
  if (d >= 30) return Math.floor(d / 30) + ' 個月前';
  if (d >= 7) return Math.floor(d / 7) + ' 週前';
  if (d >= 1) return Math.floor(d) + ' 天前';
  return Math.max(1, Math.floor(d * 24)) + ' 小時前';
}
function dur(s) {
  if (!s) return '';
  const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = String(Math.floor(s % 60)).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`;
}
const COLORS = ['#ef5350', '#ab47bc', '#5c6bc0', '#0288d1', '#00897b', '#7cb342', '#f57c00', '#6d4c41', '#546e7a'];
function avatar(name, img, at = '') {
  if (img) return `<div class="av"${at}><img src="${esc(img)}" loading="lazy" referrerpolicy="no-referrer"></div>`;
  const s = String(name || '?'); let k = 0; for (const c of s) k += c.codePointAt(0);
  return `<div class="av"${at} style="background:${COLORS[k % COLORS.length]}">${esc([...s.replace(/^@/, '')][0] || '?').toUpperCase()}</div>`;
}

/* ---------- state (my thumbnails) ---------- */
const KEY = 'ytsim.v1';
let S = { profile: { channel: '我的頻道', avatar: null, subs: '1.2萬' }, items: [], theme: 'auto', device: 'auto', lang: 'zhmix', years: 0, cat: 'art' };
try { Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { }
/* content category: the feed only shows other channels' videos of the chosen type (art = drawing/design, vlog = travel vlog) */
const ALL = { videos: D.videos, shorts: D.shorts };
function applyCat() { const f = x => (x.cat || 'art') === S.cat; D.videos = ALL.videos.filter(f); D.shorts = ALL.shorts.filter(f); if (!D.videos.length) { S.cat = 'art'; applyCat(); } }
applyCat();
function applyTheme() {
  const dark = S.theme === 'dark' || (S.theme === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
}
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme);
/* phone layout: automatic on narrow screens, or forced from settings (shown as a centred phone-width column) */
let mobile = false;
function applyDevice() {
  const m = S.device === 'mobile' || (S.device !== 'desktop' && innerWidth <= 600), changed = m !== mobile;
  mobile = m; document.body.classList.toggle('m', m); document.body.classList.toggle('forced', m && innerWidth > 600);
  document.body.classList.toggle('bigside', !m && innerWidth >= 2200); // youtube widens the watch sidebar to 700px on very wide windows
  return changed;
}

/* ytimg answers a missing size with a 120px placeholder (no error event), so step through fallbacks on load too */
window.tf = (el, ...fbs) => { if (el.naturalWidth > 120) return; const k = +(el.dataset.k || 0); if (k < fbs.length) { el.dataset.k = k + 1; el.src = fbs[k]; } };

/* unified video model */
const real = v => ({
  id: v.id, title: v.title, channel: v.channel, avatar: v.avatar,
  thumb: `https://i.ytimg.com/vi/${v.id}/hq720.jpg`, fb: `https://i.ytimg.com/vi/${v.id}/mqdefault.jpg`,
  vs: num(v.views), age: ago(v.ts), dur: dur(v.duration),
  subs: v.subs ? subsFmt(v.subs) + '位訂閱者' : '', likes: num(Math.max(1, Math.round(v.views * 0.028)))
});
const mine = it => ({
  id: it.id, mine: true, title: it.title || '(未命名影片)', channel: S.profile.channel, avatar: S.profile.avatar,
  thumb: it.thumb, fb: '', vs: it.views || '0', age: it.age || '', dur: it.dur || '',
  subs: S.profile.subs ? S.profile.subs + '位訂閱者' : '', likes: '1024'
});
const extra = new Map(); // videos opened from a channel page
const myVideos = () => S.items.filter(i => i.thumb).map(mine);
const byId = id => { const m = S.items.find(i => i.id === id); if (m) return mine(m); const v = ALL.videos.find(v => v.id === id); return v ? real(v) : extra.get(id) || null; };
/* recommendation language mix: 'zhmix' approximates what a Chinese-speaking viewer gets (mostly zh, some en/ja) */
const LANGW = { zhmix: { zh: 0.7, en: 0.2, ja: 0.1 }, zh: { zh: 1 }, en: { en: 1 }, ja: { ja: 1 }, all: null };
function picker(items) {
  const w = LANGW[S.lang], langs = w ? Object.keys(w).filter(l => items.some(x => x.lang === l)) : [];
  if (!langs.length) { let pool = []; return () => { if (!pool.length) pool = shuffle(items); return pool.pop(); }; }
  const total = langs.reduce((a, l) => a + w[l], 0), pools = {};
  return () => {
    let r = Math.random() * total, l = langs[langs.length - 1];
    for (const k of langs) { if ((r -= w[k]) < 0) { l = k; break; } }
    if (!pools[l] || !pools[l].length) pools[l] = shuffle(items.filter(x => x.lang === l));
    return pools[l].pop();
  };
}
function stream(excludeId) {
  const t0 = S.years ? Date.now() / 1000 - S.years * 31557600 : 0; // only videos uploaded in the last N years
  let pool = D.videos.filter(v => v.id !== excludeId && (!t0 || v.ts >= t0));
  if (pool.length < 30) pool = D.videos.filter(v => v.id !== excludeId);
  const nx = picker(pool);
  return () => real(nx());
}
/* take n from stream, drop my videos into random distinct slots among the first `within` */
function seeded(next, n, within, excludeId) {
  const list = Array.from({ length: n }, next);
  const mv = shuffle(myVideos().filter(v => v.id !== excludeId));
  const slots = shuffle([...Array(within).keys()]).slice(0, mv.length).sort((a, b) => a - b);
  slots.forEach((p, i) => list.splice(p, 0, mv[i]));
  return list;
}
let shortNext = picker(D.shorts);
const nextShort = () => shortNext();

/* ---------- templates ---------- */
const img = v => `<img src="${esc(v.thumb)}" loading="lazy" referrerpolicy="no-referrer"${v.fb ? ` onload="tf(this,'${v.fb}')" onerror="tf(this,'${v.fb}')"` : ''}>`;
const thumb = v => `<div class="thumb">${img(v)}${v.dur ? `<span class="dur">${v.dur}</span>` : ''}</div>`;
const stats = v => `${v.vs ? `${I('play', 12)}<span class="d-only">${esc(v.vs)}</span><span class="m-only">觀看次數：${esc(v.vs)}次</span>` : ''}${v.age ? `${v.vs ? '<span class="dl"></span>' : ''}<span>${esc(v.age)}</span>` : ''}`;
const card = v => `<a class="card" href="#/watch/${v.id}">${thumb(v)}
  <div class="info">${avatar(v.channel, v.avatar, cha(v.channel))}<div class="txt"><h3 title="${esc(v.title)}">${esc(v.title)}</h3>
  <div class="mrow"><span class="ch"${cha(v.channel)}>${esc(v.channel)}</span><span class="dl"></span>${stats(v)}</div></div><span class="ibtn kebab">${I('kebab')}</span></div></a>`;
const compact = v => `<a class="cv" href="#/watch/${v.id}">${thumb(v)}
  <div class="txt"><h3 title="${esc(v.title)}">${esc(v.title)}</h3><div class="mrow"><span class="ch"${cha(v.channel)}>${esc(v.channel)}</span></div><div class="mrow">${stats(v)}</div></div>
  <span class="ibtn kebab">${I('kebab')}</span></a>`;
const SFB = id => `tf(this,'https://i.ytimg.com/vi/${id}/hq720.jpg','https://i.ytimg.com/vi/${id}/hqdefault.jpg')`;
const scard = (s, i) => `<a class="scard" href="#/shorts/${s.id}">
  <div class="thumb"><img src="https://i.ytimg.com/vi/${s.id}/oar2.jpg" loading="lazy" referrerpolicy="no-referrer" onload="${SFB(s.id)}" onerror="${SFB(s.id)}">${i % 3 === 0 ? '<span class="new d-only">新影片</span>' : ''}</div>
  <span class="ibtn kebab">${I('kebab')}</span><div class="sm"><h3 title="${esc(s.title)}">${esc(s.title)}</h3><div class="sub">觀看次數：${num(s.views)}次</div></div></a>`;
const shelf = list => list.length ? `<div class="shelf"><div class="shelf-h">${SVG.shortsRed}<span>Shorts</span><button class="ibtn">${I('kebab')}</button></div><div class="shelf-row">${list.map(scard).join('')}</div></div>` : '';

/* ---------- chrome ---------- */
function buildChrome() {
  const meAv = avatar(S.profile.channel, S.profile.avatar);
  $('#masthead').innerHTML = `<div class="mh-start"><button class="ibtn" id="guideBtn">${I('menu')}</button><a class="logo" href="#/" id="logo">${SVG.logo}<sup>TW</sup></a></div>
    <div class="mh-center"><div class="search"><input placeholder="搜尋" spellcheck="false"><button>${I('search')}</button></div><button class="ibtn mic">${I('mic')}</button></div>
    <div class="mh-end"><button class="create" data-set>${I('plus')}建立</button><button class="ibtn m-only">${ic('forum')}</button><button class="ibtn bell">${I('bell')}<b>9+</b></button><button class="ibtn m-only">${I('search')}</button><button class="me" data-set>${meAv}</button></div>`;
  const g = (i, t, on) => `<a href="#/"${on ? ' class="on"' : ''}>${ICON[i] ? I(i) : SVG[i]}<span>${t}</span></a>`;
  const hd = t => `<a class="hd" href="#/"><span>${t}</span>${I('chevR', 16)}</a>`;
  const seen = new Set(), chans = D.videos.filter(v => v.avatar && !seen.has(v.channel) && seen.add(v.channel)).slice(0, 7);
  $('#guide').innerHTML = `<div class="gsec">${g('home', '首頁', 1)}<a href="#/shorts">${I('shorts')}<span>Shorts</span></a></div>
    <div class="gsec">${hd('訂閱內容')}${chans.map((c, i) => `<a href="${CH[c.channel] ? '#/channel/' + CH[c.channel].key : '#/'}">${avatar(c.channel, c.avatar)}<span>${esc(c.channel)}</span>${i < 2 ? '<i></i>' : ''}</a>`).join('')}${g('chevD', '顯示更多')}</div>
    <div class="gsec">${hd('個人中心')}${g('channel', '你的頻道')}${g('history', '觀看記錄')}${g('playlist', '播放清單')}${g('clock', '稍後觀看')}${g('like', '喜歡的影片')}${g('video', '你的影片')}${g('download', '已下載的內容')}${g('chevD', '顯示更多')}</div>
    <div class="gsec"><h3>更多 YouTube 功能</h3>${g('premium', 'YouTube Premium')}${g('ytmusic', 'YouTube Music')}${g('kids', 'YouTube Kids')}${g('labs', 'YouTube Labs')}</div>
    <div class="gsec"><h3>探索</h3>${g('music', '音樂')}${g('movie', '電影')}${g('live', '直播')}${g('chevD', '顯示更多')}</div>
    <div class="gsec">${g('flag', '檢舉記錄')}</div>
    <div class="gfoot"><div><a>簡介</a><a>媒體</a><a>著作權</a><a>與我們聯絡</a><a>創作者</a><a>廣告</a><a>開發人員</a></div><div><a>條款</a><a>隱私權</a><a>政策與安全性</a><a>YouTube 運作方式</a><a>測試新功能</a></div><p>© 2026 Google LLC</p></div>`;
  const m = (i, t, href = '#/') => `<a href="${href}">${I(i)}<span>${t}</span></a>`;
  $('#mini').innerHTML = m('home', '首頁') + m('shorts', 'Shorts', '#/shorts') + m('subs', '訂閱內容') + m('you', '你');
  $('#tabbar').innerHTML = `<a href="#/">${I('home')}<span>首頁</span></a><a href="#/shorts">${I('shorts')}<span>Shorts</span></a>
    <button class="plus" data-set><div>${I('plus')}</div></button><button data-set>${meAv}<span>你</span></button>`;
  const chips = S.cat === 'vlog' ? ['全部', '音樂', '旅遊', 'Vlog', '日本', 'Podcast', '美食', '合輯', '自由行', '直播中', '最新上傳', '已觀看', '讓你耳目一新']
    : ['全部', '音樂', '繪畫', 'Podcast', '素描', '合輯', '動畫', '水彩畫', '視覺藝術', '插畫', '最新上傳', '已觀看', '讓你耳目一新'];
  const mtabs = ['首頁', '訂閱內容', '電影與電視節目', '音樂', '直播', '更多'];
  $('#chips').innerHTML = chips.map((c, i) => `<button class="chip d-only${i ? '' : ' on'}">${c}</button>`).join('')
    + `<button class="mtab plus m-only">${I('plus')}</button>` + mtabs.map((c, i) => `<button class="mtab m-only${i ? '' : ' on'}">${c}</button>`).join('');
  $('#chips').onclick = e => { const b = e.target.closest('.chip,.mtab'); if (!b || b.classList.contains('plus')) return; const k = b.classList.contains('mtab') ? '.mtab' : '.chip'; $('#chips ' + k + '.on').classList.remove('on'); b.classList.add('on'); buildHome(); scrollTo(0, 0); };
  $('#guideBtn').onclick = () => {
    if (document.body.classList.contains('nog') || innerWidth <= 1312) document.body.classList.toggle('drawer');
    else document.body.classList.toggle('mini');
  };
  $('#logo').onclick = () => { buildHome(); scrollTo(0, 0); };
}
$('#scrim').onclick = () => document.body.classList.remove('drawer');
document.addEventListener('click', e => { if (e.target.closest('[data-set]')) openSettings(); });
/* channel name / avatar inside a video link opens the channel page instead */
document.addEventListener('click', e => { const c = e.target.closest('[data-ch]'); if (c) { e.preventDefault(); location.hash = '#/channel/' + c.dataset.ch; } });

/* ---------- home: rows of `cols`, Shorts shelf after row 1, row 2, then every 3 rows (order measured on youtube.com) ---------- */
let cols = 4, H = null, homeY = 0;
function setCols() {
  const w = $('#main').clientWidth, c = mobile ? 1 : w >= 1500 ? 4 : w >= 1100 ? 3 : w >= 700 ? 2 : 1;
  const changed = c !== cols; cols = c; document.documentElement.style.setProperty('--cols', c);
  return changed;
}
function buildHome() {
  if (!D.videos.length) { $('#feed').innerHTML = '<p style="padding:40px;color:var(--text2)">尚未載入影片資料(data/data.js)。</p>'; return; }
  const s = stream();
  H = { next: s, shown: [], buf: seeded(s, 20, 20), shelves: [] }; // my thumbnails land inside the first 20 videos
  layoutHome();
}
function layoutHome() { // re-flow everything already shown (used when the column count changes)
  if (!H) return;
  H.buf = H.shown.concat(H.buf); H.shown = []; H.seg = 0; $('#feed').innerHTML = ''; fill();
}
function homeMore() {
  const rows = H.seg < 2 ? 1 : 3, n = rows * (mobile ? 4 : cols);
  const vids = Array.from({ length: n }, () => H.buf.length ? H.buf.shift() : H.next());
  H.shown.push(...vids);
  const sh = H.shelves[H.seg] || (H.shelves[H.seg] = Array.from({ length: Math.min(12, D.shorts.length) }, nextShort));
  $('#feed').insertAdjacentHTML('beforeend', `<div class="grid">${vids.map(card).join('')}</div>` + shelf(sh));
  H.seg++;
}

/* ---------- watch ---------- */
let sideNext;
const COMMENTS = [['@lightandshadow_', '2 週前', '這個光影處理真的太美了，成品可以直接當桌布', '1204'], ['@minadraws', '1 個月前', 'The colors in this one are unreal. Instant subscribe.', '836'],
['@阿哲的日常', '3 週前', '看完馬上想拿起筆來畫', '412'], ['@studio.kei', '5 天前', '請問用的是哪一款筆刷？質感好漂亮', '97'], ['@inkandpaper', '2 個月前', 'Been following since the early videos, the growth is insane', '258'], ['@yuki__art', '1 週前', '線條也太穩了吧', '63']];
function buildWatch(id) {
  const v = byId(id); if (!v) { location.hash = '#/'; return; }
  const s = stream(id); const first = seeded(s, 10, 10, id); // my thumbnails land inside the first 10 recommendations
  sideNext = () => first.length ? first.shift() : s();
  const me = avatar(S.profile.channel, S.profile.avatar), rb = (i, t) => `<button class="pill round">${i}<span class="m-only">${t}</span></button>`;
  $('#watch').innerHTML = `<div class="primary">
    <div class="player"><a class="back m-only" href="#/">${I('chevD')}</a>${img(v)}<div class="pc"><div class="pbar"><i></i></div><div class="pbtns">${ic('play_arrow')}${ic('skip_next')}${ic('volume_up')}<span class="t">0:07 / ${v.dur || '10:00'}</span><span class="sp"></span>${ic('subtitles')}${ic('settings')}${ic('picture_in_picture_alt')}${ic('crop_16_9')}${ic('fullscreen')}</div></div></div>
    <h1 class="w-title">${esc(v.title)}</h1>
    <div class="owner">${avatar(v.channel, v.avatar, cha(v.channel))}<div class="who"${cha(v.channel)}><div class="nm">${esc(v.channel)}</div><div class="sc">${v.subs}</div></div>
      <button class="pill inv">訂閱</button>
      <div class="acts"><span class="seg"><button class="pill">${I('like')}<span>${v.likes}</span></button><button class="pill">${I('dislike')}</button></span>${rb(I('share'), '分享')}${rb(SVG.ask, '提問')}${rb(I('save'), '儲存')}<button class="pill round d-only">${I('moreH')}</button></div></div>
    <div class="desc"><b>觀看次數：${esc(v.vs)}次</b><b>${esc(v.age)}</b><br><span style="font-weight:500">…更多內容</span></div>
    <div class="teaser m-only"><b>留言 ${COMMENTS.length * 17 + 1}</b><div>${avatar(COMMENTS[0][0])}<span>${COMMENTS[0][2]}</span></div></div>
    <div class="cm-h"><h2>${COMMENTS.length * 17 + 1} 則留言</h2><span>${I('sort')}排序依據</span></div>
    <div class="cm-add">${me}<div>發表留言...</div></div>
    ${COMMENTS.map(c => `<div class="cm">${avatar(c[0])}<div><div class="hd">${c[0]}<span>${c[1]}</span></div><div>${c[2]}</div><div class="ft"><button>${I18('like')}</button><em>${c[3]}</em><button>${I18('dislike')}</button><b>回覆</b></div></div></div>`).join('')}
  </div>
  <div class="secondary"><div class="side-chips"><button class="chip on">全部</button><button class="chip">「${esc(v.channel)}」上傳的影片</button><button class="chip">相關內容</button><button class="chip">為你推薦</button></div><div id="side"></div></div>`;
  fill();
}
const sideMore = () => $('#side').insertAdjacentHTML('beforeend', Array.from({ length: 20 }, sideNext).map(mobile ? card : compact).join(''));

/* ---------- channel page (measured on youtube.com/@handle/videos: 1284px column, 3 video / 6 Shorts columns) ---------- */
let C = null;
const loadCh = key => new Promise(r => {
  if (window.YT_CH?.[key]) return r(window.YT_CH[key]);
  const s = document.createElement('script'); s.src = `data/ch/${key}.js`; s.onload = () => r(window.YT_CH?.[key]); s.onerror = () => r(null); document.head.append(s);
});
const chVid = (c, a) => { const v = real({ id: a[0], title: a[1], views: a[2], duration: a[3], ts: a[4], channel: c.channel, avatar: c.avatar, subs: c.subs }); if (!a[2]) v.vs = ''; extra.set(v.id, v); return v; };
const ccard = v => `<a class="card cc" href="#/watch/${v.id}">${thumb(v)}<div class="info"><div class="txt"><h3 title="${esc(v.title)}">${esc(v.title)}</h3><div class="mrow">${stats(v)}</div></div><span class="ibtn kebab">${I('kebab')}</span></div></a>`;
const cshort = a => scard({ id: a[0], title: a[1], views: a[2] }, 1);
async function buildChannel(key, tab) {
  const c = CK[key]; if (!c) { location.hash = '#/'; return; }
  const el = $('#channel');
  if (!C || C.key !== key) {
    el.innerHTML = ''; const data = await loadCh(key) || { videos: [], shorts: [] };
    if (page !== 'channel' || location.hash.split('/')[2] !== key) return;
    C = { key, data, sort: 'new' };
  }
  const d = C.data, tabs = [['home', '首頁'], ['videos', '影片']].concat(d.shorts.length ? [['shorts', 'Shorts']] : []);
  C.tab = tabs.some(t => t[0] === tab) ? tab : 'home'; C.i = 0;
  const vs = d.videos.slice();
  if (C.sort === 'pop' || C.tab === 'home') vs.sort((a, b) => b[2] - a[2]); else if (C.sort === 'old') vs.reverse();
  C.list = C.tab === 'shorts' ? d.shorts : vs;
  const meta = `<b>${esc(c.handle || '')}</b><i class="d1">•</i><span>${[c.subs ? subsFmt(c.subs) + '位訂閱者' : '', (c.videoCount || d.videos.length) + ' 部影片'].filter(Boolean).join('<i>•</i>')}</span>`;
  el.innerHTML = `<div class="ch-top">${c.banner ? `<div class="ch-banner"><img src="${esc(c.banner)}" referrerpolicy="no-referrer"></div>` : ''}
    <div class="ch-head">${avatar(c.channel, c.avatar)}<div class="ch-info"><h1>${esc(c.channel)}</h1><div class="ch-meta">${meta}</div></div>
      <div class="ch-more">${c.description ? `<div class="ch-desc"><span>${esc(c.description.split('\n')[0])}</span><b>…顯示更多</b></div>` : ''}
      <div class="ch-act"><button class="pill inv">訂閱</button></div></div></div></div>
    <div class="ch-tabs"><div>${tabs.map(t => `<a href="#/channel/${key}/${t[0]}"${t[0] === C.tab ? ' class="on"' : ''}>${t[1]}</a>`).join('')}<a>播放清單</a><a>貼文</a><span class="ibtn d-only">${I('search')}</span></div></div>
    <div class="ch-body">${C.tab === 'home'
      ? `<h2 class="ch-sec">熱門影片</h2><div class="ch-grid">${vs.slice(0, 6).map(a => ccard(chVid(c, a))).join('')}</div>` + (d.shorts.length ? `<h2 class="ch-sec">Shorts</h2><div class="ch-sgrid">${d.shorts.slice(0, 6).map(cshort).join('')}</div>` : '')
      : `<div class="ch-chips">${C.tab === 'videos' ? [['new', '最新'], ['pop', '熱門'], ['old', '最舊']].map(o => `<button class="chip${C.sort === o[0] ? ' on' : ''}" data-sort="${o[0]}">${o[1]}</button>`).join('') : '<button class="chip on">最新</button>'}</div><div class="${C.tab === 'shorts' ? 'ch-sgrid' : 'ch-grid'}" id="chList"></div>`}</div>`;
  fill();
}
function chMore() {
  const box = $('#chList'); if (!box || C.i >= C.list.length) return false;
  const part = C.list.slice(C.i, C.i += 36), c = CK[C.key];
  box.insertAdjacentHTML('beforeend', part.map(C.tab === 'shorts' ? cshort : a => ccard(chVid(c, a))).join(''));
  return true;
}
document.addEventListener('click', e => { const b = e.target.closest('[data-sort]'); if (b && C) { C.sort = b.dataset.sort; buildChannel(C.key, C.tab); } });

/* ---------- shorts player ---------- */
let spList = [], spI = 0;
function buildShorts(id) {
  if (!D.shorts.length) { location.hash = '#/'; return; }
  if (!spList.length || (id && spList[spI]?.id !== id)) {
    const w = LANGW[S.lang], pool = w ? D.shorts.filter(x => w[x.lang]) : D.shorts;
    spList = shuffle(pool.length ? pool : D.shorts); const k = spList.findIndex(s => s.id === id);
    if (k > 0) [spList[0], spList[k]] = [spList[k], spList[0]]; spI = 0;
  }
  const s = spList[spI];
  $('#shorts').innerHTML = `<div class="sp-v"><img src="https://i.ytimg.com/vi/${s.id}/oar2.jpg" referrerpolicy="no-referrer" onload="${SFB(s.id)}" onerror="${SFB(s.id)}">
    <div class="sp-o"><div class="r"><span${cha(s.channel)} style="display:contents">${avatar(s.channel, CH[s.channel]?.avatar)}${esc(s.handle || s.channel)}</span><button class="pill">訂閱</button></div><div>${esc(s.title)}</div></div></div>
    <div class="sp-a">${[['like', num(Math.max(1, Math.round(s.views * 0.04)))], ['dislike', '不喜歡'], ['sort', num(Math.max(1, Math.round(s.views * 0.0012)))], ['share', '分享'], ['kebab', '']].map(a => `<div><button class="ibtn">${I(a[0])}</button><br>${a[1]}</div>`).join('')}</div>
    <div class="sp-nav"><button class="ibtn" onclick="spGo(-1)">${ic('arrow_upward')}</button><button class="ibtn" onclick="spGo(1)">${ic('arrow_downward')}</button></div>`;
}
let spLock = 0;
window.spGo = d => {
  const n = spI + d; if (n < 0 || Date.now() < spLock) return; spLock = Date.now() + 350;
  spI = n % spList.length; history.replaceState(null, '', '#/shorts/' + spList[spI].id); buildShorts(spList[spI].id);
};
addEventListener('wheel', e => { if (!$('#shorts').hidden && $('#modal').hidden && Math.abs(e.deltaY) > 20) spGo(e.deltaY > 0 ? 1 : -1); }, { passive: true });
addEventListener('keydown', e => { if ($('#shorts').hidden || !$('#modal').hidden) return; if (e.key === 'ArrowDown') spGo(1); if (e.key === 'ArrowUp') spGo(-1); });
let ty = null;
addEventListener('touchstart', e => { ty = e.touches[0].clientY; }, { passive: true });
addEventListener('touchend', e => { if (ty === null || $('#shorts').hidden) return; const d = ty - e.changedTouches[0].clientY; ty = null; if (Math.abs(d) > 50) spGo(d > 0 ? 1 : -1); }, { passive: true });

/* ---------- infinite scroll + routing ---------- */
let page = 'home';
function fill() {
  let guard = 0;
  while (guard++ < 8 && page !== 'shorts' && document.documentElement.scrollHeight - scrollY - innerHeight < 1800) {
    if (page === 'home' && H) homeMore(); else if (page === 'watch' && sideNext && $('#side')) sideMore(); else if (page === 'channel' && C && chMore()) continue; else break;
  }
}
addEventListener('scroll', fill, { passive: true });
addEventListener('resize', () => {
  const dev = applyDevice(), c = setCols();
  if (dev && (page === 'watch' || page === 'channel')) return route();
  if ((dev || c) && page === 'home') layoutHome();
  fill();
});
function route() {
  const [, p, id, sub] = location.hash.split('/');
  if (page === 'home') homeY = scrollY;
  page = p === 'watch' ? 'watch' : p === 'shorts' ? 'shorts' : p === 'channel' ? 'channel' : 'home';
  $('#home').hidden = page !== 'home'; $('#watch').hidden = page !== 'watch'; $('#shorts').hidden = page !== 'shorts'; $('#channel').hidden = page !== 'channel';
  document.body.classList.toggle('nog', page === 'watch'); document.body.classList.remove('drawer');
  if (page === 'watch') { buildWatch(id); scrollTo(0, 0); }
  else if (page === 'shorts') { buildShorts(id); scrollTo(0, 0); }
  else if (page === 'channel') { const same = C && C.key === id; buildChannel(id, sub); if (!same) scrollTo(0, 0); }
  else { if (setCols()) layoutHome(); scrollTo(0, homeY); fill(); }
}
addEventListener('hashchange', route);

/* ---------- settings ---------- */
const loadImg = src => new Promise(r => { const im = new Image(); im.onload = () => r(im); im.src = src; });
/* keep the (downscaled) original so the crop can be re-adjusted any time after upload */
async function toSrc(file, max) {
  const u = URL.createObjectURL(file), im = await loadImg(u), k = Math.min(1, max / Math.max(im.width, im.height));
  const c = document.createElement('canvas'); c.width = Math.round(im.width * k); c.height = Math.round(im.height * k);
  c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u);
  return c.toDataURL('image/jpeg', 0.9);
}
/* crop = {z: zoom >= 1 over "cover", cx, cy: centre of the visible region, 0..1} */
function region(im, c, w, h) {
  const k = Math.max(w / im.width, h / im.height) * c.z, vw = w / k, vh = h / k;
  const sx = Math.min(im.width - vw, Math.max(0, c.cx * im.width - vw / 2)), sy = Math.min(im.height - vh, Math.max(0, c.cy * im.height - vh / 2));
  return { k, vw, vh, sx, sy };
}
async function renderCrop(src, c, w, h) {
  const im = await loadImg(src), r = region(im, c, w, h), cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  cv.getContext('2d').drawImage(im, r.sx, r.sy, r.vw, r.vh, 0, 0, w, h);
  return cv.toDataURL('image/jpeg', 0.9);
}
const CROP0 = () => ({ z: 1, cx: 0.5, cy: 0.5 });
async function openCrop(o) { // o: {src, crop, round, done(crop), replace()}
  const im = await loadImg(o.src), c = { ...CROP0(), ...o.crop }, W = Math.min(o.round ? 360 : 640, innerWidth - 64, mobile ? 366 : 9999), H2 = o.round ? W : W * 9 / 16;
  const el = document.createElement('div'); el.className = 'crop';
  el.innerHTML = `<div class="dlg" style="width:auto"><div class="dlg-h">調整範圍<button class="ibtn" data-c="x">${ic('close')}</button></div>
    <div class="dlg-b"><div class="frame${o.round ? ' round' : ''}" style="width:${W}px;height:${H2}px"><img src="${o.src}" draggable="false"></div>
    <div class="zoom">${ic('zoom_out')}<input type="range" min="1" max="4" step="0.01">${ic('zoom_in')}</div></div>
    <div class="dlg-f"><button class="blue" data-c="rep" style="margin-right:auto">更換圖片</button><button class="pill" data-c="x">取消</button><button class="pill inv" data-c="ok">完成</button></div></div>`;
  document.body.append(el);
  const fr = $('.frame', el), pic = $('img', el), rg = $('input', el); let k = 1;
  const paint = () => {
    const r = region(im, c, W, H2); k = r.k; c.cx = (r.sx + r.vw / 2) / im.width; c.cy = (r.sy + r.vh / 2) / im.height;
    pic.style.cssText = `width:${im.width * k}px;height:${im.height * k}px;left:${-r.sx * k}px;top:${-r.sy * k}px`; rg.value = c.z;
  };
  let last = null;
  fr.onpointerdown = e => { last = [e.clientX, e.clientY]; fr.setPointerCapture(e.pointerId); };
  fr.onpointermove = e => { if (!last) return; c.cx -= (e.clientX - last[0]) / (im.width * k); c.cy -= (e.clientY - last[1]) / (im.height * k); last = [e.clientX, e.clientY]; paint(); };
  fr.onpointerup = fr.onpointercancel = () => last = null;
  fr.addEventListener('wheel', e => { e.preventDefault(); c.z = Math.min(4, Math.max(1, c.z * (e.deltaY < 0 ? 1.08 : 1 / 1.08))); paint(); }, { passive: false });
  rg.oninput = () => { c.z = +rg.value; paint(); };
  el.onclick = e => {
    const a = e.target.closest('[data-c]')?.dataset.c; if (!a) return;
    e.stopPropagation(); el.remove(); if (a === 'ok') o.done(c); if (a === 'rep') o.replace();
  };
  paint();
}
function pick(cb) { const f = document.createElement('input'); f.type = 'file'; f.accept = 'image/*'; f.onchange = () => f.files[0] && cb(f.files[0]); f.click(); }
let draft;
function openSettings() { draft = JSON.parse(JSON.stringify(S)); if (!draft.items.length) addItem(); drawSettings(); $('#modal').hidden = false; }
function addItem() { draft.items.push({ id: 'my_' + Date.now().toString(36) + rnd(999), title: '', thumb: null, views: '12萬', age: '3 天前', dur: '12:34' }); }
const sel = (a, cur, opts) => `<select data-a="${a}">${opts.map(o => `<option value="${o[0]}"${cur === o[0] ? ' selected' : ''}>${o[1]}</option>`).join('')}</select>`;
function drawSettings() {
  const p = draft.profile;
  $('#modal').innerHTML = `<div class="dlg"><div class="dlg-h">我的縮圖<button class="ibtn" data-a="close">${ic('close')}</button></div>
  <div class="dlg-b">
    <div class="prof"><span data-a="avatar"${p.avatar ? ' class="has"' : ''} title="頭像">${avatar(p.channel, p.avatar)}</span>
      <div><label>頻道名稱</label><input type="text" data-p="channel" value="${esc(p.channel)}"></div>
      <div style="flex:.5"><label>訂閱數</label><input type="text" data-p="subs" value="${esc(p.subs)}"></div>
      <div style="flex:.5"><label>外觀</label>${sel('theme', draft.theme, [['auto', '跟隨系統'], ['dark', '深色'], ['light', '淺色']])}</div>
      <div style="flex:.5"><label>裝置</label>${sel('device', draft.device, [['auto', '自動'], ['desktop', '電腦版'], ['mobile', '手機版']])}</div></div>
    ${draft.items.map((it, i) => `<div class="item" data-i="${i}">
      <div class="drop${it.thumb ? ' has' : ''}" data-a="thumb"${it.thumb ? ` style="background-image:url(${it.thumb})"` : ''}>${ic('add_photo_alternate')}<span>點擊或拖曳縮圖</span></div>
      <div class="f"><div class="w"><label>標題</label><input type="text" data-k="title" value="${esc(it.title)}" placeholder="輸入影片標題"></div>
        <div><label>觀看次數</label><input type="text" data-k="views" value="${esc(it.views)}"></div>
        <div><label>上傳時間</label><input type="text" data-k="age" value="${esc(it.age)}"></div>
        <div><label>片長</label><input type="text" data-k="dur" value="${esc(it.dur)}"></div>
        <div class="w" style="text-align:right"><button class="blue" data-a="del">移除</button></div></div></div>`).join('')}
  </div>
  <div class="dlg-f"><button class="blue" data-a="add" style="margin-right:auto">新增一組</button><button class="pill" data-a="close">取消</button><button class="pill inv" data-a="save">確認並隨機放置</button></div></div>`;
}
const modal = $('#modal');
const onField = e => {
  const t = e.target, row = t.closest('.item');
  if (t.dataset.p) draft.profile[t.dataset.p] = t.value;
  if (t.dataset.k && row) draft.items[row.dataset.i][t.dataset.k] = t.value;
  if (t.dataset.a === 'theme') draft.theme = t.value;
  if (t.dataset.a === 'device') draft.device = t.value;
};
modal.addEventListener('input', onField); modal.addEventListener('change', onField);
async function setThumb(i, file) {
  if (!file || !file.type.startsWith('image/')) return;
  const it = draft.items[i]; it.src = await toSrc(file, 1920); it.crop = CROP0(); it.thumb = await renderCrop(it.src, it.crop, 1280, 720); drawSettings();
}
async function setAvatar(file) {
  const p = draft.profile; p.avatarSrc = await toSrc(file, 800); p.avatarCrop = CROP0(); p.avatar = await renderCrop(p.avatarSrc, p.avatarCrop, 176, 176); drawSettings();
}
function editThumb(i) { // first click uploads straight away; later clicks open the crop adjuster
  const it = draft.items[i]; if (!it.thumb) return pick(f => setThumb(i, f));
  openCrop({ src: it.src || it.thumb, crop: it.crop, replace: () => pick(f => setThumb(i, f)),
    done: async c => { it.src = it.src || it.thumb; it.crop = c; it.thumb = await renderCrop(it.src, c, 1280, 720); drawSettings(); } });
}
function editAvatar() {
  const p = draft.profile; if (!p.avatar) return pick(setAvatar);
  openCrop({ src: p.avatarSrc || p.avatar, crop: p.avatarCrop, round: true, replace: () => pick(setAvatar),
    done: async c => { p.avatarSrc = p.avatarSrc || p.avatar; p.avatarCrop = c; p.avatar = await renderCrop(p.avatarSrc, c, 176, 176); drawSettings(); } });
}
modal.addEventListener('click', e => {
  const b = e.target.closest('[data-a]'); if (!b || b.tagName === 'SELECT') return;
  const a = b.dataset.a, row = b.closest('.item'), i = row && +row.dataset.i;
  if (a === 'close') modal.hidden = true;
  if (a === 'add') { addItem(); drawSettings(); $('.dlg-b').scrollTop = 1e6; }
  if (a === 'del') { draft.items.splice(i, 1); drawSettings(); }
  if (a === 'thumb') editThumb(i);
  if (a === 'avatar') editAvatar();
  if (a === 'save') {
    draft.items = draft.items.filter(it => it.thumb);
    try { localStorage.setItem(KEY, JSON.stringify(draft)); } catch (err) { alert('縮圖太多,瀏覽器儲存空間不足,請移除幾組後再試。'); return; }
    S = draft; modal.hidden = true; applyTheme(); applyDevice(); buildChrome(); setCols(); homeY = 0; buildHome();
    if (page !== 'home') location.hash = '#/'; else scrollTo(0, 0);
  }
});
modal.addEventListener('dragover', e => { const d = e.target.closest('.drop'); if (d) { e.preventDefault(); d.classList.add('over'); } });
modal.addEventListener('dragleave', e => e.target.closest('.drop')?.classList.remove('over'));
modal.addEventListener('drop', e => { const d = e.target.closest('.drop'); if (d) { e.preventDefault(); setThumb(+d.closest('.item').dataset.i, e.dataTransfer.files[0]); } });

/* ---------- floating control panel ---------- */
const fab = $('#fab'), fabMenu = $('#fabMenu');
function drawFab() {
  const seg = (grp, cur, opts) => `<div class="fseg">${opts.map(o => `<button data-f="${grp}" data-v="${o[0]}"${cur === o[0] ? ' class="on"' : ''}>${o[1]}</button>`).join('')}</div>`;
  fabMenu.innerHTML = `<label>類型</label>${seg('cat', S.cat, [['art', '繪畫・設計'], ['vlog', '旅遊 Vlog']])}
    <label>裝置</label>${seg('device', S.device, [['desktop', '電腦版'], ['mobile', '手機 App'], ['auto', '自動']])}
    <label>頁面</label>${seg('page', page, [['home', '主頁'], ['watch', '影片頁'], ['shorts', 'Shorts']])}
    <label>推薦語言</label>${seg('lang', S.lang, [['zhmix', '中文為主'], ['zh', '中'], ['en', '英'], ['ja', '日'], ['all', '全部']])}
    <label>上傳時間</label>${seg('years', String(S.years || 0), [['0', '不限'], ['1', '1 年內'], ['2', '2 年內'], ['3', '3 年內'], ['5', '5 年內']])}
    <label>外觀</label>${seg('theme', S.theme, [['dark', '深色'], ['light', '淺色'], ['auto', '跟隨系統']])}
    <div class="fact"><button data-f="edit">${ic('image')}修改我的縮圖</button><button data-f="shuffle">${ic('shuffle')}重新洗牌</button></div>`;
}
const saveS = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { } };
function toggleFab(open) { fabMenu.hidden = !open; fab.classList.toggle('open', open); if (open) drawFab(); }
$('#fabBtn').onclick = () => toggleFab(fabMenu.hidden);
document.addEventListener('click', e => { if (!fabMenu.hidden && !e.composedPath().includes(fab)) toggleFab(false); });
fabMenu.onclick = e => {
  const b = e.target.closest('[data-f]'); if (!b) return;
  const f = b.dataset.f, v = b.dataset.v;
  if (f === 'edit') { toggleFab(false); return openSettings(); }
  if (f === 'shuffle') { toggleFab(false); if (page === 'home') { buildHome(); scrollTo(0, 0); } else route(); return; }
  if (f === 'cat') { S.cat = v; saveS(); applyCat(); shortNext = picker(D.shorts); spList = []; buildChrome(); if (page === 'home') { buildHome(); scrollTo(0, 0); } else if (page === 'watch') location.hash = '#/watch/' + D.videos[rnd(D.videos.length)].id; else route(); }
  if (f === 'lang') { S.lang = v; saveS(); shortNext = picker(D.shorts); spList = []; if (page === 'home') { buildHome(); scrollTo(0, 0); } else route(); }
  if (f === 'years') { S.years = +v; saveS(); if (page === 'home') { buildHome(); scrollTo(0, 0); } else route(); }
  if (f === 'theme') { S.theme = v; saveS(); applyTheme(); }
  if (f === 'device') { S.device = v; saveS(); applyDevice(); setCols(); if (page === 'home') layoutHome(); else route(); }
  if (f === 'page') {
    const rv = D.videos.length ? D.videos[rnd(D.videos.length)].id : '';
    const h = v === 'home' ? '#/' : v === 'shorts' ? '#/shorts' : '#/watch/' + rv;
    if (location.hash === h || (v === 'home' && page === 'home')) { if (v === 'home') scrollTo(0, 0); } else location.hash = h;
    return setTimeout(drawFab, 60);
  }
  drawFab();
};

/* ---------- boot ---------- */
applyTheme(); applyDevice(); buildChrome(); setCols(); buildHome(); route();
if (!S.items.length) openSettings();
