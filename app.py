import shutil
from pathlib import Path

import streamlit as st
import yt_dlp

st.set_page_config(page_title="URL → MP3/MP4", page_icon="🎬")
st.title("🎬 URL → MP3 / MP4 конвертор")
st.caption("Работи с YouTube и хиляди други сайтове (yt-dlp). Използвай само за съдържание, което имаш право да теглиш.")

if shutil.which("ffmpeg") is None:
    st.error(
        "FFmpeg не е намерен. Нужен е за MP3 и за обединяване на видео+аудио. "
        "Инсталирай го с: `winget install Gyan.FFmpeg` и рестартирай cmd."
    )

url = st.text_input("Постави линк (URL)", placeholder="https://...")
fmt = st.radio("Формат", ["MP3", "MP4"], horizontal=True)

if fmt == "MP3":
    quality = st.selectbox("Качество (kbps)", ["320", "256", "192", "128"], index=2)
else:
    quality = st.selectbox("Максимална резолюция", ["2160", "1440", "1080", "720", "480", "360"], index=2)

playlist = st.checkbox("Изтегли целия плейлист (ако линкът е плейлист)", value=False)
default_dir = str(Path.home() / "OneDrive" / "Desktop" / "URL-Converter")
out_dir = st.text_input("Папка за запис", value=default_dir)


def build_options(outdir: Path, progress_cb):
    opts = {
        "outtmpl": str(outdir / "%(title).150B [%(id)s].%(ext)s"),
        "noplaylist": not playlist,
        "progress_hooks": [progress_cb],
        "quiet": True,
        "no_warnings": True,
    }
    if fmt == "MP3":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": quality,
            }
        ]
    else:
        h = quality
        opts["format"] = (
            f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"
        )
        opts["merge_output_format"] = "mp4"
    return opts


if st.button("Конвертирай", type="primary", disabled=not url.strip()):
    outdir = Path(out_dir).expanduser()
    outdir.mkdir(parents=True, exist_ok=True)
    bar = st.progress(0.0)
    status = st.empty()

    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                bar.progress(min(d["downloaded_bytes"] / total, 1.0))
            status.text(f"Теглене... {d.get('_percent_str', '').strip()} {d.get('_speed_str', '').strip()}")
        elif d["status"] == "finished":
            bar.progress(1.0)
            status.text("Обработка (конвертиране)...")

    try:
        with yt_dlp.YoutubeDL(build_options(outdir, hook)) as ydl:
            info = ydl.extract_info(url.strip(), download=True)
        title = info.get("title", "файл") if info else "файл"
        status.empty()
        st.success(f"Готово: {title}")
        st.info(f"Запазено в: {outdir}")
    except Exception as e:
        status.empty()
        st.error(f"Грешка: {e}")
