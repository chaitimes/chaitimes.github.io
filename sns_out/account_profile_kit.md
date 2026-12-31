# CHAI TIMES（チャイタイムズ）SNSアカウント設定＆自動投稿セットアップガイド

登録メールアドレス：`tsumasns@gmail.com`

---

## 1. X（旧Twitter）推奨プロフィール設定
- **新規登録URL**：`https://x.com/i/flow/signup`
- **名前**：`CHAI TIMES（チャイタイムズ）｜チャイ専門メディア`
- **ユーザー名候補**：`@chaitimes_jp`（使用済みなら `@tokyo_chai_times` / `@chaitimes_tea`）
- **自己紹介文（160字以内）**：
```text
チャイの新店舗・チェーン新作・スイーツ・おうちチャイの最新ニュースと全国33店舗のチャイ専門店ガイドを毎日発信中☕✨ #チャイ #マサラチャイ
```
- **Webサイト**：`https://chaitimes.github.io/`

---

## 2. Instagram 推奨プロフィール設定（プロアカウント推奨）
- **新規登録URL**：`https://www.instagram.com/accounts/emailsignup/`
- **名前**：`CHAI TIMES｜チャイ専門ニュース＆お店ガイド`
- **ユーザーネーム**：`chaitimes_official`（設定済み：`https://www.instagram.com/chaitimes_official/`）
- **自己紹介文（150字以内）**：
```text
☕ チャイの最新ニュース＆全国のお店ガイド
・新店舗オープン / 大手チェーン新作
・おうちで本格チャイの茶葉・シロップ紹介
👇 全ニュース＆全国33店舗マップはこちら
```
- **Webサイト**：`https://chaitimes.github.io/`
- **自動投稿のための切替**：「設定」→「アカウントの種類とツール」→「プロアカウント（クリエイター/ビジネス）に切り替える」→ Facebookページとリンク

---

## 3. 自動投稿の2つの接続方法（どちらか選ぶだけで毎日自動投稿）

### 方法A：GitHub Actions 直接API投稿（`post_to_sns.py` 稼働済み）
X Developer Portal / Meta for Developers で取得したキーを GitHub Secrets に登録すると、毎日 07:00 JST に `daily-update.yml` が自動で X と Instagram に投稿します。
```bash
gh secret set X_API_KEY --repo chaitimes/chaitimes.github.io
gh secret set X_API_SECRET --repo chaitimes/chaitimes.github.io
gh secret set X_ACCESS_TOKEN --repo chaitimes/chaitimes.github.io
gh secret set X_ACCESS_SECRET --repo chaitimes/chaitimes.github.io
gh secret set IG_USER_ID --repo chaitimes/chaitimes.github.io
gh secret set IG_ACCESS_TOKEN --repo chaitimes/chaitimes.github.io
```

### 方法B：RSS連携サービス（Buffer / Make / IFTTT 等・開発者登録不要）
サイトが標準 RSS 2.0 フィードを配信しているため、アカウント作成後すぐに以下の URL を登録するだけで自動投稿が動きます：
- **RSSフィードURL**：`https://chaitimes.github.io/feed.xml`
- **X 用 RSS**：`https://chaitimes.github.io/feed_x.xml`
- **Instagram 用 RSS**：`https://chaitimes.github.io/feed_ig.xml`
