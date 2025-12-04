import asyncio
from api.qsp_client_async import QSPClientAsync


async def main():
    client = QSPClientAsync()
    # 1. テキスト送信
    await client.send_text("こんにちは！これは Stage117 の MAC 付き暗号通信テストです。")
    # 2. ファイル送信（sample_message.txt を使用）
    await client.send_file("sample_message.txt")


if __name__ == "__main__":
    asyncio.run(main())
