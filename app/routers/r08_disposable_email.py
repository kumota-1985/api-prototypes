import uuid
import httpx
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel
from typing import Dict

from app.core.deps import get_http_client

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

# メモリ内簡易データベース
EMAIL_DB: Dict[str, str] = {}

async def send_webhook_task(client: httpx.AsyncClient, webhook_url: str, payload: dict):
    """共有HTTPXクライアントを利用した非同期Webhook送信タスク"""
    try:
        # 共有クライアントを使用してWebhookを送信（接続プールの活用）
        response = await client.post(webhook_url, json=payload)
        print(f"Webhook sent to {webhook_url}. Status: {response.status_code}")
    except Exception as e:
        print(f"Failed to send webhook to {webhook_url}: {str(e)}")

@router.post("/create", response_model=CreateEmailResponse)
async def create_disposable_email(request: CreateEmailRequest):
    """
    一時的な使い捨てメールアドレス（シミュレーション用）を発行し、
    そのアドレスにメールが届いた際に通知するWebhook URLを登録します。
    """
    if not request.webhook_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="有効なWebhook URL (http/https) を指定してください。")

    email_id = str(uuid.uuid4())[:8]
    email_address = f"demo_{email_id}@disposable.example.com"
    
    EMAIL_DB[email_id] = request.webhook_url
    
    return CreateEmailResponse(
        email_id=email_id,
        email_address=email_address,
        webhook_url=request.webhook_url
    )

@router.post("/simulate-receive")
async def simulate_receive_email(
    request: SimulateEmailRequest, 
    background_tasks: BackgroundTasks,
    client: httpx.AsyncClient = Depends(get_http_client)
):
    """
    【デモ・テスト用】作成した使い捨てメールアドレスへのメール受信をシミュレートします。
    (接続プーリングを適用したバックグラウンドWebhook送信を実装)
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
        "received_at": "2026-06-21T00:00:00Z"
    }

    # Webhookタスクに共有HTTPXクライアントを引き渡し
    background_tasks.add_task(send_webhook_task, client, webhook_url, payload)

    return {
        "status": "accepted",
        "message": f"メール受信を受理しました。Webhook URL ({webhook_url}) へデータを転送します。",
        "transferred_payload": payload
    }
