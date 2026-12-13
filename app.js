const $ = s => document.querySelector(s);
const d = $('dialog');
const filters = [...document.querySelectorAll('select')];
const esc = x => String(x).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
const v = f => esc(f.value);
const link = (url, label, cls = '') =>
  /^https:\/\//.test(url)
    ? `<a target="_blank" rel="noopener noreferrer" class="${cls}" href="${esc(url)}">${label} ↗</a>`
    : '';
const prefOf = s => (s.pref && s.pref.value) || '東京都';
const fullAddr = s => {
  const p = prefOf(s);
  const a = s.address.value || '';
  return a.startsWith(p) ? a : p + a;
};
const route = s =>
  link(
    'https://www.google.com/maps/dir/?api=1&destination=' +
      encodeURIComponent(fullAddr(s) + ' ' + s.name.value),
    '経路',
    'route'
  );
const mapsPhotoReviewLink = s =>
  link(
    'https://www.google.com/maps/search/?api=1&query=' +
      encodeURIComponent(fullAddr(s) + ' ' + s.name.value),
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

const ed = id => (window.editorial && window.editorial[id]) || null;
const placeInfo = id => (window.placesCache && window.placesCache[id]) || null;
const affUrl = (u, kind) =>
  typeof window.buildAffiliateUrl === 'function' ? window.buildAffiliateUrl(u, kind) : u;

/* 0. View Switcher: HOME (News Main) vs Separate Content (Tokyo Shops Directory) */
function switchView(viewName, skipScroll = false) {
  const isShops = viewName === 'shops';
  const vHome = $('#view-home');
  const vShops = $('#view-shops');
  if (vHome) vHome.hidden = isShops;
  if (vShops) vShops.hidden = !isShops;
  document.querySelectorAll('[data-view]').forEach(el => {
    el.classList.toggle('active', el.dataset.view === (isShops ? 'shops' : 'home'));
  });
  if (!skipScroll) window.scrollTo({ top: 0, behavior: 'smooth' });
}

document.querySelectorAll('[data-view]').forEach(btn => {
  btn.addEventListener('click', () => {
    const vName = btn.dataset.view;
    if (vName === 'shops') {
      location.hash = 'shops';
    } else {
      history.replaceState(null, '', location.href.split('#')[0]);
      switchView('home');
    }
  });
});

/* 1. TOP HEADLINE (Featured News First View: 1 Main + 2 Sub) */
const NEWS_CATEGORIES = ['', 'チェーン・メーカー', 'スイーツ・グルメ', '新店舗', 'おうちチャイ', 'イベント', '間借り・屋台'];

function newsBadgeClass(cat) {
  return cat === 'イベント' ? ' cat-event' : cat === '間借り・屋台' ? ' cat-stall' : '';
}

function newsSortKey(dStr) {
  const m = String(dStr || '').match(/(\d{4})[.\-\/](\d{1,2})(?:[.\-\/](\d{1,2}))?/);
  if (!m) return 0;
  return Number(m[1]) * 10000 + Number(m[2]) * 100 + Number(m[3] || 1);
}

function getSortedNews() {
  return [...(window.chaiNews || [])].sort((a, b) => newsSortKey(b.date) - newsSortKey(a.date));
}

function productSvg(kind) {
  if (kind === 'syrup') {
    return `<svg viewBox="0 0 80 80" class="prod-svg" aria-hidden="true"><rect width="80" height="80" rx="10" fill="#f2e4d0"/><rect x="30" y="14" width="20" height="8" rx="2" fill="#5a3822"/><path d="M27 28 C27 23 32 22 32 22 H48 C48 22 53 23 53 28 V62 C53 66 50 68 46 68 H34 C30 68 27 66 27 62 Z" fill="#9e3f1f"/><rect x="30" y="37" width="20" height="16" rx="2" fill="#fcf6ea"/><text x="40" y="48" text-anchor="middle" font-size="7" font-weight="bold" fill="#2b1d14">CHAI</text></svg>`;
  }
  return `<svg viewBox="0 0 80 80" class="prod-svg" aria-hidden="true"><rect width="80" height="80" rx="10" fill="#f2e4d0"/><path d="M22 20 H58 L54 64 H26 Z" fill="#2f4b3a"/><rect x="28" y="32" width="24" height="18" rx="3" fill="#fcf6ea"/><text x="40" y="43" text-anchor="middle" font-size="7" font-weight="bold" fill="#2b1d14">SPICE</text></svg>`;
}

const inFeedPrCards = [
  {
    kind: 'tea',
    title: 'おうちで本格マサラチャイ：アッサムCTC茶葉＆ホールスパイス',
    desc: '記事を読んで飲みたくなったら。鍋で煮出すだけで専門店風の香り。',
    amazon: 'https://www.amazon.co.jp/s?k=%E3%82%A2%E3%83%83%E3%82%B5%E3%83%A0+CTC+%E3%83%81%E3%83%A3%E3%82%A4+%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9',
    rakuten: 'https://search.rakuten.co.jp/search/mall/%E3%82%A2%E3%83%83%E3%82%B5%E3%83%A0+CTC+%E3%83%81%E3%83%A3%E3%82%A4/'
  },
  {
    kind: 'syrup',
    title: '牛乳で割るだけ：人気のクラフトチャイシロップ・濃縮ベース',
    desc: 'アイスもホットも30秒。忙しい朝や仕事の合間におすすめ。',
    amazon: 'https://www.amazon.co.jp/s?k=%E3%82%AF%E3%83%A9%E3%83%95%E3%83%88%E3%83%81%E3%83%A3%E3%82%A4+%E3%82%B7%E3%83%AD%E3%83%83%E3%83%97+%E3%83%99%E3%83%BC%E3%82%B9',
    rakuten: 'https://search.rakuten.co.jp/search/mall/%E3%83%81%E3%83%A3%E3%82%A4+%E3%82%B7%E3%83%AD%E3%83%83%E3%83%97+%E3%83%99%E3%83%BC%E3%82%B9/'
  }
];

function renderInFeedPr(idx) {
  const pr = inFeedPrCards[idx % inFeedPrCards.length];
  return `<li class="infeed-pr">
    <div class="infeed-pr-box">
      ${productSvg(pr.kind)}
      <div class="infeed-pr-body">
        <span class="affiliate-pr">PR・おすすめ商品</span>
        <strong>${esc(pr.title)}</strong>
        <p>${esc(pr.desc)}</p>
        <div class="affiliate-btns">
          <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(pr.amazon, 'amazon'))}" class="btn-aff-amz">Amazonで見る ↗</a>
          <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(pr.rakuten, 'rakuten'))}" class="btn-aff-rak">楽天で見る ↗</a>
        </div>
      </div>
    </div>
  </li>`;
}

function renderHeadlines() {
  const grid = $('#headline-grid');
  if (!grid) return;
  const items = getSortedNews();
  if (!items.length) {
    grid.innerHTML = '<p style="margin:0;color:var(--soil-muted);">現在表示できるニュースはありません。</p>';
    return;
  }
  const lead = items[0];
  const subs = items.slice(1, 3);
  const leadMedia = lead.quoteImg
    ? `<img class="headline-lead-media" src="${esc(lead.quoteImg)}" alt="${esc(lead.title)}" referrerpolicy="no-referrer">`
    : `<div class="photo headline-lead-media ${esc(lead.thumb || 'hero-nb')}" aria-hidden="true"></div>`;

  const leadHtml = `<a class="headline-lead" href="#news/${esc(lead.id)}">
    ${leadMedia}
    <div class="headline-lead-body">
      <h2 class="headline-lead-title">${esc(lead.title)}</h2>
      <div class="news-row-meta" style="margin:6px 0;">
        <span class="news-date">${esc(lead.date)}</span>
        <span class="news-badge${newsBadgeClass(lead.category)}">${esc(lead.category)}</span>
        ${lead.area ? `<span class="headline-area">${esc(lead.area)}</span>` : ''}
      </div>
      <p class="headline-lead-summary">${esc(lead.summary)}</p>
      <span class="headline-lead-cta">記事の全文を読む →</span>
    </div>
  </a>`;

  const subsHtml = `<div class="headline-subs">
    ${subs
      .map(
        item => `<a class="headline-sub-card" href="#news/${esc(item.id)}">
          <h3 class="headline-sub-title">${esc(item.title)}</h3>
          <div class="news-row-meta" style="margin:4px 0 6px;">
            <span class="news-date">${esc(item.date)}</span>
            <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
            ${item.area ? `<span class="headline-area">${esc(item.area)}</span>` : ''}
          </div>
          <p class="headline-sub-summary">${esc(item.summary)}</p>
          <span class="headline-lead-cta">記事を読む →</span>
        </a>`
      )
      .join('')}
  </div>`;

  grid.innerHTML = leadHtml + subsHtml;
}
renderHeadlines();

/* 2. CHAI TIMES NEWS FEED (Main Content on HOME, chronological, title on top, in-feed PR) */
let activeHomeNewsCat = '';

function renderNewsHome() {
  const items = getSortedNews();
  const listEl = $('#news-list');
  const allBtn = $('#news-all-btn');
  const pillsEl = $('#news-cat-pills');
  if (!listEl) return;
  if (allBtn) allBtn.textContent = `すべてのニュースを見る（全${items.length}件） →`;

  if (pillsEl) {
    pillsEl.innerHTML = NEWS_CATEGORIES
      .map(c => {
        const cnt = c ? items.filter(x => x.category === c).length : items.length;
        return `<button type="button" class="pill${activeHomeNewsCat === c ? ' active' : ''}" data-hcat="${esc(c)}">${c || '全件'}<span>${cnt}</span></button>`;
      })
      .join('');
    pillsEl.querySelectorAll('button').forEach(b => {
      b.onclick = () => {
        activeHomeNewsCat = b.dataset.hcat;
        renderNewsHome();
      };
    });
  }

  const filtered = activeHomeNewsCat ? items.filter(x => x.category === activeHomeNewsCat) : items;
  const rows = [];
  filtered.slice(0, 20).forEach((item, i) => {
    rows.push(`<li>
      <a class="news-row" href="#news/${esc(item.id)}">
        ${
          item.quoteImg
            ? `<img class="news-thumb" src="${esc(item.quoteImg)}" alt="" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;">`
            : `<div class="photo news-thumb ${esc(item.thumb || 'p0')}" aria-hidden="true"></div>`
        }
        <div class="news-row-main">
          <span class="news-row-title">${esc(item.title)}</span>
          <div class="news-row-meta">
            <span class="news-date">${esc(item.date)}</span>
            <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
          </div>
          <span class="news-row-sub">${esc(item.summary)}</span>
        </div>
        <span class="news-row-arrow" aria-hidden="true">→</span>
      </a>
    </li>`);
    if (i === 4) rows.push(renderInFeedPr(0));
    if (i === 9) rows.push(renderInFeedPr(1));
  });
  listEl.innerHTML = rows.join('');
}
renderNewsHome();

function openNewsArticle(id) {
  const items = window.chaiNews || [];
  const item = items.find(x => x.id === id);
  if (!item) return;
  const affImgHtml =
    item.affiliate && item.affiliate.img && /^https:\/\//.test(item.affiliate.img)
      ? `<img class="aff-modal-thumb" src="${esc(item.affiliate.img)}" alt="${esc(item.affiliate.title)}" loading="lazy" style="object-fit:contain;background:#fff;padding:4px;">`
      : '';
  const affHtml = item.affiliate
    ? `<div class="affiliate-box">
        <span class="affiliate-pr">PR・関連商品</span>
        <div class="aff-modal-row">
          ${affImgHtml}
          <div>
            <h3>${esc(item.affiliate.title)}</h3>
            <p style="margin-bottom:0;">${esc(item.affiliate.desc)}</p>
          </div>
        </div>
        <div class="affiliate-btns">
          <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(item.affiliate.amazon, 'amazon'))}" class="btn-aff-amz">Amazonで商品を見る ↗</a>
          <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(item.affiliate.rakuten, 'rakuten'))}" class="btn-aff-rak">楽天市場で商品を見る ↗</a>
        </div>
      </div>`
    : '';
  const sourceLinkHtml =
    item.url && /^https?:\/\//.test(item.url)
      ? `<div><a target="_blank" rel="noopener noreferrer" href="${esc(item.url)}" class="btn-source-link">元記事を読む（外部サイト） ↗</a></div>`
      : '';
  const heroMedia = item.quoteImg
    ? `<div class="shop-quote-media" style="border-radius:14px;margin-bottom:14px;">
        <img src="${esc(item.quoteImg)}" alt="${esc(item.title)}" loading="lazy" referrerpolicy="no-referrer">
        <div class="shop-quote-cite">出典：${esc(item.source)}より引用</div>
      </div>`
    : `<div class="photo ${esc(item.thumb || 'p0')}" style="aspect-ratio:16/9;border-radius:14px;margin-bottom:14px;"></div>`;
  d.innerHTML = `
    <div class="dialog-head">
      <b>CHAI TIMES　／　${esc(item.category)}</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      ${heroMedia}
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <span class="news-date">${esc(item.date)}</span>
        <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
        <span style="font-size:12px;color:var(--soil-soft);">${esc(item.area)}</span>
      </div>
      <h2>${esc(item.title)}</h2>
      <p class="news-article-body" style="white-space:pre-line;">${esc(item.body || item.summary)}</p>
      ${sourceLinkHtml}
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
  const filtered = cat ? items.filter(x => x.category === cat) : items;
  d.innerHTML = `
    <div class="dialog-head">
      <b>CHAI TIMES ニュース一覧（全${items.length}件）</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      <div class="station-pills" style="margin-bottom:16px;">
        ${NEWS_CATEGORIES
          .map(c => {
            const cnt = c ? items.filter(x => x.category === c).length : items.length;
            return `<button type="button" class="pill${cat === c ? ' active' : ''}" data-ncat="${esc(c)}">${c || '全件'}<span>${cnt}</span></button>`;
          })
          .join('')}
      </div>
      <ul class="news-list">
        ${filtered
          .map(
            item => `<li>
              <a class="news-row" href="#news/${esc(item.id)}">
                ${
                  item.quoteImg
                    ? `<img class="news-thumb" src="${esc(item.quoteImg)}" alt="" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;">`
                    : `<div class="photo news-thumb ${esc(item.thumb || 'p0')}" aria-hidden="true"></div>`
                }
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

/* 3. HP Essential Pages */
const sitePages = {
  about: {
    title: 'このサイトについて',
    body: '「CHAI TIMES（チャイタイムズ）」は、チャイの新店舗・大手チェーン新商品・スイーツ・おうちチャイ・イベント情報を届けるチャイ専門ニュースメディアです。別コンテンツとして東京23区のチャイ専門店ガイドも掲載しています。\n\n当サイトでは、実際に体験していない内容を体験談のように記述することは一切行いません。公式サイト・SNS・公開一次情報で確認できた客観事実のみを掲載しています。'
  },
  contact: {
    title: '掲載依頼・情報提供',
    body: '新店舗のオープン情報、新商品のリリース情報、間借り・屋台の出店スケジュール、掲載情報の修正依頼などを随時受け付けています。\n\n店舗オーナー様・メーカー様からの公式写真のご提供・掲載許諾も歓迎しております。'
  },
  policy: {
    title: '運営者情報・免責事項・プライバシーポリシー',
    body: '【運営】CHAI TIMES（チャイタイムズ）編集部\n\n【アフィリエイト広告について】当サイトはアフィリエイト広告（Amazonアソシエイト・楽天アフィリエイト等）を利用しています。CHAI TIMES（チャイタイムズ）は、Amazon.co.jpを宣伝しリンクすることによってサイトが紹介料を獲得できる手段を提供することを目的に設定されたアフィリエイトプログラムである、Amazonアソシエイト・プログラムの参加者です。\n\n【免責事項】掲載しているメニュー・価格・営業情報は公開一次情報をもとに整理していますが、変更・終了している場合があります。来店・購入前に各店舗・メーカーの公式サイト・SNSをご確認ください。\n\n【著作権・画像について】他社サイトやSNSの画像を無断転載することは行いません。店舗許諾済み写真または公式API連携以外の画像はAIイメージであることを明記しています。\n\n【プライバシーポリシー・Cookie】当サイトではアフィリエイト成果計測やアクセス解析のため、第三者配信事業者がCookieを使用する場合があります。Cookieを無効にする設定はお使いのブラウザから行えます。'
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

/* 4. Dedicated Shop Page (#shop-page/<id>) */
const line = m => `<span class="row"><span>${v(m.name)}</span><strong>${v(m.price)}</strong></span>`;

function openShopPage(shopId) {
  const idx = shops.findIndex(x => x.id === shopId);
  if (idx === -1) return;
  const s = shops[idx];
  const info = ed(s.id);
  const pl = placeInfo(s.id);
  const mapQuery = encodeURIComponent(fullAddr(s) + ' ' + s.name.value);
  const prevShop = shops[(idx - 1 + shops.length) % shops.length];
  const nextShop = shops[(idx + 1) % shops.length];

  const heroHtml =
    pl && pl.photoUrl
      ? `<div class="shop-quote-media" style="border-radius:14px;margin-bottom:16px;">
          <mark>${esc(prefOf(s))}</mark>
          <img src="${esc(pl.photoUrl)}" alt="${v(s.name)}" loading="lazy" referrerpolicy="no-referrer">
          <div class="shop-quote-cite">${esc(pl.photoAttribution || 'Googleマップ公式写真')}</div>
        </div>`
      : `<div class="photo ${pics[s.id] ?? 'p7'}" style="height:240px;border-radius:14px;margin-bottom:16px;">
          <mark>${esc(prefOf(s))}</mark>
          <span class="photo-source-tag">AIイメージ</span>
        </div>`;

  d.innerHTML = `
    <div class="dialog-head">
      <b>店舗紹介ページ　／　${esc(prefOf(s))}</b>
      <button type="button" class="dialog-close" aria-label="閉じる">×</button>
    </div>
    <div class="dialog-body">
      ${heroHtml}
      <div class="card-meta" style="margin-bottom:4px;">
        <span>${v(s.kind)}</span>
        <span>${esc(fullAddr(s))}</span>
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

/* 5. Nationwide Shops Directory (Prefecture-based, no stations) */
function populateFilterOptions() {
  const prefSel = $('#station');
  if (!prefSel) return;
  const prefs = [...new Set(shops.map(prefOf))];
  prefSel.innerHTML =
    '<option value="">すべての都道府県</option>' +
    prefs.map(pf => `<option value="${esc(pf)}">${esc(pf)}</option>`).join('');
}
populateFilterOptions();

function updatePinMap() {
  const frame = $('#gmap-area');
  if (!frame) return;
  const pf = $('#station').value;
  const q = pf
    ? encodeURIComponent(`${pf} チャイ専門店`)
    : encodeURIComponent('日本 チャイ専門店');
  const z = pf ? 11 : 6;
  const nextSrc = `https://maps.google.com/maps?q=${q}&t=&z=${z}&ie=UTF8&iwloc=&output=embed`;
  if (frame.dataset.src !== nextSrc) {
    frame.dataset.src = nextSrc;
    frame.src = nextSrc;
  }
}

function renderStationPills() {
  const prefCounts = new Map();
  shops.forEach(s => {
    const pf = prefOf(s);
    prefCounts.set(pf, (prefCounts.get(pf) || 0) + 1);
  });
  const activePref = $('#station').value;
  const pillsHtml = [
    `<button type="button" class="pill${activePref === '' ? ' active' : ''}" data-pref="">全国<span>${shops.length}</span></button>`,
    ...[...prefCounts.entries()].map(
      ([pf, cnt]) =>
        `<button type="button" class="pill${activePref === pf ? ' active' : ''}" data-pref="${esc(pf)}">${esc(pf)}<span>${cnt}</span></button>`
    )
  ].join('');
  $('#station-pills').innerHTML = pillsHtml;
  $('#station-pills').querySelectorAll('button').forEach(btn => {
    btn.onclick = () => {
      $('#station').value = btn.dataset.pref;
      render();
    };
  });
}

function render() {
  renderStationPills();
  updatePinMap();
  let n = 0;
  let total = 0;
  const html = shops
    .map(s => {
      if (filters[0].value && filters[0].value !== prefOf(s)) return '';
      n++;
      total += s.menus.length;
      const info = ed(s.id);
      const pl = placeInfo(s.id);
      const mediaHtml =
        pl && pl.photoUrl
          ? `<div class="shop-quote-media">
              <mark>${esc(prefOf(s))}</mark>
              <img src="${esc(pl.photoUrl)}" alt="${v(s.name)}" loading="lazy" referrerpolicy="no-referrer" onclick="location.hash='shop-page/${s.id}'" style="cursor:pointer;">
              <div class="shop-quote-cite">${esc(pl.photoAttribution || 'Googleマップ公式写真')}</div>
            </div>`
          : `<a href="#shop-page/${s.id}" class="photo ${pics[s.id] ?? 'p7'}" style="height:250px;width:100%;" aria-label="${v(s.name)}の紹介ページを見る">
              <mark>${esc(prefOf(s))}</mark>
              <span class="photo-source-tag">AIイメージ</span>
            </a>`;

      return `<article id="shop-${s.id}">
        <div class="entry-top">
          ${mediaHtml}
          <div class="entry-head-body">
            <div class="card-meta">
              <span>${v(s.kind)}</span>
              <span class="card-address">${esc(fullAddr(s))}</span>
            </div>
            <h2><a href="#shop-page/${s.id}">${v(s.name)}</a></h2>
            ${info ? `<p class="entry-overview">${esc(info.overview)}</p>` : ''}
            ${info ? `<ul class="fact-list">${info.facts.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}
          </div>
        </div>
        <div class="entry-details-grid">
          <div>
            <p class="entry-block-title">MENU（全${s.menus.length}品）</p>
            <div class="menu-list">
              ${s.menus
                .map((m, idx) => {
                  const thumbCls = 'photo menu-thumb ' + (idx === 0 ? (pics[s.id] ?? 'p7') : 'p' + ((idx + 1) % 4));
                  return `<div class="menu-item">
                    <div class="${thumbCls}" aria-hidden="true"></div>
                    <div class="menu-info">${line(m)}</div>
                  </div>`;
                })
                .join('')}
            </div>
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

  $('main').innerHTML = html;
  $('#count').innerHTML = `<em>${n}</em> 店　／　${total} 品`;
}

filters.forEach(e => (e.onchange = render));
$('#clear').onclick = () => {
  filters.forEach(e => (e.value = ''));
  render();
};

/* 6. Hash Router */
function handleHash() {
  const rawHash = location.hash.slice(1);
  if (!rawHash || rawHash === 'top' || rawHash === 'news') {
    if (d.open) d.close();
    switchView('home', true);
    return;
  }
  if (rawHash === 'shops' || rawHash === 'title') {
    if (d.open) d.close();
    switchView('shops');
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
if (typeof window.applyAffiliateLinks === 'function') window.applyAffiliateLinks(document);
