# qsp_client_async.py
# QSP-117 Async Client (TEXT + FILE + MAC)

import asyncio
import hashlib
from pathlib import Path
import json

from qsp_core.qsp_108_protocol import qsp108_encrypt
from qsp_core.key_manager import derive_mac_key, calc_mac
from transport.file_large import encrypt_large_file
from transport.message_frame import build_frame

# デモ用 QKD 鍵（32バイト固定）
DEMO_QKD_KEY = b"0" * 32


class QSPClientAsync:
    def __init__(self, host: str = "127.0.0.1", port: int = 50244):
        self.host = host
        self.port = port

    async def _open(self):
        reader, writer = await asyncio.open_connection(self.host, self.port)
        print(f"[Client] Connected to {self.host}:{self.port}")
        return reader, writer

    async def send_text(self, text: str):
        """
        小さなテキストメッセージを暗号化して送信
        """
        print("[Client] Sending TEXT...")
        reader, writer = await self._open()

        plaintext = text.encode("utf-8")
        aad = b"MSG:0"
        cipher_obj = qsp108_encrypt(DEMO_QKD_KEY, plaintext, aad)
        payload = cipher_obj.to_json().encode("utf-8")

        header = {
            "protocol_version": "QSP-117",
            "type": "MSG",
            "seq": 0,
            "payload_len": len(payload),
        }

        frame = build_frame(header, payload)
        writer.write(frame)
        await writer.drain()
        print("[Client] TEXT frame sent.")

        writer.close()
        await writer.wait_closed()
        print("[Client] TEXT connection closed.\n")

    async def send_file(self, filepath: str):
        """
        ファイルをチャンク暗号化しながら送信し、
        最後に MAC フレームを送る
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {filepath}")

        print(f"[Client] Sending FILE: {path.name}")
        reader, writer = await self._open()

        mac_key = derive_mac_key(DEMO_QKD_KEY)
        mac_hasher = hashlib.sha256()

        # チャンク送信
        for seq, cipher_obj in encrypt_large_file(DEMO_QKD_KEY, str(path)):
            payload = cipher_obj.to_json().encode("utf-8")
            mac_hasher.update(payload)

            header = {
                "protocol_version": "QSP-117",
                "type": "CHUNK",
                "seq": seq,
                "filename": path.name,
                "payload_len": len(payload),
            }

            frame = build_frame(header, payload)
            writer.write(frame)
            await writer.drain()
            print(f"[Client] Sent CHUNK {seq}")

        # MAC フレーム送信
        digest = mac_hasher.digest()
        mac = calc_mac(mac_key, digest)

        mac_header = {
            "protocol_version": "QSP-117",
            "type": "MAC",
            "seq": -1,
            "filename": path.name,
            "payload_len": len(mac),
        }
        mac_frame = build_frame(mac_header, mac)
        writer.write(mac_frame)
        await writer.drain()
        print("[Client] MAC frame sent.")

        writer.close()
        await writer.wait_closed()
        print("[Client] FILE connection closed.\n")
