SPEC_117 — QSP-117: MAC + Chunk Encryption Integration Protocol
Quantum-Safe Secure Transport — Stage117 Specification

Copyright © 2025 Motohiro Suzuki

1. 目的（Purpose）

Stage117 では、Stage115（非同期基盤）をさらに発展させ、
「完全に改ざん検出できるファイル転送」 を実現する。

目的は次の通り：

チャンク暗号化（QSP-108） の維持

MAC（Message Authentication Code）による完全性保証

ファイル全体の完全性検証

将来の「正式な QSP-TLS 化（Stage118〜）」に備える API 構造の整備

2. 背景（Background）

Stage116 までで以下を達成済み：

暗号化されたチャンク送受信

非同期通信（asyncio）

大容量ファイル送信（10MB〜100MB 以上）安定動作

暗号基盤 QSP-108（AES-256-GCM + HKDF）が完成状態

しかし
「ファイルが途中で書き換えられても気づけない」
という課題が残っている。

これを解決するために Stage117 では：

✔ ファイル全体の MAC を計算し、
✔ MAC を暗号化してサーバーへ送信し、
✔ サーバー側でも再計算して照合する

という「完全性確認」を導入する。

3. 仕様（Specification）
3.1 ファイル送信フロー（クライアント → サーバー）

クライアントはファイルを読み込む

チャンク単位で暗号化（QSP108）

frame(TYPE=FILE, INDEX=x, CHUNK=y) として送信

最後のチャンク送信完了後：
→ ファイル全体の MAC（SHA-256）を計算
→ MAC を QSP108 で暗号化
→ frame(TYPE=MAC) として送信

コネクション終了

3.2 サーバー側フロー（受信 → 検証）

チャンク受信

チャンク復号

一時ファイルに順次追記

MAC フレーム到着

復号して得られた MAC_original

サーバー側で保存したファイルを再計算 → MAC_local

MAC_original == MAC_local

✔ True → ファイル破壊なし（OK）

✘ False → 改ざん検知（NG）

4. メッセージ構造（Message Format）

Stage117 では以下の 3 種を扱う：

🔹 TEXT
TYPE = TEXT  
SEQ  = インクリメントID  
DATA = UTF-8 テキスト  

🔹 FILE（チャンク）
TYPE = FILE  
SEQ  = チャンク番号  
MIME = application/octet-stream  
DATA = 暗号化チャンク

🔹 MAC
TYPE = MAC  
SEQ  = 最終番号  
DATA = 暗号化された MAC (HMAC-SHA256)

5. 暗号仕様（Crypto Specification）
項目	内容
Key Derivation	HKDF-SHA256
Cipher	AES-256-GCM
AEAD AAD	ファイル名 + MIME + seq番号
MAC	HMAC-SHA256（ファイル全体）
QKD key	demo: fixed 32 bytes (後に QKD に置き換える)
6. API 変更点（Stage117）
6.1 クライアント API

send_text()

send_file()

send_mac() ← 新規追加

6.2 サーバー API

handle_text()

handle_file_chunk()

handle_mac() ← 新規追加

verify_integrity() ← MAC 照合関数

7. エラーハンドリング
サーバー：

チャンク欠落

チャンク順序不正

MAC mismatch

復号失敗

クライアント：

ファイル未存在

MAC 送信失敗

途中中断

8. ログ出力方針（Logging Policy）

すべて print() に統一（後に logging にアップグレード）

例：

[Server] Received chunk 5/40
[Server] MAC OK (integrity verified)

9. 将来への拡張（Future Work）

Stage118〜：

完全な QSP-TLS 化

正式な “Handshake” と “SessionID” 付与

multi-client 対応

画像 / PDF / ZIP など MIME 自動判別

QKD のリアル実装（ID-Quantique系）

10. ライセンス（License）

MIT License © 2025 Motohiro Suzuki