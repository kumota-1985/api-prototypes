import httpx
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from typing import List, Dict

from app.core.deps import get_http_client
from app.core.security import validate_safe_url

router = APIRouter(
    prefix="/tech-detector",
    tags=["06. テクノロジー検出"],
)

class TechDetectResponse(BaseModel):
    url: str
    detected_technologies: List[str]
    headers_info: Dict[str, str]

@router.get("/detect", response_model=TechDetectResponse)
async def detect_technologies(
    url: str = Query(..., description="解析したいWebサイトのURL（例: https://wordpress.org）"),
    client: httpx.AsyncClient = Depends(get_http_client)
):
    """
    指定されたURLのWebサイトのHTMLソースおよびレスポンスヘッダーを解析し、
    使用されているWeb技術（WordPress, React, GA等）を検出します。（SSRF対策および接続プーリングを適用済み）
    """
    # 1. SSRF対策としてのURL検証
    safe_url = validate_safe_url(url)

    # 2. 共有HTTPXクライアントによるリクエスト
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = await client.get(safe_url, headers=headers)
        response.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Webサイトの取得に失敗しました: {str(e)}")

    html = response.text.lower()
    resp_headers = {k.lower(): v.lower() for k, v in response.headers.items()}
    
    detected = []

    # CMS・プラットフォームの検出
    if "wp-content" in html or "wp-includes" in html or "generator\" content=\"wordpress" in html:
        detected.append("WordPress")
    if "cdn.shopify.com" in html or "shopify-payment-button" in html:
        detected.append("Shopify")
    if "wixsite.com" in html or "wix-code" in html:
        detected.append("Wix")

    # フロントエンドフレームワーク/ライブラリ
    if "_next/static" in html or "__next" in html:
        detected.append("Next.js")
    elif "react" in html or "data-reactroot" in html:
        detected.append("React")
    if "vue" in html or "v-cloak" in html:
        detected.append("Vue.js")
    if "jquery" in html or "jquery.min.js" in html:
        detected.append("jQuery")

    # CSSフレームワーク
    if "tailwindcss" in html or "tailwind.config" in html:
        detected.append("Tailwind CSS")

    # 解析・マーケティングツール
    if "google-analytics.com" in html or "googletagmanager.com" in html or "gtag(" in html:
        detected.append("Google Analytics")

    # 決済・セキュリティ
    if "js.stripe.com" in html or "stripe-button" in html:
        detected.append("Stripe")

    # HTTPヘッダーからの検出
    server = resp_headers.get("server", "")
    if "nginx" in server:
        detected.append("Nginx (Web Server)")
    elif "cloudflare" in server or "cloudflare" in resp_headers.get("cf-ray", ""):
        detected.append("Cloudflare (CDN/WAF)")
    elif "apache" in server:
        detected.append("Apache (Web Server)")
    
    x_powered_by = resp_headers.get("x-powered-by", "")
    if "next.js" in x_powered_by:
        if "Next.js" not in detected:
            detected.append("Next.js")

    detected = list(set(detected))

    info_headers = {
        "Server": response.headers.get("Server", "Unknown"),
        "X-Powered-By": response.headers.get("X-Powered-By", "Unknown"),
        "Content-Type": response.headers.get("Content-Type", "Unknown"),
    }

    return TechDetectResponse(
        url=url,
        detected_technologies=detected,
        headers_info=info_headers
    )
