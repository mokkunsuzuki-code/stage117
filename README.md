Stage117 — Quantum-Safe Transport with MAC Integrity Verification
QSP-117: Secure Async File/Text Transport with AES-GCM + HMAC-SHA256

Copyright © 2025 Motohiro Suzuki

🚀 概要（Overview）

Stage117 は量子安全プロトコル QSP の第 117 段階であり、
大容量ファイルの 暗号化送受信（AES-256-GCM） に加えて、
ファイル全体の完全性検証（MAC: HMAC-SHA256） を統合したバージョンです。

これにより、
✔ メッセージ改ざん検知
✔ ファイル破壊・欠落の追跡
✔ 安全な非同期通信
が可能になりました。

🔐 主な技術要素（Key Features）
1. AES-256-GCM（QSP108）によるチャンク暗号化

HKDF-SHA256 による鍵導出

nonce + tag を含む AEAD 方式

チャンクごとの AAD（Associated Data）

2. HMAC-SHA256 によるファイル全体の完全性検証

クライアント側で MAC を計算

暗号化 MAC をサーバーへ送信

サーバー側で再計算して一致を検証

3. 非同期通信（asyncio）

複数チャンクが高速で安全に転送可能

recv-loop / send-loop を独立実行

4. 拡張可能な API 設計

send_text()

send_file()

send_mac()（Stage117 新規）

📁 フォルダ構成（Folder Structure）
stage117/
 ├── api/
 │     ├── qsp_client.py
 │     ├── qsp_client_async.py
 │     ├── qsp_server.py
 │     └── qsp_server_async.py
 ├── qsp_core/
 │     ├── qsp_108_protocol.py
 │     └── key_manager.py
 ├── transport/
 │     ├── message_frame.py
 │     ├── file_small.py
 │     └── file_large.py
 ├── run_client117.py
 ├── run_server117.py
 ├── sample_message.txt
 ├── SPEC_117.md
 └── README.md

▶️ 実行手順（Run Guide）
1. サーバーを起動
python3 run_server117.py

2. クライアントを起動
python3 run_client117.py

ファイル送信例

テキスト送信：sample_message.txt

大容量送信：big_test.bin（任意サイズ）

📦 大容量ファイルのテスト（10MB〜100MB）

以下のコマンドでダミーファイルを生成：

dd if=/dev/urandom of=big_test.bin bs=1m count=10


クライアントコードで以下を設定：

FILE_TO_SEND = "big_test.bin"

🛡 Integrity Verification（完全性検証）

サーバーログ例：

[Server] Received chunk 40/40
[Server] MAC received
[Server] MAC Verified: OK


改ざんされていた場合：

[Server] MAC mismatch! File integrity FAILED.

📜 ライセンス（License）

MIT License © 2025 Motohiro Suzuki