# API Prototypes Project Source Code (Production Refactored)

This document contains the entire directory structure and source code of the project. You can copy and paste this into Claude to let it analyze the whole codebase.

## Directory Structure
```text
api-prototypes/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── deps.py
│   │   └── security.py
│   └── routers/
│       ├── r01_markdown_converter.py
│       ├── r02_json_extractor.py
│       ├── r03_audio_preprocessor.py
│       ├── r04_freemarket_fetcher.py
│       ├── r05_subsidy_fetcher.py
│       ├── r06_tech_detector.py
│       ├── r07_zip_to_address.py
│       ├── r08_disposable_email.py
│       ├── r09_pdf_generator.py
│       └── r10_ogp_generator.py
├── requirements.txt
└── tests/
    ├── conftest.py
    └── test_endpoints.py
```

---

## 1. app/main.py
```python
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
```

---

## 2. app/core/deps.py
```python
import httpx
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

async def get_http_client(request: Request) -> httpx.AsyncClient:
    client = getattr(request.app.state, "http_client", None)
    if client is None:
        client = httpx.AsyncClient(timeout=10.0)
    return client
```

---

## 3. app/core/security.py
```python
import socket
import ipaddress
from urllib.parse import urlparse
from fastapi import HTTPException

def is_safe_url(url: str) -> bool:
    try:
        parsed_url = urlparse(url)
        host = parsed_url.hostname
        if not host:
            return False

        host_lower = host.lower()
        if host_lower in ["localhost", "localhost.localdomain"]:
            return False

        addr_infos = socket.getaddrinfo(host, None)
        for item in addr_infos:
            ip_str = item[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_unspecified
            ):
                return False
        return True
    except Exception:
        return False

def validate_safe_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URLのスキームは http:// または https:// である必要があります。")
    if not is_safe_url(url):
        raise HTTPException(status_code=400, detail="指定されたURLへのリクエストはセキュリティポリシーにより禁止されています。")
    return url
```

---

## 4. app/routers/r01_markdown_converter.py
```python
import httpx
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from bs4 import BeautifulSoup
import markdownify

from app.core.deps import get_http_client
from app.core.security import validate_safe_url

router = APIRouter(
    prefix="/markdown-converter",
    tags=["01. RAG用Markdown変換"],
)

class MarkdownConvertRequest(BaseModel):
    url: str

class MarkdownConvertResponse(BaseModel):
    title: str
    markdown: str
    word_count: int

@router.post("/convert", response_model=MarkdownConvertResponse)
async def convert_url_to_markdown(
    request: MarkdownConvertRequest,
    client: httpx.AsyncClient = Depends(get_http_client)
):
    safe_url = validate_safe_url(request.url)
    try:
        headers = {
            "User-Agent": "Mozilla/5.0"
        }
        response = await client.get(safe_url, headers=headers)
        response.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    html_content = response.text
    soup = BeautifulSoup(html_content, "html.parser")
    noise_selectors = ["header", "footer", "nav", "aside", "noscript", "script", "style", "iframe"]
    for selector in noise_selectors:
        for element in soup.select(selector):
            element.decompose()

    title = soup.title.string.strip() if soup.title else "No Title"
    main_content = soup.find("main") or soup.find("article") or soup.find("body") or soup
    md_text = markdownify.markdownify(str(main_content), heading_style="ATX", strip=["a", "img"]).strip()

    return MarkdownConvertResponse(title=title, markdown=md_text, word_count=len(md_text))
```

---

## 5. app/routers/r02_json_extractor.py
```python
import os
import json
import base64
from typing import Optional
import httpx
from fastapi import APIRouter, File, UploadFile, Form, Header, HTTPException, Depends, Request

from app.core.deps import get_http_client, limiter

router = APIRouter(
    prefix="/json-extractor",
    tags=["02. 非構造化データJSON抽出"],
)

@router.post("/extract")
@limiter.limit("10/minute")
async def extract_structured_json(
    request: Request,
    file: UploadFile = File(...),
    schema_keys: str = Form(...),
    openai_api_key: Optional[str] = Header(None, alias="X-OpenAI-API-Key"),
    client: httpx.AsyncClient = Depends(get_http_client)
):
    keys = [k.strip() for k in schema_keys.split(",") if k.strip()]
    if not keys:
        raise HTTPException(status_code=400, detail="schema_keys is empty")

    content = await file.read()
    file_type = file.content_type or ""
    api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")

    if not api_key:
        mock_data = {key: f"Dummy {key}" for key in keys}
        return {"status": "success", "mode": "demo_mock", "data": mock_data}

    is_image = file_type.startswith("image/")
    properties = {key: {"type": "string"} for key in keys}
    json_schema = {
        "name": "extracted_data",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": properties,
            "required": keys,
            "additionalProperties": False
        }
    }

    if is_image:
        base64_image = base64.b64encode(content).decode("utf-8")
        messages = [
            {"role": "user", "content": [
                {"type": "text", "text": f"Extract: {', '.join(keys)}"},
                {"type": "image_url", "image_url": {"url": f"data:{file_type};base64,{base64_image}"}}
            ]}
        ]
    else:
        messages = [
            {"role": "user", "content": f"Extract {', '.join(keys)} from:\n{content.decode('utf-8', errors='ignore')}"}
        ]

    try:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini",
                "messages": messages,
                "response_format": {"type": "json_schema", "json_schema": json_schema},
                "temperature": 0.0
            }
        )
        response.raise_for_status()
        res_json = response.json()
        extracted_data = json.loads(res_json["choices"][0]["message"]["content"])
        return {"status": "success", "mode": "live_openai", "data": extracted_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 6. app/routers/r03_audio_preprocessor.py
```python
import os
import shutil
import tempfile
from fastapi import APIRouter, File, UploadFile, Form, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydub import AudioSegment
from pydub.silence import split_on_silence

router = APIRouter(
    prefix="/audio-preprocessor",
    tags=["03. 音声ノイズ・無音カット"],
)

def cleanup_file(filepath: str):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        print(f"Error deleting temp file {filepath}: {str(e)}")

@router.post("/strip-silence")
def strip_silence(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    silence_thresh: int = Form(-50),
    min_silence_len: int = Form(1000),
    keep_silence: int = Form(200)
):
    file_extension = file.filename.split(".")[-1] if file.filename else "mp3"
    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}")
    temp_input.close()
    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}")
    temp_output.close()

    with open(temp_input.name, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    try:
        try:
            sound = AudioSegment.from_file(temp_input.name, format=file_extension)
        except Exception as e:
            return FileResponse(
                path=temp_input.name,
                media_type=file.content_type or "audio/mpeg",
                filename=f"warning_{file.filename}",
                headers={"X-Audio-Warning": f"ffmpeg error. Error: {str(e)}"}
            )

        chunks = split_on_silence(sound, min_silence_len=min_silence_len, silence_thresh=silence_thresh, keep_silence=keep_silence)
        output_sound = chunks[0] if chunks else sound
        if chunks:
            for chunk in chunks[1:]:
                output_sound += chunk

        output_sound.export(temp_output.name, format=file_extension)
        return FileResponse(path=temp_output.name, media_type=file.content_type or "audio/mpeg", filename=f"processed_{file.filename}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 7. app/routers/r04_freemarket_fetcher.py
```python
import random
from typing import List, Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel

router = APIRouter(
    prefix="/freemarket",
    tags=["04. フリマ横断価格相場"],
)

class ProductItem(BaseModel):
    platform: str
    title: str
    price: int
    status: str
    url: str

class MarketPriceSummary(BaseModel):
    keyword: str
    average_price: int
    median_price: int
    min_price: int
    max_price: int
    total_results: int
    items: List[ProductItem]

@router.get("/search", response_model=MarketPriceSummary)
async def search_market_price(
    keyword: str = Query(...),
    platform: Optional[str] = Query(None)
):
    seed = sum(ord(c) for c in keyword)
    local_rand = random.Random(seed)
    base_price = 10000
    if "iphone" in keyword.lower():
        base_price = 70000
    elif "switch" in keyword.lower():
        base_price = 28000

    platforms = ["メルカリ", "ヤフオク", "ラクマ"]
    if platform:
        if platform.lower() == "mercari":
            platforms = ["メルカリ"]

    items = []
    prices = []
    for i in range(1, 21):
        plat = local_rand.choice(platforms)
        price = int(base_price * local_rand.uniform(0.7, 1.3))
        price = (price // 10) * 10
        prices.append(price)
        items.append(ProductItem(
            platform=plat,
            title=f"{keyword} {i}",
            price=price,
            status="sold" if local_rand.random() > 0.3 else "active",
            url=f"https://example.com/item/{plat}/{i}"
        ))

    prices.sort()
    return MarketPriceSummary(
        keyword=keyword,
        average_price=int(sum(prices) / len(prices)),
        median_price=prices[len(prices) // 2],
        min_price=prices[0],
        max_price=prices[-1],
        total_results=len(items),
        items=items
    )
```

---

## 8. app/routers/r09_pdf_generator.py
```python
import os
import tempfile
from typing import List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

router = APIRouter(
    prefix="/pdf-generator",
    tags=["09. HTMLからのPDF生成"],
)

class InvoiceItem(BaseModel):
    description: str
    quantity: int
    unit_price: float

class CreateInvoiceRequest(BaseModel):
    company_name: str
    client_name: str
    invoice_number: str
    date: str
    items: List[InvoiceItem]

def cleanup_file(filepath: str):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        print(f"Error deleting temp file: {str(e)}")

@router.post("/invoice")
def generate_invoice_pdf(request: CreateInvoiceRequest, background_tasks: BackgroundTasks):
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = temp_file.name
    temp_file.close()

    background_tasks.add_task(cleanup_file, pdf_path)

    try:
        doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(name="TitleStyle", parent=styles["Heading1"], fontSize=24, leading=28, textColor=colors.HexColor("#1A365D"))
        normal_style = ParagraphStyle(name="NormalStyle", parent=styles["Normal"], fontSize=10, leading=14)

        story = [Paragraph("INVOICE", title_style), Spacer(1, 10)]
        table_data = [[Paragraph("Description", normal_style), Paragraph("Qty", normal_style), Paragraph("Price", normal_style), Paragraph("Total", normal_style)]]
        
        subtotal = 0.0
        for item in request.items:
            tot = item.quantity * item.unit_price
            subtotal += tot
            table_data.append([Paragraph(item.description, normal_style), Paragraph(str(item.quantity), normal_style), Paragraph(f"${item.unit_price:.2f}", normal_style), Paragraph(f"${tot:.2f}", normal_style)])

        table_data.append(["", "", Paragraph("Grand Total", normal_style), Paragraph(f"${subtotal:.2f}", normal_style)])
        items_table = Table(table_data, colWidths=[300, 50, 90, 100])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("GRID", (0, 0), (-1, -2), 0.5, colors.HexColor("#CBD5E0")),
        ]))
        story.append(items_table)
        doc.build(story)

        return FileResponse(path=pdf_path, media_type="application/pdf", filename=f"invoice_{request.invoice_number}.pdf")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```
