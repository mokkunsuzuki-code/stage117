import asyncio
from api.qsp_server_async import QSPServerAsync


async def main():
    server = QSPServerAsync()
    await server.start()


if __name__ == "__main__":
    asyncio.run(main())
