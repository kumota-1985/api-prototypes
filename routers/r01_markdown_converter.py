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
    """
    指定されたURLのWebページを取得し、不要なノイズ（ヘッダー、フッター、ナビゲーション、広告、スクリプトなど）を除去して、
    LLMが理解しやすい綺麗なMarkdown形式に変換します。
    """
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

    # 不要な要素を削除
    noise_selectors = [
        "header", "footer", "nav", "aside", "noscript", "script", "style", "iframe",
        ".ads", ".ad", "#ads", "#ad", ".footer", ".header", ".navigation", ".sidebar",
        "[role='banner']", "[role='navigation']", "[role='contentinfo']"
    ]
    for selector in noise_selectors:
        for element in soup.select(selector):
            element.decompose()

    # タイトルの取得
    title = soup.title.string.strip() if soup.title else "No Title"

    # メインコンテンツらしき要素の絞り込み（なければbody全体）
    main_content = soup.find("main") or soup.find("article") or soup.find("body")
    if not main_content:
        main_content = soup

    # Markdownへの変換
    md_text = markdownify.markdownify(
        str(main_content),
        heading_style="ATX",
        strip=["a", "img"] # リンクと画像タグを無視してテキストのみを抽出したい場合は有効化（RAG用なのでテキスト重視）
    ).strip()

    # 複数空行の整理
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
