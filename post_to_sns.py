#!/usr/bin/env python3
"""
CHAI TIMES（チャイタイムズ）｜X・Instagram 自動投稿スクリプト（標準ライブラリのみ）
- 環境変数（GitHub Actions Secrets 等）が設定されている場合のみ、API 経由で自動投稿します。
  - X (Twitter) API v2 (OAuth 1.0a):
      X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET
  - Instagram Graph API (ビジネス/クリエイターアカウント):
      IG_USER_ID, IG_ACCESS_TOKEN
- sns_out/posted_state.json に投稿済みニュースIDを記録し、重複投稿を防ぎます。
- APIキー未設定時はエラー終了せず、必要な環境変数と設定方法を表示して安全にスキップします。
"""
import argparse
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import fetch_news_rss
import generate_sns_posts

ROOT = Path(__file__).resolve().parent
NEWS_JS = ROOT / "news.js"
SHOPS_JS = ROOT / "shops.js"
SNS_DIR = ROOT / "sns_out"
STATE_FILE = SNS_DIR / "posted_state.json"

SITE_URL = "https://chaitimes.github.io/"
DEFAULT_IG_IMAGE = "https://chaitimes.github.io/hero-main.jpg"
JST = timezone(timedelta(hours=9))


def load_state() -> Dict[str, Any]:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"x_posted_ids": [], "ig_posted_ids": [], "last_run": None}


def save_state(state: Dict[str, Any]) -> None:
    SNS_DIR.mkdir(parents=True, exist_ok=True)
    state["last_run"] = datetime.now(JST).strftime("%Y.%m.%d %H:%M JST")
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def percent_encode(s: str) -> str:
    return urllib.parse.quote(str(s), safe="~")


def build_oauth1_header(
    method: str,
    url: str,
    consumer_key: str,
    consumer_secret: str,
    access_token: str,
    access_secret: str,
) -> str:
    oauth_params = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": access_token,
        "oauth_version": "1.0",
    }
    param_str = "&".join(f"{percent_encode(k)}={percent_encode(v)}" for k, v in sorted(oauth_params.items()))
    base_str = f"{method.upper()}&{percent_encode(url)}&{percent_encode(param_str)}"
    signing_key = f"{percent_encode(consumer_secret)}&{percent_encode(access_secret)}"
    sig = base64.b64encode(
        hmac.new(signing_key.encode("utf-8"), base_str.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")
    oauth_params["oauth_signature"] = sig
    header_val = ", ".join(f'{percent_encode(k)}="{percent_encode(v)}"' for k, v in sorted(oauth_params.items()))
    return f"OAuth {header_val}"


def post_to_x(text: str, dry_run: bool = False) -> Optional[str]:
    ck = os.getenv("X_API_KEY", "").strip()
    cs = os.getenv("X_API_SECRET", "").strip()
    at = os.getenv("X_ACCESS_TOKEN", "").strip()
    ats = os.getenv("X_ACCESS_SECRET", "").strip()
    if not all([ck, cs, at, ats]):
        print("[SKIP X] 環境変数 X_API_KEY / X_API_SECRET / X_ACCESS_TOKEN / X_ACCESS_SECRET が未設定です。")
        return None
    if dry_run:
        print(f"[DRY-RUN X] Would post:\n{text}")
        return "dry-run"

    url = "https://api.twitter.com/2/tweets"
    auth = build_oauth1_header("POST", url, ck, cs, at, ats)
    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": auth,
            "Content-Type": "application/json",
            "User-Agent": "ChaiTimesBot/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            data = json.loads(res.read().decode("utf-8"))
            tweet_id = (data.get("data") or {}).get("id")
            print(f"[OK X] Posted tweet id={tweet_id}")
            return tweet_id
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", "ignore")
        print(f"[WARN X] HTTP {e.code}: {err_body}")
        return None


def post_to_instagram(image_url: str, caption: str, dry_run: bool = False) -> Optional[str]:
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    ig_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    if not ig_user_id or not ig_token:
        print("[SKIP IG] 環境変数 IG_USER_ID / IG_ACCESS_TOKEN が未設定です。")
        return None
    if dry_run:
        print(f"[DRY-RUN IG] Would post image={image_url}\ncaption={caption[:100]}...")
        return "dry-run"

    # Step 1: Create media container
    create_url = f"https://graph.facebook.com/v21.0/{urllib.parse.quote(ig_user_id)}/media"
    create_data = urllib.parse.urlencode({
        "image_url": image_url,
        "caption": caption,
        "access_token": ig_token,
    }).encode("utf-8")
    try:
        req1 = urllib.request.Request(create_url, data=create_data, method="POST")
        with urllib.request.urlopen(req1, timeout=20) as r1:
            c_res = json.loads(r1.read().decode("utf-8"))
            creation_id = c_res.get("id")
        if not creation_id:
            print(f"[WARN IG] Failed to get creation_id: {c_res}")
            return None

        # Step 2: Publish media container
        pub_url = f"https://graph.facebook.com/v21.0/{urllib.parse.quote(ig_user_id)}/media_publish"
        pub_data = urllib.parse.urlencode({
            "creation_id": creation_id,
            "access_token": ig_token,
        }).encode("utf-8")
        req2 = urllib.request.Request(pub_url, data=pub_data, method="POST")
        with urllib.request.urlopen(req2, timeout=20) as r2:
            p_res = json.loads(r2.read().decode("utf-8"))
            media_id = p_res.get("id")
            print(f"[OK IG] Published media id={media_id}")
            return media_id
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", "ignore")
        print(f"[WARN IG] HTTP {e.code}: {err_body}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="CHAI TIMES X・Instagram 自動投稿スクリプト")
    parser.add_argument("--dry-run", action="store_true", help="実投稿せず内容のみ確認する")
    args = parser.parse_args()

    news = fetch_news_rss.parse_js_array(NEWS_JS.read_text(encoding="utf-8"))
    news_sorted = sorted(news, key=lambda x: fetch_news_rss.date_sort_key(x.get("date", "")), reverse=True)
    state = load_state()

    x_posted = set(state.get("x_posted_ids") or [])
    ig_posted = set(state.get("ig_posted_ids") or [])

    target_x = next((n for n in news_sorted if n.get("id") not in x_posted), news_sorted[0] if news_sorted else None)
    target_ig = next((n for n in news_sorted if n.get("id") not in ig_posted), news_sorted[0] if news_sorted else None)

    if target_x:
        clean_title, _ = fetch_news_rss.split_title_and_source(target_x["title"], "")
        import re as _re
        x_slug = _re.sub(r"[^a-zA-Z0-9_-]", "-", str(target_x["id"])).strip("-")
        x_text = generate_sns_posts.format_x_post(
            "【今日のチャイニュース】",
            clean_title,
            f"{SITE_URL}news/{x_slug}.html",
            "#チャイ #CHAITIMES",
        )
        res_x = post_to_x(x_text, dry_run=args.dry_run)
        if res_x and not args.dry_run:
            x_posted.add(target_x["id"])
            state["x_posted_ids"] = list(x_posted)[-100:]

    if target_ig:
        clean_title, pub = fetch_news_rss.split_title_and_source(target_ig["title"], "")
        aff = target_ig.get("affiliate") or {}
        ig_img = aff.get("img") if str(aff.get("img", "")).startswith("https://") else DEFAULT_IG_IMAGE
        import re as _re
        ig_slug = _re.sub(r"[^a-zA-Z0-9_-]", "-", str(target_ig["id"])).strip("-")
        ig_caption = (
            f"☕ {clean_title}（{pub}）\n\n"
            f"{target_ig.get('summary', '')}\n\n"
            f"おすすめアイテム：{aff.get('title', '')}\n"
            f"続きと全国のチャイ専門店ガイドはプロフィールのリンク（CHAI TIMES）へ。\n"
            f"{SITE_URL}news/{ig_slug}.html\n\n"
            f"#チャイ #マサラチャイ #チャイ専門店 #おうちチャイ #CHAITIMES"
        )
        res_ig = post_to_instagram(ig_img, ig_caption, dry_run=args.dry_run)
        if res_ig and not args.dry_run:
            ig_posted.add(target_ig["id"])
            state["ig_posted_ids"] = list(ig_posted)[-100:]

    if not args.dry_run:
        save_state(state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
