const $ = s => document.querySelector(s);
const d = $('dialog');
const filters = [...document.querySelectorAll('select')];
const esc = x => String(x).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
const v = f => esc(f.value);
const affUrl = (url, platform) =>
  typeof window.buildAffiliateUrl === 'function' ? window.buildAffiliateUrl(url, platform) : url;

const link = (url, label, cls = '') =>
  /^https:\/\//.test(url)
    ? `<a target="_blank" rel="noopener noreferrer" class="${cls}" href="${esc(url)}">${label} ↗</a>`
    : '';
const route = s =>
  link(
    'https://www.google.com/maps/dir/?api=1&destination=' +
      encodeURIComponent('東京都' + s.address.value + ' ' + s.name.value),
    '経路',
    'route'
  );
const mapsPhotoReviewLink = s =>
  link(
    'https://www.google.com/maps/search/?api=1&query=' +
      encodeURIComponent('東京都' + s.address.value + ' ' + s.name.value),
    'Googleマップで写真・口コミを見る',
    'dialog-link'
  );

const pics = {
  cobachi: 'kuramae-nb',
  single: 'p1',
  moksha: 'p2',
  mumbai: 'p3',
  bliss: 'p5',
  chiyaba: 'p0',
  urn: 'p4',
  julay: 'p6',
  mychai: 'p7',
  chaipio: 'p1',
  ocher: 'p2',
  tynk: 'p3',
  shorakuen: 'p5',
  icstea: 'p0',
  cafechairo: 'p4'
};

const brandLogos = {
  cobachi: { mark: 'COBACHI CHAI', sub: 'KURAMAE', bg: 'linear-gradient(145deg, #4b2b1d, #2d1810)' },
  single: { mark: 'Single O', sub: 'RYOGOKU', bg: 'linear-gradient(145deg, #2d4237, #1b2a22)' },
  moksha: { mark: 'MOKSHA CHAI', sub: 'NAKAMEGURO', bg: 'linear-gradient(145deg, #7c381f, #4c1f10)' },
  mumbai: { mark: 'MUMBAI DINING', sub: 'EBISU', bg: 'linear-gradient(145deg, #6d3d1c, #3f210d)' },
  bliss: { mark: 'BLISS', sub: 'KURAMAE', bg: 'linear-gradient(145deg, #3c342b, #231e19)' },
  chiyaba: { mark: 'Chiyaba', sub: 'NAKAMEGURO', bg: 'linear-gradient(145deg, #374a38, #202d21)' },
  urn: { mark: 'uRn. chAi&TeA', sub: 'EBISU', bg: 'linear-gradient(145deg, #5c3a28, #362015)' },
  julay: { mark: 'JULAY', sub: 'KOENJI', bg: 'linear-gradient(145deg, #6b4522, #3e2712)' },
  mychai: { mark: 'myChai', sub: 'RYOGOKU', bg: 'linear-gradient(145deg, #7d4225, #4b2412)' },
  chaipio: { mark: 'ChaiPio', sub: 'SHIMOKITAZAWA', bg: 'linear-gradient(145deg, #8b4720, #55280f)' },
  ocher: { mark: 'OCHER', sub: 'SHIMOKITAZAWA', bg: 'linear-gradient(145deg, #7a5228, #482f15)' },
  tynk: { mark: 'TYNK', sub: 'KABUTOCHO', bg: 'linear-gradient(145deg, #2f453b, #1c2b24)' },
  shorakuen: { mark: '小楽園', sub: 'YOYOGI-UEHARA', bg: 'linear-gradient(145deg, #6b3328, #3e1b15)' },
  icstea: { mark: 'icsTEA', sub: 'YOYOGI PARK', bg: 'linear-gradient(145deg, #3b4b3e, #232d25)' },
  cafechairo: { mark: 'かふぇ茶色', sub: 'OMOTESANDO', bg: 'linear-gradient(145deg, #523b28, #312216)' }
};

function faviconUrl(url) {
  try {
    if (!/^https:\/\//.test(url)) return '';
    const host = new URL(url).hostname;
    if (host.includes('google.com') || host.includes('instagram.com')) return '';
    return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(host)}&sz=128`;
  } catch {
    return '';
  }
}

/* Approximate coordinates for Tokyo 23 wards pin map */
const coords = {
  cobachi: [35.7034, 139.7910],
  single: [35.6996, 139.8045],
  moksha: [35.6468, 139.6960],
  mumbai: [35.6467, 139.7101],
  bliss: [35.7012, 139.7918],
  chiyaba: [35.6425, 139.6982],
  urn: [35.6462, 139.7145],
  julay: [35.7068, 139.6476],
  mychai: [35.6975, 139.7985],
  chaipio: [35.6615, 139.6690],
  ocher: [35.6619, 139.6675],
  tynk: [35.6815, 139.7785],
  shorakuen: [35.6682, 139.6815],
  icstea: [35.6670, 139.6895],
  cafechairo: [35.6660, 139.7082]
};
const ed = id => (window.editorial && window.editorial[id]) || null;
const placeInfo = id => (window.placesCache && window.placesCache[id]) || null;

function photoProps(s) {
  const pl = placeInfo(s.id);
  if (pl && pl.photoUrl && /^https:\/\//.test(pl.photoUrl)) {
    return {
      cls: 'photo custom-photo',
      style: `--custom-url: url("${esc(pl.photoUrl)}")`,
      badge: pl.photoAttribution || '公式写真'
    };
  }
  return {
    cls: 'photo ' + (pics[s.id] ?? 'p7'),
    style: '',
    badge: 'AIイメージ'
  };
}

/* 1. Data-driven editorial slides */
const rawEntries = [
  { label: 'Tokyo Chai Walk', title: '今日は、どの街で<br>チャイを飲む？', cls: 'hero-nb' },
  { label: 'Spice & Tea', title: '蔵前のクラフトチャイを<br>見てみる。', cls: 'kuramae-nb', id: 'cobachi', menuName: 'linen' },
  { label: 'Chai Soda', title: '中目黒の<br>クラフトチャイソーダ。', cls: 'p2', id: 'moksha', menuName: 'クラフトチャイソーダ' },
  { label: 'Chai Latte', title: '両国のカフェで<br>チャイラテを。', cls: 'p1', id: 'single', menuName: 'チャイラテ' },
  { label: 'Masala Chai', title: '恵比寿で味わう<br>マサラチャイ。', cls: 'p3', id: 'mumbai', menuName: 'ムンバイマサラチャイ（14〜17時・2時間おかわり自由）' },
  { label: 'Tokyo Walk', title: '蔵前で立ち寄る<br>HOT / ICE チャイ。', cls: 'p6', id: 'bliss', menuName: 'チャイ（HOT / ICE）' }
];

const slides = rawEntries
  .map(entry => {
    if (!entry.id) return { ...entry, shop: null, menu: null };
    const shop = shops.find(x => x.id === entry.id);
    if (!shop) return null;
    const menu = entry.menuName
      ? shop.menus.find(m => m.name.value === entry.menuName)
      : shop.menus[0];
    if (entry.menuName && !menu) return null;
    return { ...entry, shop, menu };
  })
  .filter(Boolean);

const rail = $('#rail');
const dotsEl = $('#dots');
rail.innerHTML = slides
  .map((item, i) => {
    const tag = i === 0 ? 'h1' : 'h3';
    const hash = item.shop
      ? '#' + item.shop.id + (item.menu ? '/' + encodeURIComponent(item.menu.name.value) : '')
      : '#title';
    const cupHtml = item.menu
      ? `<div class="slide-cup"><span>${v(item.menu.name)}</span><strong>${v(item.menu.price)}</strong></div>`
      : '';
    const ctaText = item.shop ? `${v(item.shop.station)}の店を見る ↓` : '街からお店を探す ↓';
    return `<div class="slide">
      <div class="photo ${item.cls}"></div>
      <span class="slide-eyebrow">${item.label}</span>
      <${tag}>${item.title}</${tag}>
      ${cupHtml}
      <a class="slide-cta" href="${hash}">${ctaText}</a>
    </div>`;
  })
  .join('');

dotsEl.innerHTML = slides.map(() => '<span class="hero-dot"></span>').join('');

let current = 0;
const totalSlides = slides.length;
const pad2 = n => String(n).padStart(2, '0');

function sync() {
  if (!rail.clientWidth || !totalSlides) return;
  current = Math.max(0, Math.min(totalSlides - 1, Math.round(rail.scrollLeft / rail.clientWidth)));
  $('#num').textContent = `${pad2(current + 1)} / ${pad2(totalSlides)}`;
  [...rail.children].forEach((el, i) => el.classList.toggle('active', i === current));
  [...dotsEl.children].forEach((el, i) => el.classList.toggle('active', i === current));
}
rail.onscroll = sync;
sync();

function step(n) {
  if (!totalSlides) return;
  const nextIdx = (current + n + totalSlides) % totalSlides;
  rail.scrollTo({
    left: nextIdx * rail.clientWidth,
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
  });
}
$('#next').onclick = () => step(1);
$('#prev').onclick = () => step(-1);

/* 1.5 News list on HOME (latest 3 items) + Archive/Article modal view */
function newsBadgeClass(cat) {
  return cat === 'イベント' ? ' cat-event' : cat === '間借り・屋台' ? ' cat-stall' : '';
}

function renderNewsHome() {
  const items = window.chaiNews || [];
  const listEl = $('#news-list');
  const allBtn = $('#news-all-btn');
  if (!listEl) return;
  if (allBtn) allBtn.textContent = `ニュース一覧を見る（全${items.length}件） →`;

  listEl.innerHTML = items
    .slice(0, 5)
    .map(
      item => `<li>
        <a class="news-row" href="#news/${esc(item.id)}">
          <div class="photo news-thumb ${esc(item.thumb || 'p0')}" aria-hidden="true"></div>
          <div class="news-row-main">
            <div class="news-row-meta">
              <span class="news-date">${esc(item.date)}</span>
              <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
            </div>
            <span class="news-row-title">${esc(item.title)}</span>
            <span class="news-row-sub">${esc(item.summary)}</span>
          </div>
          <span class="news-row-arrow" aria-hidden="true">→</span>
        </a>
      </li>`
    )
    .join('');
}
renderNewsHome();

function openNewsArticle(id) {
  const items = window.chaiNews || [];
  const item = items.find(x => x.id === id);
  if (!item) return;
  const affHtml = item.affiliate
    ? `<div class="affiliate-box">
        <span class="affiliate-pr">PR・関連商品</span>
        <h3>${esc(item.affiliate.title)}</h3>
        <p>${esc(item.affiliate.desc)}</p>
        <div class="affiliate-btns">
          <a target="_blank" rel="noopener noreferrer sponsored" data-aff="amazon" href="${esc(affUrl(item.affiliate.amazon, 'amazon'))}" class="btn-aff-amz">Amazonで見る ↗</a>
          <a target="_blank" rel="noopener noreferrer sponsored" data-aff="rakuten" href="${esc(affUrl(item.affiliate.rakuten, 'rakuten'))}" class="btn-aff-rak">楽天市場で見る ↗</a>
        </div>
      </div>`
    : '';
  d.innerHTML = `
    <div class="dialog-head">
      <b>CHAI NEWS　／　${esc(item.category)}</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      <div class="photo ${esc(item.thumb || 'p0')}" style="aspect-ratio:16/9;border-radius:14px;margin-bottom:14px;"></div>
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <span class="news-date">${esc(item.date)}</span>
        <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
        <span style="font-size:12px;color:var(--soil-soft);">${esc(item.area)}</span>
      </div>
      <h2>${esc(item.title)}</h2>
      <p class="news-article-body">${esc(item.body || item.summary)}</p>
      ${affHtml}
      <div class="dialog-foot">
        <small>※ ${esc(item.source)}（本記事にはプロモーションが含まれる場合があります／実体験レビューではありません）</small>
        <div style="margin-top:16px;">
          <a href="#news-all" class="btn-news-all">← ニュース一覧を見る</a>
        </div>
      </div>
    </div>`;
  d.querySelector('.dialog-close').onclick = () => d.close();
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

function openNewsArchive(cat = '') {
  const items = window.chaiNews || [];
  const cats = ['', '新店舗', 'チェーン・メーカー', '間借り・屋台', 'イベント'];
  const filtered = cat ? items.filter(x => x.category === cat) : items;
  d.innerHTML = `
    <div class="dialog-head">
      <b>CHAI NEWS 一覧（全${items.length}件）</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      <div class="station-pills" style="margin-bottom:16px;">
        ${cats
          .map(c => {
            const cnt = c ? items.filter(x => x.category === c).length : items.length;
            return `<button type="button" class="pill${cat === c ? ' active' : ''}" data-ncat="${esc(c)}">${c || 'すべて'}<span>${cnt}</span></button>`;
          })
          .join('')}
      </div>
      <ul class="news-list">
        ${filtered
          .map(
            item => `<li>
              <a class="news-row" href="#news/${esc(item.id)}">
                <span class="news-date">${esc(item.date)}</span>
                <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
                <span class="news-row-title">${esc(item.title)}</span>
                <span class="news-row-arrow" aria-hidden="true">→</span>
              </a>
            </li>`
          )
          .join('')}
      </ul>
    </div>`;
  d.querySelector('.dialog-close').onclick = () => d.close();
  d.querySelectorAll('[data-ncat]').forEach(btn => {
    btn.onclick = () => openNewsArchive(btn.dataset.ncat);
  });
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

/* 1.8 HP Essential Pages (About / Contact / Policy) */
const sitePages = {
  about: {
    title: 'このサイトについて',
    body: '「東京チャイマップ（Tokyo Chai Walk）」は、東京23区を中心にチャイ専門店・チャイスタンド・間借り・屋台、および大手チェーンや飲料メーカーの新商品ニュースを整理する街歩きガイドメディアです。\n\n当サイトでは、実際に体験していない内容を体験談のように記述することは一切行いません。公式サイト・SNS・公開一次情報で確認できた客観事実（住所・メニュー・価格等）のみを掲載しています。'
  },
  contact: {
    title: '掲載依頼・情報提供',
    body: '新店舗のオープン情報、間借り・屋台の出店スケジュール、掲載情報の修正依頼などを随時受け付けています。\n\n店舗オーナー様からの公式写真のご提供・掲載許諾も歓迎しております。公開準備が整い次第、専用フォームおよび公式SNS窓口をこちらに設置します。'
  },
  policy: {
    title: '運営者情報・免責事項・プライバシーポリシー',
    body: '【運営】東京チャイマップ編集部\n\n【アフィリエイト広告について】当サイトはアフィリエイト広告（Amazonアソシエイト・楽天アフィリエイト等）を利用しています。東京チャイマップは、Amazon.co.jpを宣伝しリンクすることによってサイトが紹介料を獲得できる手段を提供することを目的に設定されたアフィリエイトプログラムである、Amazonアソシエイト・プログラムの参加者です。\n\n【免責事項】掲載しているメニュー・価格・営業情報は公開一次情報をもとに整理していますが、変更・終了している場合があります。来店前に各店舗の公式サイト・SNSをご確認ください。\n\n【著作権・画像について】他社サイトやSNSの画像を無断転載することは行いません。店舗許諾済み写真または公式API連携以外の画像はAIイメージであることを明記しています。\n\n【プライバシーポリシー・Cookie】当サイトではアフィリエイト成果計測やアクセス解析のため、第三者配信事業者がCookieを使用する場合があります。Cookieを無効にする設定はお使いのブラウザから行えます。'
  }
};

function openSitePage(key) {
  const p = sitePages[key];
  if (!p) return;
  d.innerHTML = `
    <div class="dialog-head">
      <b>${esc(p.title)}</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      <h2>${esc(p.title)}</h2>
      <div class="news-article-body" style="white-space:pre-line;">${esc(p.body)}</div>
    </div>`;
  d.querySelector('.dialog-close').onclick = () => d.close();
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

/* 1.85 Dedicated Shop Introduction Page View (#shop-page/<id>) */
function openShopPage(shopId) {
  const idx = shops.findIndex(x => x.id === shopId);
  if (idx === -1) return;
  const s = shops[idx];
  const info = ed(s.id);
  const pl = placeInfo(s.id);
  const brand = brandLogos[s.id] || { mark: s.name.value, sub: s.station.value, bg: '#3a261b' };
  const topImg = (pl && pl.photoUrl) || brand.quoteImg || '';
  const citeLabel =
    pl && pl.photoUrl
      ? esc(pl.photoAttribution || 'Googleマップ公式写真（Places API）')
      : `出典：<a target="_blank" rel="noopener noreferrer" href="${esc(s.official.value)}">${v(s.name)} 公式サイト</a>より引用`;
  const mapQuery = encodeURIComponent('東京都' + s.address.value + ' ' + s.name.value);
  const prevShop = shops[(idx - 1 + shops.length) % shops.length];
  const nextShop = shops[(idx + 1) % shops.length];

  const heroHtml = topImg
    ? `<div class="shop-quote-media" style="border-radius:14px;margin-bottom:16px;">
        <mark>${v(s.station)}駅</mark>
        <img src="${esc(topImg)}" alt="${v(s.name)}" loading="lazy" referrerpolicy="no-referrer">
        <div class="shop-quote-cite">${citeLabel}</div>
      </div>`
    : `<div class="shop-logo-card" style="--brand-bg:${brand.bg};border-radius:14px;margin-bottom:16px;">
        <mark>${v(s.station)}駅</mark>
        <div class="shop-logo-mark">${esc(brand.mark)}</div>
        <div class="shop-logo-sub">${esc(brand.sub)}</div>
      </div>`;

  d.innerHTML = `
    <div class="dialog-head">
      <b>店舗紹介ページ　／　${v(s.station)}駅</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      ${heroHtml}
      <div class="card-meta" style="margin-bottom:4px;">
        <span>${v(s.kind)}</span>
        <span>東京都${v(s.address)}</span>
      </div>
      <h2>${v(s.name)}</h2>
      ${info ? `<p class="entry-overview">${esc(info.overview)}</p>` : ''}
      ${info ? `<ul class="fact-list">${info.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}
      <div class="dialog-links" style="margin-top:12px;">
        ${route(s)}
        ${mapsPhotoReviewLink(s)}
        ${link(s.official.value, '公式サイト', 'dialog-link')}
        ${link(s.online.value, '公式通販', 'dialog-link')}
      </div>
      <div class="dialog-section-label">MENU（全${s.menus.length}品）</div>
      <div class="menu-list">
        ${s.menus
          .map((m, i) => {
            const thumbCls = 'photo menu-thumb ' + (i === 0 ? (pics[s.id] ?? 'p7') : 'p' + ((i + 1) % 4));
            return `<div class="menu-item">
              <div class="${thumbCls}" aria-hidden="true"></div>
              <div class="menu-info">${line(m)}</div>
            </div>`;
          })
          .join('')}
      </div>
      <div class="dialog-section-label">ACCESS MAP</div>
      <div class="map-embed-wrap">
        <iframe title="${v(s.name)}の地図" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="https://maps.google.com/maps?q=${mapQuery}&t=&z=16&ie=UTF8&iwloc=&output=embed"></iframe>
      </div>
      <div class="dialog-foot" style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;">
        <a href="#shop-page/${prevShop.id}" class="btn-news-all">← ${v(prevShop.name)}</a>
        <a href="#shop-page/${nextShop.id}" class="btn-news-all">${v(nextShop.name)} →</a>
      </div>
    </div>`;
  d.querySelector('.dialog-close').onclick = () => d.close();
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

/* 1.9 Area Google Map synced with selected station */
function updatePinMap(visibleShops) {
  const frame = $('#gmap-area');
  if (!frame) return;
  const st = $('#station').value;
  const q = st
    ? encodeURIComponent(`東京都 ${st}駅 チャイ`)
    : encodeURIComponent('東京23区 チャイ専門店');
  const z = st ? 15 : 12;
  const nextSrc = `https://maps.google.com/maps?q=${q}&t=&z=${z}&ie=UTF8&iwloc=&output=embed`;
  if (frame.dataset.src !== nextSrc) {
    frame.dataset.src = nextSrc;
    frame.src = nextSrc;
  }
}

/* 2. Dynamic station select */
function populateFilterOptions() {
  const stationSel = $('#station');
  const stations = [...new Set(shops.map(s => s.station.value))];
  stationSel.innerHTML =
    '<option value="">すべての場所</option>' +
    stations.map(st => `<option value="${esc(st)}">${esc(st)}</option>`).join('');
}
populateFilterOptions();

function renderStationPills() {
  const stationCounts = new Map();
  shops.forEach(s => {
    const st = s.station.value;
    stationCounts.set(st, (stationCounts.get(st) || 0) + 1);
  });
  const activeStation = $('#station').value;
  const pillsHtml = [
    `<button type="button" class="pill${activeStation === '' ? ' active' : ''}" data-station="">全駅<span>${shops.length}</span></button>`,
    ...[...stationCounts.entries()].map(
      ([st, cnt]) =>
        `<button type="button" class="pill${activeStation === st ? ' active' : ''}" data-station="${esc(st)}">${esc(st)}<span>${cnt}</span></button>`
    )
  ].join('');
  $('#station-pills').innerHTML = pillsHtml;
  $('#station-pills').querySelectorAll('button').forEach(btn => {
    btn.onclick = () => {
      $('#station').value = btn.dataset.station;
      render();
    };
  });
}

const match = m => filters.slice(1).every(e => !e.value || m[e.id].value === e.value);
const line = m => `<span class="row"><span>${v(m.name)}</span><strong>${v(m.price)}</strong></span>`;
const refs = (name, f) =>
  `${name} ${f.date} ${f.urls.map((u, i) => link(u, '出典' + (i + 1))).join(' ')}<br>`;

function getMatchingCups() {
  const list = [];
  shops.forEach(s => {
    if (filters[0].value && filters[0].value !== s.station.value) return;
    s.menus.filter(match).forEach(m => list.push({ shop: s, menu: m }));
  });
  return list;
}

const toastEl = $('#toast');
function showToast(msg, withClear = false) {
  toastEl.innerHTML = `<span>${msg}</span>${withClear ? '<button type="button" id="toast-clear">条件をクリア</button>' : ''}`;
  toastEl.hidden = false;
  const btn = $('#toast-clear');
  if (btn) btn.onclick = clearFilters;
}
function hideToast() {
  toastEl.hidden = true;
}

let featuredShopId = '';
let featuredMenuName = '';

/* 3. Lucky button scrolls directly to the picked shop & highlights the cup on the same page */
let lastKey = '';
function pickLucky() {
  const cups = getMatchingCups();
  if (!cups.length) {
    showToast('現在の条件に一致する一杯がありません。条件を解除して探してみてください。', true);
    $('#title').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    return;
  }
  hideToast();
  const choices = cups.filter(c => `${c.shop.id}/${c.menu.name.value}` !== lastKey);
  const pick = (choices.length ? choices : cups)[Math.floor(Math.random() * (choices.length || cups.length))];
  lastKey = `${pick.shop.id}/${pick.menu.name.value}`;
  location.hash = `${pick.shop.id}/${encodeURIComponent(pick.menu.name.value)}`;
}
$('#lucky').onclick = pickLucky;
const dockLucky = $('#dock-lucky');
if (dockLucky) dockLucky.onclick = pickLucky;

/* 4. Render 1-page complete shop entries (Photo, Overview, All Menus, Reviews, Map, Sources inline) */
function render() {
  hideToast();
  renderStationPills();
  let n = 0;
  let total = 0;
  const visibleShops = [];
  const html = shops
    .map(s => {
      const ms = s.menus.filter(match);
      if (!ms.length || (filters[0].value && filters[0].value !== s.station.value)) return '';
      n++;
      total += ms.length;
      visibleShops.push(s);

      const isFeaturedShop = featuredShopId === s.id;
      const orderedMenus = [...ms].sort((a, b) => {
        if (isFeaturedShop && a.name.value === featuredMenuName) return -1;
        if (isFeaturedShop && b.name.value === featuredMenuName) return 1;
        return 0;
      });

      const info = ed(s.id);
      const pl = placeInfo(s.id);
      const brand = brandLogos[s.id] || { mark: s.name.value, sub: s.station.value, bg: '#3a261b' };
      const logoImgHtml =
        brand.logoUrl && /^https:\/\//.test(brand.logoUrl)
          ? `<img class="shop-logo-img" src="${esc(brand.logoUrl)}" alt="${v(s.name)} ロゴ" loading="lazy">`
          : `<div class="shop-logo-mark">${esc(brand.mark)}</div><div class="shop-logo-sub">${esc(brand.sub)}</div>`;

      const reviewHtml =
        pl && pl.rating
          ? `<div class="review-box">
              <strong>Google評価：★ ${esc(pl.rating)}（${esc(pl.userRatingCount)}件）</strong><br>
              <small>${esc(pl.attribution || 'Powered by Google')}</small>
            </div>`
          : `<div class="review-box">
              <strong>公開口コミ・評価</strong><br>
              <span>Googleマップの最新評価・口コミは下のリンクから確認できます。</span>
            </div>`;

      const topImg = (pl && pl.photoUrl) || brand.quoteImg || '';
      const citeLabel =
        pl && pl.photoUrl
          ? esc(pl.photoAttribution || 'Googleマップ公式写真（Places API）')
          : `出典：<a target="_blank" rel="noopener noreferrer" href="${esc(s.official.value)}">${v(s.name)} 公式サイト</a>より引用`;

      const mediaHtml = topImg
        ? `<div class="shop-quote-media">
            <mark>${v(s.station)}駅</mark>
            <img src="${esc(topImg)}" alt="${v(s.name)} 公式画像" loading="lazy" referrerpolicy="no-referrer" onclick="location.hash='shop-page/${s.id}'" style="cursor:pointer;">
            <div class="shop-quote-cite">${citeLabel}</div>
          </div>`
        : `<a href="#shop-page/${s.id}" class="photo ${pics[s.id] ?? 'p7'}" style="height:250px;width:100%;" aria-label="${v(s.name)}の紹介ページを見る">
            <mark>${v(s.station)}駅</mark>
            <span class="photo-source-tag">AIイメージ</span>
          </a>`;

      return `<article id="shop-${s.id}">
        <div class="entry-top">
          ${mediaHtml}
          <div class="entry-head-body">
            <div class="card-meta">
              <span>${v(s.kind)}</span>
              <span class="card-address">東京都${v(s.address)}</span>
            </div>
            <h2><a href="#shop-page/${s.id}">${v(s.name)}</a></h2>
            ${info ? `<p class="entry-overview">${esc(info.overview)}</p>` : ''}
            ${info ? `<ul class="fact-list">${info.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}
            ${info ? `<small class="entry-source-note">※ ${esc(info.sourceNote)}</small>` : ''}
          </div>
        </div>

        <div class="entry-details-grid">
          <div>
            <p class="entry-block-title">MENU（全${orderedMenus.length}品）</p>
            <div class="menu-list">
              ${orderedMenus
                .map((m, idx) => {
                  const isFeat = isFeaturedShop && featuredMenuName && m.name.value === featuredMenuName;
                  const thumbCls = 'photo menu-thumb ' + (idx === 0 ? (pics[s.id] ?? 'p7') : 'p' + ((idx + 1) % 4));
                  return `<div class="menu-item${isFeat ? ' featured' : ''}">
                    <div class="${thumbCls}" aria-hidden="true"></div>
                    <div class="menu-info">
                      ${isFeat ? '<span class="featured-label">PICK UP</span>' : ''}
                      ${line(m)}
                      ${
                        m.price.urls.length > 1 && m.price.value === '未確認'
                          ? '<small class="menu-warn">※ 公式ページ間で価格表記に相違あり</small>'
                          : ''
                      }
                    </div>
                  </div>`;
                })
                .join('')}
            </div>
            ${reviewHtml}
            <div class="entry-actions-bar">
              <a href="#shop-page/${s.id}" class="btn-detail" style="flex:0 1 auto;padding:10px 18px;">店舗紹介ページを見る →</a>
              ${route(s)}
              ${mapsPhotoReviewLink(s)}
              ${link(s.official.value, '公式サイト', 'dialog-link')}
              ${link(s.online.value, '公式通販', 'dialog-link')}
            </div>
          </div>
        </div>
      </article>`;
    })
    .join('');

  updatePinMap(visibleShops);

  $('main').innerHTML =
    html ||
    `<div class="empty-state">
      <p>該当するお店がありません。未確認の項目は「可」「不可」のどちらにも含めていません。</p>
      <button type="button" id="empty-clear">すべての条件をクリアする</button>
    </div>`;

  const emptyBtn = $('#empty-clear');
  if (emptyBtn) emptyBtn.onclick = clearFilters;

  $('#count').innerHTML = `<em>${n}</em> 店　／　${total} 品`;
}

function clearFilters() {
  filters.forEach(e => (e.value = ''));
  render();
}

filters.forEach(e => (e.onchange = render));
$('#clear').onclick = clearFilters;

/* 5. Hash navigation (News article/archive + Shop jump) */
function handleHash() {
  const rawHash = location.hash.slice(1);
  if (!rawHash || rawHash === 'top' || rawHash === 'title' || rawHash === 'news') {
    if (d.open) d.close();
    return;
  }
  if (rawHash === 'news-all') {
    openNewsArchive('');
    return;
  }
  if (rawHash.startsWith('news/')) {
    openNewsArticle(decodeURIComponent(rawHash.slice(5)));
    return;
  }
  if (rawHash.startsWith('page/')) {
    openSitePage(rawHash.slice(5));
    return;
  }
  if (rawHash.startsWith('shop-page/')) {
    openShopPage(rawHash.slice(10));
    return;
  }
  if (d.open) d.close();

  const cleaned = rawHash.startsWith('shop-') ? rawHash.slice(5) : rawHash;
  const [shopId, encodedMenu] = cleaned.split('/');
  const s = shops.find(x => x.id === shopId);
  if (!s) return;

  featuredShopId = s.id;
  featuredMenuName = encodedMenu ? decodeURIComponent(encodedMenu) : '';
  if ($('#station').value && $('#station').value !== s.station.value) {
    $('#station').value = '';
  }
  render();

  const target = document.getElementById('shop-' + s.id);
  if (target) {
    target.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
}

d.onclose = () => {
  if (location.hash.startsWith('#news') || location.hash.startsWith('#page/') || location.hash.startsWith('#shop-page/')) {
    history.replaceState(null, '', location.href.split('#')[0]);
  }
};
d.addEventListener('click', e => {
  if (e.target === d) d.close();
});

onhashchange = handleHash;
render();
handleHash();
if (typeof window.applyAffiliateLinks === 'function') {
  window.applyAffiliateLinks(document);
}
