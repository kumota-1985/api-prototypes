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
