import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter(
    prefix="/zipcode",
    tags=["07. 郵便番号⇄住所"],
)

class AddressInfo(BaseModel):
    zipcode: str
    pref: str  # 都道府県
    city: str  # 市区町村
    town: str  # 町域名
    full_address: str

# ローカル簡易辞書（外部APIがタイムアウトした際、またはデモ用の即時応答用）
LOCAL_ZIP_DB = {
    "1000001": AddressInfo(zipcode="1000001", pref="東京都", city="千代田区", town="千代田", full_address="東京都千代田区千代田"),
    "1050011": AddressInfo(zipcode="1050011", pref="東京都", city="港区", town="芝公園（東京タワー付近）", full_address="東京都港区芝公園"),
    "6008216": AddressInfo(zipcode="6008216", pref="京都府", city="京都市下京区", town="東塩小路町（京都駅付近）", full_address="京都府京都市下京区東塩小路町"),
    "5420071": AddressInfo(zipcode="5420071", pref="大阪府", city="大阪市中央区", town="道頓堀", full_address="大阪府大阪市中央区道頓堀"),
    "0600000": AddressInfo(zipcode="0600000", pref="北海道", city="札幌市北区", town="北一条西", full_address="北海道札幌市北区北一条西"),
    "8120011": AddressInfo(zipcode="8120011", pref="福岡県", city="福岡市博多区", town="博多駅前", full_address="福岡県福岡市博多区博多駅前"),
    "9000014": AddressInfo(zipcode="9000014", pref="沖縄県", city="那覇市", town="松尾（国際通り付近）", full_address="沖縄県那覇市松尾")
}

@router.get("/address", response_model=AddressInfo)
async def get_address_by_zip(
    zipcode: str = Query(..., description="郵便番号（ハイフンなし7桁、例: 1050011）")
):
    """
    郵便番号（7桁）から住所情報を取得します。
    ローカルキャッシュになければ、外部の住所検索サービスへフォールバックして検索します。
    """
    clean_zip = zipcode.replace("-", "").strip()
    if len(clean_zip) != 7 or not clean_zip.isdigit():
        raise HTTPException(status_code=400, detail="郵便番号は7桁の数字で指定してください。")

    # 1. ローカル辞書チェック
    if clean_zip in LOCAL_ZIP_DB:
        return LOCAL_ZIP_DB[clean_zip]

    # 2. 外部無料API (zipcloud) へフォールバック
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"https://zipcloud.ibsnet.co.jp/api/search?zipcode={clean_zip}")
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == 200 and data.get("results"):
                res = data["results"][0]
                pref = res["address1"]
                city = res["address2"]
                town = res["address3"]
                return AddressInfo(
                    zipcode=clean_zip,
                    pref=pref,
                    city=city,
                    town=town,
                    full_address=f"{pref}{city}{town}"
                )
            else:
                raise HTTPException(status_code=404, detail="該当する住所が見つかりませんでした。")
                
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="外部住所検索サービスへの接続に失敗しました。")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"処理エラー: {str(e)}")

@router.get("/search", response_model=List[AddressInfo])
async def search_zip_by_address(
    q: str = Query(..., description="住所キーワード（例: 芝公園, 道頓堀）")
):
    """
    部分住所から郵便番号と正確な住所情報を検索します（ローカル辞書から部分一致で検索します）。
    """
    if len(q) < 2:
        raise HTTPException(status_code=400, detail="検索キーワードは2文字以上で入力してください。")
        
    results = []
    for zip_code, info in LOCAL_ZIP_DB.items():
        if q in info.full_address:
            results.append(info)
            
    return results
