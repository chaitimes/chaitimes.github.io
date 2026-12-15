const $ = s => document.querySelector(s);
const d = $('dialog');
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
const affCatalog = () => Object.values(window.CHAI_AFFILIATE_ITEMS || {});
const affItemById = id => (window.CHAI_AFFILIATE_ITEMS && window.CHAI_AFFILIATE_ITEMS[id]) || null;

/* Toast & Clipboard helper for X / Instagram sharing */
let toastTimer = null;
function showToast(msg) {
  const el = $('#copy-toast');
  if (!el) return;
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 2400);
}

function copyTextWithToast(text, label = 'SNS投稿文をコピーしました') {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => showToast(label)).catch(() => fallbackCopy(text, label));
  } else {
    fallbackCopy(text, label);
  }
}

function fallbackCopy(text, label) {
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand('copy');
    showToast(label);
  } catch {
    showToast('コピーに失敗しました');
  }
  document.body.removeChild(ta);
}

function buildXIntentUrl(text, hash = '') {
  const base = (window.SNS_CONFIG && window.SNS_CONFIG.siteUrl) || location.href.split('#')[0];
  const url = hash ? `${base.replace(/#.*$/, '')}#${hash}` : base;
  return `https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}&url=${encodeURIComponent(url)}`;
}

/* 0. View Switcher: HOME vs Nationwide Shops Directory */
function switchView(viewName, skipScroll = false) {
  const allowed = ['home', 'recipe', 'spices', 'shops'];
  const target = allowed.includes(viewName) ? viewName : 'home';
  allowed.forEach(k => {
    const el = $('#view-' + k);
    if (el) {
      el.hidden = k !== target;
      if (k === target) {
        el.querySelectorAll('.flow-reveal').forEach(node => node.classList.add('is-visible'));
      }
    }
  });
  document.querySelectorAll('[data-view]').forEach(el => {
    el.classList.toggle('active', el.dataset.view === target);
  });
  if (target === 'shops') render();
  if (!skipScroll) window.scrollTo({ top: 0, behavior: 'smooth' });
}

document.querySelectorAll('[data-view]').forEach(btn => {
  btn.addEventListener('click', () => {
    const vName = btn.dataset.view;
    if (vName === 'home') {
      history.replaceState(null, '', location.href.split('#')[0]);
      switchView('home');
    } else {
      location.hash = vName;
    }
  });
});

/* Freshness Badge */
(function renderUpdatedBadge() {
  const el = $('#news-updated');
  if (!el) return;
  const meta = window.chaiMeta;
  if (meta && meta.updatedAt) {
    el.textContent = `最終更新：${meta.updatedAt}（毎日自動更新）`;
  }
})();

/* 1. TOP HEADLINE (Featured News First View: 1 Main + 2 Sub) */
const NEWS_CATEGORIES = ['', 'チェーン・メーカー', 'スイーツ・グルメ', '新店舗', 'おうちチャイ', 'イベント', '間借り・屋台'];

function newsBadgeClass(cat) {
  return cat === 'イベント' ? ' cat-event' : cat === '間借り・屋台' ? ' cat-stall' : '';
}

function newsSortKey(dStr) {
  const s = String(dStr || '');
  const m = s.match(/(\d{4})[.\-\/](\d{1,2})(?:[.\-\/](\d{1,2}))?/);
  if (m) return Number(m[1]) * 10000 + Number(m[2]) * 100 + Number(m[3] || 1);
  if (s.includes('秋') || s.includes('冬')) return 20261115;
  if (s.includes('随時')) return 20260101;
  return 0;
}

function getSortedNews() {
  return [...(window.chaiNews || [])].sort((a, b) => newsSortKey(b.date) - newsSortKey(a.date));
}

const inFeedKeys = ['assam_ctc', 'chai_syrup', 'prana_chai', 'muji_chai'];

function renderInFeedPr(idx) {
  const key = inFeedKeys[idx % inFeedKeys.length];
  const pr = affItemById(key) || affCatalog()[0];
  if (!pr) return '';
  return `<li class="infeed-pr">
    <div class="infeed-pr-box">
      <div class="infeed-pr-media">
        <img src="${esc(pr.img)}" alt="${esc(pr.title)}" loading="lazy" referrerpolicy="no-referrer">
      </div>
      <div class="infeed-pr-body">
        <div class="aff-head-row" style="margin-bottom:4px;">
          <span class="affiliate-pr" style="margin-bottom:0;">PR・おすすめ商品</span>
          <span class="aff-cite-inline">${esc(pr.cite || '公式商品画像引用')}</span>
        </div>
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

let headlineTimer = null;
function renderHeadlines() {
  const grid = $('#headline-grid');
  if (!grid) return;
  const items = getSortedNews().slice(0, 5);
  if (!items.length) {
    grid.innerHTML = '<p style="margin:0;color:var(--soil-muted);">現在表示できるニュースはありません。</p>';
    return;
  }

  grid.style.display = 'block';
  grid.innerHTML = `<div class="headline-slider-wrap" id="hl-wrap">
    <div class="headline-track" id="hl-track">
      ${items
        .map(item => {
          const media = item.quoteImg
            ? `<img class="headline-slide-media" src="${esc(item.quoteImg)}" alt="${esc(item.title)}" referrerpolicy="no-referrer">`
            : `<div class="photo headline-slide-media ${esc(item.thumb || 'hero-nb')}" aria-hidden="true"></div>`;
          return `<a class="headline-slide" href="#news/${esc(item.id)}">
            ${media}
            <div class="headline-slide-body">
              <h2>${esc(item.title)}</h2>
              <div class="news-row-meta" style="margin:6px 0;">
                <span class="news-date">${esc(item.date)}</span>
                <span class="news-badge${newsBadgeClass(item.category)}">${esc(item.category)}</span>
                ${item.area ? `<span class="headline-area">${esc(item.area)}</span>` : ''}
              </div>
              <p>${esc(item.summary)}</p>
              <span class="headline-lead-cta">記事の全文＆関連商品を見る →</span>
            </div>
          </a>`;
        })
        .join('')}
    </div>
    <div class="headline-slider-ctrl">
      <div class="headline-dots" id="hl-dots">
        ${items.map((_, i) => `<button type="button" class="headline-dot${i === 0 ? ' active' : ''}" data-idx="${i}" aria-label="スライド${i + 1}"></button>`).join('')}
      </div>
      <div class="headline-arrows">
        <button type="button" id="hl-prev" aria-label="前のニュース">←</button>
        <button type="button" id="hl-next" aria-label="次のニュース">→</button>
      </div>
    </div>
  </div>`;

  const track = $('#hl-track');
  const wrap = $('#hl-wrap');
  const dots = [...document.querySelectorAll('#hl-dots .headline-dot')];
  let idx = 0;

  function go(n) {
    idx = (n + items.length) % items.length;
    track.scrollTo({
      left: idx * track.clientWidth,
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    });
    dots.forEach((dot, i) => dot.classList.toggle('active', i === idx));
  }

  track.addEventListener('scroll', () => {
    if (!track.clientWidth) return;
    idx = Math.round(track.scrollLeft / track.clientWidth);
    dots.forEach((dot, i) => dot.classList.toggle('active', i === idx));
  }, { passive: true });

  dots.forEach(dot => (dot.onclick = () => go(Number(dot.dataset.idx))));
  $('#hl-prev').onclick = () => go(idx - 1);
  $('#hl-next').onclick = () => go(idx + 1);

  if (headlineTimer) clearInterval(headlineTimer);
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches && items.length > 1) {
    let paused = false;
    wrap.addEventListener('mouseenter', () => (paused = true));
    wrap.addEventListener('mouseleave', () => (paused = false));
    wrap.addEventListener('touchstart', () => (paused = true), { passive: true });
    headlineTimer = setInterval(() => {
      if (!paused && !d.open) go(idx + 1);
    }, 4500);
  }
}
renderHeadlines();

/* 2. CHAI TIMES NEWS FEED */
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
  filtered.slice(0, 4).forEach((item, i) => {
    const srcName = (item.source || 'CHAI NEWS').split(/[（(]/)[0].trim().slice(0, 14);
    const thumbMedia = item.quoteImg
      ? `<img class="news-thumb" src="${esc(item.quoteImg)}" alt="" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;">`
      : `<div class="news-source-box" aria-hidden="true"><span>${esc(item.category)}</span><strong>${esc(srcName)}</strong></div>`;

    rows.push(`<li>
      <a class="news-row" href="#news/${esc(item.id)}">
        ${thumbMedia}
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
    if (i === 14) rows.push(renderInFeedPr(2));
  });
  listEl.innerHTML = rows.join('');
}
renderNewsHome();

/* 2.5 HOME AFFILIATE PRODUCT CATALOG (Official product image citations) */
let showAllAffProducts = false;

function renderAffiliateCatalog() {
  const grid = $('#aff-grid');
  const toggleBtn = $('#aff-toggle-all');
  if (!grid) return;
  const all = affCatalog();
  const list = showAllAffProducts ? all : all.filter(x => x.featured).slice(0, 6);
  if (toggleBtn) {
    toggleBtn.textContent = showAllAffProducts ? 'おすすめ6点に戻す' : `全商品を見る（${all.length}点）`;
    toggleBtn.onclick = () => {
      showAllAffProducts = !showAllAffProducts;
      renderAffiliateCatalog();
    };
  }
  grid.innerHTML = list
    .map(
      item => `<div class="aff-card">
        <div class="aff-prod-img-wrap">
          <span class="aff-img-badge">PR</span>
          <img src="${esc(item.img)}" alt="${esc(item.title)}" loading="lazy" referrerpolicy="no-referrer">
          <span class="aff-img-cite">${esc(item.cite || '公式商品画像引用')}</span>
        </div>
        <div class="aff-body">
          <div class="aff-head-row"><span class="aff-pr-tag">PR</span><span class="aff-cat">${esc(item.cat)}</span></div>
          <h3>${esc(item.title)}</h3>
          <p>${esc(item.desc)}</p>
          <div class="affiliate-btns">
            <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(item.amazon, 'amazon'))}" class="btn-aff-amz">Amazonで見る ↗</a>
            <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(item.rakuten, 'rakuten'))}" class="btn-aff-rak">楽天で見る ↗</a>
          </div>
        </div>
      </div>`
    )
    .join('');
}
renderAffiliateCatalog();

/* 2.6 SNS Follow & Quick Share Banner */
function renderSnsBar() {
  const box = $('#sns-follow-bar');
  if (!box) return;
  const cfg = window.SNS_CONFIG || {};
  const latest = getSortedNews()[0];
  const shareText = latest
    ? `【CHAI TIMES】${latest.title}\n\n最新のチャイニュース・全国のお店ガイドはこちら\n#チャイ #チャイタイムズ #スパイスチャイ`
    : 'CHAI TIMES｜チャイ専門ニュースメディア＆全国のお店ガイド #チャイ #チャイタイムズ';

  const followBtns = [];
  if (cfg.xUrl) {
    followBtns.push(`<a target="_blank" rel="noopener noreferrer" href="${esc(cfg.xUrl)}" class="btn-sns-x">𝕏 公式アカウントをフォロー ↗</a>`);
  }
  if (cfg.instagramUrl) {
    followBtns.push(`<a target="_blank" rel="noopener noreferrer" href="${esc(cfg.instagramUrl)}" class="btn-sns-ig">Instagram をフォロー ↗</a>`);
  }

  box.innerHTML = `
    <div>
      <p class="eyebrow">X &amp; INSTAGRAM</p>
      <h2>SNSで最新チャイ情報を発信・シェア</h2>
      <p>新店舗・チェーン新作・おうちチャイ情報を毎日更新。ワンクリックでXへ投稿、またはInstagram用キャプションをコピーできます。</p>
    </div>
    <div class="sns-actions-row">
      ${followBtns.join('')}
      <a target="_blank" rel="noopener noreferrer" href="${esc(buildXIntentUrl(shareText))}" class="btn-sns-x">𝕏 で最新ニュースをポスト ↗</a>
      <button type="button" id="btn-copy-top-ig" class="btn-sns-ig">Instagram用テキストをコピー</button>
    </div>`;

  const copyBtn = $('#btn-copy-top-ig');
  if (copyBtn) {
    copyBtn.onclick = () => {
      const igText = `${shareText}\n\nプロフィールのリンクから全ニュースと全国のお店一覧をチェックできます。\n${(cfg.siteUrl || location.href.split('#')[0])}\n#チャイ専門店 #おうちチャイ #マサラチャイ`;
      copyTextWithToast(igText, 'Instagram用キャプションをコピーしました');
    };
  }
}
renderSnsBar();

function renderAffiliateBoxHtml(aff, heading = 'PR・関連商品') {
  if (!aff) return '';
  const affImgHtml =
    aff.img && /^https:\/\//.test(aff.img)
      ? `<div class="aff-modal-img-wrap">
          <img class="aff-modal-thumb" src="${esc(aff.img)}" alt="${esc(aff.title)}" loading="lazy" referrerpolicy="no-referrer">
          ${aff.cite ? `<span class="aff-modal-cite">${esc(aff.cite)}</span>` : ''}
        </div>`
      : '';
  return `<div class="affiliate-box">
    <span class="affiliate-pr">${esc(heading)}</span>
    <div class="aff-modal-row">
      ${affImgHtml}
      <div>
        <h3>${esc(aff.title)}</h3>
        <p style="margin-bottom:0;">${esc(aff.desc)}</p>
      </div>
    </div>
    <div class="affiliate-btns" style="margin-top:12px;">
      <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(aff.amazon, 'amazon'))}" class="btn-aff-amz">Amazonで商品を見る ↗</a>
      <a target="_blank" rel="noopener noreferrer sponsored" href="${esc(affUrl(aff.rakuten, 'rakuten'))}" class="btn-aff-rak">楽天市場で商品を見る ↗</a>
    </div>
  </div>`;
}

function openNewsArticle(id) {
  const items = window.chaiNews || [];
  const item = items.find(x => x.id === id);
  if (!item) return;
  const affHtml = renderAffiliateBoxHtml(item.affiliate, 'PR・この記事に関連するチャイ商品');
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

  const xShareText = `【チャイ最新ニュース】\n${item.title}\n\n#チャイ #CHAITIMES`;
  const igShareText = `${item.title}\n\n${item.summary}\n\n詳細と関連アイテムはCHAI TIMESへ：\n${(window.SNS_CONFIG && window.SNS_CONFIG.siteUrl) || location.href.split('#')[0]}#news/${item.id}\n\n#チャイ #チャイ専門店 #スパイスチャイ #おうちチャイ`;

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
      <div class="sns-modal-bar">
        <a target="_blank" rel="noopener noreferrer" href="${esc(buildXIntentUrl(xShareText, 'news/' + item.id))}" class="btn-sns-x">𝕏 でポストする ↗</a>
        <button type="button" class="btn-sns-ig" id="modal-copy-sns">Instagram用テキストをコピー</button>
      </div>
      ${affHtml}
      <div class="dialog-foot">
        <small>※ ${esc(item.source)}（本記事にはプロモーションが含まれる場合があります／実体験レビューではありません）</small>
        <div style="margin-top:16px;">
          <a href="#news-all" class="btn-news-all">← ニュース一覧を見る</a>
        </div>
      </div>
    </div>`;
  d.querySelector('.dialog-close').onclick = () => d.close();
  const copyBtn = d.querySelector('#modal-copy-sns');
  if (copyBtn) copyBtn.onclick = () => copyTextWithToast(igShareText, 'Instagram用テキストをコピーしました');
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

function openNewsArchive(cat = '') {
  const items = getSortedNews();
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
          .map(item => {
            const thumbMedia = item.quoteImg
              ? `<img class="news-thumb" src="${esc(item.quoteImg)}" alt="" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;">`
              : item.affiliate && item.affiliate.img
                ? `<img class="news-thumb news-thumb-prod" src="${esc(item.affiliate.img)}" alt="" loading="lazy" referrerpolicy="no-referrer">`
                : `<div class="photo news-thumb ${esc(item.thumb || 'p0')}" aria-hidden="true"></div>`;
            return `<li>
              <a class="news-row" href="#news/${esc(item.id)}">
                ${thumbMedia}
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
            </li>`;
          })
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
    body: '「CHAI TIMES（チャイタイムズ）」は、チャイの新店舗・大手チェーン新商品・スイーツ・おうちチャイ・イベント情報を毎日届けるチャイ専門ニュースメディアです。別コンテンツとして全国のチャイ専門店ガイドも掲載しています。\n\n当サイトでは、実際に体験していない内容を体験談のように記述することは一切行いません。公式サイト・SNS・公開一次情報で確認できた客観事実のみを掲載しています。'
  },
  contact: {
    title: '掲載依頼・情報提供',
    body: '新店舗のオープン情報、新商品のリリース情報、間借り・屋台の出店スケジュール、掲載情報の修正依頼などを随時受け付けています。\n\n店舗オーナー様・メーカー様からの公式写真のご提供・掲載許諾も歓迎しております。'
  },
  policy: {
    title: '運営者情報・免責事項・プライバシーポリシー',
    body: '【運営】CHAI TIMES（チャイタイムズ）編集部\n\n【アフィリエイト広告について】当サイトはアフィリエイト広告（Amazonアソシエイト・楽天アフィリエイト等）を利用しています。CHAI TIMES（チャイタイムズ）は、Amazon.co.jpを宣伝しリンクすることによってサイトが紹介料を獲得できる手段を提供することを目的に設定されたアフィリエイトプログラムである、Amazonアソシエイト・プログラムの参加者です。\n\n【免責事項】掲載しているメニュー・価格・営業情報は公開一次情報をもとに整理していますが、変更・終了している場合があります。来店・購入前に各店舗・メーカーの公式サイト・SNSをご確認ください。\n\n【著作権・商品画像について】紹介しているアフィリエイト商品の画像はAmazon.co.jpおよび楽天市場の各商品ページから出典を明記して引用しています。店舗写真については許諾済みまたは公式API連携以外の画像はAIイメージであることを明記しています。\n\n【プライバシーポリシー・Cookie】当サイトではアフィリエイト成果計測やアクセス解析のため、第三者配信事業者がCookieを使用する場合があります。Cookieを無効にする設定はお使いのブラウザから行えます。'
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

function getShopAffiliateItem(shopId) {
  if (shopId === 'moksha') return affItemById('moksha_chai');
  if (shopId === 'ocher' || shopId === 'shorakuen' || shopId === 'cafechairo') return affItemById('wakocha_chai');
  if (shopId === 'tynk') return affItemById('decaf_rooibos');
  if (shopId === 'single' || shopId === 'urn') return affItemById('prana_chai');
  return affItemById('assam_ctc');
}

function openShopPage(shopId) {
  const idx = shops.findIndex(x => x.id === shopId);
  if (idx === -1) return;
  const s = shops[idx];
  const info = ed(s.id);
  const pl = placeInfo(s.id);
  const mapQuery = encodeURIComponent(fullAddr(s) + ' ' + s.name.value);
  const prevShop = shops[(idx - 1 + shops.length) % shops.length];
  const nextShop = shops[(idx + 1) % shops.length];
  const shopAff = getShopAffiliateItem(s.id);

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

  const shopXText = `【チャイのお店紹介】${s.name.value}（${prefOf(s)}・${s.station.value}）\n${info ? info.overview.slice(0, 75) + '…' : ''}\n#チャイ #チャイ専門店 #CHAITIMES`;
  const shopIgText = `${s.name.value}（${fullAddr(s)}）\n\n${info ? info.overview : ''}\n\n全国のお店ガイドはこちら：\n${(window.SNS_CONFIG && window.SNS_CONFIG.siteUrl) || location.href.split('#')[0]}#shop-page/${s.id}\n\n#チャイ #チャイ専門店 #${s.station.value}カフェ #CHAITIMES`;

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
      <div class="sns-modal-bar">
        <a target="_blank" rel="noopener noreferrer" href="${esc(buildXIntentUrl(shopXText, 'shop-page/' + s.id))}" class="btn-sns-x">𝕏 でこのお店をシェア ↗</a>
        <button type="button" class="btn-sns-ig" id="modal-copy-shop-sns">Instagram用テキストをコピー</button>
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
      ${renderAffiliateBoxHtml(shopAff, 'PR・おうちで専門店の味を楽しむ関連商品')}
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
  const copyBtn = d.querySelector('#modal-copy-shop-sns');
  if (copyBtn) copyBtn.onclick = () => copyTextWithToast(shopIgText, '店舗のSNS投稿文をコピーしました');
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}

/* 5. Nationwide Shops Directory (Prefecture + Keyword + Online + Random) */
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

function getFilteredShops() {
  const prefVal = ($('#station') && $('#station').value) || '';
  const kw = (($('#shop-search') && $('#shop-search').value) || '').trim().toLowerCase();
  const onlineOnly = Boolean($('#shop-online-only') && $('#shop-online-only').checked);

  return shops.filter(s => {
    if (prefVal && prefVal !== prefOf(s)) return false;
    if (onlineOnly && !/^https:\/\//.test((s.online && s.online.value) || '')) return false;
    if (kw) {
      const info = ed(s.id);
      const hay = [
        s.name.value,
        s.station.value,
        s.kind.value,
        s.address.value,
        prefOf(s),
        info ? info.overview : '',
        ...(info ? info.facts : []),
        ...s.menus.map(m => m.name.value)
      ]
        .join(' ')
        .toLowerCase();
      if (!hay.includes(kw)) return false;
    }
    return true;
  });
}

function render() {
  renderStationPills();
  updatePinMap();
  const filtered = getFilteredShops();
  let total = 0;

  if (!filtered.length) {
    $('main').innerHTML = `<div class="empty-state">
      <p>条件に一致するチャイ専門店が見つかりませんでした。</p>
      <button type="button" id="empty-reset">条件をすべてリセット</button>
    </div>`;
    const resetBtn = $('#empty-reset');
    if (resetBtn) {
      resetBtn.onclick = () => {
        $('#station').value = '';
        if ($('#shop-search')) $('#shop-search').value = '';
        if ($('#shop-online-only')) $('#shop-online-only').checked = false;
        render();
      };
    }
    $('#count').innerHTML = '<em>0</em> 店　／　0 品';
    return;
  }

  const html = filtered
    .map(s => {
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
  $('#count').innerHTML = `<em>${filtered.length}</em> 店　／　${total} 品`;
}

if ($('#station')) $('#station').onchange = render;
if ($('#shop-search')) $('#shop-search').oninput = render;
if ($('#shop-online-only')) $('#shop-online-only').onchange = render;
if ($('#shop-random')) {
  $('#shop-random').onclick = () => {
    const list = getFilteredShops();
    if (!list.length) {
      showToast('該当するお店がありません。条件をクリアしてください');
      return;
    }
    const picked = list[Math.floor(Math.random() * list.length)];
    location.hash = `shop-page/${picked.id}`;
  };
}
if ($('#clear')) {
  $('#clear').onclick = () => {
    if ($('#station')) $('#station').value = '';
    if ($('#shop-search')) $('#shop-search').value = '';
    if ($('#shop-online-only')) $('#shop-online-only').checked = false;
    render();
  };
}

/* 6. Hash Router */
function handleHash() {
  const rawHash = location.hash.slice(1);
  if (!rawHash || rawHash === 'top' || rawHash === 'news' || rawHash === 'picks') {
    if (d.open) d.close();
    switchView('home', true);
    return;
  }
  if (rawHash === 'recipe' || rawHash === 'guide') {
    if (d.open) d.close();
    switchView('recipe');
    return;
  }
  if (rawHash === 'spices') {
    if (d.open) d.close();
    switchView('spices');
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

/* Flowing Scroll Progress Bar, Sticky Header State & IntersectionObserver Reveal */
(function initFlowPolish() {
  const bar = document.createElement('div');
  bar.className = 'scroll-progress';
  document.body.prepend(bar);

  const header = $('.site-header');
  const onScroll = () => {
    const h = document.documentElement;
    const max = h.scrollHeight - h.clientHeight;
    bar.style.width = max > 0 ? Math.min(100, (window.scrollY / max) * 100) + '%' : '0%';
    if (header) header.classList.toggle('scrolled', window.scrollY > 18);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) return;
  const io = new IntersectionObserver(
    entries => {
      entries.forEach(e => {
        if (e.isIntersecting) {
          e.target.classList.add('is-visible');
          io.unobserve(e.target);
        }
      });
    },
    { threshold: 0.08, rootMargin: '0px 0px -24px 0px' }
  );

  function observeFlow() {
    document
      .querySelectorAll('section, .aff-card, .step-card, .spice-card, .dosha-card, .qa-card, .visual-nav-card')
      .forEach(el => {
        if (!el.classList.contains('is-visible')) {
          el.classList.add('flow-reveal');
          io.observe(el);
        }
      });
  }
  observeFlow();
  window.addEventListener('hashchange', () => setTimeout(observeFlow, 60));
})();
