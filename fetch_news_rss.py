#!/usr/bin/env python3
"""
東京チャイマップ｜RSS自動ニュース取得スクリプト（無料・追加課金ゼロ・標準ライブラリのみ）
- Google News RSS から大手飲料メーカー・カフェチェーン・新店舗・イベントの
  チャイ関連ニュースを取得し、タイトル・カテゴリに応じた関連アフィリエイト商品と
  サムネイル（thumb）を自動付与して news.js にマージします。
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
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent
NEWS_JS = ROOT / "news.js"

QUERIES: List[Tuple[str, str]] = [
    ("チェーン・メーカー", "チャイ (スターバックス OR タリーズ OR 無印良品 OR カルディ OR 伊藤園 OR キリン OR コンビニ)"),
    ("スイーツ・グルメ", "チャイ (スイーツ OR ケーキ OR アイス OR チョコ OR プリン OR ドーナツ)"),
    ("おうちチャイ", "クラフトチャイ OR マサラチャイ (シロップ OR 茶葉 OR レシピ OR 新発売)"),
    ("新店舗", "チャイ専門店 OR チャイスタンド オープン"),
    ("イベント", "チャイ (イベント OR ポップアップ OR フェス OR 期間限定)"),
]

# タイトルキーワードに応じたアフィリエイト＆サムネイル自動マッピング
KEYWORD_RULES: List[Tuple[Tuple[str, ...], str, str, str, str]] = [
    (
        ("スターバックス", "スタバ", "teavana"),
        "p2",
        "おうちスタバ気分を楽しむチャイシロップ・濃縮ベース",
        "牛乳やオーツミルクで割るだけでカフェ風のチャイラテが作れる濃縮ベース。",
        "チャイ シロップ ベース",
    ),
    (
        ("無印良品", "muji"),
        "p1",
        "無印良品 チャイブレンド・スパイスティー関連商品",
        "鍋を使わず手軽に淹れられるチャイティーバッグやインスタントチャイ。",
        "無印良品 チャイ",
    ),
    (
        ("タリーズ", "伊藤園"),
        "p3",
        "伊藤園 TULLY'S &TEA スパイスチャイ ティーバッグ",
        "牛乳とレンジ・お湯で手軽に作れるタリーズ監修のスパイスチャイ。",
        "伊藤園 タリーズ スパイスチャイ",
    ),
    (
        ("ノンカフェイン", "カフェインレス", "デカフェ", "ルイボス", "ハーブ", "漢方"),
        "kuramae-nb",
        "ノンカフェイン・ルイボスベースのスパイスチャイ",
        "夜のリラックスタイムにも楽しめるカフェインレスのクラフトチャイ。",
        "ノンカフェイン チャイ",
    ),
    (
        ("和紅茶", "ほうじ茶", "抹茶", "日本茶", "ジャパニーズ"),
        "p5",
        "和紅茶・ほうじ茶ベースのジャパニーズチャイ",
        "国産茶葉と和スパイス（生姜・山椒・クロモジ等）のチャイブレンド。",
        "和紅茶 チャイ",
    ),
    (
        ("間借り", "屋台", "キッチン", "マーケット"),
        "p6",
        "チャイ作り専用ミルクパン・片手鍋",
        "スパイスと茶葉を煮出して注ぎやすい定番のミルクパン。",
        "チャイ ミルクパン",
    ),
    (
        ("イベント", "フェス", "ポップアップ", "催事", "博"),
        "p7",
        "世界のチャイ・スパイスティー飲み比べアソート",
        "インド・ネパール・和漢など多彩なチャイを手軽に飲み比べ。",
        "チャイ 飲み比べ",
    ),
]

CATEGORY_DEFAULTS: Dict[str, Tuple[str, str, str, str]] = {
    "チェーン・メーカー": (
        "p1",
        "手軽に淹れられる本格チャイティーバッグ・パウダー",
        "お湯やミルクを注ぐだけで楽しめる人気メーカーのチャイ関連商品。",
        "チャイ ティーバッグ スパイス",
    ),
    "新店舗": (
        "hero-nb",
        "おうちで本格チャイ＆ミルクティーを楽しむアッサムCTC茶葉",
        "濃厚なミルクティーやマサラチャイに欠かせないアッサムCTC茶葉・スパイスセット。",
        "アッサム CTC チャイ",
    ),
    "イベント": (
        "p7",
        "世界のチャイ・スパイスティー飲み比べアソート",
        "イベント気分を自宅で楽しめるスパイスチャイ飲み比べセット。",
        "チャイ 飲み比べ セット",
    ),
    "間借り・屋台": (
        "p6",
        "チャイ作り専用ミルクパン・片手鍋",
        "スパイスと茶葉を煮出して注ぎやすい定番のミルクパン。",
        "チャイ ミルクパン",
    ),
}


def make_affiliate(title: str, desc: str, keyword: str) -> Dict[str, str]:
    q = urllib.parse.quote(keyword)
    return {
        "title": title,
        "desc": desc,
        "amazon": f"https://www.amazon.co.jp/s?k={q}",
        "rakuten": f"https://search.rakuten.co.jp/search/mall/{q}/",
    }


def enrich_item_metadata(title: str, category: str) -> Tuple[str, Dict[str, str]]:
    """タイトルとカテゴリから thumb と affiliate オブジェクトを決定する。"""
    lower = title.lower()
    for keywords, thumb, aff_title, aff_desc, aff_kw in KEYWORD_RULES:
        if any(k.lower() in lower for k in keywords):
            return thumb, make_affiliate(aff_title, aff_desc, aff_kw)

    thumb, aff_title, aff_desc, aff_kw = CATEGORY_DEFAULTS.get(
        category,
        (
            "p4",
            "ホールスパイスお試しセット（カルダモン・シナモン・クローブ）",
            "専門店の味を再現する基本のホールスパイススターターセット。",
            "チャイ ホールスパイス セット",
        ),
    )
    return thumb, make_affiliate(aff_title, aff_desc, aff_kw)


def parse_js_array(raw_js: str) -> List[Dict[str, Any]]:
    """
    `window.chaiNews = [...]` 形式のJSファイルから配列を安全にパースする。
    JSON形式だけでなく、キーがクォートされていないJSオブジェクトリテラルにも対応する。
    """
    if " = " not in raw_js:
        raise ValueError("JS assignment ' = ' not found")
    body = raw_js.split(" = ", 1)[1].strip().rstrip(";").strip()
    try:
        data = json.loads(body)
        if not isinstance(data, list):
            raise ValueError("Root value is not a list")
        return data
    except json.JSONDecodeError:
        # 行頭の非クォートキー (例: `  id: "..."`) をJSONキーに正規化
        normalized = re.sub(r'(^|[\{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', body, flags=re.MULTILINE)
        # 末尾カンマを除去
        normalized = re.sub(r",\s*([\}\]])", r"\1", normalized)
        data = json.loads(normalized)
        if not isinstance(data, list):
            raise ValueError("Root value is not a list")
        return data


def strip_html(raw_html: str) -> str:
    """HTMLタグを除去し、HTMLエンティティをデコードして整形テキストを返す。"""
    if not raw_html:
        return ""
    text = html.unescape(raw_html)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_title_and_source(raw_title: str, source_tag: str = "") -> Tuple[str, str]:
    """
    Google News RSS のタイトル末尾に付く ' - 配信元名' を分離し、
    (クリーンな見出し, 配信元名) を返す。<source> タグがあればそれを優先する。
    """
    source = source_tag.strip()
    clean_title = raw_title.strip()
    if " - " in clean_title:
        head, tail = clean_title.rsplit(" - ", 1)
        if not source and tail.strip():
            source = tail.strip()
        if head.strip():
            clean_title = head.strip()
    return clean_title, (source or "外部メディア")


def build_rss_article_texts(
    raw_title: str,
    description_html: str,
    source_tag: str,
    category: str,
    date_str: str,
    link: str,
) -> Tuple[str, str, str]:
    """
    RSSアイテムから客観事実ベースの (summary, body, source_label) を生成する。
    体験談や創作表現は一切入れず、配信元・公開日・カテゴリ・記事要点・元記事URL案内を明記する。
    """
    clean_title, publisher = split_title_and_source(raw_title, source_tag)
    desc_text = strip_html(description_html)
    # Google News の description はタイトルと配信元の繰り返しになることが多いため重複を除外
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
        f"【記事要点】",
        f"{publisher}より{date_str}付で公開された「{clean_title}」に関するニュースです（カテゴリ：{category}）。",
    ]
    if desc_text:
        body_lines.append(f"\n【RSS概要テキスト】\n{desc_text}")
    body_lines.extend(
        [
            "",
            "【掲載情報】",
            f"・配信元：{publisher}",
            f"・公開日：{date_str}",
            f"・カテゴリ：{category}",
            "",
            "【元記事のご案内】",
            "本記事はRSSフィードで配信された公開情報をもとに要点を整理しています。写真・価格・開催期間などの最新かつ詳細な情報は、以下の元記事URLよりご確認ください。",
            f"{link}" if link else "（元記事URLの取得なし）",
        ]
    )
    body = "\n".join(body_lines)
    source_label = f"{publisher}（Google News RSS）"
    return summary, body, source_label


def fetch_rss(category: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
    q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={q}&hl=ja&gl=JP&ceid=JP:ja"
    req = urllib.request.Request(url, headers={"User-Agent": "TokyoChaiMapBot/1.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        xml_data = res.read()
    root = ET.fromstring(xml_data)
    items: List[Dict[str, Any]] = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        description_html = (item.findtext("description") or "").strip()
        source_tag = (item.findtext("source") or "").strip()
        if not title:
            continue
        try:
            dt = datetime.strptime(pub[:16], "%a, %d %b %Y")
            date_str = dt.strftime("%Y.%m.%d")
        except Exception:
            date_str = datetime.now().strftime("%Y.%m.%d")
        digest = hashlib.sha1(title.encode("utf-8")).hexdigest()[:8]
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:24] or digest
        thumb, affiliate = enrich_item_metadata(title, category)
        summary, body, source_label = build_rss_article_texts(
            raw_title=title,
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
            "title": title,
            "summary": summary,
            "body": body,
            "url": link,
            "source": source_label,
            "affiliate": affiliate,
        })
    return items


def run(dry_run: bool = False, limit: int = 5) -> Dict[str, Any]:
    existing: List[Dict[str, Any]] = []
    if NEWS_JS.exists():
        existing = parse_js_array(NEWS_JS.read_text(encoding="utf-8"))

    # 既存記事で thumb / affiliate が欠けているものがあれば補完対象として記録
    enriched_existing = 0
    for item in existing:
        if not item.get("thumb") or not item.get("affiliate"):
            thumb, affiliate = enrich_item_metadata(
                str(item.get("title", "")),
                str(item.get("category", "")),
            )
            if not item.get("thumb"):
                item["thumb"] = thumb
            if not item.get("affiliate"):
                item["affiliate"] = affiliate
            enriched_existing += 1

    seen_titles = {x.get("title", "") for x in existing}
    added_items: List[Dict[str, Any]] = []
    warnings: List[str] = []

    for cat, q in QUERIES:
        try:
            for item in fetch_rss(cat, q, limit=limit):
                if item["title"] not in seen_titles:
                    existing.insert(0, item)
                    seen_titles.add(item["title"])
                    added_items.append(item)
        except Exception as e:
            msg = f"[WARN] {cat} RSS fetch skipped: {e}"
            warnings.append(msg)
            print(msg)

    if not dry_run:
        NEWS_JS.write_text(
            "window.chaiNews = " + json.dumps(existing, ensure_ascii=False, indent=2) + ";\n",
            encoding="utf-8",
        )
        print(f"Done. Added {len(added_items)} RSS items, enriched {enriched_existing} existing (total: {len(existing)}).")
    else:
        print(
            f"[DRY-RUN] Would add {len(added_items)} RSS items, enrich {enriched_existing} existing "
            f"(total would be: {len(existing)}). news.js not modified."
        )

    return {
        "added": len(added_items),
        "enriched_existing": enriched_existing,
        "total": len(existing),
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="東京チャイマップ RSS自動ニュース取得スクリプト")
    parser.add_argument("--dry-run", action="store_true", help="news.js を書き換えずに取得・付与結果を確認する")
    parser.add_argument("--limit", type=int, default=5, help="各クエリあたりの最大取得件数 (default: 5)")
    args = parser.parse_args()
    run(dry_run=args.dry_run, limit=args.limit)


if __name__ == "__main__":
    main()
