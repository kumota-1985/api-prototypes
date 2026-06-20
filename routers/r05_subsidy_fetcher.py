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
    target_area: str  # 都道府県名、または "全国"
    max_amount: str   # 助成額（例: "最大450万円", "2/3補助"）
    category: str      # カテゴリ（例: IT導入, 創業支援, 省エネ）
    application_period: str  # 申請期間
    url: str

# 模擬データ（日本の主要な補助金・助成金）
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
        title="福岡市 スタートアップ立地促進補助金（オフィス賃料補助）",
        organization="福岡市 経済観光文化局",
        target_area="福岡県",
        max_amount="月額賃料の1/2（最大15万円/月、最長3年間）",
        category="創業・スタートアップ",
        application_period="2026年4月1日 〜 2027年3月31日",
        url="https://example.fukuoka.jp/startup-rent"
    ),
    SubsidyItem(
        id="sub_007",
        title="東京都 中小企業等省エネルギー設備導入促進事業",
        organization="東京都地球温暖化防止活動推進センター",
        target_area="東京都",
        max_amount="最大1500万円 (助成率1/2〜2/3)",
        category="省エネ・環境対策",
        application_period="2026年5月15日 〜 2027年2月28日",
        url="https://example.tokyo.jp/saving-energy"
    )
]

@router.get("/list", response_model=List[SubsidyItem])
async def list_subsidies(
    area: Optional[str] = Query(None, description="対象地域（例: 東京都, 全国）"),
    category: Optional[str] = Query(None, description="カテゴリ（例: 創業, IT, 省エネ）"),
    keyword: Optional[str] = Query(None, description="キーワード検索")
):
    """
    日本全国の自治体や官公庁が発表する補助金・助成金のリストを返却します。
    地域、カテゴリ、任意のキーワードによるフィルタリングが可能です。
    """
    filtered = SAMPLE_SUBSIDIES.copy()

    if area:
        # "東京都" や "全国" などの前方/部分一致
        filtered = [item for item in filtered if area.lower() in item.target_area.lower() or item.target_area == "全国"]

    if category:
        filtered = [item for item in filtered if category.lower() in item.category.lower()]

    if keyword:
        keyword_lower = keyword.lower()
        filtered = [
            item for item in filtered 
            if keyword_lower in item.title.lower() 
            or keyword_lower in item.organization.lower() 
            or keyword_lower in item.category.lower()
        ]

    return filtered
