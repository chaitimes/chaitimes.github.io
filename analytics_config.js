/**
 * CHAI TIMES｜GA4（Google Analytics 4）＆アフィリエイトクリック計測設定
 * measurementId に 'G-XXXXXXXXXX' を設定すると自動でPV＆PRクリック計測を開始します。
 */
window.ANALYTICS_CONFIG = {
  ga4MeasurementId: '' // 例: 'G-XXXXXXXXXX'
};

(function initGA4() {
  const id = window.ANALYTICS_CONFIG && window.ANALYTICS_CONFIG.ga4MeasurementId;
  if (!id || !/^G-[A-Z0-9]+$/i.test(id)) return;
  const s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;
  gtag('js', new Date());
  gtag('config', id);

  document.addEventListener('click', e => {
    const a = e.target.closest('a[rel~="sponsored"]');
    if (!a) return;
    gtag('event', 'affiliate_click', {
      link_url: a.href,
      link_text: (a.textContent || '').trim().slice(0, 60)
    });
  });
})();
