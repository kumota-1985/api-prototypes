import io
import shutil
import tempfile
from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from fastapi.responses import StreamingResponse, FileResponse
from pydub import AudioSegment
from pydub.silence import split_on_silence

router = APIRouter(
    prefix="/audio-preprocessor",
    tags=["03. 音声ノイズ・無音カット"],
)

@router.post("/strip-silence")
async def strip_silence(
    file: UploadFile = File(..., description="無音をカットしたい音声ファイル（MP3, WAVなど）"),
    silence_thresh: int = Form(-50, description="無音と判定するしきい値（dB、値が小さいほど厳しい。例: -50）"),
    min_silence_len: int = Form(1000, description="無音と判定する最小の長さ（ミリ秒。例: 1000 = 1秒以上）"),
    keep_silence: int = Form(200, description="カット後に残す無音のバッファ時間（ミリ秒。例: 200）")
):
    """
    アップロードされた音声ファイルから、一定デシベル以下の無音区間を検出し、
    自動でカットして短縮した音声を生成して返却します。
    """
    file_extension = file.filename.split(".")[-1] if file.filename else "mp3"
    
    # 一時ファイルの作成
    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as temp_input:
        shutil.copyfileobj(file.file, temp_input)
        temp_input_path = temp_input.name

    temp_output_path = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}").name

    try:
        # 音声ファイルの読み込み
        # ffmpegがない場合はここで例外（FileNotFoundError等）が発生する
        try:
            sound = AudioSegment.from_file(temp_input_path, format=file_extension)
        except Exception as e:
            # ffmpeg未インストール時のフォールバック処理
            # 元のファイルをそのまま返しつつ、警告ヘッダーを付与する
            return FileResponse(
                path=temp_input_path,
                media_type=file.content_type or "audio/mpeg",
                filename=f"warning_original_{file.filename}",
                headers={
                    "X-Audio-Warning": f"ffmpeg is not installed or config error. Returned original file. Error: {str(e)}"
                }
            )

        # 無音カット処理
        # split_on_silenceは無音部分で音声を分割する
        chunks = split_on_silence(
            sound,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh,
            keep_silence=keep_silence
        )

        # 分割された音声パーツを再結合
        if chunks:
            output_sound = chunks[0]
            for chunk in chunks[1:]:
                output_sound += chunk
        else:
            output_sound = sound  # すべて無音、あるいは分割できなかった場合は元のまま

        # ファイルに書き出し
        output_sound.export(temp_output_path, format=file_extension)

        return FileResponse(
            path=temp_output_path,
            media_type=file.content_type or "audio/mpeg",
            filename=f"processed_{file.filename}"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"音声処理中にエラーが発生しました: {str(e)}")
