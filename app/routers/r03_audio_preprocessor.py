import os
import shutil
import tempfile
from fastapi import APIRouter, File, UploadFile, Form, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydub import AudioSegment
from pydub.silence import split_on_silence

router = APIRouter(
    prefix="/audio-preprocessor",
    tags=["03. 音声ノイズ・無音カット"],
)

def cleanup_file(filepath: str):
    """不要になった一時ファイルを削除するヘルパー"""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        print(f"一時ファイルの削除に失敗しました {filepath}: {str(e)}")

@router.post("/strip-silence")
def strip_silence(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="無音をカットしたい音声ファイル（MP3, WAVなど）"),
    silence_thresh: int = Form(-50, description="無音と判定するしきい値（dB）"),
    min_silence_len: int = Form(1000, description="無音と判定する最小の長さ（ミリ秒）"),
    keep_silence: int = Form(200, description="カット後に残す無音のバッファ時間（ミリ秒）")
):
    """
    アップロードされた音声ファイルから、一定デシベル以下の無音区間をカットします。
    (同期スレッドプールおよびBackgroundTasksによる一時ファイル削除を適用済み)
    """
    file_extension = file.filename.split(".")[-1] if file.filename else "mp3"
    
    # 入力用の一時ファイルを作成
    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}")
    temp_input.close()
    
    # 出力用の一時ファイルを作成
    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}")
    temp_output.close()

    # ファイルの書き出し
    with open(temp_input.name, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 処理終了後（レスポンス完了後）にファイルを削除するように登録
    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    try:
        try:
            sound = AudioSegment.from_file(temp_input.name, format=file_extension)
        except Exception as e:
            # ffmpeg未インストール時のフォールバック処理
            return FileResponse(
                path=temp_input.name,
                media_type=file.content_type or "audio/mpeg",
                filename=f"warning_original_{file.filename}",
                headers={
                    "X-Audio-Warning": f"ffmpeg is not installed or config error. Returned original file. Error: {str(e)}"
                }
            )

        # 無音カット処理
        chunks = split_on_silence(
            sound,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh,
            keep_silence=keep_silence
        )

        if chunks:
            output_sound = chunks[0]
            for chunk in chunks[1:]:
                output_sound += chunk
        else:
            output_sound = sound

        # ファイルに書き出し
        output_sound.export(temp_output.name, format=file_extension)

        return FileResponse(
            path=temp_output.name,
            media_type=file.content_type or "audio/mpeg",
            filename=f"processed_{file.filename}"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"音声処理中にエラーが発生しました: {str(e)}")
