import os
import json
import base64
from typing import List, Optional
import httpx
from fastapi import APIRouter, File, UploadFile, Form, Header, HTTPException, Depends, Request

from app.core.deps import get_http_client, limiter

router = APIRouter(
    prefix="/json-extractor",
    tags=["02. 非構造化データJSON抽出"],
)

@router.post("/extract")
@limiter.limit("10/minute")  # 1分間に最大10回のリクエスト制限（レートリミット）
async def extract_structured_json(
    request: Request, # slowapiがクライアントIP特定や状態管理をするためにRequestオブジェクトが必須
    file: UploadFile = File(..., description="解析したいPDF、画像、またはテキストファイル"),
    schema_keys: str = Form(..., description="抽出したい項目のキー（カンマ区切り、例: company_name, date, total_amount）"),
    openai_api_key: Optional[str] = Header(None, alias="X-OpenAI-API-Key", description="OpenAI APIキー"),
    client: httpx.AsyncClient = Depends(get_http_client)
):
    """
    非構造化ファイルから、指定されたスキーマに沿ったJSONデータをAI（LLM）を用いて抽出します。
    （レートリミットおよび接続プーリングを適用済み）
    """
    keys = [k.strip() for k in schema_keys.split(",") if k.strip()]
    if not keys:
        raise HTTPException(status_code=400, detail="schema_keysが指定されていないか、空です。")

    content = await file.read()
    file_type = file.content_type or ""

    api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")

    if not api_key:
        # デモ用モックデータの生成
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
        # 共有クライアントを使用してOpenAIにPOST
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
            
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"OpenAI APIエラー: {e.response.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"処理中にエラーが発生しました: {str(e)}")
