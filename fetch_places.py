#!/usr/bin/env python3
"""
東京チャイマップ｜Google Places API (New) 合法自動取得スクリプト（雛形）
- 無断スクレイピングは行わず、Google Maps Platform 公式API経由で
  評価・レビュー件数・営業時間・公式帰属リンクを取得します。
- 実行には環境変数 GOOGLE_PLACES_API_KEY が必要です（課金・API有効化は本人承認後）。
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHOPS_JS = ROOT / "shops.js"
OUT_JS = ROOT / "places_cache.js"


def load_shops():
    raw = SHOPS_JS.read_text(encoding="utf-8").split(" = ", 1)[1]
    return json.loads(raw)


def search_place(api_key: str, query: str) -> dict:
    url = "https://places.googleapis.com/v1/places:searchText"
    payload = json.dumps({"textQuery": query, "languageCode": "ja"}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": (
                "places.id,places.displayName,places.rating,"
                "places.userRatingCount,places.googleMapsUri,"
                "places.regularOpeningHours.weekdayDescriptions,"
                "places.photos"
            ),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as res:
        data = json.loads(res.read().decode("utf-8"))
        return (data.get("places") or [{}])[0]


def fetch_photo_uri(api_key: str, photo_name: str) -> str:
    url = f"https://places.googleapis.com/v1/{photo_name}/media?maxWidthPx=800&skipHttpRedirect=true"
    req = urllib.request.Request(url, headers={"X-Goog-Api-Key": api_key})
    with urllib.request.urlopen(req, timeout=15) as res:
        data = json.loads(res.read().decode("utf-8"))
        return data.get("photoUri", "")


def main():
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        print(
            "GOOGLE_PLACES_API_KEY が未設定です。\n"
            "Google Cloud で Places API (New) を有効化後、キーを設定して実行してください。\n"
            "例: GOOGLE_PLACES_API_KEY=xxx python3 fetch_places.py"
        )
        sys.exit(0)

    shops = load_shops()
    cache = {}
    for s in shops:
        pref = (s.get("pref") or {}).get("value", "東京都")
        addr = s["address"]["value"]
        full_addr = addr if addr.startswith(pref) else pref + addr
        q = f"{full_addr} {s['name']['value']}"
        try:
            place = search_place(api_key, q)
            photos = place.get("photos") or []
            photo_url = ""
            photo_attr = "Powered by Google"
            if photos:
                pname = photos[0].get("name", "")
                if pname:
                    photo_url = fetch_photo_uri(api_key, pname)
                attrs = photos[0].get("authorAttributions") or []
                if attrs and attrs[0].get("displayName"):
                    photo_attr = f"Photo by {attrs[0]['displayName']} / Google"
            cache[s["id"]] = {
                "rating": place.get("rating"),
                "userRatingCount": place.get("userRatingCount"),
                "googleMapsUri": place.get("googleMapsUri"),
                "photoUrl": photo_url,
                "photoAttribution": photo_attr,
                "hours": (place.get("regularOpeningHours") or {}).get("weekdayDescriptions", []),
                "attribution": "Powered by Google",
            }
            print("OK:", s["id"], "rating:", place.get("rating"), "photo:", bool(photo_url))
        except Exception as e:
            print("ERR:", s["id"], e)
    OUT_JS.write_text(
        "window.placesCache = " + json.dumps(cache, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Updated {OUT_JS} ({len(cache)} shops)")


if __name__ == "__main__":
    main()
