# QSP-116 – Chunked Frames & MAC Integrity  
**Quantum-Safe Protocol (QSP) – Chunked Transfer with HMAC**

---

## 1. Overview

QSP-116 は、QSP-115（非同期APIレイヤー）の上に以下の2つの機能を追加する段階である。

1. **フレーム分割・結合（Chunked Transfer）**
2. **HMAC によるフレーム単位の完全性検証（MAC Integrity）**

これにより、QSP プロトコルは

- 大容量データを安全かつ効率的に分割送信できる
- 途中で改ざんされたフレームを検知して破棄できる

という、実運用レベルに近い堅牢性を獲得する。

---

## 2. Architecture

QSP-116 は QSP-115 のフレーム構造を拡張し、  
ヘッダおよび暗号データに対して MAC を付与する。

Application
↓
QSP-API (Async, QSP-115)
↓
QSP-116 Chunk & MAC Layer ← ★本段階
↓
QSP-114 Frame Format
↓
QSP108 Crypto Core
↓
TCP Transport

csharp
コードをコピーする

---

## 3. Frame Format (QSP-116)

### 3.1 拡張ヘッダ

QSP-114 のヘッダに、チャンク転送用のフィールドを追加する。

```jsonc
{
  "protocol_version": "QSP-116",
  "cipher": "QSP-108-AES256GCM",
  "session_id": int,
  "sequence": int,
  "timestamp": epoch,
  "payload_type": "MSG|FILE|BIG",
  "payload_length": int,
  "message_id": int,       // 1つの論理メッセージ / ファイル単位のID
  "chunk_index": int,      // チャンク番号（0,1,2,...）
  "chunk_total": int       // 総チャンク数（単発メッセージの場合は 1）
}
3.2 フレーム全体構造
jsonc
コードをコピーする
{
  "header": { ... 上記ヘッダ ... },

  // QSP108Ciphertext.to_json() による暗号化ペイロード
  "ciphertext": {
    "nonce": "...",
    "tag": "...",
    "ciphertext": "..."
  },

  // HMAC-SHA256(header + ciphertext) の Hex 文字列
  "mac": "abcdef1234..."
}
4. Chunked Transfer Specification
4.1 Small Message / File (非分割)
payload_type = "MSG" または "FILE"

chunk_index = 0

chunk_total = 1

message_id は送信ごとにインクリメント（例: 1, 2, 3, ...）

4.2 Large File / Stream (分割転送)
大容量ファイルおよび将来のストリーミング用途のために、
payload_type = "BIG" を用いる。

クライアント側：

ファイルを固定サイズ（例: 256KB）で分割

1ファイルごとに message_id を決定（連番）

各チャンクに対し

chunk_index を 0 から chunk_total-1 まで付与

chunk_total は総チャンク数

サーバ側：

(session_id, message_id) をキーに一時バッファを管理

chunk_index 順にバイナリを連結し、chunk_total 分揃ったら1ファイルとして完成

完成後、received_<session_id>/message_<message_id>.bin などの名前で保存

5. MAC Integrity (HMAC-SHA256)
5.1 MAC Key
実運用では QKD鍵または鍵導出関数 HKDF により、
暗号鍵と MAC鍵を分離することが望ましい。

本段階（QSP-116）では簡易実装として

text
コードをコピーする
MAC_KEY = HMAC-KEY-DERIVED-FROM(QKD_KEY or DEMO_QKD_KEY)
のように「一貫した MAC 用シークレット」を利用する。

5.2 MAC 計算ルール
MAC は ヘッダ + 暗号化データ を対象に計算する。

text
コードをコピーする
mac_input = JSON-ENCODE(header, sort_keys=True)
            || JSON-ENCODE(ciphertext, sort_keys=True)

mac = HMAC-SHA256(MAC_KEY, mac_input)
mac_hex = mac を16進数文字列にしたもの
header・ciphertext は JSON 文字列に変換し、
sort_keys=True で順序を固定する。

これにより送信側・受信側で同じ mac_input が得られる。

5.3 MAC 検証ルール
受信側は以下を行う：

フレームから header, ciphertext, mac を取り出す

同じ手順で mac_input を生成

expected_mac = HMAC-SHA256(MAC_KEY, mac_input) を計算

expected_mac_hex と受信した mac が一致するか比較

一致すれば復号へ進む。不一致なら 改ざん／破損とみなして破棄 する。

MAC 検証に失敗した場合：

ログに MAC_VERIFY_FAILED を出力

当該フレームは無視し、必要なら上位層にエラー通知する

復号（qsp108_decrypt）は実行しない

6. Error Model (QSP-116)
QSP-115 のエラーモデルに以下を追加する。

エラーコード	説明	対応方針
MAC_VERIFY_FAILED	MAC 不一致。改ざんまたは破損の可能性あり	フレーム破棄、ログ出力
CHUNK_OUT_OF_RANGE	chunk_index が chunk_total の範囲外	フレーム破棄
MISSING_CHUNKS	chunk_total 分揃わないままタイムアウト	部分データ削除、エラー通知
DUPLICATE_CHUNK	同じ (message_id, chunk_index) が再度到着	二重フレームの破棄

7. Compatibility
バージョン	説明
QSP-114	基本ヘッダ仕様。MAC・チャンク機能なし
QSP-115	非同期APIレイヤー。ヘッダは QSP-114 準拠
QSP-116	QSP-115 を拡張し、チャンク＋MAC を追加

QSP-116 対応実装は、protocol_version フィールドを見て
QSP-114/115 と区別可能とする。

8. Implementation Plan (for Stage117)
Stage117 では、この仕様に基づき以下を実装・検証する。

QSPFrame クラスの拡張

mac フィールドの付加

MAC 計算／検証ロジック

JSON 変換時の sort_keys=True 対応

QSPClientAsync の修正

大容量ファイル送信時に message_id, chunk_index, chunk_total を設定

小容量メッセージも chunk_index=0, chunk_total=1 で統一

QSPServerAsync の修正

(session_id, message_id) ごとのチャンクバッファ管理

全チャンク揃った段階で1ファイルとして連結・保存

MAC 検証エラーやチャンク欠落時のエラーハンドリング

動作検証

小容量メッセージ／ファイル送受信

10MB 以上の BIG ファイル送受信

意図的に MAC やチャンクを壊したテストで検出が動作すること

9. License
MIT License © 2025 Motohiro Suzuki
