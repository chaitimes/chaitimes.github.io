#!/usr/bin/env python3
"""
CHAI TIMES（チャイタイムズ）｜静的SEOページ自動生成エンジン (SSG)
shops.js / editorial.js / news.js および SEO特集コンテンツから、
検索エンジン＆AI検索に最適化された個別HTMLページ群を一括生成します。

生成されるディレクトリ:
  - shops/<id>.html      : 全国のチャイ専門店・カフェ個別ページ
  - area/<slug>.html     : 都道府県別まとめページ (+ area/index.html)
  - news/<id>.html       : ニュース個別アーカイブページ (+ news/index.html)
  - guides/<slug>.html   : 高検索ボリューム向けSEO特集ガイド (+ guides/index.html)
"""
from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qsl, quote, urlencode, urlparse, urlunparse

import fetch_news_rss

AMAZON_TAG = os.environ.get("AMAZON_TAG", "yangyang0217-22").strip()
RAKUTEN_ID = os.environ.get("RAKUTEN_ID", "58de3b3d.ee744f08.58de3b49.0e859933").strip()

GUIDE_AFF_MAP: Dict[str, List[str]] = {
    "masala-chai-recipe": ["assam_ctc", "spice_set"],
    "chai-spices": ["spice_set", "assam_ctc"],
    "ayurveda-chai-dosha": ["spice_set", "decaf_rooibos"],
    "commercial-chai-comparison": ["muji_chai", "prana_chai"],
    "caffeine-free-chai": ["decaf_rooibos", "wakocha_chai"],
    "chai-tea-bag-ranking": ["tullys_itoen", "assort_chai"],
    "milk-pan-pot-guide": ["milk_pan", "assam_ctc"],
    "chai-gift-guide": ["prana_chai", "assort_chai"],
    "iced-chai-recipe": ["chai_syrup", "assam_ctc"],
    "soy-oat-milk-chai": ["chai_syrup", "prana_chai"],
    "home-chai-cost": ["assam_ctc", "muji_chai"],
    "chai-latte-vs-masala-chai": ["spice_set", "muji_chai"],
    "spice-tea-benefits": ["decaf_rooibos", "spice_set"],
    "what-is-chai": ["assam_ctc", "assort_chai"],
    "tokyo-chai-guide": ["moksha_chai", "prana_chai"],
    "osaka-kyoto-chai-guide": ["prana_chai", "wakocha_chai"],
    "chai-syrup-guide": ["chai_syrup", "prana_chai"],
    "muji-kaldi-chai-guide": ["muji_chai", "assort_chai"],
    "sticky-chai-guide": ["prana_chai", "moksha_chai"],
    "chai-spice-starter-guide": ["spice_set", "milk_pan"],
}


def build_aff_url(raw_url: str, platform: str = "") -> str:
    if not raw_url:
        return ""
    is_amz = platform == "amazon" or "amazon.co.jp" in raw_url.lower()
    is_rak = platform == "rakuten" or "rakuten.co.jp" in raw_url.lower()
    if is_amz and AMAZON_TAG:
        parsed = urlparse(raw_url)
        qs = dict(parse_qsl(parsed.query, keep_blank_values=True))
        qs["tag"] = AMAZON_TAG
        return urlunparse(parsed._replace(query=urlencode(qs)))
    if is_rak and RAKUTEN_ID and "hb.afl.rakuten.co.jp" not in raw_url.lower():
        enc = quote(raw_url, safe="")
        return f"https://hb.afl.rakuten.co.jp/ichiba/{quote(RAKUTEN_ID, safe='')}/?pc={enc}&m={enc}"
    return raw_url


def render_aff_box(aff: Dict[str, Any]) -> str:
    if not isinstance(aff, dict) or not aff.get("title"):
        return ""
    aff_img = str(aff.get("img", "") or "")
    img_tag = f'<img src="{esc(aff_img)}" alt="{esc(aff.get("title"))}" loading="lazy">' if aff_img else ""
    desc = str(aff.get("desc", "") or "")
    desc_tag = f'<p style="font-size:13px;line-height:1.65;margin:4px 0 0;color:#463d35;">{esc(desc)}</p>' if desc else ""
    cite = str(aff.get("cite", "") or "")
    cite_tag = f'<div style="font-size:11px;color:#6c6258;margin-top:6px;">{esc(cite)}</div>' if cite else ""
    amz_url = build_aff_url(str(aff.get("amazon", "") or ""), "amazon")
    rak_url = build_aff_url(str(aff.get("rakuten", "") or ""), "rakuten")
    amz = (
        f'<a class="seo-btn seo-btn-primary" data-aff="amazon" href="{esc(amz_url)}" '
        f'target="_blank" rel="noopener noreferrer sponsored">Amazonで見る ↗</a>'
        if amz_url else ""
    )
    rak = (
        f'<a class="seo-btn seo-btn-outline" data-aff="rakuten" href="{esc(rak_url)}" '
        f'target="_blank" rel="noopener noreferrer sponsored">楽天で見る ↗</a>'
        if rak_url else ""
    )
    return (
        f'<div class="aff-box">{img_tag}'
        f'<div class="aff-box-body"><strong>{esc(aff.get("title"))}</strong>{desc_tag}'
        f'<div class="seo-actions">{amz}{rak}</div>{cite_tag}</div></div>'
    )


def render_aff_section(items: List[Dict[str, Any]], heading: str = "おうちで楽しめる関連チャイアイテム（PR）") -> str:
    boxes = "".join(render_aff_box(it) for it in items if isinstance(it, dict) and it.get("title"))
    if not boxes:
        return ""
    return f'<section class="seo-card"><h2>{esc(heading)}</h2>{boxes}</section>'

ROOT = Path(__file__).resolve().parent
SHOPS_JS = ROOT / "shops.js"
EDITORIAL_JS = ROOT / "editorial.js"
NEWS_JS = ROOT / "news.js"
JST = timezone(timedelta(hours=9))

PREF_SLUGS = {
    "東京都": "tokyo",
    "神奈川県": "kanagawa",
    "大阪府": "osaka",
    "京都府": "kyoto",
    "兵庫県": "hyogo",
    "愛知県": "aichi",
    "福岡県": "fukuoka",
    "北海道": "hokkaido",
    "宮城県": "miyagi",
    "広島県": "hiroshima",
    "沖縄県": "okinawa",
}

STATION_SLUGS = {
    "蔵前": "kuramae",
    "両国": "ryogoku",
    "中目黒": "nakameguro",
    "恵比寿": "ebisu",
    "下北沢": "shimokitazawa",
}


def load_shops() -> List[Dict[str, Any]]:
    raw = SHOPS_JS.read_text(encoding="utf-8")
    return fetch_news_rss.parse_js_array(raw)


def load_editorial() -> Dict[str, Dict[str, Any]]:
    if not EDITORIAL_JS.exists():
        return {}
    raw = EDITORIAL_JS.read_text(encoding="utf-8")
    # window.editorial = { ... }; をJSオブジェクトリテラルとして緩くJSON化、またはキー抽出
    m = re.search(r"window\.editorial\s*=\s*(\{.*\})\s*;?\s*$", raw, re.S)
    if not m:
        return {}
    body = m.group(1)
    # unquoted keys -> quoted keys (safe for this structured file)
    body_json = re.sub(r"(?m)^(\s*)([a-zA-Z0-9_]+)\s*:", r'\1"\2":', body)
    body_json = re.sub(r",(\s*[}\]])", r"\1", body_json)
    try:
        return json.loads(body_json)
    except Exception:
        return {}


def load_news() -> List[Dict[str, Any]]:
    raw = NEWS_JS.read_text(encoding="utf-8")
    return fetch_news_rss.parse_js_array(raw)


def val(field: Any) -> str:
    if isinstance(field, dict):
        return str(field.get("value", "") or "")
    return str(field or "")


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def sanitize_slug(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "-", str(s)).strip("-") or "item"


def page_css() -> str:
    return """
<style>
  .seo-wrap { max-width: 920px; margin: 0 auto; padding: 20px 18px 72px; }
  .breadcrumb { display: flex; flex-wrap: wrap; gap: 6px; font-size: 12px; color: #6c6258; margin-bottom: 18px; }
  .breadcrumb a { color: #8c4a27; text-decoration: none; }
  .breadcrumb a:hover { text-decoration: underline; }
  .seo-hero { background: #fffcf7; border: 1px solid #e6dccf; border-radius: 16px; padding: 24px 22px; margin-bottom: 24px; }
  .seo-eyebrow { font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: #8c4a27; font-weight: 700; margin: 0 0 8px; }
  .seo-h1 { font-family: 'Shippori Mincho', serif; font-size: clamp(22px, 4vw, 32px); line-height: 1.38; margin: 0 0 12px; color: #221c16; }
  .seo-lead { font-size: 15px; line-height: 1.8; color: #463d35; margin: 0; }
  .seo-meta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 14px; font-size: 12px; color: #6c6258; }
  .seo-pill { display: inline-block; background: #f3ece1; color: #5b3b24; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; text-decoration: none; }
  .seo-card { background: #fff; border: 1px solid #e6dccf; border-radius: 14px; padding: 20px; margin-bottom: 18px; }
  .seo-card h2 { font-family: 'Shippori Mincho', serif; font-size: 20px; margin: 0 0 12px; color: #221c16; border-left: 4px solid #8c4a27; padding-left: 10px; }
  .seo-card h3 { font-size: 16px; margin: 18px 0 8px; color: #3a2a1e; }
  .seo-card p { font-size: 15px; line-height: 1.85; color: #332c26; margin: 0 0 12px; }
  .seo-card ul, .seo-card ol { padding-left: 20px; margin: 8px 0 14px; line-height: 1.8; color: #332c26; }
  .seo-table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 14px; }
  .seo-table th, .seo-table td { border-bottom: 1px solid #eee5d8; padding: 10px 8px; text-align: left; vertical-align: top; }
  .seo-table th { width: 28%; color: #6c6258; font-weight: 600; }
  .seo-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; margin-top: 12px; }
  .seo-mini-card { display: block; background: #fffcf7; border: 1px solid #e6dccf; border-radius: 12px; padding: 14px 16px; text-decoration: none; color: inherit; transition: transform .15s ease, border-color .15s ease; }
  .seo-mini-card:hover { transform: translateY(-2px); border-color: #8c4a27; }
  .seo-mini-card strong { display: block; font-size: 15px; color: #221c16; margin-bottom: 4px; }
  .seo-mini-card span { font-size: 12px; color: #6c6258; line-height: 1.5; display: block; }
  .seo-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
  .seo-btn { display: inline-flex; align-items: center; gap: 6px; padding: 10px 16px; border-radius: 999px; font-size: 13px; font-weight: 700; text-decoration: none; }
  .seo-btn-primary { background: #8c4a27; color: #fff; }
  .seo-btn-outline { background: #fff; color: #8c4a27; border: 1px solid #8c4a27; }
  .seo-cluster { background: #f8f3eb; border-radius: 14px; padding: 18px; margin-top: 26px; }
  .seo-cluster h2 { font-size: 16px; margin: 0 0 10px; color: #221c16; }
  .seo-cluster-links { display: flex; flex-wrap: wrap; gap: 8px; }
  .seo-cluster-links a { background: #fff; border: 1px solid #e0d4c3; border-radius: 999px; padding: 6px 12px; font-size: 12px; color: #463d35; text-decoration: none; }
  .seo-cluster-links a:hover { border-color: #8c4a27; color: #8c4a27; }
  .aff-box { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; background: #fff9f0; border: 1px solid #ead8bf; border-radius: 12px; padding: 14px; margin-top: 14px; }
  .aff-box img { width: 84px; height: 84px; object-fit: contain; background: #fff; border-radius: 8px; padding: 4px; }
  .aff-box-body { flex: 1; min-width: 200px; }
</style>
"""


GUIDES: List[Dict[str, Any]] = [
    {
        "slug": "masala-chai-recipe",
        "title": "本格マサラチャイの作り方｜失敗しない黄金比と4ステップ手順",
        "short_title": "本格マサラチャイの作り方・黄金比",
        "description": "おうちで濃厚な本格マサラチャイを作る黄金比（水100ml：牛乳150ml・アッサムCTC茶葉5g）と4ステップ手順、薄くなる・香りが立たない原因と解決法を解説。",
        "eyebrow": "HOW TO MAKE CHAI",
        "lead": "専門店のようなコクとスパイス香る一杯を自宅で再現する基本の黄金比と手順です。ポイントは『アッサムCTC茶葉』と『水からスパイスを煮出す順番』にあります。",
        "sections": [
            {
                "h2": "1. マグカップ1杯分（約220ml）の黄金比",
                "paragraphs": [
                    "水100ml（40%）に対して牛乳150ml（60%）が、茶葉の渋み・スパイスの香り・ミルクのコクが最もバランスよくまとまる基本比率です。",
                    "茶葉は丸い粒状で濃く抽出できる『アッサムCTC』を小さじ2（約5g）、甘みはコクのあるきび砂糖を小さじ2用意します。"
                ],
                "list": [
                    "水：100ml",
                    "牛乳：150ml（濃厚にしたい場合は成分無調整牛乳）",
                    "茶葉：アッサムCTC 小さじ2（約5g）",
                    "きび砂糖：小さじ2（お好みで調整）",
                    "ホールスパイス：カルダモン2粒・シナモン1/2本・クローブ2粒・生姜スライス2枚"
                ]
            },
            {
                "h2": "2. 失敗しない4ステップ手順（所要時間：約6分）",
                "paragraphs": [
                    "カルダモンは必ず鞘を割り、中の黒い種を軽く潰してから使います。ホールスパイスの香りは水溶性・脂溶性の成分があるため、最初に水からしっかり煮出すのが鉄則です。"
                ],
                "ordered": [
                    "【スパイスを煮出す（2分）】小鍋に水100mlと潰したスパイスを入れ、中火で沸騰させて弱火で2分煮出します。",
                    "【茶葉を濃く抽出（1〜2分）】アッサムCTC茶葉を加え、弱中火で赤褐色になるまでしっかり煮出します。",
                    "【牛乳と砂糖を加える（1分）】牛乳と砂糖を加え、鍋のフチがふつふつと湧く直前で弱火にし、吹きこぼれないよう1分温めます。",
                    "【高い位置から濾して注ぐ】茶こしで濾しながら、少し高めの位置からカップへ注ぐと空気を含んでまろやかな口当たりになります。"
                ]
            },
            {
                "h2": "3. よくある失敗と解決法",
                "paragraphs": [
                    "『チャイが水っぽく薄い』原因の多くは、ミルクを先に入れてしまっているか、リーフティー（ダージリン等）を使っていることです。必ず水から茶葉を煮出し、CTC製法のアッサムを選びましょう。",
                    "『スパイスが香らない』場合は、パウダースパイスではなくホールスパイスを使い、加熱直前に潰すだけで香りが劇的に変わります。"
                ]
            }
        ],
        "faq": [
            ("チャイに最適な茶葉の種類は？", "丸い粒状に加工されたアッサムCTCが定番です。短時間で濃いコクと美しい赤褐色が出ます。"),
            ("牛乳の代わりに豆乳やオーツミルクは使えますか？", "使えます。ただし豆乳は強火で沸騰させると分離しやすいため、加えた後は沸騰直前で火を止めるのがコツです。")
        ]
    },
    {
        "slug": "chai-spices",
        "title": "チャイの6大スパイス図鑑｜特徴・香りとアーユルヴェーダの知恵",
        "short_title": "チャイの6大スパイス図鑑",
        "description": "カルダモン・シナモン・ジンジャー・クローブ・ブラックペッパー・スターアニスの特徴と香りの役割、アーユルヴェーダ（3ドーシャ）視点での選び方を解説。",
        "eyebrow": "SPICE & AYURVEDA",
        "lead": "マサラチャイの魅力は、複数のスパイスが織りなす立体的な香りにあります。基本の6大スパイスの役割と、体調や気分に合わせたブレンドの考え方を整理しました。",
        "sections": [
            {
                "h2": "1. チャイを支える基本の6大スパイス",
                "paragraphs": [
                    "伝統的なマサラチャイでは、清涼感のあるトップノートから温かみのあるベースノートまで、役割の異なるスパイスを組み合わせます。"
                ],
                "list": [
                    "カルダモン（スパイスの女王）：爽やかで気品のある柑橘系の香り。チャイの華やかさの主役。",
                    "シナモン（カシア／セイロン）：甘くウッディな香り。ミルクと砂糖との相性が抜群で全体をまとめる。",
                    "ジンジャー（生姜）：キレのある辛味と温感。生生姜はフレッシュに、乾燥生姜は深いコクを出す。",
                    "クローブ（丁子）：甘く濃厚で少しスモーキーな芳香。1〜2粒入れるだけで専門店らしい奥行きが出る。",
                    "ブラックペッパー（黒胡椒）：ピリッとした刺激で甘さを引き締め、後味をスッキリさせる名脇役。",
                    "スターアニス（八角）：甘草に似た甘いエキゾチックな香り。少量で個性的な余韻を生む。"
                ]
            },
            {
                "h2": "2. アーユルヴェーダの3ドーシャ早見ガイド",
                "paragraphs": [
                    "インドの伝統医学アーユルヴェーダでは、消化の火（アグニ）や心身のバランス（ヴァータ・ピッタ・カパ）を意識してスパイスを選びます。"
                ],
                "list": [
                    "冷え・ソワソワ・乾きを感じるとき（ヴァータ向け）：シナモン＋生姜＋カルダモンを温かいミルクで。",
                    "頭がヒートアップ・イライラするとき（ピッタ向け）：清涼感のあるカルダモン多め＋フェンネル、辛味スパイスは控えめに。",
                    "重だるい・眠気・停滞感があるとき（カパ向け）：ジンジャー＋ブラックペッパー＋クローブでキリッと刺激を。"
                ]
            }
        ],
        "faq": [
            ("最低限そろえるべきスパイスは何種類？", "まずは『カルダモン・シナモン・生姜』の3つがあれば本格的なマサラチャイになります。そこにクローブを足すと一気に深みが増します。"),
            ("ホールとパウダーはどちらが良いですか？", "香りの立ち方はホールスパイスが圧倒的です。手軽さを重視する場合は仕上げにパウダーを振る方法もあります。")
        ]
    },
    {
        "slug": "commercial-chai-comparison",
        "title": "市販・おうちチャイ徹底比較｜無印良品・カルディ・日東紅茶・専門店通販の選び方",
        "short_title": "市販・おうちチャイ比較ガイド",
        "description": "無印良品・カルディ・日東紅茶のインスタント粉末から、濃縮チャイベース、ティーバッグ、専門店のお取り寄せキットまでタイプ別の選び方を整理。",
        "eyebrow": "COMMERCIAL CHAI GUIDE",
        "lead": "おうちでチャイを楽しむ方法は『粉末インスタント』『濃縮リキッド（チャイベース）』『ティーバッグ』『本格スパイスキット』の4タイプに分かれます。用途別の特徴を比較します。",
        "sections": [
            {
                "h2": "1. 4タイプ別・市販チャイの特徴比較",
                "paragraphs": [
                    "平日のデスクワーク中に1分で飲みたいのか、休日に小鍋で本格的に煮出したいのかで最適な商品は変わります。"
                ],
                "list": [
                    "【粉末・スティックタイプ】お湯や牛乳を注ぐだけ。無印良品の「素材を生かした インスタント マサラチャイ」や日東紅茶「ロイヤルミルクティー／チャイ」など手軽さNo.1。",
                    "【濃縮リキッド・チャイベース】牛乳や豆乳で3〜4倍に割るだけでアイスもホットも即完成。カルディの「オリジナル チャイベース」や専門店の濃縮シロップが人気。",
                    "【スパイス入りティーバッグ】お湯とミルクを電子レンジや小鍋で温めて抽出。ゴミ処理が楽で甘さを自分で調整できるのが強み。",
                    "【専門店のお取り寄せキット】COBACHI CHAI、モクシャチャイ、CHAI YOGA、Single Oなど、プロが配合した茶葉＆ホールスパイスで店の味を再現。"
                ]
            },
            {
                "h2": "2. 失敗しない市販チャイ選びの3基準",
                "paragraphs": [
                    "甘すぎる市販品を避けたい場合は『無糖のチャイベース』か『スパイス入りティーバッグ』を選び、後からきび砂糖やハチミツで調整するのがおすすめです。",
                    "アイスチャイをよく飲む方は、溶け残りのないリキッド（濃縮タイプ）を常備すると夏場も快適です。"
                ]
            }
        ],
        "faq": [
            ("無糖で楽しめる市販のチャイはありますか？", "濃縮リキッドの無糖タイプや、砂糖不使用のスパイスチャイティーバッグを選べば、糖質を抑えつつ濃厚なスパイス感を楽しめます。"),
            ("市販チャイをさらに美味しくするアレンジは？", "仕上げにすりおろし生姜を少し加えるか、カルダモンパウダー・シナモンパウダーをひと振りするだけで専門店風の香りになります。")
        ]
    },
    {
        "slug": "caffeine-free-chai",
        "title": "カフェインレス・ノンカフェインチャイの選び方｜夜や妊娠中でも楽しめる一杯",
        "short_title": "カフェインレス・ノンカフェインチャイ",
        "description": "寝る前のリラックスタイムやカフェインを控えたい方におすすめの、ルイボスチャイ・デカフェ紅茶チャイ・ハーブ＆和漢チャイの選び方と作り方。",
        "eyebrow": "CAFFEINE-FREE CHAI",
        "lead": "通常のマサラチャイはアッサム紅茶を使うためカフェインを含みますが、ベース茶葉を替えるだけで夜でも安心して飲める香り豊かなノンカフェインチャイが作れます。",
        "sections": [
            {
                "h2": "1. ノンカフェイン／デカフェチャイの3つの選択肢",
                "paragraphs": [
                    "紅茶の代わりに使うベース素材によって、味わいの方向性が異なります。"
                ],
                "list": [
                    "【ルイボスティーベース】最も定番のノンカフェインチャイ。クセが少なくスパイスとミルクに自然になじみ、美しい赤褐色が出ます。",
                    "【デカフェ（カフェインレス）アッサム】紅茶本来のコクと渋みを残したい方に最適。無印良品や専門店でもデカフェ仕様の茶葉が展開されています。",
                    "【ハーブ・スパイスのみのゴールデンミルク／和漢チャイ】茶葉を一切使わず、ターメリック・生姜・カルダモン・シナモン・陳皮などをミルクで煮出すスタイル。"
                ]
            },
            {
                "h2": "2. 夜のリラックスタイム向けレシピのコツ",
                "paragraphs": [
                    "お休み前に飲む場合は、刺激の強いブラックペッパーを控えめにし、甘い香りのシナモン・カルダモンを中心にすると穏やかな味わいになります。"
                ]
            }
        ],
        "faq": [
            ("チャイのスパイス自体にカフェインはありますか？", "カルダモン、シナモン、生姜、クローブなどのスパイス自体にはカフェインは含まれません。カフェインの由来はベースとなる茶葉（紅茶・緑茶・ほうじ茶等）です。"),
            ("東京でノンカフェインのチャイが飲めるお店は？", "和漢チャイやハーブチャイ、デカフェオプションを用意する専門店が増えています。来店前に各店の公式メニューでデカフェ・ルイボス対応を確認するのが確実です。")
        ]
    },
    {
        "slug": "tokyo-chai-guide",
        "title": "東京のチャイ専門店エリア別ガイド｜蔵前・中目黒・下北沢・恵比寿・両国",
        "short_title": "東京のチャイ専門店エリア別ガイド",
        "description": "東京で本格チャイが飲める専門店をエリア別に徹底整理。蔵前・両国・中目黒・恵比寿・下北沢など、街歩きと合わせて巡りたい人気店まとめ。",
        "eyebrow": "TOKYO CHAI GUIDE",
        "lead": "東京ではここ数年、シングルオリジン茶葉や和漢スパイス、クラフトチャイソーダを提供する個性豊かなチャイ専門店が急増しています。主要エリアごとの特徴をまとめました。",
        "sections": [
            {
                "h2": "1. 蔵前・両国エリア（東京チャイの聖地）",
                "paragraphs": [
                    "ロースタリーやクラフトショップが集まる蔵前〜両国エリアは、チャイ専門店の激戦区です。繊維街の名残を感じさせる『COBACHI CHAI（蔵前）』、自家製スパイスチャイの『myChai（両国）』、チャイキットも人気の『Single O（両国）』など徒歩圏内でハシゴも楽しめます。"
                ]
            },
            {
                "h2": "2. 中目黒・恵比寿・代々木エリア",
                "paragraphs": [
                    "中目黒にはインド産スパイスにこだわる『モクシャチャイ』やネパール茶の『CHIYABA』があり、恵比寿にはチャイ＆ティー専門店の『uRn.chAi&TeA』、代々木上原には和風チャイの『小楽園』など洗練された店舗が揃います。"
                ]
            },
            {
                "h2": "3. 下北沢・高円寺エリア",
                "paragraphs": [
                    "カルチャーの発信地である下北沢・高円寺には、朝から楽しめる『チャイピオ（下北沢）』、ジャパニーズチャイ＆バーの『OCHER（下北沢）』、ディープな魅力の『チャイ専門店 ジュレー（高円寺）』など個性派スタンドが点在します。"
                ]
            }
        ],
        "faq": [
            ("東京でチャイ専門店を巡るならどの駅がおすすめ？", "1日で複数店を巡るなら『蔵前・両国エリア』または『中目黒・恵比寿エリア』が徒歩や電車1〜2駅で移動しやすくおすすめです。"),
            ("アイスチャイやチャイソーダが飲める店は？", "モクシャチャイのクラフトチャイソーダや、各店の夏季・通年アイスチャイなどがあります。詳細は各店舗ページをご確認ください。")
        ]
    },
    {
        "slug": "what-is-chai",
        "title": "チャイとは？紅茶・ミルクティーとの違い・歴史とスパイスの魅力を解説",
        "short_title": "チャイとは？歴史と紅茶との違い",
        "description": "『チャイ』の語源や本来の意味、一般的なロイヤルミルクティーとの作り方の違い、スパイス入りマサラチャイが日本で愛される理由をわかりやすく解説。",
        "eyebrow": "CHAI BASICS",
        "lead": "カフェの定番メニューとなった『チャイ』。そもそも語源は何なのか、普通のミルクティーと何が違うのか、基礎知識をコンパクトにまとめました。",
        "sections": [
            {
                "h2": "1. 「チャイ」の語源と本来の意味",
                "paragraphs": [
                    "ヒンディー語やロシア語、トルコ語などで『チャイ（Chai）』は本来「お茶」全般を指す言葉です。",
                    "日本で一般的にチャイと言う場合、インド式に紅茶をミルクと砂糖で煮出し、カルダモンやシナモンなどのスパイスを加えた『マサラチャイ（Masala Chai＝スパイス入りのお茶）』を指すことがほとんどです。"
                ]
            },
            {
                "h2": "2. ロイヤルミルクティーとチャイの違い",
                "paragraphs": [
                    "どちらも茶葉をミルクで煮出す点では共通していますが、決定的な違いは『スパイスの有無』と『茶葉の選び方』にあります。",
                    "ロイヤルミルクティーは紅茶の繊細な香りを楽しむためスパイスを入れないのが一般的ですが、マサラチャイはホールスパイスと濃く出るアッサムCTC茶葉を合わせ、甘みもしっかりつけて力強い味わいに仕上げます。"
                ]
            }
        ],
        "faq": [
            ("チャイは毎日飲んでも大丈夫ですか？", "適量の紅茶とスパイスであれば日常の嗜好品として楽しめます。ただしカフェインや糖分が含まれるため、夜や量を多く飲む場合はノンカフェインベースや無糖アレンジがおすすめです。"),
            ("チャイ発祥の地はどこですか？", "お茶を煮出す文化はインドで古くからありましたが、現在のような紅茶＋ミルク＋砂糖＋スパイスのマサラチャイが庶民に広がったのは、20世紀初頭にインド紅茶協会が普及キャンペーンを行ってからとされています。")
        ]
    },
    {
        "slug": "iced-chai-recipe",
        "title": "アイスチャイ・クラフトチャイソーダの作り方｜氷を入れても薄くならない黄金比",
        "short_title": "アイスチャイ・チャイソーダの作り方",
        "description": "夏やリフレッシュに最適な濃厚アイスチャイと、専門店で人気のクラフトチャイソーダ（スパイスシロップ）の作り方・黄金比を解説。",
        "eyebrow": "ICED CHAI RECIPE",
        "lead": "氷で薄まりやすいアイスチャイを専門店並みに濃厚に仕上げるコツは『茶葉1.5倍の濃縮抽出』と『急冷』にあります。炭酸で割るクラフトチャイソーダのレシピもまとめました。",
        "sections": [
            {
                "h2": "1. 氷を入れても薄くならない濃厚アイスチャイの黄金比",
                "paragraphs": [
                    "ホットと同じ濃さで作ると氷が溶けた瞬間に水っぽくなります。茶葉を1.5倍（約7〜8g）にし、水の量を80ml程度に絞って濃い原液を作るのがポイントです。"
                ],
                "list": [
                    "水：80ml（濃いめに煮出す用）",
                    "アッサムCTC茶葉：大さじ1（約7〜8g）",
                    "牛乳：120ml（仕上げに冷たいまま注ぐ、または少量温める）",
                    "きび砂糖またはガムシロップ：小さじ2〜3",
                    "スパイス：カルダモン2粒・シナモン1/2本・生姜スライス2枚・クローブ2粒"
                ]
            },
            {
                "h2": "2. クラフトチャイソーダの作り方",
                "paragraphs": [
                    "スパイス（カルダモン・シナモン・クローブ・生姜・黒胡椒）と少量の茶葉、きび砂糖を同量の水で10分ほど煮詰めて『チャイシロップ』を作り、氷を入れたグラスで強炭酸水（1:4）と割ると爽快なチャイソーダになります。"
                ]
            }
        ],
        "faq": [
            ("アイスチャイは牛乳も一緒に煮出した方がいいですか？", "茶葉とスパイスだけを水で濃く煮出して濾し、氷と冷たい牛乳を合わせたグラスへ注ぐ『急冷方式』の方が香りが飛びにくく、見た目もきれいな2層になります。"),
            ("作ったチャイシロップはどれくらい保存できますか？", "清潔な密閉瓶に入れて冷蔵保存すれば、一般的に数日〜1週間程度楽しめます。")
        ]
    },
    {
        "slug": "chai-tea-bag-ranking",
        "title": "ティーバッグで美味しいチャイの選び方｜お湯・電子レンジで手軽に作るコツ",
        "short_title": "ティーバッグチャイの選び方とコツ",
        "description": "小鍋を使わずにマグカップだけで本格チャイが楽しめる、スパイス入りティーバッグの選び方と電子レンジを使った濃厚抽出テクニックを解説。",
        "eyebrow": "TEA BAG CHAI",
        "lead": "毎日小鍋を洗うのは大変という方に最適なのがスパイス入りチャイティーバッグです。抽出が薄くなりがちなティーバッグを濃厚に仕上げるコツを整理しました。",
        "sections": [
            {
                "h2": "1. 失敗しないチャイティーバッグ選びの3ポイント",
                "paragraphs": [
                    "ティーバッグタイプは茶葉とスパイスが最初からブレンドされているため、原材料表示の確認が重要です。"
                ],
                "list": [
                    "香料だけでなく『カルダモン・シナモン・ジンジャー・クローブ』等のスパイス実物が配合されているか",
                    "ミルクに負けない『アッサム』や『CTC茶葉』がベースになっているか",
                    "無糖タイプか加糖タイプか（甘さを自分で調整したい場合は無糖がおすすめ）"
                ]
            },
            {
                "h2": "2. 電子レンジで濃厚に出すマグカップ抽出法",
                "paragraphs": [
                    "お湯を注ぐだけではスパイスが十分に開きません。少量のお湯（60ml）でティーバッグを2分蒸らした後、牛乳140mlを加えて電子レンジ（600Wで1分〜1分20秒）で温めると、煮出しに近いコクが出ます。"
                ]
            }
        ],
        "faq": [
            ("ティーバッグ1個で何mlまで美味しく作れますか？", "日本の一般的なティーバッグ（2〜2.5g）は150〜180ml前後が濃さの限界です。大きめのマグカップで作る場合は2バッグ使うと専門店風の濃厚さになります。"),
            ("無糖のチャイティーバッグはコンビニやスーパーでも買えますか？", "カルディや成城石井、無印良品、輸入食品店（ヨギティー、トワイニング、Pukka等）やAmazon・楽天で幅広く入手可能です。")
        ]
    },
    {
        "slug": "soy-oat-milk-chai",
        "title": "豆乳・オーツミルクで作るヴィーガンチャイのコツ｜分離しない温度管理",
        "short_title": "豆乳・オーツミルクチャイの作り方",
        "description": "牛乳を使わずに濃厚で美味しいソイチャイ・オーツミルクチャイを作るポイント。豆乳が分離・凝固する原因と、相性の良い植物性ミルクの選び方を解説。",
        "eyebrow": "PLANT-BASED CHAI",
        "lead": "乳製品を控えたい方やヴィーガンの方に人気のソイチャイ・オーツミルクチャイ。牛乳と同じ感覚で沸騰させると分離しやすいため、加熱タイミングを変えるのがコツです。",
        "sections": [
            {
                "h2": "1. 植物性ミルクごとの味わいの違い",
                "paragraphs": [
                    "選ぶ植物性ミルクによってチャイの印象は大きく変わります。"
                ],
                "list": [
                    "【オーツミルク】穀物由来の自然な甘みとクリーミーさがあり、スパイスやアッサム茶葉との相性が抜群（カフェ採用率が高い）。",
                    "【無調整豆乳】あっさりしつつ大豆のコクがあり、きび砂糖や黒糖と合わせると和風チャイのような優しい味わい。",
                    "【アーモンドミルク】香ばしいナッツ風味がシナモン・カルダモンと調和し、後味が軽い。"
                ]
            },
            {
                "h2": "2. 豆乳チャイを分離させない唯一のポイント",
                "paragraphs": [
                    "豆乳のタンパク質は70〜80℃以上で急激に加熱・沸騰させると固まり（おぼろ豆腐状になり）ます。茶葉とスパイスを水でしっかり煮出して火を弱めた後、最後に豆乳を加えて『沸騰直前（フチが軽く揺れる程度）』で火を止めることでなめらかに仕上がります。"
                ]
            }
        ],
        "faq": [
            ("チャイに一番おすすめの植物性ミルクはどれですか？", "コクと甘みのバランスを重視するならバリスタ仕様のオーツミルク、ヘルシーさと入手しやすさを重視するなら成分無調整豆乳が定番です。"),
            ("豆乳と蜂蜜やメープルシロップは合いますか？", "よく合います。植物性ミルクを使う場合はきび砂糖のほか、メープルシロップやアガベシロップも自然な甘みになります。")
        ]
    },
    {
        "slug": "chai-latte-vs-masala-chai",
        "title": "チャイラテとマサラチャイの違い｜スタバ・タリーズ等のカスタム選びも整理",
        "short_title": "チャイラテとマサラチャイの違い",
        "description": "カフェのメニューにある「チャイティーラテ」と「マサラチャイ」は別の飲み物？製法・甘さ・スパイスの違いと、大手カフェでの楽しみ方をわかりやすく整理。",
        "eyebrow": "CHAI LATTE VS MASALA CHAI",
        "lead": "スターバックスやタリーズで親しまれている『チャイティーラテ』と、インド料理店や専門店の『マサラチャイ』。同じチャイでも製法と味わいの方向性に明確な違いがあります。",
        "sections": [
            {
                "h2": "1. 製法と味わいの決定的な違い",
                "paragraphs": [
                    "マサラチャイは鍋で茶葉・ホールスパイス・水・牛乳を直接煮出して作る伝統的な一杯です。",
                    "一方、一般的なカフェのチャイ（ティー）ラテは、スパイスと紅茶の濃縮シロップ（チャイベース）にスチームミルクを注いで作るスタイルが多く、フォームミルクのふわふわ感とシロップ由来の安定した甘さが特徴です。"
                ]
            },
            {
                "h2": "2. 大手カフェでスパイス感・濃厚さを引き出す注文アイデア",
                "paragraphs": [
                    "カフェのチャイラテをより本格派に近づけたい場合は、シロップ少なめ（甘さ控えめ）＋オールミルク（お湯を使わず全量ミルク）や、無料コンディメントのシナモンパウダーを追加する方法が広く知られています。"
                ]
            }
        ],
        "faq": [
            ("チャイラテはインドのチャイと同じ意味ですか？", "欧米から逆輸入された『チャイ（紅茶）＋ラテ（ミルク）』という造語表現が定着したもので、基本は同じスパイスミルクティー系ドリンクですが、シロップベースで作られる点が異なります。"),
            ("甘くないチャイラテが飲みたいときはどうすればいいですか？", "シロップが元々加糖されている店舗が多いため、無糖でスパイスを楽しみたい場合は、無糖チャイベースを扱うチャイ専門店を選ぶのが確実です。")
        ]
    },
    {
        "slug": "spice-tea-benefits",
        "title": "チャイとスパイスの健康・温活の知恵｜取り入れ方と飲み過ぎの注意点",
        "short_title": "チャイの温活とスパイス・飲み過ぎ注意",
        "description": "チャイに含まれる生姜・シナモン・カルダモンの伝統的な活用法（温活・気分転換）と、カフェインや糖分の摂りすぎを防ぐ日常の飲み方ポイントを整理。",
        "eyebrow": "CHAI & WELLNESS",
        "lead": "寒い季節の温活やデスクワークの気分転換として選ばれることが多いチャイ。スパイスと紅茶がもたらす心地よさと、毎日楽しむ上で気をつけたいポイントを整理しました。",
        "sections": [
            {
                "h2": "1. チャイが温活・リフレッシュに選ばれる理由",
                "paragraphs": [
                    "温かいミルクと紅茶に加え、生姜やシナモン、ブラックペッパーなどのスパイスを組み合わせることで、身体を内側から温めたいときや、単調な作業の合間に香りで気分を切り替えたいときに重宝されます。",
                    "カルダモンの爽やかな芳香は食後の口直しとしてもインド等で古くから親しまれています。"
                ]
            },
            {
                "h2": "2. 毎日楽しむための注意点（カフェイン・糖分）",
                "paragraphs": [
                    "市販の粉末チャイやカフェのチャイラテは砂糖が多く含まれている場合があり、またアッサム紅茶にはカフェインが含まれます。",
                    "1日に何杯も飲む場合や就寝前は、無糖タイプを選んで甘みを調整したり、ルイボスやデカフェ茶葉に切り替えると無理なく続けられます。"
                ]
            }
        ],
        "faq": [
            ("チャイは夜寝る前に飲んでも大丈夫ですか？", "通常の紅茶ベースにはカフェインが含まれるため、夜に飲む場合はノンカフェインのルイボスチャイやデカフェ仕様が安心です。"),
            ("チャイ1杯のカロリーはどれくらいですか？", "牛乳150ml＋砂糖小さじ2で作る一般的なホットチャイ（約220ml）はおおよそ120〜140kcal前後が目安です（使用するミルクや砂糖の量で変動します）。")
        ]
    },
    {
        "slug": "chai-gift-guide",
        "title": "チャイ好きに喜ばれるギフト・お取り寄せセットの選び方｜相手別おすすめ",
        "short_title": "チャイギフト・お取り寄せの選び方",
        "description": "誕生日や内祝い、手土産に人気のチャイギフト。濃縮シロップ、ティーバッグ、本格スパイス＆茶葉キットなど相手のライフスタイルに合わせた選び方を解説。",
        "eyebrow": "CHAI GIFT GUIDE",
        "lead": "コーヒーや紅茶に比べて少し特別感があり、男女問わず贈りやすいのがチャイのギフトです。贈る相手の手間に合わせた3つのタイプ別の選び方をまとめました。",
        "sections": [
            {
                "h2": "1. 相手のライフスタイル別・3つのギフトタイプ",
                "paragraphs": [
                    "『美味しいけれど作るのが大変』にならないよう、相手の暮らし方に合わせて選ぶのが喜ばれるコツです。"
                ],
                "list": [
                    "【忙しい方・子育て中の方へ】牛乳で割るだけの『濃縮チャイベース（瓶入りシロップ）』。1分でアイスもホットも作れて失敗なし。",
                    "【オフィスや手軽さ重視の方へ】個包装の『スパイスチャイ・ティーバッグ缶・アソートセット』。賞味期限が長く持ち運びもしやすい。",
                    "【料理・カフェ好きの方へ】専門店の『ホールスパイス＋アッサムCTC茶葉のスターターキット』。休日にお鍋で煮出す体験ごと贈れる。"
                ]
            },
            {
                "h2": "2. 公式オンラインストアで買える東京の専門店",
                "paragraphs": [
                    "蔵前のCOBACHI CHAI、両国のSingle O、中目黒のモクシャチャイやCHIYABA、恵比寿のuRn.chAi&TeA、代々木上原の小楽園などは公式オンラインストアを展開しており、店舗品質の茶葉やシロップをお取り寄せできます。"
                ]
            }
        ],
        "faq": [
            ("チャイのギフトの相場はどれくらいですか？", "プチギフトなら1,000〜1,500円前後、瓶入りシロップや専門店のギフトボックスは2,500〜4,500円前後が一般的です。"),
            ("夏に贈るならどのタイプが良いですか？", "炭酸水や冷たい牛乳で割れる濃縮チャイベース（シロップタイプ）は夏場のアイスチャイ・チャイソーダにすぐ使えるため人気です。")
        ]
    },
    {
        "slug": "osaka-kyoto-chai-guide",
        "title": "大阪・京都のチャイ専門店＆スパイスカフェガイド｜関西で巡る本格の一杯",
        "short_title": "大阪・京都のチャイ専門店ガイド",
        "description": "大阪（北加賀屋・本町）や京都（下京区・河原町エリア）で本格マサラチャイや和紅茶チャイが楽しめる専門店・スパイスカフェをまとめました。",
        "eyebrow": "KANSAI CHAI GUIDE",
        "lead": "東京だけでなく、大阪や京都でも独自のスパイス配合や町家・長屋空間を活かした個性豊かなチャイ専門店が広がっています。関西エリアの注目店を整理しました。",
        "sections": [
            {
                "h2": "1. 大阪エリアのチャイ専門店",
                "paragraphs": [
                    "大阪では、住之江区・北加賀屋の長屋リノベーション空間でチャイ製造工房兼カフェを展開する『talk with _』や、中央区・本町エリアでピスタチオチャイやチャイアフォガート等を提供する『AKASH』など、専門店ならではのアレンジが楽しめます。"
                ]
            },
            {
                "h2": "2. 京都エリアのチャイ専門店",
                "paragraphs": [
                    "京都・下京区エリアには、高瀬川沿いの町家で和紅茶チャイやほうじ茶チャイを提供する『みこう』や、カルダモン・ジンジャーなど7種類のチャイを展開するスパイスカフェ『Kiranah』など、京都らしいロケーションとスパイスを掛け合わせたお店があります。"
                ]
            }
        ],
        "faq": [
            ("関西のチャイ専門店の最新営業時間はどこで確認できますか？", "間借りや不定休の店舗もあるため、各店の店舗詳細ページに掲載している公式SNS・公式サイトで来店当日の営業情報をご確認いただくのが確実です。"),
            ("お取り寄せに対応している関西のお店はありますか？", "シロップや茶葉のオンライン販売を行っている店舗もあります。各店舗ページの『公式通販』欄をご確認ください。")
        ]
    },
    {
        "slug": "milk-pan-pot-guide",
        "title": "おうちチャイに必要な道具｜ミルクパン・茶こし・スパイスミルの選び方",
        "short_title": "チャイ作りの道具・ミルクパン選び",
        "description": "おうちチャイが劇的に美味しく・洗いやすくなる片手ミルクパン、細かい茶こし（ストレーナー）、スパイスを潰すすり鉢の選び方を解説。",
        "eyebrow": "CHAI TOOLS",
        "lead": "専用の高価な道具は不要ですが、注ぎ口付きのミルクパンと目の細かい茶こしを1つ用意するだけで、おうちチャイの吹きこぼれや洗い物のストレスが大きく減ります。",
        "sections": [
            {
                "h2": "1. 最初に揃えたい基本の3アイテム",
                "paragraphs": [
                    "1〜2杯分のチャイを毎日作るなら、大きすぎない12〜14cmの小鍋が最も扱いやすいサイズです。"
                ],
                "list": [
                    "【ミルクパン（直径12〜14cm・注ぎ口付き）】底が浅すぎず、牛乳の沸騰が見やすいステンレス製またはホーロー製が定番。両口注ぎ口があるとカップに注ぎやすい。",
                    "【目の細かい茶こし（二重網ストレーナー）】アッサムCTCの細かい茶葉や潰したカルダモンの種をしっかりキャッチし、舌触りをなめらかにする。",
                    "【小さなすり鉢・スパイス潰し用】カルダモンの鞘を割って種を軽く潰すのに便利。包丁の腹やコップの底でも代用可能。"
                ]
            },
            {
                "h2": "2. お手入れが楽になる小技",
                "paragraphs": [
                    "牛乳を煮出した鍋は、注いだ直後にすぐ水を入れて浸けておくだけで、鍋底のミルク膜がこびりつかず簡単に洗い流せます。"
                ]
            }
        ],
        "faq": [
            ("IHコンロでも使えるチャイ用ミルクパンは？", "ステンレス多層鋼やIH対応ホーロー製のミルクパン（14cm前後）ならIHでも問題なく使えます。極端に底径が小さい鍋はIHが反応しないことがあるため、底径12cm以上が安心です。"),
            ("テフロン（フッ素加工）の鍋でも作れますか？", "作れます。焦げ付きにくいメリットがありますが、空焚きや強火を避けると長持ちします。")
        ]
    },
    {
        "slug": "ayurveda-chai-dosha",
        "title": "アーユルヴェーダ体質別（ヴァータ・ピッタ・カパ）チャイ診断＆スパイス配合",
        "short_title": "アーユルヴェーダ体質別チャイ診断",
        "description": "インドの伝統医学アーユルヴェーダの3ドーシャ（ヴァータ・ピッタ・カパ）の考え方に基づき、その日の体調・気分に合わせたチャイのスパイス選びを整理。",
        "eyebrow": "AYURVEDA & CHAI",
        "lead": "同じマサラチャイでも、どのスパイスを主役にするかで飲み心地は変わります。アーユルヴェーダの『3つのエネルギー（ドーシャ）』をヒントにしたブレンドガイドです。",
        "sections": [
            {
                "h2": "1. 今日のコンディションで選ぶ3タイプ",
                "paragraphs": [
                    "生まれ持った体質だけでなく、季節やその日の気分によってもバランスは変化します。"
                ],
                "list": [
                    "【ヴァータ（風）が高まっているとき：冷え・乾燥・落ち着かない】→ シナモン＋生生姜＋カルダモンに、少し多めの温かいミルクときび砂糖でほっと落ち着く甘さに。",
                    "【ピッタ（火）が高まっているとき：イライラ・ほてり・食べ過ぎ】→ 清涼感のあるグリーンカルダモンを主役に、フェンネルをひとつまみ。黒胡椒や生姜は控えめに。",
                    "【カパ（水）が高まっているとき：重だるい・眠気・むくみ】→ ジンジャー＋ブラックペッパー＋クローブを効かせて、甘さは控えめ・牛乳も軽めに。"
                ]
            }
        ],
        "faq": [
            ("アーユルヴェーダの知識がなくてもアレンジできますか？", "はい。『温まりたい＝生姜・シナモン多め』『すっきりしたい＝カルダモン多め』『眠気覚まし＝黒胡椒少し』と覚えるだけで十分楽しめます。"),
            ("全てのタイプに合いやすいスパイスは？", "カルダモンは比較的バランスを取りやすい『スパイスの女王』として、どのブレンドにも合わせやすい定番スパイスです。")
        ]
    },
    {
        "slug": "home-chai-cost",
        "title": "おうちチャイは1杯いくら？カフェ・コンビニ・手作りチャイのコスパ比較",
        "short_title": "おうちチャイの1杯あたりコスパ比較",
        "description": "カフェで飲むチャイ（550〜750円）と、市販パウダー・濃縮ベース・本格手作りチャイの1杯あたりのコスト目安を比較整理しました。",
        "eyebrow": "CHAI COST COMPARISON",
        "lead": "専門店の味を楽しむ街歩きも魅力的ですが、毎日の習慣にするならコスト感も気になるところ。スタイル別の1杯あたり目安を比較しました。",
        "sections": [
            {
                "h2": "1. スタイル別・1杯あたりのコスト目安",
                "paragraphs": [
                    "（※使用する牛乳や商品の容量により変動する一般的な目安です）"
                ],
                "list": [
                    "【チャイ専門店・カフェ】：550円〜800円前後（空間・プロの一杯・アレンジを楽しむ贅沢）",
                    "【市販の濃縮チャイベース】：約120円〜200円前後（牛乳代込み・時短と美味しさの両立）",
                    "【市販のスティック粉末・ティーバッグ】：約60円〜130円前後（手軽さ重視のデイリー向け）",
                    "【茶葉＋ホールスパイス手作り】：約70円〜110円前後（アッサムCTC茶葉5g＋牛乳150ml＋スパイス・砂糖）"
                ]
            },
            {
                "h2": "2. コスパ最強は『アッサムCTC大袋＋ホールスパイス』",
                "paragraphs": [
                    "アッサムCTC茶葉（500g袋など）とホールスパイスをまとめて揃えると、1杯100円以下で専門店に近い濃厚なマサラチャイを毎日楽しめます。"
                ]
            }
        ],
        "faq": [
            ("最初に茶葉とスパイスを揃える初期費用はどれくらい？", "アッサムCTC茶葉（200〜500g）と基本スパイス3〜4種を揃えても、おおよそ2,000〜3,000円前後で数十杯分以上作れます。"),
            ("牛乳の消費が早いときの保存や工夫は？", "無調整豆乳やオーツミルクは常温長期保存できる紙パック製品が多く、まとめ買いしても管理しやすいメリットがあります。")
        ]
    },
    {
        "slug": "chai-syrup-guide",
        "title": "チャイシロップ（濃縮ベース）おすすめ比較｜牛乳で割るだけ30秒",
        "short_title": "チャイシロップ・濃縮ベース比較",
        "description": "牛乳やオーツミルクで割るだけで本格スパイスチャイが作れる濃縮チャイシロップの選び方を徹底解説。甘さ・無糖・スパイス感の違いとホット／アイス／炭酸割りの楽しみ方を整理。",
        "eyebrow": "CHAI SYRUP & BASE",
        "lead": "鍋で茶葉を煮出す時間がない平日や、アイスチャイ・チャイソーダを手軽に作りたいときに重宝するのが濃縮タイプのチャイシロップです。失敗しない選び方と使い分けをまとめました。",
        "sections": [
            {
                "h2": "1. チャイシロップを選ぶ3つのチェックポイント",
                "paragraphs": [
                    "シロップ・濃縮ベースは製品によって甘みの強さやスパイスの効き方が大きく異なります。購入前に原材料表示と希釈倍率を確認すると、好みの味に近づけやすくなります。"
                ],
                "list": [
                    "甘さの調整しやすさ：無糖・微糖タイプは甘みを自分で足せるため、豆乳やオーツミルクとも相性が良い",
                    "スパイスの構成：生姜・カルダモン・シナモン・クローブなど、ホールや抽出エキスが使われているか",
                    "希釈倍率（コスト）：『原液1：ミルク3〜4』など、1本あたり何杯分作れるかを比較する"
                ]
            },
            {
                "h2": "2. ホット・アイス・チャイソーダの基本比率",
                "paragraphs": [
                    "標準的な濃縮シロップは、冷たいミルクにもダマにならず混ざるため、季節を問わず使いやすいのが利点です。"
                ],
                "list": [
                    "ホットチャイ：シロップ大さじ1〜2＋温めた牛乳150ml",
                    "アイスチャイ：氷たっぷり＋冷たい牛乳150ml＋シロップ大さじ1〜2",
                    "チャイソーダ：強炭酸水150ml＋シロップ大さじ2（＋レモンスライス）"
                ]
            }
        ],
        "faq": [
            ("チャイシロップは開封後どれくらい日持ちしますか？", "商品によって異なりますが、要冷蔵で2週間〜1ヶ月程度が目安とされている製品が多いです。必ずボトル記載の保存方法と期限を確認してください。"),
            ("牛乳以外にも合わせられますか？", "無調整豆乳やオーツミルク、アーモンドミルク、炭酸水などとも相性が良く、カフェ風のバリエーションを簡単に作れます。")
        ]
    },
    {
        "slug": "muji-kaldi-chai-guide",
        "title": "無印良品・カルディで買えるチャイ比較｜粉末・茶葉・アレンジ方法",
        "short_title": "無印良品・カルディのチャイ比較",
        "description": "店頭や通販で手軽に買える無印良品とカルディ（および市販定番ブランド）のチャイの特徴を比較。粉末インスタント・ティーバッグ・シロップの選び方とスパイス足しアレンジを紹介。",
        "eyebrow": "STORE BRAND COMPARISON",
        "lead": "『まずは身近なお店でチャイを試したい』という人に人気の無印良品やカルディ。粉末・茶葉・ティーバッグなどタイプ別の特徴と、ひと手間で専門店っぽく仕上げるコツを整理しました。",
        "sections": [
            {
                "h2": "1. タイプ別の特徴と向いている人",
                "paragraphs": [
                    "日常使いで失敗しないためには、作る手間と味の濃さのバランスでタイプを選ぶのがポイントです。"
                ],
                "list": [
                    "粉末（インスタント）タイプ：お湯や温めたミルクに溶かすだけで完成。甘め・ミルク感重視でオフィスにも便利",
                    "ティーバッグタイプ：砂糖が入っていない製品が多く、甘さゼロ〜微糖で飲みたい人に向く",
                    "濃縮シロップ・ベース：アイスチャイやアレンジドリンクを短時間で作りたい人に最適"
                ]
            },
            {
                "h2": "2. ひと手間で香りが立つアレンジ方法",
                "paragraphs": [
                    "市販の粉末やティーバッグでも、仕上げに少量のスパイスや生姜を加えるだけで香りの輪郭がはっきりします。"
                ],
                "list": [
                    "シナモンパウダーまたはカルダモンパウダーをカップにひと振り",
                    "牛乳の割合を増やし、お湯は少なめで濃く溶かす",
                    "おろし生姜や黒胡椒をほんの少し加えて、後味をすっきり引き締める"
                ]
            }
        ],
        "faq": [
            ("無印良品のマサラチャイは牛乳で作れますか？", "お湯だけでなく温めた牛乳で作ると、より濃厚でコクのあるカフェ風の一杯になります。"),
            ("甘すぎるのが苦手な場合のおすすめは？", "無糖のティーバッグや、アッサムCTC茶葉＋ホールスパイスで甘みを自分で調整できるスタイルがおすすめです。")
        ]
    },
    {
        "slug": "sticky-chai-guide",
        "title": "スティッキーチャイとは？プラナチャイの特徴と失敗しない淹れ方",
        "short_title": "スティッキーチャイ（プラナチャイ）",
        "description": "メルボルン発のカフェ文化から広まったスティッキーチャイ（蜂蜜×ホールスパイス×茶葉）の特徴を解説。通常のマサラチャイとの違い、プラナチャイの基本的な淹れ方と保存のコツ。",
        "eyebrow": "STICKY CHAI GUIDE",
        "lead": "茶葉とホールスパイスを蜂蜜でしっとりコーティングした『スティッキーチャイ』。カフェのメニューとして定着しているプラナチャイの特徴と、自宅で香りを引き出す淹れ方を紹介します。",
        "sections": [
            {
                "h2": "1. スティッキーチャイが人気の理由",
                "paragraphs": [
                    "従来の乾燥したチャイ茶葉と異なり、蜂蜜やアガベシロップで茶葉とスパイスが絡められているため、成分が分離しにくく毎回均一なスパイス感が出せるのが特徴です。",
                    "茶葉にはセイロン紅茶やアッサムなどが使われ、シナモン・カルダモン・クローブ・スターアニス・生姜などがバランスよくブレンドされています。"
                ]
            },
            {
                "h2": "2. 自宅で淹れる基本手順（1杯分）",
                "ordered": [
                    "小鍋にスティッキーチャイ大さじ2（山盛り約15〜20g）と牛乳（または豆乳・オーツミルク）200mlを入れる",
                    "弱火〜中火で沸騰直前まで温めながら、スパイスと蜂蜜をじっくり抽出する（約3〜4分）",
                    "茶こしで濾しながらマグカップに注ぎ、お好みで蜂蜜を少し足して仕上げる"
                ]
            }
        ],
        "faq": [
            ("プラナチャイはティーポットでも淹れられますか？", "ティーポットにお湯を少量注いで蒸らし、温めたミルクを加える方法でも作れますが、小鍋で軽く煮出す方がスパイスの香りとコクがしっかり出ます。"),
            ("開封後の保存方法は？", "チャックを閉めて直射日光・高温多湿を避けて冷暗所で保管します。蜂蜜が入っているため、夏場や長期保存時は密閉性を保つことが大切です。")
        ]
    },
    {
        "slug": "chai-spice-starter-guide",
        "title": "チャイ用ホールスパイスの買い方ガイド｜最初に揃える4種と保存法",
        "short_title": "ホールスパイスの買い方・保存法",
        "description": "自宅でおうちチャイを始めるときに最初に揃えるべき基本ホールスパイス4種（カルダモン・シナモン・クローブ・生姜）の選び方、パウダーとの違い、香りが長持ちする保存方法を解説。",
        "eyebrow": "SPICE STARTER GUIDE",
        "lead": "本格的なマサラチャイ作りは、すべてのスパイスを最初から揃える必要はありません。最小限の3〜4種類だけで香りの立ち方が大きく変わる買い方と保存のコツをまとめました。",
        "sections": [
            {
                "h2": "1. 最初に揃えるならこの4つ",
                "paragraphs": [
                    "まずはマサラチャイの骨格を作る基本4種だけ用意すると、使い切れずに余らせる心配が減ります。"
                ],
                "list": [
                    "グリーンカルダモン（ホール）：チャイらしい爽やかな香りの主役。鞘を割って中の種ごと煮出す",
                    "シナモンスティック（カシア／セイロン）：甘い香りのベース。折って使うと抽出効率が上がる",
                    "クローブ（ホール）：甘くスパイシーな奥行き。入れすぎると苦くなるので1〜2粒から",
                    "生姜（生スライスまたは乾燥ジンジャー）：体感が温まりやすく、ミルクの後味を引き締める"
                ]
            },
            {
                "h2": "2. ホールとパウダーの使い分け・保存のコツ",
                "paragraphs": [
                    "鍋で煮出す場合は『ホール（原型）』の方が澄んだ香りと雑味の少なさに優れます。パウダーはカップに振りかける仕上げ用に向いています。"
                ],
                "list": [
                    "密閉瓶やジップ付き袋に入れ、光・熱・湿気を避けて冷暗所で保存する",
                    "スターターセットを利用すると、少量ずつ複数種類を試せるため初回購入の失敗が減る",
                    "茶葉は一般的なリーフよりも濃いコクが出るアッサムCTCを選ぶのが基本"
                ]
            }
        ],
        "faq": [
            ("スパイスはスーパーと専門店・通販のどちらがいいですか？", "少量で試すならスーパー、継続的に作るならコスパが良く鮮度の高い専門店・通販のパックやスターターセットが選びやすいです。"),
            ("使い終わった茶葉とスパイスはどう処理しますか？", "しっかり冷まして水気を切ってから可燃ゴミとして処分します。シンクの排水口にそのまま流さないよう茶こし・ストレーナーを活用してください。")
        ]
    }
]


def render_shell(
    *,
    title: str,
    description: str,
    canonical_url: str,
    og_image: str,
    depth: int,
    json_ld: Dict[str, Any],
    breadcrumbs: List[Tuple[str, str]],
    body_html: str,
) -> str:
    prefix = "../" * depth
    ld_str = json.dumps(json_ld, ensure_ascii=False, indent=2)
    bc_html = " / ".join(
        f'<a href="{esc(href)}">{esc(label)}</a>' if href else f"<span>{esc(label)}</span>"
        for label, href in breadcrumbs
    )

    guide_links = "".join(
        f'<a href="{prefix}guides/{g["slug"]}.html">{esc(g["short_title"])}</a>'
        for g in GUIDES
    )
    area_links = "".join(
        f'<a href="{prefix}area/{slug}.html">{esc(pref)}の専門店</a>'
        for pref, slug in PREF_SLUGS.items()
    )
    station_links = "".join(
        f'<a href="{prefix}station/{slug}.html">{esc(st)}駅</a>'
        for st, slug in STATION_SLUGS.items()
    )

    return f"""<!doctype html>
<html lang="ja">
<head>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-P8389RWB"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{esc(canonical_url)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{esc(canonical_url)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:site_name" content="CHAI TIMES（チャイタイムズ）">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(og_image)}">
<script type="application/ld+json">
{ld_str}
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500;1,600&family=Shippori+Mincho:wght@500;600;700&family=Zen+Kaku+Gothic+New:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}visual.css">
<script src="{prefix}analytics_config.js" defer></script>
{page_css()}
</head>
<body>
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-P8389RWB" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<div class="pr-notice"><span>PR</span> 当サイトはアフィリエイト広告（Amazonアソシエイト・楽天アフィリエイト等）を利用しています</div>

<header class="site-header">
  <a href="{prefix}index.html" class="brand" aria-label="CHAI TIMES（チャイタイムズ） トップ">
    <span class="brand-mark" aria-hidden="true">✳</span>
    <span class="brand-text">
      <strong>CHAI TIMES</strong>
      <em>チャイタイムズ — チャイ専門ニュースメディア</em>
    </span>
  </a>
  <nav class="header-nav" aria-label="メインメニュー">
    <a class="nav-tab" href="{prefix}index.html">トップ</a>
    <a class="nav-tab" href="{prefix}news/index.html">ニュース一覧</a>
    <a class="nav-tab" href="{prefix}guides/index.html">特集・作り方</a>
    <a class="nav-tab" href="{prefix}area/index.html">全国の専門店</a>
  </nav>
</header>

<main class="seo-wrap">
  <nav class="breadcrumb" aria-label="パンくずリスト">{bc_html}</nav>
  {body_html}

  <section class="seo-cluster" aria-label="関連ガイド">
    <h2>CHAI TIMES 特集ガイド・エリア案内</h2>
    <div class="seo-cluster-links">
      <a href="{prefix}index.html">トップページ</a>
      {guide_links}
      {area_links}
      {station_links}
    </div>
  </section>
</main>

<footer class="site-footer">
  <div class="footer-top">
    <div class="footer-brand">
      <span class="brand-mark" aria-hidden="true">✳</span>
      <span>CHAI TIMES（チャイタイムズ） — チャイ専門ニュースメディア</span>
    </div>
    <nav class="footer-nav" aria-label="サイト情報">
      <a target="_blank" rel="noopener noreferrer" href="https://x.com/chaitimes_jp">公式X (@chaitimes_jp) ↗</a>
      <a href="{prefix}guides/index.html">特集ガイド一覧</a>
      <a href="{prefix}area/index.html">全国のチャイ専門店</a>
      <a href="{prefix}news/index.html">ニュースアーカイブ</a>
    </nav>
  </div>
  <p>価格は公式掲載時のものです。営業日・最新の価格は来店前に公式情報をご確認ください。掲載内容は公開一次情報に基づく整理であり、実体験レビューではありません。</p>
  <small class="copyright">© 2026 CHAI TIMES（チャイタイムズ） / チャイ専門ニュースメディア</small>
</footer>
<script src="{prefix}analytics_config.js"></script>
</body>
</html>
"""


def breadcrumb_ld(items: List[Tuple[str, str]]) -> Dict[str, Any]:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": name,
                "item": url,
            }
            for idx, (name, url) in enumerate(items)
        ],
    }


def generate_shop_pages(
    site_url: str,
    shops: List[Dict[str, Any]],
    editorial: Dict[str, Dict[str, Any]],
    today: str,
) -> List[Tuple[str, str, str, str]]:
    out_dir = ROOT / "shops"
    out_dir.mkdir(exist_ok=True)
    urls: List[Tuple[str, str, str, str]] = []

    by_pref: Dict[str, List[Dict[str, Any]]] = {}
    for sh in shops:
        p = val(sh.get("pref")) or "東京都"
        by_pref.setdefault(p, []).append(sh)

    for sh in shops:
        sid = sanitize_slug(sh["id"])
        name = val(sh.get("name"))
        station = val(sh.get("station"))
        kind = val(sh.get("kind")) or "チャイ専門店"
        address = val(sh.get("address"))
        pref = val(sh.get("pref")) or "東京都"
        official_raw = val(sh.get("official"))
        online_raw = val(sh.get("online"))
        official = official_raw if official_raw.startswith(("http://", "https://")) else ""
        online = online_raw if online_raw.startswith(("http://", "https://")) else ""
        pref_slug = PREF_SLUGS.get(pref, "tokyo")
        ed = editorial.get(sh["id"], {})

        rel_path = f"shops/{sid}.html"
        canon = f"{site_url}/{rel_path}"
        title = f"{name}（{station}）｜メニュー・アクセス・公式情報 | CHAI TIMES"
        desc = (
            f"{pref}・{station}エリアの{kind}「{name}」の店舗情報。住所（{address}）、掲載メニュー・価格、公式通販、Googleマップ経路を公式一次情報から整理。"
        )

        menus = sh.get("menus") or []
        menu_rows = ""
        for m in menus:
            mname = val(m.get("name"))
            mprice = val(m.get("price")) or "価格未確認"
            msweet = val(m.get("sweet")) or "未確認"
            mtake = val(m.get("take")) or "未確認"
            menu_rows += (
                f"<tr><th>{esc(mname)}</th>"
                f"<td>{esc(mprice)}<br><small>甘さ調整：{esc(msweet)} ／ 持ち帰り：{esc(mtake)}</small></td></tr>"
            )
        if not menu_rows:
            menu_rows = "<tr><th>メニュー</th><td>公式メニュー確認中（店舗公式サイトをご参照ください）</td></tr>"

        facts_html = "".join(f"<li>{esc(f)}</li>" for f in ed.get("facts", []))
        overview_html = f"<p>{esc(ed['overview'])}</p>" if ed.get("overview") else ""
        source_note = esc(ed.get("sourceNote") or "公式公開一次情報に基づく整理（実体験レビューではありません）")

        dest_q = quote(f"{pref}{address} {name}")
        maps_url = f"https://www.google.com/maps/dir/?api=1&destination={dest_q}"

        actions = [f'<a class="seo-btn seo-btn-primary" href="{maps_url}" target="_blank" rel="noopener noreferrer">Googleマップで経路を見る ↗</a>']
        if official:
            actions.append(f'<a class="seo-btn seo-btn-outline" href="{esc(official)}" target="_blank" rel="noopener noreferrer">公式サイトを見る ↗</a>')
        if online:
            actions.append(f'<a class="seo-btn seo-btn-outline" href="{esc(online)}" target="_blank" rel="noopener noreferrer">公式通販を見る ↗</a>')

        siblings = [s for s in by_pref.get(pref, []) if s["id"] != sh["id"]][:6]
        sib_html = "".join(
            f'<a class="seo-mini-card" href="{sanitize_slug(s["id"])}.html">'
            f'<strong>{esc(val(s["name"]))}</strong>'
            f'<span>{esc(val(s["station"]))}｜{esc(val(s.get("kind")) or "チャイ専門店")}</span></a>'
            for s in siblings
        )

        body = f"""
<article>
  <header class="seo-hero">
    <p class="seo-eyebrow">{esc(pref)} ・ {esc(station)} ・ {esc(kind)}</p>
    <h1 class="seo-h1">{esc(name)}</h1>
    <p class="seo-lead">{esc(desc)}</p>
    <div class="seo-actions">{''.join(actions)}</div>
  </header>

  <section class="seo-card">
    <h2>店舗概要・特徴</h2>
    {overview_html}
    {"<ul>" + facts_html + "</ul>" if facts_html else ""}
    <p style="font-size:12px;color:#6c6258;">※ {source_note}</p>
  </section>

  <section class="seo-card">
    <h2>確認済みチャイメニュー・価格</h2>
    <table class="seo-table">
      <tbody>{menu_rows}</tbody>
    </table>
  </section>

  <section class="seo-card">
    <h2>アクセス・基本データ</h2>
    <table class="seo-table">
      <tbody>
        <tr><th>店名</th><td>{esc(name)}</td></tr>
        <tr><th>業態</th><td>{esc(kind)}</td></tr>
        <tr><th>最寄り駅・エリア</th><td>{esc(station)}（{esc(pref)}）</td></tr>
        <tr><th>住所</th><td>{esc(pref)}{esc(address)}</td></tr>
        <tr><th>公式情報</th><td>{f'<a href="{esc(official)}" target="_blank" rel="noopener noreferrer">{esc(official)}</a>' if official else '未確認'}</td></tr>
      </tbody>
    </table>
  </section>
{f'  {render_aff_section([fetch_news_rss.AFFILIATE_CATALOG[k] for k in (["moksha_chai", "assam_ctc"] if "moksha" in sid.lower() or "モクシャ" in name else ["assam_ctc", "prana_chai"]) if k in fetch_news_rss.AFFILIATE_CATALOG], "おうちでも専門店の味を楽しむ（PR）")}'}
  {f'<section class="seo-card"><h2>{esc(pref)}の他のチャイ専門店</h2><div class="seo-grid">{sib_html}</div></section>' if sib_html else ''}
</article>
"""

        ld = {
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([
                    ("ホーム", f"{site_url}/"),
                    ("全国の専門店", f"{site_url}/area/index.html"),
                    (pref, f"{site_url}/area/{pref_slug}.html"),
                    (name, canon),
                ]),
                {
                    "@type": "CafeOrCoffeeShop",
                    "name": name,
                    "url": canon,
                    "image": f"{site_url}/shop-kuramae.jpg",
                    "address": {
                        "@type": "PostalAddress",
                        "addressRegion": pref,
                        "streetAddress": address,
                        "addressCountry": "JP",
                    },
                    "servesCuisine": "Masala Chai, Tea",
                },
            ],
        }

        html_doc = render_shell(
            title=title,
            description=desc,
            canonical_url=canon,
            og_image=f"{site_url}/shop-kuramae.jpg",
            depth=1,
            json_ld=ld,
            breadcrumbs=[
                ("ホーム", "../index.html"),
                ("全国の専門店", "../area/index.html"),
                (pref, f"../area/{pref_slug}.html"),
                (name, ""),
            ],
            body_html=body,
        )
        (out_dir / f"{sid}.html").write_text(html_doc, encoding="utf-8")
        urls.append((canon, today, "weekly", "0.8"))
    return urls


def generate_area_pages(
    site_url: str,
    shops: List[Dict[str, Any]],
    today: str,
) -> List[Tuple[str, str, str, str]]:
    out_dir = ROOT / "area"
    out_dir.mkdir(exist_ok=True)
    urls: List[Tuple[str, str, str, str]] = []

    by_pref: Dict[str, List[Dict[str, Any]]] = {}
    for sh in shops:
        p = val(sh.get("pref")) or "東京都"
        by_pref.setdefault(p, []).append(sh)

    # エリア一覧ページ
    index_cards = ""
    for pref, slug in PREF_SLUGS.items():
        cnt = len(by_pref.get(pref, []))
        index_cards += (
            f'<a class="seo-mini-card" href="{slug}.html">'
            f'<strong>{esc(pref)}のチャイ専門店（{cnt}件）</strong>'
            f'<span>{esc(pref)}内のチャイ専門店・スパイスカフェを駅・メニュー別に掲載</span></a>'
        )
    idx_canon = f"{site_url}/area/index.html"
    idx_html = render_shell(
        title="全国のチャイ専門店・カフェ一覧｜都道府県別ガイド | CHAI TIMES",
        description=f"東京・大阪・京都・神奈川・愛知・福岡など全国{len(shops)}店舗のチャイ専門店・スパイスカフェを都道府県別に網羅。",
        canonical_url=idx_canon,
        og_image=f"{site_url}/shop-kuramae.jpg",
        depth=1,
        json_ld={
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([("ホーム", f"{site_url}/"), ("全国の専門店", idx_canon)]),
            ],
        },
        breadcrumbs=[("ホーム", "../index.html"), ("全国の専門店", "")],
        body_html=f"""
<header class="seo-hero">
  <p class="seo-eyebrow">JAPAN CHAI SHOP DIRECTORY</p>
  <h1 class="seo-h1">全国のチャイ専門店・おすすめカフェ一覧（{len(shops)}店舗）</h1>
  <p class="seo-lead">公式一次情報をもとに整理した全国{len(shops)}店舗のチャイ専門店・スタンド・スパイスカフェを都道府県別にご案内します。</p>
</header>
<section class="seo-card">
  <h2>都道府県から探す</h2>
  <div class="seo-grid">{index_cards}</div>
</section>
{render_aff_section([fetch_news_rss.AFFILIATE_CATALOG[k] for k in ("assam_ctc", "prana_chai") if k in fetch_news_rss.AFFILIATE_CATALOG], "おうちでも専門店の味を楽しむ（PR）")}
""",
    )
    (out_dir / "index.html").write_text(idx_html, encoding="utf-8")
    urls.append((idx_canon, today, "weekly", "0.8"))

    # 各都道府県ページ
    for pref, slug in PREF_SLUGS.items():
        items = by_pref.get(pref, [])
        canon = f"{site_url}/area/{slug}.html"
        title = f"{pref}のチャイ専門店・おすすめカフェ一覧（{len(items)}選）｜CHAI TIMES"
        desc = f"{pref}で本格マサラチャイやクラフトチャイが楽しめる専門店・カフェ{len(items)}店舗をまとめました。最寄り駅・メニュー・公式通販・地図を一覧比較。"

        cards = ""
        item_list = []
        for idx, sh in enumerate(items):
            sid = sanitize_slug(sh["id"])
            sname = val(sh.get("name"))
            station = val(sh.get("station"))
            kind = val(sh.get("kind")) or "チャイ専門店"
            menus = sh.get("menus") or []
            menu_preview = " / ".join(val(m.get("name")) for m in menus[:2]) or "チャイ各種"
            cards += (
                f'<a class="seo-mini-card" href="../shops/{sid}.html">'
                f'<strong>{esc(sname)}</strong>'
                f'<span>{esc(station)}｜{esc(kind)}</span>'
                f'<span style="margin-top:4px;color:#8c4a27;">{esc(menu_preview)}</span></a>'
            )
            item_list.append({"@type": "ListItem", "position": idx + 1, "name": sname, "url": f"{site_url}/shops/{sid}.html"})

        body = f"""
<header class="seo-hero">
  <p class="seo-eyebrow">AREA GUIDE ・ {esc(pref)}</p>
  <h1 class="seo-h1">{esc(pref)}のチャイ専門店・おすすめカフェ（{len(items)}店舗）</h1>
  <p class="seo-lead">{esc(desc)}</p>
</header>
<section class="seo-card">
  <h2>掲載店舗一覧</h2>
  <div class="seo-grid">{cards}</div>
</section>
{render_aff_section([fetch_news_rss.AFFILIATE_CATALOG[k] for k in ("assam_ctc", "prana_chai") if k in fetch_news_rss.AFFILIATE_CATALOG], "おうちでも専門店の味を楽しむ（PR）")}
"""
        ld = {
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([
                    ("ホーム", f"{site_url}/"),
                    ("全国の専門店", idx_canon),
                    (pref, canon),
                ]),
                {"@type": "ItemList", "name": f"{pref}のチャイ専門店", "itemListElement": item_list},
            ],
        }
        html_doc = render_shell(
            title=title,
            description=desc,
            canonical_url=canon,
            og_image=f"{site_url}/shop-kuramae.jpg",
            depth=1,
            json_ld=ld,
            breadcrumbs=[("ホーム", "../index.html"), ("全国の専門店", "index.html"), (pref, "")],
            body_html=body,
        )
        (out_dir / f"{slug}.html").write_text(html_doc, encoding="utf-8")
        urls.append((canon, today, "weekly", "0.85"))

    return urls


def generate_guide_pages(site_url: str, today: str) -> List[Tuple[str, str, str, str]]:
    out_dir = ROOT / "guides"
    out_dir.mkdir(exist_ok=True)
    urls: List[Tuple[str, str, str, str]] = []

    idx_canon = f"{site_url}/guides/index.html"
    idx_cards = "".join(
        f'<a class="seo-mini-card" href="{g["slug"]}.html">'
        f'<strong>{esc(g["short_title"])}</strong>'
        f'<span>{esc(g["description"][:85])}…</span></a>'
        for g in GUIDES
    )
    idx_html = render_shell(
        title="チャイの作り方・スパイス図鑑・市販比較ガイド一覧 | CHAI TIMES",
        description="本格マサラチャイの黄金比レシピ、6大スパイスとアーユルヴェーダ、市販チャイ比較、ノンカフェインチャイ、東京の専門店ガイドを網羅。",
        canonical_url=idx_canon,
        og_image=f"{site_url}/recipe-hero.jpg",
        depth=1,
        json_ld={"@context": "https://schema.org", "@graph": [breadcrumb_ld([("ホーム", f"{site_url}/"), ("特集ガイド", idx_canon)])]},
        breadcrumbs=[("ホーム", "../index.html"), ("特集ガイド", "")],
        body_html=f"""
<header class="seo-hero">
  <p class="seo-eyebrow">CHAI KNOWLEDGE &amp; GUIDES</p>
  <h1 class="seo-h1">チャイ特集・完全ガイド一覧</h1>
  <p class="seo-lead">おうちでの作り方からスパイスの選び方、市販商品の比較、全国の専門店情報まで、チャイを楽しむための基礎と実践をまとめました。</p>
</header>
<section class="seo-card">
  <h2>特集記事ラインナップ</h2>
  <div class="seo-grid">{idx_cards}</div>
</section>
""",
    )
    (out_dir / "index.html").write_text(idx_html, encoding="utf-8")
    urls.append((idx_canon, today, "weekly", "0.85"))

    for g in GUIDES:
        canon = f"{site_url}/guides/{g['slug']}.html"
        sec_html = ""
        for sec in g["sections"]:
            ps = "".join(f"<p>{esc(p)}</p>" for p in sec.get("paragraphs", []))
            ul = "<ul>" + "".join(f"<li>{esc(li)}</li>" for li in sec["list"]) + "</ul>" if sec.get("list") else ""
            ol = "<ol>" + "".join(f"<li>{esc(li)}</li>" for li in sec["ordered"]) + "</ol>" if sec.get("ordered") else ""
            sec_html += f'<section class="seo-card"><h2>{esc(sec["h2"])}</h2>{ps}{ul}{ol}</section>'

        faq_items = g.get("faq") or []
        faq_html = ""
        faq_ld_entities = []
        if faq_items:
            faq_rows = "".join(
                f"<h3>Q. {esc(q)}</h3><p>{esc(a)}</p>" for q, a in faq_items
            )
            faq_html = f'<section class="seo-card"><h2>よくある質問（FAQ）</h2>{faq_rows}</section>'
            faq_ld_entities = [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faq_items
            ]

        graph: List[Dict[str, Any]] = [
            breadcrumb_ld([("ホーム", f"{site_url}/"), ("特集ガイド", idx_canon), (g["short_title"], canon)]),
            {
                "@type": "Article",
                "headline": g["title"],
                "description": g["description"],
                "image": [f"{site_url}/recipe-hero.jpg"],
                "datePublished": "2026-12-13",
                "dateModified": today,
                "inLanguage": "ja",
                "author": {"@type": "Organization", "name": "CHAI TIMES編集部", "url": f"{site_url}/"},
                "publisher": {
                    "@type": "Organization",
                    "name": "CHAI TIMES編集部",
                    "logo": {"@type": "ImageObject", "url": f"{site_url}/hero-main.jpg"},
                },
                "mainEntityOfPage": canon,
            },
        ]
        if faq_ld_entities:
            graph.append({"@type": "FAQPage", "mainEntity": faq_ld_entities})

        guide_aff_keys = GUIDE_AFF_MAP.get(g["slug"], ["assam_ctc", "spice_set"])
        guide_aff_items = [fetch_news_rss.AFFILIATE_CATALOG[k] for k in guide_aff_keys if k in fetch_news_rss.AFFILIATE_CATALOG]
        guide_aff_html = render_aff_section(guide_aff_items, "この記事とあわせてチェックしたいチャイアイテム（PR）")

        g_idx = next((i for i, x in enumerate(GUIDES) if x["slug"] == g["slug"]), 0)
        rel_guides = [GUIDES[(g_idx + offset) % len(GUIDES)] for offset in (1, 2, 3) if GUIDES[(g_idx + offset) % len(GUIDES)]["slug"] != g["slug"]]
        rel_guides_html = "".join(
            f'<a class="seo-mini-card" href="{rg["slug"]}.html">'
            f'<strong>{esc(rg["short_title"])}</strong>'
            f'<span>{esc(rg["description"][:68])}…</span></a>'
            for rg in rel_guides
        )

        body = f"""
<article>
  <header class="seo-hero">
    <p class="seo-eyebrow">{esc(g["eyebrow"])}</p>
    <h1 class="seo-h1">{esc(g["title"])}</h1>
    <p class="seo-lead">{esc(g["lead"])}</p>
    <div class="seo-meta"><span>最終更新：{esc(today)}</span><span>CHAI TIMES編集部</span></div>
  </header>
  {sec_html}
  {guide_aff_html}
  {faq_html}
  <section class="seo-card">
    <h2>あわせて読みたい特集ガイド</h2>
    <div class="seo-grid">{rel_guides_html}</div>
  </section>
</article>
"""
        html_doc = render_shell(
            title=f"{g['title']} | CHAI TIMES",
            description=g["description"],
            canonical_url=canon,
            og_image=f"{site_url}/recipe-hero.jpg",
            depth=1,
            json_ld={"@context": "https://schema.org", "@graph": graph},
            breadcrumbs=[("ホーム", "../index.html"), ("特集ガイド", "index.html"), (g["short_title"], "")],
            body_html=body,
        )
        (out_dir / f"{g['slug']}.html").write_text(html_doc, encoding="utf-8")
        urls.append((canon, today, "weekly", "0.9"))

    return urls


def generate_news_pages(
    site_url: str,
    news: List[Dict[str, Any]],
    today: str,
) -> List[Tuple[str, str, str, str]]:
    out_dir = ROOT / "news"
    out_dir.mkdir(exist_ok=True)
    urls: List[Tuple[str, str, str, str]] = []

    sorted_news = sorted(news, key=lambda x: fetch_news_rss.date_sort_key(x.get("date", "")), reverse=True)

    # ニュース一覧ページ
    idx_canon = f"{site_url}/news/index.html"
    list_cards = ""
    for n in sorted_news:
        nid = sanitize_slug(n.get("id", ""))
        clean_t, pub = fetch_news_rss.split_title_and_source(str(n.get("title", "")), "")
        list_cards += (
            f'<a class="seo-mini-card" href="{nid}.html">'
            f'<strong>{esc(clean_t)}</strong>'
            f'<span>{esc(n.get("date", ""))}｜{esc(n.get("category", ""))}</span></a>'
        )
    idx_html = render_shell(
        title=f"チャイ最新ニュース一覧（全{len(sorted_news)}件）｜新店舗・新作・イベント | CHAI TIMES",
        description="全国の新規オープンチャイ専門店、大手カフェチェーンの新作チャイ、コンビニ飲料、おうちチャイ新商品のニュースを毎日アーカイブ。",
        canonical_url=idx_canon,
        og_image=f"{site_url}/hero-main.jpg",
        depth=1,
        json_ld={"@context": "https://schema.org", "@graph": [breadcrumb_ld([("ホーム", f"{site_url}/"), ("ニュース一覧", idx_canon)])]},
        breadcrumbs=[("ホーム", "../index.html"), ("ニュース一覧", "")],
        body_html=f"""
<header class="seo-hero">
  <p class="seo-eyebrow">CHAI NEWS ARCHIVE</p>
  <h1 class="seo-h1">チャイ最新ニュース一覧（全{len(sorted_news)}件）</h1>
  <p class="seo-lead">新店舗オープン、大手カフェ・メーカーの新商品、イベント、おうちチャイ情報を毎日自動更新でアーカイブしています。</p>
</header>
<section class="seo-card">
  <h2>アーカイブ一覧</h2>
  <div class="seo-grid">{list_cards}</div>
</section>
""",
    )
    (out_dir / "index.html").write_text(idx_html, encoding="utf-8")
    urls.append((idx_canon, today, "daily", "0.8"))

    # 各ニュース個別ページ
    for idx, n in enumerate(sorted_news):
        nid = sanitize_slug(n.get("id", f"news-{idx}"))
        clean_t, pub = fetch_news_rss.split_title_and_source(str(n.get("title", "")), "")
        date_str = str(n.get("date", today))
        cat = str(n.get("category", "チャイニュース"))
        area = str(n.get("area", "全国"))
        summary = str(n.get("summary", ""))
        body_text = str(n.get("body", summary))
        src = n.get("source") or {}
        src_url = src.get("url", "") if isinstance(src, dict) else ""
        src_name = src.get("name", pub or "公式発表・ニュース") if isinstance(src, dict) else (pub or "ニュース")
        aff = n.get("affiliate") or {}

        canon = f"{site_url}/news/{nid}.html"
        desc = (summary or body_text)[:140]

        aff_html = render_aff_section([aff], "おうちで楽しめる関連チャイアイテム（PR）") if isinstance(aff, dict) and aff.get("title") else ""

        recent_links = "".join(
            f'<a class="seo-mini-card" href="{sanitize_slug(r.get("id", ""))}.html">'
            f'<strong>{esc(fetch_news_rss.split_title_and_source(str(r.get("title", "")), "")[0])}</strong>'
            f'<span>{esc(r.get("date", ""))}｜{esc(r.get("category", ""))}</span></a>'
            for r in sorted_news[:6] if r.get("id") != n.get("id")
        )

        body = f"""
<article>
  <header class="seo-hero">
    <p class="seo-eyebrow">{esc(cat)} ・ {esc(area)}</p>
    <h1 class="seo-h1">{esc(clean_t)}</h1>
    <div class="seo-meta"><span>公開日：{esc(date_str)}</span><span>情報元：{esc(src_name)}</span></div>
  </header>
  <section class="seo-card">
    <h2>ニュース概要</h2>
    <p>{esc(summary)}</p>
    {f'<p>{esc(body_text)}</p>' if body_text and body_text != summary else ''}
    {f'<div class="seo-actions"><a class="seo-btn seo-btn-outline" href="{esc(src_url)}" target="_blank" rel="noopener noreferrer">元記事・公式発表を読む ↗</a></div>' if src_url else ''}
  </section>
  {aff_html}
  <section class="seo-card">
    <h2>最新のチャイニュース</h2>
    <div class="seo-grid">{recent_links}</div>
  </section>
</article>
"""
        iso_date = re.sub(r"[^0-9-]", "-", date_str)
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso_date) or iso_date > today:
            iso_date = today

        seo_title_body = clean_t if len(clean_t) <= 50 else clean_t[:49].rstrip() + "…"
        ld = {
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([("ホーム", f"{site_url}/"), ("ニュース一覧", idx_canon), (clean_t, canon)]),
                {
                    "@type": "NewsArticle",
                    "headline": clean_t,
                    "image": [f"{site_url}/hero-main.jpg"],
                    "datePublished": iso_date,
                    "dateModified": iso_date,
                    "inLanguage": "ja",
                    "description": desc,
                    "author": {"@type": "Organization", "name": "CHAI TIMES編集部", "url": f"{site_url}/"},
                    "publisher": {
                        "@type": "Organization",
                        "name": "CHAI TIMES編集部",
                        "logo": {"@type": "ImageObject", "url": f"{site_url}/hero-main.jpg"},
                    },
                    "mainEntityOfPage": canon,
                },
            ],
        }
        html_doc = render_shell(
            title=f"{seo_title_body} | CHAI TIMES",
            description=desc,
            canonical_url=canon,
            og_image=f"{site_url}/hero-main.jpg",
            depth=1,
            json_ld=ld,
            breadcrumbs=[("ホーム", "../index.html"), ("ニュース一覧", "index.html"), (clean_t[:28] + ("…" if len(clean_t) > 28 else ""), "")],
            body_html=body,
        )
        (out_dir / f"{nid}.html").write_text(html_doc, encoding="utf-8")
        urls.append((canon, iso_date, "weekly", "0.7"))

    return urls


def generate_station_pages(
    site_url: str,
    shops: List[Dict[str, Any]],
    today: str,
) -> List[Tuple[str, str, str, str]]:
    out_dir = ROOT / "station"
    out_dir.mkdir(exist_ok=True)
    urls: List[Tuple[str, str, str, str]] = []

    by_station: Dict[str, List[Dict[str, Any]]] = {}
    for sh in shops:
        st = val(sh.get("station"))
        if st and st not in PREF_SLUGS:
            by_station.setdefault(st, []).append(sh)

    target_stations = {st: items for st, items in by_station.items() if len(items) >= 2}

    idx_cards = ""
    for st, items in target_stations.items():
        slug = STATION_SLUGS.get(st, sanitize_slug(st))
        idx_cards += (
            f'<a class="seo-mini-card" href="{slug}.html">'
            f'<strong>{esc(st)}駅のチャイ専門店（{len(items)}件）</strong>'
            f'<span>{esc(st)}周辺で巡れるチャイ専門店・カフェまとめ</span></a>'
        )
    idx_canon = f"{site_url}/station/index.html"
    idx_html = render_shell(
        title="主要駅別のチャイ専門店・街歩きガイド一覧 | CHAI TIMES",
        description="蔵前・中目黒・恵比寿・下北沢・両国など、複数店舗が徒歩圏内に集まる主要駅のチャイ専門店まとめ。",
        canonical_url=idx_canon,
        og_image=f"{site_url}/shop-kuramae.jpg",
        depth=1,
        json_ld={"@context": "https://schema.org", "@graph": [breadcrumb_ld([("ホーム", f"{site_url}/"), ("駅別ガイド", idx_canon)])]},
        breadcrumbs=[("ホーム", "../index.html"), ("駅別ガイド", "")],
        body_html=f"""
<header class="seo-hero">
  <p class="seo-eyebrow">STATION CHAI GUIDE</p>
  <h1 class="seo-h1">主要駅別のチャイ専門店・街歩きガイド</h1>
  <p class="seo-lead">複数店舗が集まる駅を中心に、街歩きと合わせて巡れるチャイ専門店・カフェを駅別にまとめました。</p>
</header>
<section class="seo-card">
  <h2>駅別まとめ一覧</h2>
  <div class="seo-grid">{idx_cards}</div>
</section>
""",
    )
    (out_dir / "index.html").write_text(idx_html, encoding="utf-8")
    urls.append((idx_canon, today, "weekly", "0.85"))

    for st, items in target_stations.items():
        slug = STATION_SLUGS.get(st, sanitize_slug(st))
        pref = val(items[0].get("pref")) or "東京都"
        canon = f"{site_url}/station/{slug}.html"
        title = f"{st}のチャイ専門店・おすすめカフェまとめ（{len(items)}選）｜CHAI TIMES"
        desc = (
            f"{st}駅周辺（{pref}）で本格マサラチャイやスパイスチャイが飲める人気専門店・カフェ{len(items)}店舗を徹底整理。"
            f"各店のメニュー・価格帯・住所・Googleマップ経路・関連するおうちチャイ情報までひと目で比較できます。"
        )

        cards = ""
        item_list = []
        for idx, sh in enumerate(items):
            sid = sanitize_slug(sh["id"])
            sname = val(sh.get("name"))
            kind = val(sh.get("kind")) or "チャイ専門店"
            addr = val(sh.get("address"))
            menus = sh.get("menus") or []
            menu_preview = " / ".join(f"{val(m.get('name'))}({val(m.get('price')) or '価格未確認'})" for m in menus[:2]) or "チャイ各種"
            cards += (
                f'<a class="seo-mini-card" href="../shops/{sid}.html">'
                f'<strong>{esc(sname)}</strong>'
                f'<span>{esc(kind)}｜{esc(addr)}</span>'
                f'<span style="margin-top:4px;color:#8c4a27;">{esc(menu_preview)}</span></a>'
            )
            item_list.append({"@type": "ListItem", "position": idx + 1, "name": sname, "url": f"{site_url}/shops/{sid}.html"})

        body = f"""
<header class="seo-hero">
  <p class="seo-eyebrow">STATION GUIDE ・ {esc(st)}駅（{esc(pref)}）</p>
  <h1 class="seo-h1">{esc(st)}のチャイ専門店・おすすめカフェ（{len(items)}店舗）</h1>
  <p class="seo-lead">{esc(desc)}</p>
</header>
<section class="seo-card">
  <h2>{esc(st)}駅周辺の掲載店舗</h2>
  <div class="seo-grid">{cards}</div>
</section>
"""
        ld = {
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([("ホーム", f"{site_url}/"), ("駅別ガイド", idx_canon), (f"{st}駅", canon)]),
                {"@type": "ItemList", "name": f"{st}のチャイ専門店", "itemListElement": item_list},
            ],
        }
        html_doc = render_shell(
            title=title,
            description=desc,
            canonical_url=canon,
            og_image=f"{site_url}/shop-kuramae.jpg",
            depth=1,
            json_ld=ld,
            breadcrumbs=[("ホーム", "../index.html"), ("駅別ガイド", "index.html"), (f"{st}駅", "")],
            body_html=body,
        )
        (out_dir / f"{slug}.html").write_text(html_doc, encoding="utf-8")
        urls.append((canon, today, "weekly", "0.85"))

    return urls


def update_llms_txt(site_url: str, shops: List[Dict[str, Any]], news: List[Dict[str, Any]]) -> None:
    guide_lines = "\n".join(f"- [{g['short_title']}]({site_url}/guides/{g['slug']}.html): {g['description']}" for g in GUIDES)
    area_lines = "\n".join(f"- [{pref}のチャイ専門店]({site_url}/area/{slug}.html)" for pref, slug in PREF_SLUGS.items())
    station_lines = "\n".join(f"- [{st}駅のチャイ専門店]({site_url}/station/{slug}.html)" for st, slug in STATION_SLUGS.items())
    content = f"""# CHAI TIMES（チャイタイムズ）

> 日本全国のチャイ専門ニュース・本格マサラチャイの作り方・アーユルヴェーダ6大スパイス図鑑・全国{len(shops)}店舗のチャイ専門店ガイドを提供する専門メディア。

## 公式サイト・公式SNS
- Website: {site_url}/
- Official X: https://x.com/chaitimes_jp
- Sitemap: {site_url}/sitemap.xml
- ニュースアーカイブ（{len(news)}件）: {site_url}/news/index.html
- 全国のチャイ専門店一覧（{len(shops)}店舗）: {site_url}/area/index.html
- 主要駅別ガイド: {site_url}/station/index.html

## 特集・完全ガイド
{guide_lines}

## 都道府県別チャイ専門店ガイド
{area_lines}

## 主要駅別チャイ専門店ガイド
{station_lines}

## 編集方針
- 実際に体験していない内容を体験談のように記述しない。
- 公開一次情報・公式発表に基づく客観的事実を整理する。
"""
    (ROOT / "llms.txt").write_text(content, encoding="utf-8")


def generate_all(site_url: str = "https://chaitimes.github.io") -> List[Tuple[str, str, str, str]]:
    site_url = site_url.rstrip("/")
    today = datetime.now(JST).strftime("%Y-%m-%d")
    shops = load_shops()
    editorial = load_editorial()
    news = load_news()

    urls: List[Tuple[str, str, str, str]] = [
        (f"{site_url}/", today, "daily", "1.0"),
    ]
    urls.extend(generate_guide_pages(site_url, today))
    urls.extend(generate_area_pages(site_url, shops, today))
    urls.extend(generate_station_pages(site_url, shops, today))
    urls.extend(generate_shop_pages(site_url, shops, editorial, today))
    urls.extend(generate_news_pages(site_url, news, today))
    update_llms_txt(site_url, shops, news)
    return urls


if __name__ == "__main__":
    generated = generate_all()
    print(f"Generated {len(generated)} URLs successfully.")
