/**
 * CHAI TIMES｜GA4（Google Analytics 4）＆アフィリエイトクリック計測設定
 * measurementId に 'G-XXXXXXXXXX' を設定すると自動でPV＆PRクリック計測を開始します。
 */
window.ANALYTICS_CONFIG = {
  ga4MeasurementId: 'G-ZKFW0Q27KF'
};

(function initGA4() {
  const id = window.ANALYTICS_CONFIG && window.ANALYTICS_CONFIG.ga4MeasurementId;
  if (!id || !/^G-[A-Z0-9]+$/i.test(id)) return;
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = window.gtag || gtag;

  // GTM（GTM-P8389RWB）が既に読み込まれている場合は二重PV計測を防ぎ、イベントのみ送信する
  const hasGTM = !!document.querySelector('script[src*="googletagmanager.com/gtm.js"]');
  if (!hasGTM) {
    const s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', id);
  }

  document.addEventListener('click', e => {
    const a = e.target.closest('a[rel~="sponsored"]');
    if (!a) return;
    const payload = {
      event: 'affiliate_click',
      link_url: a.href,
      link_text: (a.textContent || '').trim().slice(0, 60),
      affiliate_platform: a.dataset.aff || (/rakuten/i.test(a.href) ? 'rakuten' : /amazon/i.test(a.href) ? 'amazon' : 'other')
    };
    window.dataLayer.push(payload);
    if (typeof window.gtag === 'function') {
      window.gtag('event', 'affiliate_click', {
        link_url: payload.link_url,
        link_text: payload.link_text,
        affiliate_platform: payload.affiliate_platform
      });
    }
  });
})();
