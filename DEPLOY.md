# 東京チャイマップ｜5分で無料公開＆毎日自動運用ガイド（DEPLOY.md）

この手順書は、**月額0円・サーバー管理不要**で「東京チャイマップ」をインターネット公開し、さらに**毎日自動でニュース収集・アフィリエイト付与・サイトマップ更新**まで回すためのガイドです。

---

## 0. 公開前の事前準備（ローカル確認）

まずはローカルで自動更新パイプラインの動作確認（ドライラン）ができます。

```bash
cd "chai"
python3 auto_update.py --dry-run
```

問題なければ、本番用の更新を実行します（RSS取得 → JSON検証 → `sitemap.xml` 更新 → `TokyoChai.html` 生成）。

```bash
python3 auto_update.py
```

---

## 1. GitHub リポジトリの作成とプッシュ（約2分）

1. GitHub で新しいリポジトリ（例: `tokyo-chai-map`、Public 推奨）を作成します。
2. プロジェクトのルートディレクトリ（`chai/` の1つ上）で以下を実行してプッシュします。

```bash
git init
git add .
git commit -m "Initial commit: Tokyo Chai Map"
git branch -M main
git remote add origin https://github.com/<あなたのGitHubユーザー名>/tokyo-chai-map.git
git push -u origin main
```

---

## 2. 無料公開手順（おすすめ：Cloudflare Pages / 約2分）

### 方法A：Cloudflare Pages（推奨・完全無料・帯域無制限・高速CDN）

1. [Cloudflare Dashboard](https://dash.cloudflare.com/) にログインし、左メニューの **Workers & Pages** → **Create** → **Pages** → **Connect to Git** を選択します。
2. 先ほど作成した `tokyo-chai-map` リポジトリを選択します。
3. ビルド設定を以下のように入力します：
   - **Production branch**: `main`
   - **Framework preset**: `None`
   - **Build command**: （空欄）
   - **Build output directory**: `chai`
4. **Save and Deploy** をクリックします。約30秒〜1分で `https://<プロジェクト名>.pages.dev` に公開されます。
5. 発行されたURLが `https://tokyo-chai-map.pages.dev` 以外の場合は、以下の2か所のURLを公開URLに合わせて更新してください：
   - `chai/robots.txt` の `Sitemap:` 行
   - `.github/workflows/daily-update.yml` の `SITE_URL`

### 方法B：GitHub Pages（完全無料・GitHubだけで完結）

1. GitHub リポジトリの **Settings** → **Pages** を開きます。
2. **Build and deployment** の Source で **Deploy from a branch** を選択します。
3. Branch に `main`、フォルダに `/ (root)` を選択して **Save** をクリックします。
   - ※ ルート直下ではなく `chai/` を公開したい場合は、Cloudflare Pages（方法A）の方が設定がシンプルでおすすめです。

---

## 3. 毎日自動更新（GitHub Actions・無料）の有効化（約1分）

`chai/daily-update.yml` をリポジトリ内の `.github/workflows/daily-update.yml` に配置してプッシュするだけで、**毎日朝 7:00（JST）** に以下が自動実行されます：

1. Google News RSS から最新のチャイニュースを取得し、自動でアフィリエイト商品リンク＆サムネイルを付与
2. `shops.js` / `news.js` のデータ妥当性チェック
3. `sitemap.xml` の `<lastmod>` を最新化
4. `TokyoChai.html` を再生成し、変更があれば自動で `main` ブランチへコミット＆プッシュ（Cloudflare Pages が検知して自動で本番反映）

```bash
mkdir -p .github/workflows
cp chai/daily-update.yml .github/workflows/daily-update.yml
git add .github/workflows/daily-update.yml
git commit -m "ci: enable daily auto update workflow"
git push
```

> **手動テスト**: GitHub リポジトリの **Actions** タブ → **Daily Chai Map Auto Update** → **Run workflow** からいつでも手動実行できます。

---

## 4. Google Search Console 登録（任意・公開後）

1. [Google Search Console](https://search.google.com/search-console) に公開URLを登録します。
2. 左メニューの **サイトマップ** から `sitemap.xml` を送信すると、検索エンジンへのインデックスが早まります。
