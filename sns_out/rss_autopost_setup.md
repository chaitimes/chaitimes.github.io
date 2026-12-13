# CHAI TIMES｜方法B（RSS連携・開発者登録不要）自動投稿セットアップ

登録メールアドレス：`tsumasns@gmail.com`

すでにサイト側から以下の **Nano Banana 自撮り風写真付き RSS フィード** が毎日 07:00 JST に自動配信される状態になっています：

- **Instagram 用 RSS**：`https://hiroyuki0217-lgtm.github.io/tokyo-chai-map/feed_ig.xml`
- **X 用 RSS（140字最適化）**：`https://hiroyuki0217-lgtm.github.io/tokyo-chai-map/feed_x.xml`
- **共通 RSS**：`https://hiroyuki0217-lgtm.github.io/tokyo-chai-map/feed.xml`

---

## 1. Buffer を使う場合（一番かんたん・無料枠で X ＋ Instagram 連携可）
1. `https://login.buffer.com/signup` に `tsumasns@gmail.com` で登録
2. **Channels** から作成した X と Instagram（プロアカウント）を接続
3. **Publishing → Feeds（または Zapier/Make/RSS連携）**、もしくは以下の Make.com を使うと Buffer の無料枠でも完全自動投稿できます

## 2. Make.com を使う場合（無料枠 月1,000オペレーション・完全自動）
1. `https://www.make.com/en/register` に `tsumasns@gmail.com` で登録
2. **Scenarios → Create a new scenario** → 下部メニュー「`...`」→ **Import Blueprint**
3. [make_rss_to_x_ig_blueprint.json](./make_rss_to_x_ig_blueprint.json) を読み込む
4. **Instagram for Business** モジュールに Instagram アカウントを接続し、X にも投稿したい場合は右側に **Buffer** または **HTTP/X** モジュールを1つ繋ぐ
5. 左下の **Scheduling** を ON（1日1回、例：毎日 07:30 JST）にして完了！

## 3. IFTTT を使う場合（スマホから3分で設定）
1. `https://ifttt.com/join` に `tsumasns@gmail.com` で登録
2. **Create → If This: RSS Feed (New feed item)**
   - Feed URL に `https://hiroyuki0217-lgtm.github.io/tokyo-chai-map/feed_x.xml` を入力
3. **Then That: X (Post a tweet with image)** または **Buffer (Add to queue)** を選択して完了！
