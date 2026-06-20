# hashlibのモンキーパッチ (Python 3.8.xでのReportLabのMD5互換性問題への対応)
import hashlib
original_md5 = hashlib.md5
def patched_md5(*args, **kwargs):
    kwargs.pop("usedforsecurity", None)
    return original_md5(*args, **kwargs)
hashlib.md5 = patched_md5

from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.deps import limiter
from app.routers import (
    r01_markdown_converter,
    r02_json_extractor,
    r03_audio_preprocessor,
    r04_freemarket_fetcher,
    r05_subsidy_fetcher,
    r06_tech_detector,
    r07_zip_to_address,
    r08_disposable_email,
    r09_pdf_generator,
    r10_ogp_generator,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # アプリ起動時に共有HTTPXクライアント接続プールを作成
    limits = httpx.Limits(max_keepalive_connections=15, max_connections=100)
    app.state.http_client = httpx.AsyncClient(limits=limits, timeout=10.0)
    yield
    # アプリ終了時に接続プールを安全にクローズ
    await app.state.http_client.aclose()

app = FastAPI(
    title="本番グレード APIビジネス・ハブ",
    description="2026年のAPIトレンドに基づく10のAPI。クリーンアーキテクチャ、セキュリティ、スケーラビリティが適用されています。",
    version="1.0.0",
    lifespan=lifespan
)

# レートリミッターの設定とエラーハンドラーの登録
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORSの設定 (※本番運用時は特定のドメインのみに制限することを推奨)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 各ルーターの登録
app.include_router(r01_markdown_converter.router)
app.include_router(r02_json_extractor.router)
app.include_router(r03_audio_preprocessor.router)
app.include_router(r04_freemarket_fetcher.router)
app.include_router(r05_subsidy_fetcher.router)
app.include_router(r06_tech_detector.router)
app.include_router(r07_zip_to_address.router)
app.include_router(r08_disposable_email.router)
app.include_router(r09_pdf_generator.router)
app.include_router(r10_ogp_generator.router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to the API Prototypes Hub!",
        "documentation": "/docs"
    }
