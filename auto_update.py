#!/usr/bin/env python3
"""
CHAI TIMES（チャイタイムズ）｜0円・完全自動運用パイプライン
1コマンドで以下を一気通貫で実行します：
  1. fetch_news_rss.py による最新チャイニュースのRSS取得＆ノイズ除去＆商品画像付きアフィリエイト付与
  2. shops.js / news.js の構文・必須フィールド・画像URL妥当性検証
  3. sitemap.xml の自動更新
  4. generate_sns_posts.py による X・Instagram 発信パック（sns_out/）自動生成
  5. export.py による単一HTML（TokyoChai.html）の再生成（--skip-export でスキップ可）
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import build_pages
import fetch_news_rss
import generate_sns_posts

ROOT = Path(__file__).resolve().parent
SHOPS_JS = ROOT / "shops.js"
NEWS_JS = ROOT / "news.js"
SITEMAP_XML = ROOT / "sitemap.xml"
FEED_XML = ROOT / "feed.xml"
FEED_X_XML = ROOT / "feed_x.xml"
FEED_IG_XML = ROOT / "feed_ig.xml"
EXPORT_PY = ROOT / "export.py"

DEFAULT_SITE_URL = os.environ.get("SITE_URL", "https://chaitimes.github.io").rstrip("/")
INDEXNOW_KEY = "4f82ce5825c94139a4fe88e9832bac36"
JST = timezone(timedelta(hours=9))


def validate_shops(shops: List[Dict[str, Any]]) -> List[str]:
    errors: List[str] = []
    if not shops:
        errors.append("shops.js: 店舗データが0件です")
        return errors
    seen_ids = set()
    for idx, shop in enumerate(shops):
        if not isinstance(shop, dict):
            errors.append(f"shops.js[{idx}]: オブジェクトではありません")
            continue
        sid = shop.get("id")
        if not sid or not isinstance(sid, str):
            errors.append(f"shops.js[{idx}]: id が不正です")
        elif sid in seen_ids:
            errors.append(f"shops.js[{idx}]: 重複した id '{sid}'")
        else:
            seen_ids.add(sid)
        for req in ("name", "station", "address"):
            field = shop.get(req)
            if isinstance(field, dict):
                if not field.get("value"):
                    errors.append(f"shops.js[{sid or idx}]: {req}.value が空です")
            elif not field:
                errors.append(f"shops.js[{sid or idx}]: {req} が欠落しています")
    return errors


def validate_news(news: List[Dict[str, Any]]) -> List[str]:
    errors: List[str] = []
    if not news:
        errors.append("news.js: ニュースデータが0件です")
        return errors
    seen_ids = set()
    for idx, item in enumerate(news):
        if not isinstance(item, dict):
            errors.append(f"news.js[{idx}]: オブジェクトではありません")
            continue
        nid = item.get("id")
        if not nid or not isinstance(nid, str):
            errors.append(f"news.js[{idx}]: id が不正です")
        elif nid in seen_ids:
            errors.append(f"news.js[{idx}]: 重複した id '{nid}'")
        else:
            seen_ids.add(nid)
        for req in ("date", "category", "title"):
            if not item.get(req):
                errors.append(f"news.js[{nid or idx}]: {req} が欠落しています")
        aff = item.get("affiliate")
        if aff is not None:
            if not isinstance(aff, dict) or not aff.get("amazon") or not aff.get("rakuten"):
                errors.append(f"news.js[{nid or idx}]: affiliate に amazon/rakuten URL が不足しています")
            if not str(aff.get("img", "")).startswith("https://"):
                errors.append(f"news.js[{nid or idx}]: affiliate.img（公式商品画像URL）が未設定です")
    return errors


def validate_data_files() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[str]]:
    errors: List[str] = []
    shops: List[Dict[str, Any]] = []
    news: List[Dict[str, Any]] = []

    if not SHOPS_JS.exists():
        errors.append("shops.js が見つかりません")
    else:
        try:
            shops = fetch_news_rss.parse_js_array(SHOPS_JS.read_text(encoding="utf-8"))
            errors.extend(validate_shops(shops))
        except Exception as e:
            errors.append(f"shops.js のパースに失敗: {e}")

    if not NEWS_JS.exists():
        errors.append("news.js が見つかりません")
    else:
        try:
            news = fetch_news_rss.parse_js_array(NEWS_JS.read_text(encoding="utf-8"))
            errors.extend(validate_news(news))
        except Exception as e:
            errors.append(f"news.js のパースに失敗: {e}")

    return shops, news, errors


def build_sitemap_xml(
    site_url: str,
    shops: List[Dict[str, Any]],
    news: List[Dict[str, Any]],
    entries: List[Tuple[str, str, str, str]] | None = None,
) -> str:
    today = datetime.now(JST).strftime("%Y-%m-%d")
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    urlset = ET.Element(f"{{{ns}}}urlset")

    if entries is None:
        entries = [
            (f"{site_url}/", today, "daily", "1.0"),
            (f"{site_url}/index.html", today, "daily", "0.9"),
        ]
    for loc, lastmod, changefreq, priority in entries:
        url_el = ET.SubElement(urlset, f"{{{ns}}}url")
        ET.SubElement(url_el, f"{{{ns}}}loc").text = loc
        ET.SubElement(url_el, f"{{{ns}}}lastmod").text = lastmod
        ET.SubElement(url_el, f"{{{ns}}}changefreq").text = changefreq
        ET.SubElement(url_el, f"{{{ns}}}priority").text = priority

    ET.indent(urlset, space="  ")
    xml_body = ET.tostring(urlset, encoding="unicode", xml_declaration=True)
    comment = f"<!-- Auto-generated by auto_update.py | shops: {len(shops)}, news: {len(news)}, updated: {today} -->\n"
    return xml_body.replace("?>\n", f"?>\n{comment}", 1) + "\n"


def pick_selfie_photo_url(site_url: str, item: Dict[str, Any], idx: int) -> str:
    """記事カテゴリ・順番に応じて検証済みNano Banana自撮り風写真URLを割り当てる。"""
    cat = str(item.get("category", ""))
    if cat in ("スイーツ・グルメ", "チェーン・メーカー"):
        num = "02"
    elif cat in ("イベント", "おうちチャイ"):
        num = "03"
    elif cat in ("新店舗", "間借り・屋台"):
        num = "01"
    else:
        num = f"0{(idx % 3) + 1}"
    return f"{site_url}/sns_photos/chai_selfie_{num}.jpg"


def build_rss_feed_xml(site_url: str, news: List[Dict[str, Any]], mode: str = "default") -> str:
    from email.utils import format_datetime
    media_ns = "http://search.yahoo.com/mrss/"
    content_ns = "http://purl.org/rss/1.0/modules/content/"
    atom_ns = "http://www.w3.org/2005/Atom"
    ET.register_namespace("media", media_ns)
    ET.register_namespace("content", content_ns)
    ET.register_namespace("atom", atom_ns)

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    feed_name = "feed_x.xml" if mode == "x" else "feed_ig.xml" if mode == "ig" else "feed.xml"
    ET.SubElement(channel, "title").text = "CHAI TIMES（チャイタイムズ）"
    ET.SubElement(channel, "link").text = f"{site_url}/"
    ET.SubElement(channel, "description").text = "チャイの新店舗・大手チェーン新作・スイーツ・おうちチャイ・イベント情報を毎日届けるチャイ専門ニュースメディア。"
    ET.SubElement(channel, "language").text = "ja"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(JST))
    ET.SubElement(
        channel,
        f"{{{atom_ns}}}link",
        href=f"{site_url}/{feed_name}",
        rel="self",
        type="application/rss+xml",
    )

    sorted_news = sorted(news, key=lambda x: fetch_news_rss.date_sort_key(x.get("date", "")), reverse=True)
    for idx, n in enumerate(sorted_news[:20]):
        item = ET.SubElement(channel, "item")
        clean_t, pub = fetch_news_rss.split_title_and_source(str(n.get("title", "")), "")
        nid_slug = build_pages.sanitize_slug(str(n.get("id", "")))
        item_url = f"{site_url}/news/{nid_slug}.html"
        photo_url = pick_selfie_photo_url(site_url, n, idx)
        aff = n.get("affiliate") or {}

        if mode == "x":
            short_t = clean_t if len(clean_t) <= 68 else clean_t[:67] + "…"
            desc_text = f"【今日のチャイニュース】\n{short_t}\n\n{item_url}\n#チャイ #CHAITIMES"
            ET.SubElement(item, "title").text = short_t
        elif mode == "ig":
            desc_text = (
                f"☕ {clean_t}\n\n"
                f"{n.get('summary', '')}\n\n"
                f"おうちチャイおすすめ：{aff.get('title', 'スパイスチャイ')}\n"
                f"（※画像はAI生成イメージです）\n\n"
                f"詳細と全国のお店ガイドはプロフィールのリンク（CHAI TIMES）へ。\n"
                f"{item_url}\n\n"
                f"#チャイ #マサラチャイ #チャイ専門店 #おうちチャイ #CHAITIMES"
            )
            ET.SubElement(item, "title").text = clean_t
        else:
            desc_text = f"{n.get('summary', '')}（画像：AI生成イメージ）"
            ET.SubElement(item, "title").text = clean_t

        ET.SubElement(item, "link").text = item_url
        ET.SubElement(item, "guid", isPermaLink="true").text = item_url
        ET.SubElement(item, "category").text = str(n.get("category", ""))
        ET.SubElement(item, "description").text = desc_text
        ET.SubElement(item, f"{{{content_ns}}}encoded").text = f'<p><img src="{photo_url}" alt="{clean_t}" /></p><p>{desc_text}</p>'
        ET.SubElement(item, "enclosure", url=photo_url, length="700000", type="image/jpeg")
        ET.SubElement(item, f"{{{media_ns}}}content", url=photo_url, medium="image", type="image/jpeg")

    ET.indent(rss, space="  ")
    return ET.tostring(rss, encoding="unicode", xml_declaration=True) + "\n"


def ping_indexnow(site_base: str, url_list: List[str], dry_run: bool = False) -> None:
    key_file = ROOT / f"{INDEXNOW_KEY}.txt"
    if not key_file.exists():
        print(f"[INFO] IndexNow key file ({key_file.name}) not found; skipping IndexNow ping.")
        return
    if dry_run:
        print(f"[DRY-RUN] Would submit {len(url_list)} URLs to IndexNow.")
        return
    host = urlparse(site_base).netloc
    payload = json.dumps({
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{site_base}/{INDEXNOW_KEY}.txt",
        "urlList": url_list[:10000],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"OK: IndexNow submitted {len(url_list)} URLs (HTTP {resp.status}).")
    except Exception as e:
        print(f"[WARN] IndexNow ping skipped/failed (non-fatal): {e}")


def run_export(dry_run: bool) -> None:
    if dry_run:
        print(f"[DRY-RUN] Would run: {sys.executable} {EXPORT_PY.name}")
        return
    if not EXPORT_PY.exists():
        raise FileNotFoundError(f"{EXPORT_PY} が見つかりません")
    res = subprocess.run(
        [sys.executable, str(EXPORT_PY)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    if res.stdout.strip():
        print(res.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description="CHAI TIMES 完全自動運用パイプライン")
    parser.add_argument("--dry-run", action="store_true", help="ファイルを書き換えずに全ステップを検証する")
    parser.add_argument("--skip-rss", action="store_true", help="RSS取得をスキップして検証・更新のみ行う")
    parser.add_argument("--skip-export", action="store_true", help="TokyoChai.html 生成をスキップする")
    parser.add_argument("--skip-indexnow", action="store_true", help="IndexNow 送信をスキップする")
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL, help=f"sitemap.xml に出力する公開URL (default: {DEFAULT_SITE_URL})")
    args = parser.parse_args()

    print("=== [1/5] RSSニュース自動取得＆クレンジング＆商品画像紐付け ===")
    if args.skip_rss:
        print("Skipped (--skip-rss)")
    else:
        fetch_news_rss.run(dry_run=args.dry_run)

    print("=== [2/5] shops.js / news.js 妥当性検証 ===")
    shops, news, errors = validate_data_files()
    if errors:
        print("[ERROR] データ検証でエラーが検出されました:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"OK: shops.js ({len(shops)}件), news.js ({len(news)}件) ともに正常です。")

    print("=== [3/5] 静的SEOページ生成 & sitemap.xml & RSS feeds 自動更新 ===")
    site_base = args.site_url.rstrip("/")
    if args.dry_run:
        sitemap_content = build_sitemap_xml(site_base, shops, news)
        print(f"[DRY-RUN] Would generate static SEO pages, sitemap.xml & 3 RSS feeds for {args.site_url}")
    else:
        generated_entries = build_pages.generate_all(site_base)
        sitemap_content = build_sitemap_xml(site_base, shops, news, entries=generated_entries)
        feed_content = build_rss_feed_xml(site_base, news, mode="default")
        feed_x_content = build_rss_feed_xml(site_base, news, mode="x")
        feed_ig_content = build_rss_feed_xml(site_base, news, mode="ig")
        SITEMAP_XML.write_text(sitemap_content, encoding="utf-8")
        FEED_XML.write_text(feed_content, encoding="utf-8")
        FEED_X_XML.write_text(feed_x_content, encoding="utf-8")
        FEED_IG_XML.write_text(feed_ig_content, encoding="utf-8")
        print(f"OK: 静的ページ({len(generated_entries)} URLs), sitemap.xml, llms.txt & RSS feeds を更新しました ({args.site_url})。")
        if not args.skip_indexnow:
            ping_indexnow(site_base, [u[0] for u in generated_entries], dry_run=args.dry_run)

    print("=== [4/5] X・Instagram 発信コンテンツ生成 ===")
    if args.dry_run:
        print("[DRY-RUN] Would generate sns_out/latest_sns_pack.md & ig_cards.html")
    else:
        generate_sns_posts.generate()

    print("=== [5/5] export.py 実行（単一HTML生成） ===")
    if args.skip_export:
        print("Skipped (--skip-export)")
    else:
        run_export(dry_run=args.dry_run)

    print("=== 完了: 全ステップが正常終了しました ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
