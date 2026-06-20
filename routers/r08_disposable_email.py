import uuid
import httpx
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, HttpUrl
from typing import Dict, Optional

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

# メモリ内簡易データベース (実運用では Redis などが望ましい)
# { email_id: webhook_url }
EMAIL_DB: Dict[str, str] = {}

@router.post("/create", response_model=CreateEmailResponse)
async def create_disposable_email(request: CreateEmailRequest):
    """
    一時的な使い捨てメールアドレス（シミュレーション用）を発行し、
    そのアドレスにメールが届いた際に通知するWebhook URLを登録します。
    """
    # 簡易検証
    if not request.webhook_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="有効なWebhook URL (http/https) を指定してください。")

    email_id = str(uuid.uuid4())[:8]  # 簡易的な8桁ID
    email_address = f"demo_{email_id}@disposable.example.com"
    
    EMAIL_DB[email_id] = request.webhook_url
    
    return CreateEmailResponse(
        email_id=email_id,
        email_address=email_address,
        webhook_url=request.webhook_url
    )

async def send_webhook_task(webhook_url: str, payload: dict):
    """バックグラウンドでWebhookを送信するタスク"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 登録されたWebhookに対してPOST送信
            response = await client.post(webhook_url, json=payload)
            print(f"Webhook sent to {webhook_url}. Status: {response.status_code}")
    except Exception as e:
        print(f"Failed to send webhook to {webhook_url}: {str(e)}")

@router.post("/simulate-receive")
async def simulate_receive_email(
    request: SimulateEmailRequest, 
    background_tasks: BackgroundTasks
):
    """
    【デモ・テスト用】作成した使い捨てメールアドレスへのメール受信をシミュレートします。
    呼び出されると、事前に登録されたWebhook URLへメールデータが非同期でPOST転送されます。
    """
    if request.email_id not in EMAIL_DB:
        raise HTTPException(status_code=404, detail="指定されたemail_idが見つかりません。")

    webhook_url = EMAIL_DB[request.email_id]

    payload = {
        "event": "email_received",
        "email_id": request.email_id,
        "sender": request.sender,
        "subject": request.subject,
        "body": request.body,
        "received_at": "2026-06-21T00:00:00Z" # 固定または現在時刻
    }

    # Webhookの送信をバックグラウンドタスクとして追加（レスポンスを即座に返すため）
    background_tasks.add_task(send_webhook_task, webhook_url, payload)

    return {
        "status": "accepted",
        "message": f"メール受信を受理しました。Webhook URL ({webhook_url}) へデータを転送します。",
        "transferred_payload": payload
    }
