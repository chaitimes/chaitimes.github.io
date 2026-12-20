#!/usr/bin/env python3
"""
CHAI TIMES（チャイタイムズ）｜RSS自動ニュース取得・クレンジングスクリプト
- Google News RSS から大手飲料メーカー・カフェチェーン・新店舗・スイーツ・おうちチャイ・
  イベントのチャイ関連ニュースを取得します。
- 非チャイ飲料ノイズ（キャラクター名・人名等）の除外、タイトル正規化による重複排除、
  検証済み実商品のアフィリエイト情報＋公式商品画像（img/cite）の自動付与を行います。
- 実行例:
    python3 fetch_news_rss.py
    python3 fetch_news_rss.py --dry-run
"""
import argparse
import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent
NEWS_JS = ROOT / "news.js"
JST = timezone(timedelta(hours=9))

QUERIES: List[Tuple[str, str]] = [
    ("チェーン・メーカー", "チャイ (スターバックス OR タリーズ OR 無印良品 OR カルディ OR 伊藤園 OR サントリー OR キリン OR コンビニ)"),
    ("スイーツ・グルメ", "マサラチャイ OR スパイスチャイ (スイーツ OR ケーキ OR アイス OR チョコ OR プリン OR ドーナツ OR カフェ)"),
    ("おうちチャイ", "クラフトチャイ OR マサラチャイ (シロップ OR 茶葉 OR レシピ OR 新発売 OR 久世福)"),
    ("新店舗", "(チャイ専門店 OR チャイスタンド OR チャイカフェ) オープン"),
    ("イベント", "(マサラチャイ OR クラフトチャイ OR スパイスチャイ) (イベント OR ポップアップ OR フェス OR 期間限定)"),
]

# チャイ飲料・スイーツ・店舗と無関係なノイズを除外
EXCLUDE_KEYWORDS: Tuple[str, ...] = (
    "チャイロイコグマ",
    "リラックマ",
    "チャイロイプリン",
    "ティナ・チャイ",
    "チャイコフスキー",
    "チャイニーズ",
    "チャイナ",
    "スイートチリ",
    "チャイハネ",
    "舞台塾",
    "おどる古事記",
)

# 検証済み実商品マスター（HTTP 200確認済みの公式商品画像URL＋出典）
AFFILIATE_CATALOG: Dict[str, Dict[str, str]] = {
    "assam_ctc": {
        "id": "assam_ctc",
        "title": "神戸スパイス アッサムCTC 紅茶 茶葉＆チャイマサラ",
        "desc": "濃厚なミルクに負けないインド産アッサムCTC茶葉。鍋で短時間煮出すだけで専門店のようなコクが出せます。",
        "img": "https://tshop.r10s.jp/kobe-spice/cabinet/05573078/imgrc0069512987.jpg?fitin=500:500",
        "cite": "画像引用：神戸スパイス（楽天市場公式商品画像）",
        "amazon": "https://www.amazon.co.jp/dp/B0967ZLVYK",
        "rakuten": "https://item.rakuten.co.jp/kobe-spice/10001366/",
    },
    "prana_chai": {
        "id": "prana_chai",
        "title": "PRANA CHAI（プラナチャイ）オリジナルブレンド 250g",
        "desc": "メルボルン発の100%セイロン紅茶とホールスパイス、蜂蜜を絡めた人気スティッキーチャイ。全国のカフェでも採用。",
        "img": "https://tshop.r10s.jp/goodplants/cabinet/13886937/chai250_1.jpg?fitin=500:500",
        "cite": "画像引用：PRANA CHAI 正規取扱店（楽天市場公式商品画像）",
        "amazon": "https://www.amazon.co.jp/s?k=%E3%83%97%E3%83%A9%E3%83%8A%E3%83%81%E3%83%A3%E3%82%A4+250g",
        "rakuten": "https://item.rakuten.co.jp/goodplants/prc250/",
    },
    "chai_syrup": {
        "id": "chai_syrup",
        "title": "イトク食品 クラフトジンジャーチャイ 濃縮シロップ 200ml",
        "desc": "牛乳やオーツミルクで割るだけで、ホットもアイスも30秒で完成する国産生姜＆スパイスのクラフトチャイベース。",
        "img": "https://m.media-amazon.com/images/I/61EGnf9uvjL._AC_SL1500_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B09VYVWWBS",
        "rakuten": "https://item.rakuten.co.jp/faspc/chaibase/",
    },
    "milk_pan": {
        "id": "milk_pan",
        "title": "CAROTE 片手鍋 ミルクパン 16cm IH対応（注ぎ口・蓋付き）",
        "desc": "スパイスと茶葉をじっくり煮出し、カップへこぼさず注げる注ぎ口付き。こびりつきにくく毎日のおうちチャイに最適。",
        "img": "https://m.media-amazon.com/images/I/615yt3sgVjL._AC_SL1500_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B0895YNC9X",
        "rakuten": "https://item.rakuten.co.jp/kumorizora/388548/",
    },
    "tullys_itoen": {
        "id": "tullys_itoen",
        "title": "伊藤園 TULLY'S &TEA スパイスチャイ ティーバッグ（8袋入）",
        "desc": "タリーズ監修の無糖スパイスチャイ。アッサム紅茶にカルダモン等が爽やかに香り、ミルクとレンジで手軽に楽しめます。",
        "img": "https://m.media-amazon.com/images/I/71v-cFX9wfL._AC_SL1500_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B0HJQ7Q44C",
        "rakuten": "https://search.rakuten.co.jp/search/mall/%E4%BC%8A%E8%97%A4%E5%9C%92+%E3%82%BF%E3%83%AA%E3%83%BC%E3%82%BA+%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9%E3%83%81%E3%83%A3%E3%82%A4/",
    },
    "muji_chai": {
        "id": "muji_chai",
        "title": "無印良品 おうちで味わうカフェメニュー マサラチャイ 170g",
        "desc": "お湯や温めた牛乳に溶かすだけでスパイスの香りとミルクのコクが広がる、無印良品の定番人気マサラチャイ。",
        "img": "https://m.media-amazon.com/images/I/71Awe-xiO+L._AC_SL1500_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B0HMZL887Y",
        "rakuten": "https://item.rakuten.co.jp/united-shop01/un0hmzl887y/",
    },
    "decaf_rooibos": {
        "id": "decaf_rooibos",
        "title": "SONNENTOR（ゾネントア）オーガニック ルイボスチャイ 18袋",
        "desc": "有機ルイボスにシナモン・カルダモン・クローブ等をブレンド。夜のリラックスタイムにも安心なノンカフェインチャイ。",
        "img": "https://m.media-amazon.com/images/I/61Mg+7+hKJL._AC_SL1001_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B0FNR4TPJP",
        "rakuten": "https://item.rakuten.co.jp/your-sales-shop/2b96nqrd88/",
    },
    "wakocha_chai": {
        "id": "wakocha_chai",
        "title": "国産茶葉の和紅茶チャイ・スパイスブレンド（ティーバッグ）",
        "desc": "渋みが少なくやさしい甘みの国産和紅茶とスパイスを組み合わせたジャパニーズチャイ。ストレートでもミルクでも。",
        "img": "https://tshop.r10s.jp/tea-agent/cabinet/black_tea/06201453/imgrc0118333495.jpg?fitin=500:500",
        "cite": "画像引用：楽天市場 公式商品画像",
        "amazon": "https://www.amazon.co.jp/dp/B0HFNTMYBY",
        "rakuten": "https://item.rakuten.co.jp/tea-agent/10000672b/",
    },
    "assort_chai": {
        "id": "assort_chai",
        "title": "本格スパイスチャイ 6種飲み比べセット／AHMAD TEA チャイスパイス",
        "desc": "カルダモン・ジンジャー・マサラなど多彩なスパイス配合を自宅で飲み比べできるアソート＆定番ティーバッグ。",
        "img": "https://tshop.r10s.jp/inspice/cabinet/sets/imgrc0107827397.jpg?fitin=500:500",
        "cite": "画像引用：INSPICE（楽天市場公式商品画像）",
        "amazon": "https://www.amazon.co.jp/dp/B07VTNMT6B",
        "rakuten": "https://item.rakuten.co.jp/inspice/set-chai6/",
    },
    "spice_set": {
        "id": "spice_set",
        "title": "神戸スパイス チャイ用ホールスパイス＆マサラ スターターセット",
        "desc": "グリーンカルダモン・シナモン・クローブなど、専門店の香りを自宅の鍋で再現するための基本スパイスセット。",
        "img": "https://tshop.r10s.jp/kobe-spice/cabinet/05573078/imgrc0080367048.jpg?fitin=500:500",
        "cite": "画像引用：神戸スパイス（楽天市場公式商品画像）",
        "amazon": "https://www.amazon.co.jp/s?k=%E7%A5%9E%E6%88%B8%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9+%E3%83%81%E3%83%A3%E3%82%A4+%E3%82%B9%E3%83%91%E3%82%A4%E3%82%B9+%E3%82%BB%E3%83%83%E3%83%88",
        "rakuten": "https://item.rakuten.co.jp/kobe-spice/10004836/",
    },
    "yakuzen_rtd": {
        "id": "yakuzen_rtd",
        "title": "サントリー 薬膳好日 薬膳チャイ 500ml×24本",
        "desc": "紅茶とミルクのコクに生姜・シナモン等の薬膳素材をバランスよく配合。キャップを開けてすぐ飲める話題のペットボトルチャイ。",
        "img": "https://m.media-amazon.com/images/I/71Pjg0Xj5dL._AC_SL1500_.jpg",
        "cite": "画像引用：Amazon.co.jp 商品ページ",
        "amazon": "https://www.amazon.co.jp/dp/B0HJCB9B2R",
        "rakuten": "https://item.rakuten.co.jp/izmic-ec/680142-01/",
    },
    "moksha_chai": {
        "id": "moksha_chai",
        "title": "中目黒モクシャチャイ ロイヤルマサラチャイ＆レンジdeチャイ",
        "desc": "中目黒の人気チャイ専門店「モクシャチャイ」公式ブレンド。電子レンジや鍋で専門店の味をそのまま再現できます。",
        "img": "https://tshop.r10s.jp/mokshachai/cabinet/items/chai_50.jpg?fitin=500:500",
        "cite": "画像引用：モクシャチャイ公式ショップ（楽天市場）",
        "amazon": "https://www.amazon.co.jp/s?k=%E3%83%A2%E3%82%AF%E3%82%B7%E3%83%A3%E3%83%81%E3%83%A3%E3%82%A4",
        "rakuten": "https://item.rakuten.co.jp/mokshachai/10000001/",
    },
}

KEYWORD_RULES: List[Tuple[Tuple[str, ...], str, str]] = [
    (("薬膳好日", "薬膳チャイ", "クラフトボス", "午後の紅茶"), "p1", "yakuzen_rtd"),
    (("タリーズ", "tully", "伊藤園"), "p3", "tullys_itoen"),
    (("無印良品", "muji"), "p1", "muji_chai"),
    (("スターバックス", "スタバ", "teavana", "シロップ", "クラフトチャイ", "久世福", "apothecary"), "p2", "chai_syrup"),
    (("プラナチャイ", "prana"), "p4", "prana_chai"),
    (("モクシャ", "moksha"), "p2", "moksha_chai"),
    (("ノンカフェイン", "カフェインレス", "デカフェ", "ルイボス", "ハーブ", "和漢", "ティンク", "tynk"), "kuramae-nb", "decaf_rooibos"),
    (("和紅茶", "ほうじ茶", "抹茶", "日本茶", "ジャパニーズ", "ocher"), "p5", "wakocha_chai"),
    (("間借り", "屋台", "キッチン", "マーケット"), "p6", "milk_pan"),
    (("イベント", "フェス", "ポップアップ", "催事", "博", "飲み比べ"), "p7", "assort_chai"),
    (("スイーツ", "ショコラ", "チョコ", "ケーキ", "アイス", "ドーナツ", "スコーン", "ベーグル", "プリン"), "p4", "spice_set"),
]

CATEGORY_DEFAULTS: Dict[str, Tuple[str, str]] = {
    "チェーン・メーカー": ("p1", "tullys_itoen"),
    "スイーツ・グルメ": ("p4", "prana_chai"),
    "おうちチャイ": ("p2", "chai_syrup"),
    "新店舗": ("hero-nb", "assam_ctc"),
    "イベント": ("p7", "assort_chai"),
    "間借り・屋台": ("p6", "milk_pan"),
}


def enrich_item_metadata(title: str, category: str) -> Tuple[str, Dict[str, str]]:
    """タイトルとカテゴリから thumb と検証済み商品アフィリエイト辞書を決定する。"""
    lower = title.lower()
    for keywords, thumb, item_key in KEYWORD_RULES:
        if any(k.lower() in lower for k in keywords):
            return thumb, dict(AFFILIATE_CATALOG[item_key])

    thumb, item_key = CATEGORY_DEFAULTS.get(category, ("p4", "spice_set"))
    return thumb, dict(AFFILIATE_CATALOG[item_key])


def is_noise_article(title: str, summary: str = "") -> bool:
    """飲料・店舗・スイーツのチャイと無関係なノイズ記事を判定する。"""
    text = f"{title} {summary}".lower()
    if any(ng.lower() in text for ng in EXCLUDE_KEYWORDS):
        return True
    # タイトル・概要のどちらにも「チャイ」または「chai」が含まれない場合は除外
    if "チャイ" not in text and "chai" not in text:
        return True
    return False


def parse_js_array(raw_js: str) -> List[Dict[str, Any]]:
    """`window.xxx = [...]` 形式のJSファイルから配列を安全にパースする（末尾の別変数定義にも対応）。"""
    if " = " not in raw_js:
        raise ValueError("JS assignment ' = ' not found")
    body = raw_js.split(" = ", 1)[1].strip()
    # 先頭配列 `[ ... ];` のみを切り出す（後ろに window.chaiMeta 等が続いていても安全）
    if body.startswith("["):
        decoder = json.JSONDecoder()
        try:
            data, _ = decoder.raw_decode(body)
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
    body = body.split(";\nwindow.", 1)[0].strip().rstrip(";").strip()
    try:
        data = json.loads(body)
        if not isinstance(data, list):
            raise ValueError("Root value is not a list")
        return data
    except json.JSONDecodeError:
        normalized = re.sub(r'(^|[\{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', body, flags=re.MULTILINE)
        normalized = re.sub(r",\s*([\}\]])", r"\1", normalized)
        data = json.loads(normalized)
        if not isinstance(data, list):
            raise ValueError("Root value is not a list")
        return data


def strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    text = html.unescape(raw_html)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


MEDIA_PREFIX_RE = re.compile(
    r"^(?:画像|写真|動画|フォト|図版|スライド)\s*\d+\s*[/／]\s*\d+\s*[>＞｜|：:\-・\s]+",
)


def strip_media_prefix(title: str) -> str:
    """メディア側の『画像4 / 8＞』『写真12/12｜』等のギャラリー用プレフィックスを除去する。"""
    t = title.strip()
    while True:
        nt = MEDIA_PREFIX_RE.sub("", t).strip()
        if nt == t:
            break
        t = nt
    return t


def split_title_and_source(raw_title: str, source_tag: str = "") -> Tuple[str, str]:
    source = source_tag.strip()
    clean_title = strip_media_prefix(raw_title)
    if " - " in clean_title:
        head, tail = clean_title.rsplit(" - ", 1)
        if not source and tail.strip():
            source = tail.strip()
        if head.strip():
            clean_title = strip_media_prefix(head)
    return clean_title, (source or "外部メディア")


def normalize_title_key(title: str) -> str:
    clean_title, _ = split_title_and_source(title, "")
    return re.sub(r"[\s　・｜|【】「」『』\[\]()（）!！?？,、。]+", "", clean_title).lower()


def date_sort_key(date_str: str) -> int:
    s = str(date_str or "")
    m = re.search(r"(\d{4})[.\-/](\d{1,2})(?:[.\-/](\d{1,2}))?", s)
    if m:
        return int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3) or 1)
    if "秋" in s or "冬" in s:
        return 20261115
    if "随時" in s:
        return 20260101
    return 0


def build_rss_article_texts(
    raw_title: str,
    description_html: str,
    source_tag: str,
    category: str,
    date_str: str,
    link: str,
) -> Tuple[str, str, str]:
    clean_title, publisher = split_title_and_source(raw_title, source_tag)
    desc_text = strip_html(description_html)
    if desc_text:
        normalized_desc = desc_text.replace(publisher, "").strip(" -|｜　")
        if not normalized_desc or normalized_desc == clean_title or normalized_desc in raw_title:
            desc_text = ""

    summary_parts = [
        f"{publisher}が{date_str}に公開した「{category}」カテゴリのチャイ関連トピックです。",
        f"記事では「{clean_title}」について報じています。",
    ]
    if desc_text:
        summary_parts.append(f"概要：{desc_text}")
    else:
        summary_parts.append("詳細な内容や最新情報は配信元の元記事にて確認できます。")
    summary = "".join(summary_parts)

    body_lines = [
        "【記事要点】",
        f"{publisher}より{date_str}付で公開された「{clean_title}」に関するニュースです（カテゴリ：{category}）。",
    ]
    if desc_text:
        body_lines.append(f"\n【RSS概要テキスト】\n{desc_text}")
    body_lines.extend([
        "",
        "【掲載情報】",
        f"・配信元：{publisher}",
        f"・公開日：{date_str}",
        f"・カテゴリ：{category}",
        "",
        "【元記事のご案内】",
        "本記事はRSSフィードで配信された公開情報をもとに要点を整理しています。写真・価格・開催期間などの最新かつ詳細な情報は、以下の元記事URLよりご確認ください。",
        f"{link}" if link else "（元記事URLの取得なし）",
    ])
    body = "\n".join(body_lines)
    source_label = f"{publisher}（Google News RSS）"
    return summary, body, source_label


def fetch_rss(category: str, query: str, limit: int = 6) -> List[Dict[str, Any]]:
    q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={q}&hl=ja&gl=JP&ceid=JP:ja"
    req = urllib.request.Request(url, headers={"User-Agent": "ChaiTimesBot/2.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        xml_data = res.read()
    root = ET.fromstring(xml_data)
    items: List[Dict[str, Any]] = []
    for item in root.findall("./channel/item")[: limit * 2]:
        raw_title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        description_html = (item.findtext("description") or "").strip()
        source_tag = (item.findtext("source") or "").strip()
        if not raw_title or is_noise_article(raw_title, description_html):
            continue
        try:
            dt = datetime.strptime(pub[:16], "%a, %d %b %Y")
            date_str = dt.strftime("%Y.%m.%d")
        except Exception:
            date_str = datetime.now(JST).strftime("%Y.%m.%d")
        clean_title, _ = split_title_and_source(raw_title, source_tag)
        digest = hashlib.sha1(clean_title.encode("utf-8")).hexdigest()[:8]
        slug = re.sub(r"[^a-z0-9]+", "-", clean_title.lower()).strip("-")[:24] or digest
        thumb, affiliate = enrich_item_metadata(clean_title, category)
        summary, body, source_label = build_rss_article_texts(
            raw_title=raw_title,
            description_html=description_html,
            source_tag=source_tag,
            category=category,
            date_str=date_str,
            link=link,
        )
        items.append({
            "id": f"rss-{slug}-{digest}",
            "date": date_str,
            "category": category,
            "area": "全国・東京",
            "thumb": thumb,
            "title": raw_title,
            "summary": summary,
            "body": body,
            "url": link,
            "source": source_label,
            "affiliate": affiliate,
        })
        if len(items) >= limit:
            break
    return items


def run(dry_run: bool = False, limit: int = 6, refresh_affiliate: bool = True) -> Dict[str, Any]:
    existing_raw: List[Dict[str, Any]] = []
    if NEWS_JS.exists():
        existing_raw = parse_js_array(NEWS_JS.read_text(encoding="utf-8"))

    cleaned: List[Dict[str, Any]] = []
    seen_keys = set()
    removed_noise = 0
    removed_dupes = 0
    enriched_existing = 0

    for item in existing_raw:
        title = strip_media_prefix(str(item.get("title", "")))
        item["title"] = title
        summary = str(item.get("summary", ""))
        if is_noise_article(title, summary):
            removed_noise += 1
            continue
        key = normalize_title_key(title)
        if key in seen_keys:
            removed_dupes += 1
            continue
        seen_keys.add(key)

        aff = item.get("affiliate") or {}
        if refresh_affiliate or not item.get("thumb") or not aff.get("img"):
            thumb, affiliate = enrich_item_metadata(title, str(item.get("category", "")))
            if not item.get("thumb"):
                item["thumb"] = thumb
            item["affiliate"] = affiliate
            enriched_existing += 1
        cleaned.append(item)

    added_items: List[Dict[str, Any]] = []
    warnings: List[str] = []

    for cat, q in QUERIES:
        try:
            for item in fetch_rss(cat, q, limit=limit):
                key = normalize_title_key(item["title"])
                if key not in seen_keys:
                    cleaned.append(item)
                    seen_keys.add(key)
                    added_items.append(item)
        except Exception as e:
            msg = f"[WARN] {cat} RSS fetch skipped: {e}"
            warnings.append(msg)
            print(msg)

    cleaned.sort(key=lambda x: date_sort_key(x.get("date", "")), reverse=True)
    now_jst = datetime.now(JST).strftime("%Y.%m.%d %H:%M JST")
    meta = {"updatedAt": now_jst, "totalNews": len(cleaned)}

    if not dry_run:
        js_out = (
            "window.chaiNews = "
            + json.dumps(cleaned, ensure_ascii=False, indent=2)
            + ";\nwindow.chaiMeta = "
            + json.dumps(meta, ensure_ascii=False)
            + ";\n"
        )
        NEWS_JS.write_text(js_out, encoding="utf-8")
        print(
            f"Done. Added {len(added_items)} RSS items, removed {removed_noise} noise & {removed_dupes} dupes, "
            f"enriched {enriched_existing} items (total: {len(cleaned)})."
        )
    else:
        print(
            f"[DRY-RUN] Would add {len(added_items)} RSS items, remove {removed_noise} noise & {removed_dupes} dupes, "
            f"enrich {enriched_existing} items (total would be: {len(cleaned)})."
        )

    return {
        "added": len(added_items),
        "removed_noise": removed_noise,
        "removed_dupes": removed_dupes,
        "enriched_existing": enriched_existing,
        "total": len(cleaned),
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="CHAI TIMES RSS自動ニュース取得＆クレンジングスクリプト")
    parser.add_argument("--dry-run", action="store_true", help="news.js を書き換えずに結果を確認する")
    parser.add_argument("--limit", type=int, default=6, help="各クエリあたりの最大取得件数 (default: 6)")
    parser.add_argument("--no-refresh-affiliate", action="store_true", help="既存記事のアフィリエイト再紐付けを行わない")
    args = parser.parse_args()
    run(dry_run=args.dry_run, limit=args.limit, refresh_affiliate=not args.no_refresh_affiliate)


if __name__ == "__main__":
    main()
