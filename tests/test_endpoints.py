import io
import json
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
import httpx

# ==========================================
# 00. Root API
# ==========================================
def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to the API Prototypes Hub!"


# ==========================================
# 01. RAG用Markdown変換 (r01_markdown_converter)
# ==========================================
@patch("httpx.AsyncClient.get")
def test_markdown_converter_success(mock_get, client):
    with patch("app.core.security.is_safe_url", return_value=True):
        # モックレスポンスの設定
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = "<html><head><title>Test Title</title></head><body><main><h1>Hello World</h1><p>Test content.</p></main></body></html>"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        payload = {"url": "https://dummy-site.local"}
        response = client.post("/markdown-converter/convert", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Title"
        assert "Hello World" in data["markdown"]
        assert data["word_count"] > 0

@patch("httpx.AsyncClient.get")
def test_markdown_converter_http_error(mock_get, client):
    with patch("app.core.security.is_safe_url", return_value=True):
        # ターゲットサイトが404を返す場合
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            message="Not Found",
            request=MagicMock(),
            response=mock_response
        )
        mock_get.return_value = mock_response

        payload = {"url": "https://dummy-site.local/not-found"}
        response = client.post("/markdown-converter/convert", json=payload)
        assert response.status_code == 404
        assert "Webページの取得に失敗しました" in response.json()["detail"]

@patch("httpx.AsyncClient.get")
def test_markdown_converter_network_error(mock_get, client):
    with patch("app.core.security.is_safe_url", return_value=True):
        # 通信タイムアウトエラー
        mock_get.side_effect = httpx.ConnectTimeout("Connection timed out")

        payload = {"url": "https://dummy-site.local"}
        response = client.post("/markdown-converter/convert", json=payload)
        assert response.status_code == 500
        assert "通信エラーが発生しました" in response.json()["detail"]

def test_markdown_converter_ssrf_protection(client):
    # ローカルアドレス（SSRF）に対するリクエスト
    payload = {"url": "http://127.0.0.1:8000/docs"}
    response = client.post("/markdown-converter/convert", json=payload)
    assert response.status_code == 400
    assert "禁止されています" in response.json()["detail"]


# ==========================================
# 02. 非構造化データJSON抽出 (r02_json_extractor)
# ==========================================
def test_json_extractor_demo_mode(client):
    # APIキーが無い場合のモックデータ返却テスト
    file_content = b"Sample document text containing date 2026-06-21 and amount 12800."
    files = {"file": ("invoice.txt", io.BytesIO(file_content), "text/plain")}
    data = {"schema_keys": "company_name,date,total_amount"}

    response = client.post("/json-extractor/extract", files=files, data=data)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["mode"] == "demo_mock"
    assert "company_name" in res_data["data"]
    assert res_data["data"]["total_amount"] == 12800

@patch("httpx.AsyncClient.post")
def test_json_extractor_openai_live_success(mock_post, client):
    # OpenAI API呼び出しのモック
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": '{"company_name": "OpenAI Corp", "date": "2026-06-21", "total_amount": "100"}'
                }
            }
        ]
    }
    mock_response.raise_for_status.return_value = None
    mock_post.return_value = mock_response

    file_content = b"Mock PDF Binary"
    files = {"file": ("invoice.pdf", io.BytesIO(file_content), "application/pdf")}
    data = {"schema_keys": "company_name,date,total_amount"}
    headers = {"X-OpenAI-API-Key": "sk-dummy-key-12345"}

    response = client.post("/json-extractor/extract", files=files, data=data, headers=headers)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["mode"] == "live_openai"
    assert res_data["data"]["company_name"] == "OpenAI Corp"

def test_json_extractor_validation_error(client):
    # スキーマキーが空の場合のエラーテスト (値としてスペースを渡して確実にパラメータを送信)
    files = {"file": ("invoice.txt", io.BytesIO(b"data"), "text/plain")}
    data = {"schema_keys": " , "}
    response = client.post("/json-extractor/extract", files=files, data=data)
    assert response.status_code == 400
    assert "schema_keysが指定されていないか、空です。" in response.json()["detail"]


# ==========================================
# 03. 音声ノイズ・無音カット (r03_audio_preprocessor)
# ==========================================
@patch("app.routers.r03_audio_preprocessor.AudioSegment")
@patch("app.routers.r03_audio_preprocessor.split_on_silence")
def test_audio_preprocessor_success(mock_split, mock_audio_class, client):
    # AudioSegmentの読み込みと分割処理のモック
    mock_sound = MagicMock()
    mock_audio_class.from_file.return_value = mock_sound
    
    mock_chunk = MagicMock()
    mock_split.return_value = [mock_chunk]

    audio_bytes = b"fake-audio-bytes"
    files = {"file": ("test.mp3", io.BytesIO(audio_bytes), "audio/mpeg")}
    
    response = client.post("/audio-preprocessor/strip-silence", files=files)
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"

@patch("app.routers.r03_audio_preprocessor.AudioSegment.from_file")
def test_audio_preprocessor_ffmpeg_fallback(mock_from_file, client):
    # ffmpegが無い場合の例外発生シミュレーション
    mock_from_file.side_effect = Exception("ffmpeg not found")

    audio_bytes = b"fake-audio-bytes"
    files = {"file": ("test.wav", io.BytesIO(audio_bytes), "audio/x-wav")}
    
    response = client.post("/audio-preprocessor/strip-silence", files=files)
    assert response.status_code == 200
    assert "X-Audio-Warning" in response.headers
    assert "ffmpeg is not installed" in response.headers["X-Audio-Warning"]


# ==========================================
# 04. フリマ横断価格相場 (r04_freemarket_fetcher)
# ==========================================
def test_freemarket_fetcher_all(client):
    response = client.get("/freemarket/search?keyword=Switch")
    assert response.status_code == 200
    data = response.json()
    assert data["keyword"] == "Switch"
    assert len(data["items"]) == 20
    assert "average_price" in data

def test_freemarket_fetcher_filter(client):
    response = client.get("/freemarket/search?keyword=iPhone&platform=mercari")
    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["platform"] == "メルカリ"


# ==========================================
# 05. 自治体補助金情報 (r05_subsidy_fetcher)
# ==========================================
def test_subsidy_fetcher_all(client):
    response = client.get("/subsidies/list")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0

def test_subsidy_fetcher_filter_area(client):
    response = client.get("/subsidies/list?area=東京都")
    assert response.status_code == 200
    for item in response.json():
        assert "東京都" in item["target_area"] or item["target_area"] == "全国"


# ==========================================
# 06. テクノロジー検出 (r06_tech_detector)
# ==========================================
@patch("httpx.AsyncClient.get")
def test_tech_detector_success(mock_get, client):
    with patch("app.core.security.is_safe_url", return_value=True):
        # WordPressとNginxを検出するHTMLのモック
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '<html><head><meta name="generator" content="WordPress 6.4"></head><body></body></html>'
        mock_response.headers = {"Server": "nginx", "Content-Type": "text/html"}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        response = client.get("/tech-detector/detect?url=https://sample-wp.local")
        assert response.status_code == 200
        data = response.json()
        assert "WordPress" in data["detected_technologies"]
        assert "Nginx (Web Server)" in data["detected_technologies"]

@patch("httpx.AsyncClient.get")
def test_tech_detector_failure(mock_get, client):
    with patch("app.core.security.is_safe_url", return_value=True):
        mock_get.side_effect = httpx.HTTPError("Request failed")
        
        response = client.get("/tech-detector/detect?url=https://broken-url.local")
        assert response.status_code == 500
        assert "Webサイトの取得に失敗しました" in response.json()["detail"]

def test_tech_detector_ssrf_protection(client):
    # SSRFプロテクションテスト
    response = client.get("/tech-detector/detect?url=http://169.254.169.254/latest/meta-data")
    assert response.status_code == 400
    assert "禁止されています" in response.json()["detail"]


# ==========================================
# 07. 郵便番号⇄住所 (r07_zip_to_address)
# ==========================================
def test_zip_to_address_local_db(client):
    # ローカル辞書にある郵便番号
    response = client.get("/zipcode/address?zipcode=1050011")
    assert response.status_code == 200
    data = response.json()
    assert data["pref"] == "東京都"
    assert "芝公園" in data["town"]

@patch("httpx.AsyncClient.get")
def test_zip_to_address_external_fallback(mock_get, client):
    # 外部API呼び出しが必要な郵便番号
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": 200,
        "results": [
            {
                "address1": "東京都",
                "address2": "千代田区",
                "address3": "丸の内"
            }
        ]
    }
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    response = client.get("/zipcode/address?zipcode=1000005")
    assert response.status_code == 200
    data = response.json()
    assert data["pref"] == "東京都"
    assert data["town"] == "丸の内"

def test_zip_to_address_invalid_format(client):
    response = client.get("/zipcode/address?zipcode=123")
    assert response.status_code == 400
    assert "郵便番号は7桁の数字" in response.json()["detail"]


# ==========================================
# 08. 使い捨てメール＆Webhook (r08_disposable_email)
# ==========================================
def test_create_disposable_email_success(client):
    payload = {"webhook_url": "https://callback.local/webhook"}
    response = client.post("/disposable-email/create", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "email_id" in data
    assert "@disposable.example.com" in data["email_address"]

def test_create_disposable_email_invalid_url(client):
    payload = {"webhook_url": "invalid-url"}
    response = client.post("/disposable-email/create", json=payload)
    assert response.status_code == 400

@patch("app.routers.r08_disposable_email.send_webhook_task")
def test_simulate_receive_email_success(mock_task, client):
    # 1. 使い捨てアドレスの作成
    create_response = client.post(
        "/disposable-email/create", 
        json={"webhook_url": "https://callback.local/webhook"}
    )
    email_id = create_response.json()["email_id"]

    # 2. 受信のシミュレーション
    payload = {
        "email_id": email_id,
        "sender": "sender@sender.local",
        "subject": "Hello",
        "body": "This is a body text."
    }
    response = client.post("/disposable-email/simulate-receive", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    
    # バックグラウンドタスクがスケジュールされたか検証
    mock_task.assert_called_once()

def test_simulate_receive_email_not_found(client):
    payload = {
        "email_id": "nonexistent_id",
        "sender": "sender@sender.local",
        "subject": "Hello",
        "body": "This is a body."
    }
    response = client.post("/disposable-email/simulate-receive", json=payload)
    assert response.status_code == 404


# ==========================================
# 09. HTMLからのPDF生成 (r09_pdf_generator)
# ==========================================
def test_pdf_generator_success(client):
    payload = {
        "company_name": "Test Company Ltd",
        "client_name": "John Doe",
        "invoice_number": "INV-2026-001",
        "date": "2026-06-21",
        "items": [
            {"description": "Consulting Service", "quantity": 10, "unit_price": 150.0},
            {"description": "Setup Fee", "quantity": 1, "unit_price": 500.0}
        ]
    }
    response = client.post("/pdf-generator/invoice", json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    # PDFマジックバイト（%PDF）の検証
    assert response.content.startswith(b"%PDF")


# ==========================================
# 10. 動的OGP画像生成 (r10_ogp_generator)
# ==========================================
@patch("app.routers.r10_ogp_generator.os.path.exists")
def test_ogp_generator_success(mock_exists, client):
    # フォント未存在（Linux環境やテスト環境）を想定してImageFont.load_default()をトリガー
    mock_exists.return_value = False

    response = client.get("/ogp-generator/generate?title=Test+Title&subtitle=Demo+Subtitle")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    # PNGファイル署名の検証
    assert response.content.startswith(b"\x89PNG")
