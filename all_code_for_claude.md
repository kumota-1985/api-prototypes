# API Prototypes Project Source Code for Claude

This document contains the entire directory structure and source code of the project. You can copy and paste this into Claude to let it analyze the whole codebase.

## Directory Structure
```text
api-prototypes/
├── main.py
├── requirements.txt
├── test_apis.py
└── routers/
    ├── r01_markdown_converter.py
    ├── r02_json_extractor.py
    ├── r03_audio_preprocessor.py
    ├── r04_freemarket_fetcher.py
    ├── r05_subsidy_fetcher.py
    ├── r06_tech_detector.py
    ├── r07_zip_to_address.py
    ├── r08_disposable_email.py
    ├── r09_pdf_generator.py
    └── r10_ogp_generator.py
```

---

## 1. main.py
```python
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
```

---

## 2. requirements.txt
```text
fastapi
uvicorn
pydantic
httpx
beautifulsoup4
markdownify
pillow
reportlab
pydub
python-multipart
jinja2
```

---

## 3. test_apis.py
```python
import httpx
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_root():
    print("Testing Root...")
    r = httpx.get(f"{BASE_URL}/")
    print(r.json())
    assert r.status_code == 200

def test_markdown_converter():
    print("\nTesting Markdown Converter...")
    payload = {"url": "https://example.com"}
    r = httpx.post(f"{BASE_URL}/markdown-converter/convert", json=payload)
    data = r.json()
    print("Title:", data.get("title"))
    print("Markdown length:", len(data.get("markdown", "")))
    assert r.status_code == 200

def test_freemarket_fetcher():
    print("\nTesting Freemarket Fetcher...")
    r = httpx.get(f"{BASE_URL}/freemarket/search?keyword=Switch")
    data = r.json()
    print("Avg Price:", data.get("average_price"))
    print("Total Items:", data.get("total_results"))
    assert r.status_code == 200

def test_zipcode():
    print("\nTesting Zipcode Converter...")
    # ローカル辞書
    r1 = httpx.get(f"{BASE_URL}/zipcode/address?zipcode=1050011")
    print("Local 1050011:", r1.json().get("full_address"))
    assert r1.status_code == 200
    
    # 外部フォールバック (東京タワー近辺以外の郵便番号、例：100-0005)
    r2 = httpx.get(f"{BASE_URL}/zipcode/address?zipcode=1000005")
    print("External 1000005:", r2.json().get("full_address"))
    assert r2.status_code == 200

def test_ogp_generator():
    print("\nTesting OGP Generator...")
    r = httpx.get(f"{BASE_URL}/ogp-generator/generate?title=Test+Title&subtitle=Demo+Subtitle")
    assert r.status_code == 200
    with open("test_ogp.png", "wb") as f:
        f.write(r.content)
    print("OGP image saved to test_ogp.png")

if __name__ == "__main__":
    try:
        test_root()
        test_markdown_converter()
        test_freemarket_fetcher()
        test_zipcode()
        test_ogp_generator()
        print("\nAll integration tests passed successfully!")
    except Exception as e:
        print(f"\nTest failed: {str(e)}")
        sys.exit(1)
```

---

## 4. routers/r01_markdown_converter.py
```python
import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, HttpUrl
from bs4 import BeautifulSoup
import markdownify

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
async def convert_url_to_markdown(request: MarkdownConvertRequest):
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(request.url, headers=headers)
            response.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Webページの取得に失敗しました: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"通信エラーが発生しました: {str(e)}")

    html_content = response.text
    soup = BeautifulSoup(html_content, "html.parser")

    noise_selectors = [
        "header", "footer", "nav", "aside", "noscript", "script", "style", "iframe",
        ".ads", ".ad", "#ads", "#ad", ".footer", ".header", ".navigation", ".sidebar",
        "[role='banner']", "[role='navigation']", "[role='contentinfo']"
    ]
    for selector in noise_selectors:
        for element in soup.select(selector):
            element.decompose()

    title = soup.title.string.strip() if soup.title else "No Title"

    main_content = soup.find("main") or soup.find("article") or soup.find("body")
    if not main_content:
        main_content = soup

    md_text = markdownify.markdownify(
        str(main_content),
        heading_style="ATX",
        strip=["a", "img"]
    ).strip()

    lines = md_text.split("\n")
    cleaned_lines = []
    prev_empty = False
    for line in lines:
        if line.strip() == "":
            if not prev_empty:
                cleaned_lines.append("")
                prev_empty = True
        else:
            cleaned_lines.append(line)
            prev_empty = False
    
    final_md = "\n".join(cleaned_lines)

    return MarkdownConvertResponse(
        title=title,
        markdown=final_md,
        word_count=len(final_md)
    )
```

---

## 5. routers/r02_json_extractor.py
```python
import os
import json
import base64
from typing import List, Optional
import httpx
from fastapi import APIRouter, File, UploadFile, Form, Header, HTTPException

router = APIRouter(
    prefix="/json-extractor",
    tags=["02. 非構造化データJSON抽出"],
)

@router.post("/extract")
async def extract_structured_json(
    file: UploadFile = File(..., description="解析したいPDF、画像、またはテキストファイル"),
    schema_keys: str = Form(..., description="抽出したい項目のキー（カンマ区切り、例: company_name, date, total_amount）"),
    openai_api_key: Optional[str] = Header(None, alias="X-OpenAI-API-Key", description="OpenAI APIキー")
):
    keys = [k.strip() for k in schema_keys.split(",") if k.strip()]
    if not keys:
        raise HTTPException(status_code=400, detail="schema_keysが指定されていないか、空です。")

    content = await file.read()
    file_type = file.content_type or ""

    api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")

    if not api_key:
        mock_data = {}
        for key in keys:
            key_lower = key.lower()
            if "name" in key_lower:
                mock_data[key] = f"株式会社デモテクノロジー (ファイル: {file.filename})"
            elif "date" in key_lower:
                mock_data[key] = "2026-06-21"
            elif "amount" in key_lower or "price" in key_lower or "total" in key_lower:
                mock_data[key] = 12800
            elif "email" in key_lower:
                mock_data[key] = "demo@example.com"
            elif "address" in key_lower:
                mock_data[key] = "東京都千代田区大手町1-1-1"
            else:
                mock_data[key] = f"ダミー値 ({key})"
        
        return {
            "status": "success",
            "mode": "demo_mock",
            "message": "APIキーが指定されていないため、ダミーデータを返却しています。",
            "data": mock_data
        }

    is_image = file_type.startswith("image/")
    
    properties = {key: {"type": "string", "description": f"Extract the value for {key}"} for key in keys}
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

    system_prompt = (
        "You are an expert document analyzer. Extract the requested fields from the provided document. "
        "Return the output exactly matching the JSON schema. If a value is not found, output an empty string or null."
    )
    
    if is_image:
        base64_image = base64.b64encode(content).decode("utf-8")
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Extract the following keys: {', '.join(keys)}"},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{file_type};base64,{base64_image}"}
                    }
                ]
            }
        ]
    else:
        try:
            text_content = content.decode("utf-8")
        except UnicodeDecodeError:
            text_content = f"[Binary/PDF content - length {len(content)} bytes.]"

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Document content:\n{text_content}\n\nExtract the following keys: {', '.join(keys)}"
            }
        ]

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": messages,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": json_schema
                    },
                    "temperature": 0.0
                }
            )
            response.raise_for_status()
            res_json = response.json()
            extracted_str = res_json["choices"][0]["message"]["content"]
            extracted_data = json.loads(extracted_str)

            return {
                "status": "success",
                "mode": "live_openai",
                "data": extracted_data
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
```

---

## 6. routers/r03_audio_preprocessor.py
```python
import io
import shutil
import tempfile
from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from fastapi.responses import StreamingResponse, FileResponse
from pydub import AudioSegment
from pydub.silence import split_on_silence

router = APIRouter(
    prefix="/audio-preprocessor",
    tags=["03. 音声ノイズ・無音カット"],
)

@router.post("/strip-silence")
async def strip_silence(
    file: UploadFile = File(..., description="無音をカットしたい音声ファイル（MP3, WAVなど）"),
    silence_thresh: int = Form(-50, description="無音と判定するしきい値（dB）"),
    min_silence_len: int = Form(1000, description="無音の最小長さ（ミリ秒）"),
    keep_silence: int = Form(200, description="残す無音のバッファ時間（ミリ秒）")
):
    file_extension = file.filename.split(".")[-1] if file.filename else "mp3"
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as temp_input:
        shutil.copyfileobj(file.file, temp_input)
        temp_input_path = temp_input.name

    temp_output_path = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}").name

    try:
        try:
            sound = AudioSegment.from_file(temp_input_path, format=file_extension)
        except Exception as e:
            return FileResponse(
                path=temp_input_path,
                media_type=file.content_type or "audio/mpeg",
                filename=f"warning_original_{file.filename}",
                headers={
                    "X-Audio-Warning": f"ffmpeg error. Returned original. Error: {str(e)}"
                }
            )

        chunks = split_on_silence(
            sound,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh,
            keep_silence=keep_silence
        )

        if chunks:
            output_sound = chunks[0]
            for chunk in chunks[1:]:
                output_sound += chunk
        else:
            output_sound = sound

        output_sound.export(temp_output_path, format=file_extension)

        return FileResponse(
            path=temp_output_path,
            media_type=file.content_type or "audio/mpeg",
            filename=f"processed_{file.filename}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
```

---

## 7. routers/r04_freemarket_fetcher.py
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
    random.seed(seed)
    
    base_price = 10000
    if "iphone" in keyword.lower():
        base_price = 70000
    elif "switch" in keyword.lower():
        base_price = 28000
    elif "ps5" in keyword.lower():
        base_price = 55000
    else:
        base_price = 1000 + (seed % 49) * 1000

    platforms = ["メルカリ", "ヤフオク", "ラクマ"]
    if platform:
        if platform.lower() == "mercari":
            platforms = ["メルカリ"]
        elif platform.lower() in ["yahoo", "yahuoku"]:
            platforms = ["ヤフオク"]
        elif platform.lower() == "rakuma":
            platforms = ["ラクマ"]

    items = []
    prices = []
    
    for i in range(1, 21):
        plat = random.choice(platforms)
        price = int(base_price * random.uniform(0.7, 1.3))
        price = (price // 10) * 10
        prices.append(price)
        
        status = "sold" if random.random() > 0.3 else "active"
        adjectives = ["【美品】", "即購入OK！", "中古品 ", "動作確認済み ", ""]
        adj = random.choice(adjectives)
        title = f"{adj}{keyword} {i}"
        
        items.append(ProductItem(
            platform=plat,
            title=title,
            price=price,
            status=status,
            url=f"https://example.com/item/{plat}/{i}"
        ))

    prices.sort()
    avg_price = int(sum(prices) / len(prices))
    median_price = prices[len(prices) // 2]
    min_price = prices[0]
    max_price = prices[-1]

    random.seed()

    return MarketPriceSummary(
        keyword=keyword,
        average_price=avg_price,
        median_price=median_price,
        min_price=min_price,
        max_price=max_price,
        total_results=len(items),
        items=items
    )
```

---

## 8. routers/r05_subsidy_fetcher.py
```python
from typing import List, Optional
from fastapi import APIRouter, Query
from pydantic import BaseModel

router = APIRouter(
    prefix="/subsidies",
    tags=["05. 自治体補助金情報"],
)

class SubsidyItem(BaseModel):
    id: str
    title: str
    organization: str
    target_area: str
    max_amount: str
    category: str
    application_period: str
    url: str

SAMPLE_SUBSIDIES = [
    SubsidyItem(
        id="sub_001",
        title="IT導入補助金 2026",
        organization="独立行政法人 中小企業基盤整備機構",
        target_area="全国",
        max_amount="最大450万円",
        category="IT導入・業務効率化",
        application_period="2026年4月1日 〜 2026年12月25日",
        url="https://example.go.jp/it-hojo"
    ),
    SubsidyItem(
        id="sub_002",
        title="ものづくり・商業・サービス生産性向上促進補助金",
        organization="中小企業庁",
        target_area="全国",
        max_amount="最大1250万円",
        category="設備投資・新製品開発",
        application_period="2026年5月10日 〜 2026年9月30日",
        url="https://example.go.jp/monodukuri"
    ),
    SubsidyItem(
        id="sub_003",
        title="小規模事業者持続化補助金",
        organization="日本商工会議所",
        target_area="全国",
        max_amount="最大200万円",
        category="販路開拓・PR支援",
        application_period="常時受付（次回締切: 2026年8月15日）",
        url="https://example.go.jp/jizokuka"
    ),
    SubsidyItem(
        id="sub_004",
        title="東京都 中小企業等による感染症対策・BCP策定支援助成金",
        organization="東京都中小企業振興公社",
        target_area="東京都",
        max_amount="最大100万円 (助成率1/2)",
        category="BCP・安全対策",
        application_period="2026年6月1日 〜 2026年11月30日",
        url="https://example.tokyo.jp/bcp-josei"
    ),
    SubsidyItem(
        id="sub_005",
        title="大阪府 企業主導型創業支援事業補助金",
        organization="大阪府 産業労働部",
        target_area="大阪府",
        max_amount="最大300万円 (助成率2/3)",
        category="創業・スタートアップ",
        application_period="2026年7月1日 〜 2026年8月31日",
        url="https://example.osaka.jp/sogyo"
    ),
    SubsidyItem(
        id="sub_006",
        title="福岡市 スタートアップ立地促進補助金",
        organization="福岡市 経済観光文化局",
        target_area="福岡県",
        max_amount="月額賃料の1/2",
        category="創業・スタートアップ",
        application_period="2026年4月1日 〜 2027年3月31日",
        url="https://example.fukuoka.jp/startup-rent"
    )
]

@router.get("/list", response_model=List[SubsidyItem])
async def list_subsidies(
    area: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None)
):
    filtered = SAMPLE_SUBSIDIES.copy()
    if area:
        filtered = [item for item in filtered if area.lower() in item.target_area.lower() or item.target_area == "全国"]
    if category:
        filtered = [item for item in filtered if category.lower() in item.category.lower()]
    if keyword:
        keyword_lower = keyword.lower()
        filtered = [
            item for item in filtered 
            if keyword_lower in item.title.lower() 
            or keyword_lower in item.organization.lower()
        ]
    return filtered
```

---

## 9. routers/r06_tech_detector.py
```python
import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict

router = APIRouter(
    prefix="/tech-detector",
    tags=["06. テクノロジー検出"],
)

class TechDetectResponse(BaseModel):
    url: str
    detected_technologies: List[str]
    headers_info: Dict[str, str]

@router.get("/detect", response_model=TechDetectResponse)
async def detect_technologies(url: str = Query(...)):
    try:
        headers = {
            "User-Agent": "Mozilla/5.0"
        }
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch site: {str(e)}")

    html = response.text.lower()
    resp_headers = {k.lower(): v.lower() for k, v in response.headers.items()}
    detected = []

    if "wp-content" in html or "wp-includes" in html:
        detected.append("WordPress")
    if "cdn.shopify.com" in html:
        detected.append("Shopify")
    if "_next/static" in html:
        detected.append("Next.js")
    elif "react" in html:
        detected.append("React")
    if "tailwindcss" in html:
        detected.append("Tailwind CSS")
    if "google-analytics.com" in html or "googletagmanager.com" in html:
        detected.append("Google Analytics")
    if "js.stripe.com" in html:
        detected.append("Stripe")

    server = resp_headers.get("server", "")
    if "nginx" in server:
        detected.append("Nginx")
    elif "cloudflare" in server:
        detected.append("Cloudflare")

    info_headers = {
        "Server": response.headers.get("Server", "Unknown"),
        "X-Powered-By": response.headers.get("X-Powered-By", "Unknown"),
        "Content-Type": response.headers.get("Content-Type", "Unknown"),
    }

    return TechDetectResponse(
        url=url,
        detected_technologies=list(set(detected)),
        headers_info=info_headers
    )
```

---

## 10. routers/r07_zip_to_address.py
```python
import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List

router = APIRouter(
    prefix="/zipcode",
    tags=["07. 郵便番号⇄住所"],
)

class AddressInfo(BaseModel):
    zipcode: str
    pref: str
    city: str
    town: str
    full_address: str

LOCAL_ZIP_DB = {
    "1000001": AddressInfo(zipcode="1000001", pref="東京都", city="千代田区", town="千代田", full_address="東京都千代田区千代田"),
    "1050011": AddressInfo(zipcode="1050011", pref="東京都", city="港区", town="芝公園", full_address="東京都港区芝公園"),
    "6008216": AddressInfo(zipcode="6008216", pref="京都府", city="京都市下京区", town="東塩小路町", full_address="京都府京都市下京区東塩小路町"),
    "5420071": AddressInfo(zipcode="5420071", pref="大阪府", city="大阪市中央区", town="道頓堀", full_address="大阪府大阪市中央区道頓堀"),
}

@router.get("/address", response_model=AddressInfo)
async def get_address_by_zip(zipcode: str = Query(...)):
    clean_zip = zipcode.replace("-", "").strip()
    if clean_zip in LOCAL_ZIP_DB:
        return LOCAL_ZIP_DB[clean_zip]

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"https://zipcloud.ibsnet.co.jp/api/search?zipcode={clean_zip}")
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == 200 and data.get("results"):
                res = data["results"][0]
                return AddressInfo(
                    zipcode=clean_zip,
                    pref=res["address1"],
                    city=res["address2"],
                    town=res["address3"],
                    full_address=f"{res['address1']}{res['address2']}{res['address3']}"
                )
            else:
                raise HTTPException(status_code=404, detail="Address not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 11. routers/r08_disposable_email.py
```python
import uuid
import httpx
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict

router = APIRouter(
    prefix="/disposable-email",
    tags=["08. 使い捨てメール＆Webhook"],
)

class CreateEmailRequest(BaseModel):
    webhook_url: str

class CreateEmailResponse(BaseModel):
    email_id: str
    email_address: str
    webhook_url: str

class SimulateEmailRequest(BaseModel):
    email_id: str
    sender: str
    subject: str
    body: str

EMAIL_DB: Dict[str, str] = {}

@router.post("/create", response_model=CreateEmailResponse)
async def create_disposable_email(request: CreateEmailRequest):
    if not request.webhook_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid Webhook URL")
    email_id = str(uuid.uuid4())[:8]
    email_address = f"demo_{email_id}@disposable.example.com"
    EMAIL_DB[email_id] = request.webhook_url
    return CreateEmailResponse(email_id=email_id, email_address=email_address, webhook_url=request.webhook_url)

async def send_webhook_task(webhook_url: str, payload: dict):
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(webhook_url, json=payload)
    except Exception:
        pass

@router.post("/simulate-receive")
async def simulate_receive_email(request: SimulateEmailRequest, background_tasks: BackgroundTasks):
    if request.email_id not in EMAIL_DB:
        raise HTTPException(status_code=404, detail="email_id not found")
    webhook_url = EMAIL_DB[request.email_id]
    payload = {
        "event": "email_received",
        "email_id": request.email_id,
        "sender": request.sender,
        "subject": request.subject,
        "body": request.body,
        "received_at": "2026-06-21T00:00:00Z"
    }
    background_tasks.add_task(send_webhook_task, webhook_url, payload)
    return {"status": "accepted", "transferred_payload": payload}
```

---

## 12. routers/r09_pdf_generator.py
```python
import tempfile
from typing import List
from fastapi import APIRouter, HTTPException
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

@router.post("/invoice")
async def generate_invoice_pdf(request: CreateInvoiceRequest):
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf_path = temp_file.name

    try:
        doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(name="TitleStyle", parent=styles["Heading1"], fontSize=24, leading=28, textColor=colors.HexColor("#1A365D"), spaceAfter=15)
        normal_style = ParagraphStyle(name="NormalStyle", parent=styles["Normal"], fontSize=10, leading=14, textColor=colors.HexColor("#2D3748"))
        bold_style = ParagraphStyle(name="BoldStyle", parent=normal_style, fontName="Helvetica-Bold")

        story = []
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 10))

        meta_data = [
            [Paragraph(f"<b>From:</b><br/>{request.company_name}", normal_style), Paragraph(f"<b>Invoice No:</b> {request.invoice_number}<br/><b>Date:</b> {request.date}", normal_style)],
            [Paragraph(f"<b>To:</b><br/>{request.client_name}", normal_style), ""]
        ]
        meta_table = Table(meta_data, colWidths=[270, 270])
        meta_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("SPAN", (0, 1), (1, 1)),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        table_data = [[Paragraph("<b>Description</b>", bold_style), Paragraph("<b>Qty</b>", bold_style), Paragraph("<b>Unit Price</b>", bold_style), Paragraph("<b>Total</b>", bold_style)]]
        subtotal = 0.0
        for item in request.items:
            total_item = item.quantity * item.unit_price
            subtotal += total_item
            table_data.append([Paragraph(item.description, normal_style), Paragraph(str(item.quantity), normal_style), Paragraph(f"${item.unit_price:,.2f}", normal_style), Paragraph(f"${total_item:,.2f}", normal_style)])

        tax = subtotal * 0.10
        grand_total = subtotal + tax

        table_data.append(["", "", Paragraph("<b>Subtotal</b>", normal_style), Paragraph(f"${subtotal:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Tax (10%)</b>", normal_style), Paragraph(f"${tax:,.2f}", normal_style)])
        table_data.append(["", "", Paragraph("<b>Grand Total</b>", bold_style), Paragraph(f"${grand_total:,.2f}", bold_style)])

        items_table = Table(table_data, colWidths=[300, 50, 90, 100])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -4), 0.5, colors.HexColor("#CBD5E0")),
            ("LINEABOVE", (2, -3), (3, -1), 1, colors.HexColor("#1A365D")),
        ]))
        story.append(items_table)
        story.append(Spacer(1, 30))
        story.append(Paragraph("Thank you for your business!", bold_style))

        doc.build(story)
        return FileResponse(path=pdf_path, media_type="application/pdf", filename=f"invoice_{request.invoice_number}.pdf")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 13. routers/r10_ogp_generator.py
```python
import io
import os
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from PIL import Image, ImageDraw, ImageFont

router = APIRouter(
    prefix="/ogp-generator",
    tags=["10. 動的OGP画像生成"],
)

def get_japanese_font(font_size: int):
    font_paths = [
        "C:\\Windows\\Fonts\\meiryo.ttc",
        "C:\\Windows\\Fonts\\msgothic.ttc",
        "C:\\Windows\\Fonts\\yuGothM.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, font_size, index=0)
            except IOError:
                continue
    return ImageFont.load_default()

@router.get("/generate")
async def generate_ogp(
    title: str = Query(...),
    subtitle: str = Query(""),
    theme_color: str = Query("1A365D"),
    bg_color: str = Query("F7FAFC")
):
    def hex_to_rgb(hex_str):
        hex_str = hex_str.lstrip("#")
        return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

    try:
        rgb_theme = hex_to_rgb(theme_color)
        rgb_bg = hex_to_rgb(bg_color)
    except Exception:
        rgb_theme = (26, 54, 93)
        rgb_bg = (247, 250, 252)

    img = Image.new("RGB", (1200, 630), rgb_bg)
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, 30, 630], fill=rgb_theme)
    draw.ellipse([1000, -100, 1300, 200], fill=None, outline=rgb_theme, width=4)
    draw.ellipse([-100, 500, 200, 800], fill=None, outline=rgb_theme, width=4)

    title_font = get_japanese_font(60)
    subtitle_font = get_japanese_font(32)

    max_chars = 20
    title_lines = []
    for i in range(0, len(title), max_chars):
        title_lines.append(title[i:i+max_chars])

    y_offset = 220
    for line in title_lines:
        draw.text((100, y_offset), line, fill=rgb_theme, font=title_font)
        y_offset += 80

    if subtitle:
        y_offset += 20
        draw.text((100, y_offset), subtitle, fill=(100, 110, 120), font=subtitle_font)

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="image/png")
```
