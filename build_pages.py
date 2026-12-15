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
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import quote

import fetch_news_rss

ROOT = Path(__file__).resolve().parent
SHOPS_JS = ROOT / "shops.js"
EDITORIAL_JS = ROOT / "editorial.js"
NEWS_JS = ROOT / "news.js"
JST = timezone(timedelta(hours=9))

PREF_SLUGS = {
    "東京都": "tokyo",
    "大阪府": "osaka",
    "京都府": "kyoto",
    "神奈川県": "kanagawa",
    "愛知県": "aichi",
    "福岡県": "fukuoka",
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
                "dateModified": today,
                "author": {"@type": "Organization", "name": "CHAI TIMES編集部"},
                "publisher": {"@type": "Organization", "name": "CHAI TIMES編集部"},
                "mainEntityOfPage": canon,
            },
        ]
        if faq_ld_entities:
            graph.append({"@type": "FAQPage", "mainEntity": faq_ld_entities})

        body = f"""
<article>
  <header class="seo-hero">
    <p class="seo-eyebrow">{esc(g["eyebrow"])}</p>
    <h1 class="seo-h1">{esc(g["title"])}</h1>
    <p class="seo-lead">{esc(g["lead"])}</p>
    <div class="seo-meta"><span>最終更新：{esc(today)}</span><span>CHAI TIMES編集部</span></div>
  </header>
  {sec_html}
  {faq_html}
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

        aff_html = ""
        if isinstance(aff, dict) and aff.get("title"):
            aff_img = aff.get("img", "")
            img_tag = f'<img src="{esc(aff_img)}" alt="{esc(aff.get("title"))}" loading="lazy">' if aff_img else ""
            amz = f'<a class="seo-btn seo-btn-primary" href="{esc(aff["amazon"])}" target="_blank" rel="noopener noreferrer sponsored">Amazonで見る ↗</a>' if aff.get("amazon") else ""
            rak = f'<a class="seo-btn seo-btn-outline" href="{esc(aff["rakuten"])}" target="_blank" rel="noopener noreferrer sponsored">楽天で見る ↗</a>' if aff.get("rakuten") else ""
            aff_html = f"""
<section class="seo-card">
  <h2>おうちで楽しめる関連チャイアイテム（PR）</h2>
  <div class="aff-box">
    {img_tag}
    <div class="aff-box-body">
      <strong>{esc(aff.get("title"))}</strong>
      <div class="seo-actions">{amz}{rak}</div>
    </div>
  </div>
</section>
"""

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
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", iso_date):
            iso_date = today

        ld = {
            "@context": "https://schema.org",
            "@graph": [
                breadcrumb_ld([("ホーム", f"{site_url}/"), ("ニュース一覧", idx_canon), (clean_t, canon)]),
                {
                    "@type": "NewsArticle",
                    "headline": clean_t,
                    "datePublished": iso_date,
                    "dateModified": iso_date,
                    "description": desc,
                    "author": {"@type": "Organization", "name": "CHAI TIMES編集部"},
                    "publisher": {"@type": "Organization", "name": "CHAI TIMES編集部"},
                    "mainEntityOfPage": canon,
                },
            ],
        }
        html_doc = render_shell(
            title=f"{clean_t} | CHAI TIMES",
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


def update_llms_txt(site_url: str, shops: List[Dict[str, Any]], news: List[Dict[str, Any]]) -> None:
    guide_lines = "\n".join(f"- [{g['short_title']}]({site_url}/guides/{g['slug']}.html): {g['description']}" for g in GUIDES)
    area_lines = "\n".join(f"- [{pref}のチャイ専門店]({site_url}/area/{slug}.html)" for pref, slug in PREF_SLUGS.items())
    content = f"""# CHAI TIMES（チャイタイムズ）

> 日本全国のチャイ専門ニュース・本格マサラチャイの作り方・アーユルヴェーダ6大スパイス図鑑・全国{len(shops)}店舗のチャイ専門店ガイドを提供する専門メディア。

## 公式サイト・公式SNS
- Website: {site_url}/
- Official X: https://x.com/chaitimes_jp
- Sitemap: {site_url}/sitemap.xml
- ニュースアーカイブ（{len(news)}件）: {site_url}/news/index.html
- 全国のチャイ専門店一覧（{len(shops)}店舗）: {site_url}/area/index.html

## 特集・完全ガイド
{guide_lines}

## 都道府県別チャイ専門店ガイド
{area_lines}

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
        (f"{site_url}/index.html", today, "daily", "0.9"),
    ]
    urls.extend(generate_guide_pages(site_url, today))
    urls.extend(generate_area_pages(site_url, shops, today))
    urls.extend(generate_shop_pages(site_url, shops, editorial, today))
    urls.extend(generate_news_pages(site_url, news, today))
    update_llms_txt(site_url, shops, news)
    return urls


if __name__ == "__main__":
    generated = generate_all()
    print(f"Generated {len(generated)} URLs successfully.")
