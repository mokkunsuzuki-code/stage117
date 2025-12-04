# qsp_server_async.py
# QSP-117 Async Server (TEXT + FILE + MAC Verify)

import asyncio
import json
import hashlib
from pathlib import Path

from qsp_core.qsp_108_protocol import qsp108_decrypt, QSP108Ciphertext
from qsp_core.key_manager import derive_mac_key, calc_mac

# デモ用 QKD 鍵
DEMO_QKD_KEY = b"0" * 32


class QSPServerAsync:
    def __init__(self, host: str = "127.0.0.1", port: int = 50244):
        self.host = host
        self.port = port

    async def start(self):
        server = await asyncio.start_server(
            self._handle_client, self.host, self.port
        )
        addr = ", ".join(str(s.getsockname()) for s in server.sockets)
        print(f"[Server] Running on {addr}")
        async with server:
            await server.serve_forever()

    async def _read_exactly(self, reader: asyncio.StreamReader, n: int) -> bytes:
        try:
            data = await reader.readexactly(n)
        except asyncio.IncompleteReadError:
            raise EOFError
        return data

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername")
        print(f"[Server] Client connected: {peer}")

        mac_key = derive_mac_key(DEMO_QKD_KEY)
        mac_hasher = None
        out_fp = None
        out_path = None

        base_dir = Path("received_stage117")
        base_dir.mkdir(exist_ok=True)

        try:
            while True:
                # 4 バイト: header_len
                try:
                    header_len_bytes = await self._read_exactly(reader, 4)
                except EOFError:
                    break
                header_len = int.from_bytes(header_len_bytes, "big")

                # ヘッダ JSON
                header_json = await self._read_exactly(reader, header_len)
                header = json.loads(header_json.decode("utf-8"))

                # 8 バイト: payload_len
                payload_len_bytes = await self._read_exactly(reader, 8)
                payload_len = int.from_bytes(payload_len_bytes, "big")

                # ペイロード
                payload = await self._read_exactly(reader, payload_len)

                mtype = header.get("type")

                if mtype == "MSG":
                    # テキストメッセージの復号
                    cipher_obj = QSP108Ciphertext.from_json(payload.decode("utf-8"))
                    pt = qsp108_decrypt(DEMO_QKD_KEY, cipher_obj)
                    text = pt.decode("utf-8")
                    print(f"[Server] TEXT from client: {text}")

                elif mtype == "CHUNK":
                    # ファイルチャンク
                    if mac_hasher is None:
                        mac_hasher = hashlib.sha256()
                        fname = header.get("filename", "unknown.bin")
                        out_path = base_dir / fname
                        out_fp = out_path.open("wb")
                        print(f"[Server] Start receiving FILE: {fname}")

                    mac_hasher.update(payload)

                    cipher_obj = QSP108Ciphertext.from_json(payload.decode("utf-8"))
                    pt = qsp108_decrypt(DEMO_QKD_KEY, cipher_obj)
                    out_fp.write(pt)

                    print(f"[Server] Received CHUNK seq={header.get('seq')}")

                elif mtype == "MAC":
                    # MAC 検証
                    if mac_hasher is None:
                        print("[Server] MAC received but no file chunks. Ignored.")
                        continue

                    mac_recv = payload
                    digest = mac_hasher.digest()
                    mac_calc = calc_mac(mac_key, digest)

                    ok = mac_recv == mac_calc
                    if ok:
                        print(f"[Server] MAC Verified: OK (file={out_path})")
                    else:
                        print(f"[Server] MAC mismatch! File may be corrupted. (file={out_path})")

                    if out_fp is not None:
                        out_fp.close()
                        out_fp = None
                    mac_hasher = None

                else:
                    print(f"[Server] Unknown frame type: {mtype}")

        except EOFError:
            print("[Server] Connection closed by client.")
        finally:
            if out_fp is not None:
                out_fp.close()
            writer.close()
            await writer.wait_closed()
            print("[Server] Client disconnected.")
