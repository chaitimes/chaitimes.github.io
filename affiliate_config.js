/**
 * CHAI TIMES（チャイタイムズ）アフィリエイト＆SNS設定
 *
 * amazonTag / rakutenId を設定するだけで、サイト内の全 Amazon・楽天リンクに
 * アフィリエイトIDが自動付与されます。
 * SNS_CONFIG にX・InstagramのアカウントURLを入れると、サイト内のフォロー導線も自動で有効になります。
 */
window.AFFILIATE_CONFIG = {
  amazonTag: 'yangyang0217-22', // AmazonアソシエイトID
  rakutenId: ''  // 例: '12345678.abcdef01.12345678.abcdef01'
};

window.SNS_CONFIG = {
  siteUrl: 'https://hiroyuki0217-lgtm.github.io/tokyo-chai-map/',
  xHandle: '',        // 例: 'chaitimes_jp'（@なし）
  xUrl: '',           // 例: 'https://x.com/chaitimes_jp'
  instagramHandle: '', // 例: 'chaitimes_jp'（@なし）
  instagramUrl: ''    // 例: 'https://www.instagram.com/chaitimes_jp/'
};

/**
 * 検証済みチャイ関連アフィリエイト商品カタログ（公式商品画像URL＋出典付き）
 */
window.CHAI_AFFILIATE_ITEMS = {
  assam_ctc: {
    id: 'assam_ctc',
    cat: '茶葉＆スパイス',
    title: '神戸スパイス アッサムCTC 紅茶 茶葉＆チャイマサラ',
    desc: '濃厚なミルクに負けないインド産アッサムCTC茶葉。鍋で短時間煮出すだけで専門店のようなコクが出せます。',
    img: 'https://tshop.r10s.jp/kobe-spice/cabinet/05573078/imgrc0069512987.jpg?fitin=500:500',
    cite: '画像引用：神戸スパイス（楽天市場公式商品画像）',
    amazon: 'https://www.amazon.co.jp/dp/B0967ZLVYK',
    rakuten: 'https://item.rakuten.co.jp/kobe-spice/10001366/',
    featured: true
  },
  prana_chai: {
    id: 'prana_chai',
    cat: 'スティッキーチャイ',
    title: 'PRANA CHAI（プラナチャイ）オリジナルブレンド 250g',
    desc: 'メルボルン発の100%セイロン紅茶とホールスパイス、蜂蜜を絡めた人気スティッキーチャイ。全国のカフェでも採用。',
    img: 'https://tshop.r10s.jp/goodplants/cabinet/13886937/chai250_1.jpg?fitin=500:500',
    cite: '画像引用：PRANA CHAI 正規取扱店（楽天市場公式商品画像）',
    amazon: 'https://www.amazon.co.jp/s?k=%E3%83%97%E3%83%A9%E3%83%8A%E3%83%81%E3%83%A3%E3%82%A4+250g',
    rakuten: 'https://item.rakuten.co.jp/goodplants/prc250/',
    featured: true
  },
  chai_syrup: {
    id: 'chai_syrup',
    cat: '濃縮チャイベース',
    title: 'イトク食品 クラフトジンジャーチャイ 濃縮シロップ 200ml',
    desc: '牛乳やオーツミルクで割るだけで、ホットもアイスも30秒で完成する国産生姜＆スパイスのクラフトチャイベース。',
    img: 'https://m.media-amazon.com/images/I/61EGnf9uvjL._AC_SL1500_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B09VYVWWBS',
    rakuten: 'https://item.rakuten.co.jp/faspc/chaibase/',
    featured: true
  },
  milk_pan: {
    id: 'milk_pan',
    cat: '道具・ミルクパン',
    title: 'CAROTE 片手鍋 ミルクパン 16cm IH対応（注ぎ口・蓋付き）',
    desc: 'スパイスと茶葉をじっくり煮出し、カップへこぼさず注げる注ぎ口付き。こびりつきにくく毎日のおうちチャイに最適。',
    img: 'https://m.media-amazon.com/images/I/615yt3sgVjL._AC_SL1500_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B0895YNC9X',
    rakuten: 'https://item.rakuten.co.jp/kumorizora/388548/',
    featured: true
  },
  tullys_itoen: {
    id: 'tullys_itoen',
    cat: 'ティーバッグ',
    title: '伊藤園 TULLY\'S &TEA スパイスチャイ ティーバッグ（8袋入）',
    desc: 'タリーズ監修の無糖スパイスチャイ。アッサム紅茶にカルダモン等が爽やかに香り、ミルクとレンジで手軽に楽しめます。',
    img: 'https://m.media-amazon.com/images/I/71v-cFX9wfL._AC_SL1500_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B0HJQ7Q44C',
    rakuten: 'https://search.rakuten.co.jp/search/mall/%E4%BC%8A%E8%97%A4%E5%9C%92+%E3%82%BF%E3%83%AA%E3%83%BC%E3%82%BA+%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9%E3%83%81%E3%83%A3%E3%82%A4/',
    featured: false
  },
  muji_chai: {
    id: 'muji_chai',
    cat: 'インスタント',
    title: '無印良品 おうちで味わうカフェメニュー マサラチャイ 170g',
    desc: 'お湯や温めた牛乳に溶かすだけでスパイスの香りとミルクのコクが広がる、無印良品の定番人気マサラチャイ。',
    img: 'https://m.media-amazon.com/images/I/71Awe-xiO+L._AC_SL1500_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B0HMZL887Y',
    rakuten: 'https://item.rakuten.co.jp/united-shop01/un0hmzl887y/',
    featured: true
  },
  decaf_rooibos: {
    id: 'decaf_rooibos',
    cat: 'ノンカフェイン',
    title: 'SONNENTOR（ゾネントア）オーガニック ルイボスチャイ 18袋',
    desc: '有機ルイボスにシナモン・カルダモン・クローブ等をブレンド。夜のリラックスタイムにも安心なノンカフェインチャイ。',
    img: 'https://m.media-amazon.com/images/I/61Mg+7+hKJL._AC_SL1001_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B0FNR4TPJP',
    rakuten: 'https://item.rakuten.co.jp/your-sales-shop/2b96nqrd88/',
    featured: true
  },
  wakocha_chai: {
    id: 'wakocha_chai',
    cat: '和紅茶チャイ',
    title: '国産茶葉の和紅茶チャイ・スパイスブレンド（ティーバッグ）',
    desc: '渋みが少なくやさしい甘みの国産和紅茶とスパイスを組み合わせたジャパニーズチャイ。ストレートでもミルクでも。',
    img: 'https://tshop.r10s.jp/tea-agent/cabinet/black_tea/06201453/imgrc0118333495.jpg?fitin=500:500',
    cite: '画像引用：楽天市場 公式商品画像',
    amazon: 'https://www.amazon.co.jp/dp/B0HFNTMYBY',
    rakuten: 'https://item.rakuten.co.jp/tea-agent/10000672b/',
    featured: false
  },
  assort_chai: {
    id: 'assort_chai',
    cat: '飲み比べセット',
    title: '本格スパイスチャイ 6種飲み比べセット／AHMAD TEA チャイスパイス',
    desc: 'カルダモン・ジンジャー・マサラなど多彩なスパイス配合を自宅で飲み比べできるアソート＆定番ティーバッグ。',
    img: 'https://tshop.r10s.jp/inspice/cabinet/sets/imgrc0107827397.jpg?fitin=500:500',
    cite: '画像引用：INSPICE（楽天市場公式商品画像）',
    amazon: 'https://www.amazon.co.jp/dp/B07VTNMT6B',
    rakuten: 'https://item.rakuten.co.jp/inspice/set-chai6/',
    featured: false
  },
  spice_set: {
    id: 'spice_set',
    cat: 'ホールスパイス',
    title: '神戸スパイス チャイ用ホールスパイス＆マサラ スターターセット',
    desc: 'グリーンカルダモン・シナモン・クローブなど、専門店の香りを自宅の鍋で再現するための基本スパイスセット。',
    img: 'https://tshop.r10s.jp/kobe-spice/cabinet/05573078/imgrc0080367048.jpg?fitin=500:500',
    cite: '画像引用：神戸スパイス（楽天市場公式商品画像）',
    amazon: 'https://www.amazon.co.jp/s?k=%E7%A5%9E%E6%88%B8%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9+%E3%83%81%E3%83%A3%E3%82%A4+%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9+%E3%82%BB%E3%83%83%E3%83%88',
    rakuten: 'https://item.rakuten.co.jp/kobe-spice/10004836/',
    featured: false
  },
  yakuzen_rtd: {
    id: 'yakuzen_rtd',
    cat: 'ドリンク・RTD',
    title: 'サントリー 薬膳好日 薬膳チャイ 500ml×24本',
    desc: '紅茶とミルクのコクに生姜・シナモン等の薬膳素材をバランスよく配合。キャップを開けてすぐ飲める話題のペットボトルチャイ。',
    img: 'https://m.media-amazon.com/images/I/71Pjg0Xj5dL._AC_SL1500_.jpg',
    cite: '画像引用：Amazon.co.jp 商品ページ',
    amazon: 'https://www.amazon.co.jp/dp/B0HJCB9B2R',
    rakuten: 'https://item.rakuten.co.jp/izmic-ec/680142-01/',
    featured: false
  },
  moksha_chai: {
    id: 'moksha_chai',
    cat: '専門店公式',
    title: '中目黒モクシャチャイ ロイヤルマサラチャイ＆レンジdeチャイ',
    desc: '中目黒の人気チャイ専門店「モクシャチャイ」公式ブレンド。電子レンジや鍋で専門店の味をそのまま再現できます。',
    img: 'https://tshop.r10s.jp/mokshachai/cabinet/items/chai_50.jpg?fitin=500:500',
    cite: '画像引用：モクシャチャイ公式ショップ（楽天市場）',
    amazon: 'https://www.amazon.co.jp/s?k=%E3%83%A2%E3%82%AF%E3%82%B7%E3%83%A3%E3%83%81%E3%83%A3%E3%82%A4',
    rakuten: 'https://item.rakuten.co.jp/mokshachai/10000001/',
    featured: false
  }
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
