#!/usr/bin/env python3
"""
CHAI TIMES（チャイタイムズ）｜X・Instagram 発信コンテンツ自動生成スクリプト
- news.js / shops.js / editorial.js から、毎日の X（140字以内）投稿案、
  Instagram キャプション案、4:5 縦長カルーセル画像用 HTML（sns_out/ig_cards.html）を
  0トークン（標準ライブラリのみ）で自動生成します。
"""
import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import fetch_news_rss

ROOT = Path(__file__).resolve().parent
NEWS_JS = ROOT / "news.js"
SHOPS_JS = ROOT / "shops.js"
EDITORIAL_JS = ROOT / "editorial.js"
SNS_DIR = ROOT / "sns_out"

SITE_URL = "https://chaitimes.github.io/"
AMAZON_TAG = "yangyang0217-22"
JST = timezone(timedelta(hours=9))


def load_editorial() -> Dict[str, Any]:
    if not EDITORIAL_JS.exists():
        return {}
    raw = EDITORIAL_JS.read_text(encoding="utf-8")
    body = raw.split(" = ", 1)[1].strip().rstrip(";").strip()
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        normalized = re.sub(r'(^|[\{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', body, flags=re.MULTILINE)
        normalized = re.sub(r",\s*([\}\]])", r"\1", normalized)
        return json.loads(normalized)


def with_amazon_tag(url: str) -> str:
    if not url or "amazon.co.jp" not in url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}tag={AMAZON_TAG}" if f"tag={AMAZON_TAG}" not in url else url


def format_x_post(header: str, body: str, url: str, tags: str) -> str:
    """URLとハッシュタグを絶対に切らずに、Xの140字制限（URLは23字換算）に収める。"""
    footer = f"{url}\n{tags}".strip()
    # XはURL長に関わらず1URL=23文字換算。表示上も読みやすいよう本文を最大72文字に調整
    max_body = 72
    clean_body = body.strip()
    if len(clean_body) > max_body:
        clean_body = clean_body[: max_body - 1] + "…"
    return f"{header}\n{clean_body}\n\n{footer}"


def pick_daily_shop(shops: List[Dict[str, Any]]) -> Dict[str, Any]:
    day_idx = datetime.now(JST).timetuple().tm_yday
    return shops[day_idx % len(shops)]


def generate() -> Dict[str, str]:
    SNS_DIR.mkdir(parents=True, exist_ok=True)
    news = fetch_news_rss.parse_js_array(NEWS_JS.read_text(encoding="utf-8"))
    shops = fetch_news_rss.parse_js_array(SHOPS_JS.read_text(encoding="utf-8"))
    editorial = load_editorial()

    news_sorted = sorted(news, key=lambda x: fetch_news_rss.date_sort_key(x.get("date", "")), reverse=True)
    top3 = news_sorted[:3]
    lead = top3[0]
    shop = pick_daily_shop(shops)
    shop_ed = editorial.get(shop["id"], {})
    aff = lead.get("affiliate") or {}

    now_str = datetime.now(JST).strftime("%Y.%m.%d %H:%M JST")
    lead_clean_title, lead_pub = fetch_news_rss.split_title_and_source(lead["title"], "")
    lead_url = f"{SITE_URL}news/{re.sub(r'[^a-zA-Z0-9_-]', '-', str(lead['id'])).strip('-')}.html"
    shop_pref = (shop.get("pref") or {}).get("value", "東京都")
    shop_station = (shop.get("station") or {}).get("value", "")
    shop_url = f"{SITE_URL}shops/{re.sub(r'[^a-zA-Z0-9_-]', '-', str(shop['id'])).strip('-')}.html"
    aff_amz = with_amazon_tag(aff.get("amazon", ""))

    # X Post 1: Latest News
    x1_body = format_x_post(
        "【今日のチャイニュース】",
        lead_clean_title,
        lead_url,
        "#チャイ #CHAITIMES",
    )
    # X Post 2: Shop Introduction
    shop_ov = shop_ed.get("overview", f"{shop_pref}のチャイスポット。")
    x2_body = format_x_post(
        f"【全国のチャイのお店】{shop['name']['value']}（{shop_pref}・{shop_station}）",
        shop_ov,
        shop_url,
        "#チャイ専門店 #チャイ",
    )
    # X Post 3: Home Chai Affiliate Pick
    x3_body = format_x_post(
        f"【おうちチャイPR】{aff.get('title', 'おすすめチャイ')}",
        aff.get("desc", ""),
        aff_amz,
        "#おうちチャイ #PR",
    )

    ig_caption = f"""☕ 今日のチャイまとめ（{datetime.now(JST).strftime('%Y/%m/%d')}）

① 最新ニュース
{lead_clean_title}（{lead_pub}）

② 今日のお店ピックアップ
{shop['name']['value']}（{shop_pref}・{shop_station}）
{shop_ov}

③ おうちで楽しむチャイ（PR）
{aff.get('title', '')}
{aff.get('desc', '')}

最新ニュースと全国{len(shops)}店舗の詳細はプロフィールのリンク（CHAI TIMES）からチェックできます。
{SITE_URL}

#チャイ #マサラチャイ #チャイ専門店 #おうちチャイ #スパイスチャイ #チャイ好き #CHAITIMES"""

    md_content = f"""# CHAI TIMES SNS発信パック
生成日時：{now_str}

---

## 1. X（旧Twitter）投稿案（そのままコピペ可）

### パターンA：最新ニュース速報
```text
{x1_body}
```

### パターンB：全国のお店紹介
```text
{x2_body}
```

### パターンC：おうちチャイ商品紹介（PR）
```text
{x3_body}
```

---

## 2. Instagram フィード・リール用キャプション案

```text
{ig_caption}
```

---

## 3. Instagram カルーセル画像（4:5 縦長）
同フォルダの `ig_cards.html` をブラウザで開くと、そのまま投稿・スクショできる4枚のスライドが表示されます。
"""
    md_path = SNS_DIR / "latest_sns_pack.md"
    md_path.write_text(md_content, encoding="utf-8")

    # Build 4:5 Instagram visual carousel HTML
    top_rows_html = "".join(
        f"""<div class="ig-news-item">
          <span class="ig-cat">{html.escape(n.get('category', ''))}</span>
          <strong>{html.escape(fetch_news_rss.split_title_and_source(n.get('title', ''), '')[0])}</strong>
          <small>{html.escape(n.get('date', ''))}</small>
        </div>"""
        for n in top3
    )

    ig_html = f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>CHAI TIMES Instagram カルーセルカード ({now_str})</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px; background: #2b1d14; color: #2b1d14;
    font-family: "Zen Kaku Gothic New", "Hiragino Sans", sans-serif;
  }}
  h1 {{ color: #f7efe1; font-size: 18px; margin: 0 0 8px; }}
  p.hint {{ color: #d8c6ae; font-size: 13px; margin: 0 0 24px; }}
  .grid {{ display: flex; flex-wrap: wrap; gap: 24px; }}
  .card {{
    width: 432px; height: 540px; /* 4:5 Instagram Feed Ratio */
    background: #f7efe1; border-radius: 18px; padding: 28px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 18px 40px rgba(0,0,0,0.35); position: relative; overflow: hidden;
  }}
  .card-dark {{ background: #2b1d14; color: #f7efe1; }}
  .eyebrow {{ font-size: 11px; letter-spacing: 0.18em; color: #9e3f1f; font-weight: 700; }}
  .card-dark .eyebrow {{ color: #d89b48; }}
  .title {{ font-size: 26px; font-weight: 700; line-height: 1.35; margin: 10px 0; }}
  .sub {{ font-size: 14px; line-height: 1.7; opacity: 0.88; }}
  .ig-news-item {{
    padding: 12px 14px; border-radius: 12px; background: #fffaf2;
    border: 1px solid #b9a184; margin-bottom: 10px;
  }}
  .ig-cat {{
    display: inline-block; font-size: 10px; font-weight: 700; padding: 2px 8px;
    border-radius: 999px; background: #9e3f1f; color: #fff; margin-bottom: 4px;
  }}
  .ig-news-item strong {{ display: block; font-size: 14px; line-height: 1.45; }}
  .ig-news-item small {{ font-size: 11px; color: #755b48; }}
  .prod-box {{
    background: #fff; border: 1px solid #b9a184; border-radius: 14px;
    padding: 16px; text-align: center;
  }}
  .prod-box img {{ width: 190px; height: 190px; object-fit: contain; }}
  .cite {{ font-size: 10px; color: #755b48; margin-top: 4px; }}
  .foot {{ font-size: 11px; opacity: 0.72; border-top: 1px solid rgba(150,124,94,0.35); padding-top: 10px; }}
</style>
</head>
<body>
  <h1>CHAI TIMES｜Instagram 投稿用 4:5 カルーセルカード</h1>
  <p class="hint">生成日時：{html.escape(now_str)} ／ 各カードをそのままスクリーンショットして Instagram に投稿できます。</p>
  <div class="grid">
    <div class="card card-dark" style="background: linear-gradient(180deg, rgba(28,16,10,0.28) 0%, rgba(28,16,10,0.88) 72%), url('../sns_photos/chai_selfie_01.jpg') center/cover no-repeat;">
      <div>
        <div class="eyebrow">CHAI TIMES / DAILY PICKUP</div>
        <div class="title" style="text-shadow:0 2px 12px rgba(0,0,0,0.5);">今日のチャイ<br>最新ニュース＆<br>全国のお店案内</div>
      </div>
      <div class="ig-news-item" style="background:rgba(28,16,10,0.78);border-color:rgba(216,155,72,0.5);color:#f7efe1;backdrop-filter:blur(6px);">
        <span class="ig-cat" style="background:#d89b48;color:#2b1d14;">TOP STORY</span>
        <strong>{html.escape(lead_clean_title)}</strong>
      </div>
      <div class="foot">CHAI TIMES（チャイタイムズ）｜画像：AIイメージ</div>
    </div>

    <div class="card">
      <div>
        <div class="eyebrow">LATEST NEWS</div>
        <div class="title" style="font-size:21px;">最新のチャイニュース3選</div>
        {top_rows_html}
      </div>
      <div class="foot">続きは CHAI TIMES サイト内でチェック</div>
    </div>

    <div class="card">
      <div>
        <div class="eyebrow">SHOP GUIDE / {html.escape(shop_pref)}</div>
        <div class="title" style="font-size:22px;">{html.escape(shop['name']['value'])}</div>
        <p class="sub">{html.escape(shop_ov)}</p>
        <p class="sub" style="font-size:12px;color:#5a4334;">住所：{html.escape(shop_pref + shop['address']['value'])}</p>
      </div>
      <div class="foot">全国{len(shops)}店舗のチャイ専門店ガイドに掲載中</div>
    </div>

    <div class="card">
      <div>
        <div class="eyebrow">PR / HOME CHAI PICK</div>
        <div class="title" style="font-size:19px;">{html.escape(aff.get('title', ''))}</div>
        <div class="prod-box">
          <img src="{html.escape(aff.get('img', ''))}" alt="" referrerpolicy="no-referrer">
          <div class="cite">{html.escape(aff.get('cite', ''))}</div>
        </div>
        <p class="sub" style="margin-top:10px;font-size:13px;">{html.escape(aff.get('desc', ''))}</p>
      </div>
      <div class="foot">Amazon・楽天リンクは CHAI TIMES サイト内へ</div>
    </div>
  </div>
</body>
</html>
"""
    html_path = SNS_DIR / "ig_cards.html"
    html_path.write_text(ig_html, encoding="utf-8")
    print(f"Generated SNS pack: {md_path} & {html_path}")
    return {"md": str(md_path), "html": str(html_path)}


if __name__ == "__main__":
    generate()
