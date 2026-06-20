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
    status: str  # "sold" or "active"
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
    keyword: str = Query(..., description="検索したい商品キーワード（例: iPhone 14, Switch）"),
    platform: Optional[str] = Query(None, description="プラットフォーム絞り込み（mercari, yahoo, rakuma など、未指定の場合は全て）")
):
    """
    主要フリマ・オークションサイト（メルカリ、ヤフオク、ラクマ）から指定キーワードの最新取引データを取得し、
    平均価格、最高・最低価格、および商品リストを出力します（※デモ用の動的モックデータを出力します）。
    """
    # デモ用のベース価格をキーワードの長さや文字から適当に決める（一定の一貫性を持たせるため）
    seed = sum(ord(c) for c in keyword)
    random.seed(seed)
    
    base_price = 10000
    if "iphone" in keyword.lower():
        base_price = 70000
    elif "switch" in keyword.lower():
        base_price = 28000
    elif "ps5" in keyword.lower() or "playstation" in keyword.lower():
        base_price = 55000
    elif "book" in keyword.lower() or "本" in keyword:
        base_price = 15000
    else:
        # キーワードの文字コード合計をベース価格にする（1000〜50000の範囲）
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
    
    # 20個のデモアイテムを生成
    for i in range(1, 21):
        plat = random.choice(platforms)
        # 価格のばらつき（base_priceの 70%〜130%）
        price = int(base_price * random.uniform(0.7, 1.3))
        # 10円単位に丸める
        price = (price // 10) * 10
        prices.append(price)
        
        status = "sold" if random.random() > 0.3 else "active"
        
        # タイトルの揺らぎ
        adjectives = ["【美品】", "即購入OK！", "中古品 ", "動作確認済み ", "【限定値下】", ""]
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

    # randomのシードをリセット（他への影響を防ぐ）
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
