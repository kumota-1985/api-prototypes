from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import (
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

app = FastAPI(
    title="APIビジネス・プロトタイプ集",
    description="2026年のAPIトレンドに基づく10のAPIプロトタイプです。Swagger UIから手軽に各APIをお試しいただけます。",
    version="1.0.0"
)

# CORSの設定 (ローカル検証や外部フロントエンドからの呼び出しを許可)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ルーターの登録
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
