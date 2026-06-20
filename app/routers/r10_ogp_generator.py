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
    """ポータブルなフォント選択ロジック（Windowsフォントを自動探索し、見つからない場合は安全にデフォルトにフォールバック）"""
    font_paths = [
        "C:\\Windows\\Fonts\\meiryo.ttc",       # メイリオ
        "C:\\Windows\\Fonts\\msgothic.ttc",     # MSゴシック
        "C:\\Windows\\Fonts\\yuGothM.ttc",      # 游ゴシック
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, font_size, index=0)
            except IOError:
                continue
    # Linux環境やフォントがない場合は、Pillowのデフォルトフォントに安全にフォールバック
    return ImageFont.load_default()

@router.get("/generate")
def generate_ogp(
    title: str = Query(..., description="画像に描画するメインタイトル"),
    subtitle: str = Query("", description="画像に描画するサブタイトル（任意）"),
    theme_color: str = Query("1A365D", description="テーマカラー（HEXコード）"),
    bg_color: str = Query("F7FAFC", description="背景カラー（HEXコード）")
):
    """
    タイトル・サブタイトルからSNS共有用のOGP画像を生成します。
    (同期スレッドプールおよびポータブルフォントフォールバックを適用済み)
    """
    def hex_to_rgb(hex_str):
        hex_str = hex_str.lstrip("#")
        return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

    try:
        rgb_theme = hex_to_rgb(theme_color)
        rgb_bg = hex_to_rgb(bg_color)
    except Exception:
        rgb_theme = (26, 54, 93)
        rgb_bg = (247, 250, 252)

    # OGPサイズ(1200x630)のキャンバス
    img = Image.new("RGB", (1200, 630), rgb_bg)
    draw = ImageDraw.Draw(img)

    # 装飾グラフィック
    draw.rectangle([0, 0, 30, 630], fill=rgb_theme)
    draw.ellipse([1000, -100, 1300, 200], fill=None, outline=rgb_theme, width=4)
    draw.ellipse([-100, 500, 200, 800], fill=None, outline=rgb_theme, width=4)

    title_font = get_japanese_font(60)
    subtitle_font = get_japanese_font(32)

    # 簡易折り返し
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
