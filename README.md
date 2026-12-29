# Instagramリール自動投稿
毎日18:47ごろ、`queue/` の承認済み台本を1本選び、動画を作って公式APIで投稿します。

## 初期設定
1. Instagramをプロアカウントにする。
2. Meta for Developersでアプリを作り、InstagramのAPI設定からトークンを発行する。権限は `instagram_business_basic` と `instagram_business_content_publish`。
3. このリポジトリを公開設定にし、Settings → Pages → Source を「GitHub Actions」にする。
4. Settings → Secrets and variables → Actions で登録する。
   - Secret `IG_TOKEN`: 手順2のトークン
   - Secret `GH_PAT`: このリポジトリだけ、Secretsの読み書きだけを許可したfine-grained token（自動延長用。期限が切れたら作り直す）
   - Variable `AUTO_POST`: 最初は `false`
5. Actions →「毎日の投稿」を手動実行し、previewの動画を確認する。
6. `AUTO_POST` を `true` にすると、本当に投稿される。`false` に戻すと止まる。

トークンはチャットやファイルに書かないでください。

## 台本
`"approved": true` のものだけ、ファイル名の順に投稿します。在庫が切れると投稿せず、警告だけ出します。数字は承認前に一次資料で確認してください。
公開リポジトリなので、投稿前の台本も他の人から見えます。

## 制限
GitHubの混雑で時刻が遅れたり、まれに実行されないことがあります。Instagramのアプリ内にある曲は、この方法では付けられません。
