/**
 * 東京チャイマップ アフィリエイト設定
 *
 * amazonTag / rakutenId を設定するだけで、サイト内の全 Amazon・楽天リンクに
 * アフィリエイトIDが自動付与されます。
 * 未設定（空文字）の場合は、そのまま通常の検索URLへ遷移します。
 */
window.AFFILIATE_CONFIG = {
  amazonTag: 'yangyang0217-22', // AmazonアソシエイトID
  rakutenId: ''  // 例: '12345678.abcdef01.12345678.abcdef01'
};

/**
 * URLにアフィリエイトタグを自動付与する
 * @param {string} rawUrl 元の商品・検索URL
 * @param {'amazon'|'rakuten'} [platform] プラットフォーム指定（省略時はURLから自動判定）
 * @returns {string}
 */
window.buildAffiliateUrl = function buildAffiliateUrl(rawUrl, platform) {
  if (!rawUrl || typeof rawUrl !== 'string') return '';
  const cfg = window.AFFILIATE_CONFIG || {};
  const isAmazon = platform === 'amazon' || /amazon\.co\.jp/i.test(rawUrl);
  const isRakuten = platform === 'rakuten' || /rakuten\.co\.jp/i.test(rawUrl);

  if (isAmazon) {
    const tag = (cfg.amazonTag || '').trim();
    if (!tag) return rawUrl;
    try {
      const u = new URL(rawUrl);
      u.searchParams.set('tag', tag);
      return u.toString();
    } catch {
      const sep = rawUrl.includes('?') ? '&' : '?';
      return rawUrl + sep + 'tag=' + encodeURIComponent(tag);
    }
  }

  if (isRakuten) {
    const rid = (cfg.rakutenId || '').trim();
    if (!rid) return rawUrl;
    if (/^https?:\/\/hb\.afl\.rakuten\.co\.jp\//i.test(rawUrl)) return rawUrl;
    const enc = encodeURIComponent(rawUrl);
    return `https://hb.afl.rakuten.co.jp/hgc/${encodeURIComponent(rid)}/?pc=${enc}&m=${enc}`;
  }

  return rawUrl;
};

/**
 * 指定ルート配下の全Amazon/楽天リンクにアフィリエイトURLを適用する
 * @param {ParentNode} [root=document]
 */
window.applyAffiliateLinks = function applyAffiliateLinks(root = document) {
  if (!root || !root.querySelectorAll) return;
  const links = root.querySelectorAll('a[data-aff], a[href*="amazon.co.jp"], a[href*="rakuten.co.jp"]');
  links.forEach(a => {
    const baseHref = a.dataset.rawHref || a.getAttribute('href') || '';
    if (!baseHref) return;
    if (!a.dataset.rawHref) a.dataset.rawHref = baseHref;
    const platform = a.dataset.aff || undefined;
    const nextHref = window.buildAffiliateUrl(baseHref, platform);
    if (nextHref && a.getAttribute('href') !== nextHref) {
      a.setAttribute('href', nextHref);
    }
  });
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => window.applyAffiliateLinks(document));
} else {
  window.applyAffiliateLinks(document);
}
