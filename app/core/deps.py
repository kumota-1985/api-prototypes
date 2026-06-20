import httpx
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

# グローバルなレートリミッターインスタンスの設定
# キーにはクライアントのIPアドレスを使用
limiter = Limiter(key_func=get_remote_address)

async def get_http_client(request: Request) -> httpx.AsyncClient:
    """
    FastAPIのRequestオブジェクトに紐付けられた、
    アプリケーション内で共有のhttpx.AsyncClient接続プールインスタンスを返却します。
    """
    client = getattr(request.app.state, "http_client", None)
    if client is None:
        # フォールバック (主にテスト等でlifespanが走らない場合の対応)
        client = httpx.AsyncClient(timeout=10.0)
    return client
