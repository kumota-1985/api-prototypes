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
    """Windows環境で利用可能な日本語フォントを探して読み込みます。"""
    font_paths = [
        "C:\\Windows\\Fonts\\meiryo.ttc",       # メイリオ
        "C:\\Windows\\Fonts\\msgothic.ttc",     # MSゴシック
        "C:\\Windows\\Fonts\\yuGothM.ttc",      # 游ゴシック
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                # ttcフォントはインデックス0を指定することが多い
                return ImageFont.truetype(path, font_size, index=0)
            except IOError:
                continue
    # 見つからない場合はデフォルトフォント
    return ImageFont.load_default()

@router.get("/generate")
async def generate_ogp(
    title: str = Query(..., description="画像に描画するメインタイトル"),
    subtitle: str = Query("", description="画像に描画するサブタイトル（任意）"),
    theme_color: str = Query("1A365D", description="テーマカラー（HEXコード、デフォルト: 濃紺）"),
    bg_color: str = Query("F7FAFC", description="背景カラー（HEXコード、デフォルト: 白に近いグレー）")
):
    """
    指定されたタイトル・サブタイトルやカラーから、
    Pillowを使用してSNS共有用のOGP画像（1200x630px）を動的に生成して返却します。
    """
    # HEXカラーの解析
    def hex_to_rgb(hex_str):
        hex_str = hex_str.lstrip("#")
        return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

    try:
        rgb_theme = hex_to_rgb(theme_color)
        rgb_bg = hex_to_rgb(bg_color)
    except Exception:
        rgb_theme = (26, 54, 93)  # フォールバック
        rgb_bg = (247, 250, 252)

    # 1200x630 のキャンバス作成
    img = Image.new("RGB", (1200, 630), rgb_bg)
    draw = ImageDraw.Draw(img)

    # 装飾的なグラフィック（左端に太いラインと、角に円を描画）
    # 左側のライン
    draw.rectangle([0, 0, 30, 630], fill=rgb_theme)
    
    # 右上の円装飾
    draw.ellipse([1000, -100, 1300, 200], fill=None, outline=rgb_theme, width=4)
    # 左下の円装飾
    draw.ellipse([-100, 500, 200, 800], fill=None, outline=rgb_theme, width=4)

    # フォントの読み込み
    title_font = get_japanese_font(60)
    subtitle_font = get_japanese_font(32)

    # テキスト描画（中央左寄せ）
    # テキストの折り返し処理（簡易版）
    max_chars = 20
    title_lines = []
    for i in range(0, len(title), max_chars):
        title_lines.append(title[i:i+max_chars])

    y_offset = 220
    # タイトルの描画
    for line in title_lines:
        draw.text((100, y_offset), line, fill=rgb_theme, font=title_font)
        y_offset += 80

    # サブタイトルの描画
    if subtitle:
        y_offset += 20
        draw.text((100, y_offset), subtitle, fill=(100, 110, 120), font=subtitle_font)

    # メディアをバイトストリームに保存
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="image/png")
