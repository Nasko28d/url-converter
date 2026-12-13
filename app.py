import shutil
import tempfile
from pathlib import Path

import streamlit as st
import yt_dlp

st.set_page_config(page_title="URL → MP3/MP4", page_icon="🎬")
st.title("🎬 URL → MP3 / MP4 конвертор")
st.caption("Работи с много сайтове (yt-dlp). Използвай само за съдържание, което имаш право да теглиш.")

# Ако приложението върви на твоя компютър, пази и копие тук (иначе се пропуска)
LOCAL_DIR = Path(r"C:\Users\slav1\OneDrive\Desktop\URL-Converter\downloads")

if shutil.which("ffmpeg") is None:
    st.error("FFmpeg не е намерен. Локално: `winget install Gyan.FFmpeg`. В Streamlit Cloud: добави `packages.txt` с ред `ffmpeg`.")

url = st.text_input("Постави линк (URL)", placeholder="https://...")
fmt = st.radio("Формат", ["MP3", "MP4"], horizontal=True)

if fmt == "MP3":
    quality = st.selectbox("Качество (kbps)", ["320", "256", "192", "128"], index=2)
else:
    quality = st.selectbox("Максимална резолюция", ["1080", "720", "480", "360"], index=1)

playlist = st.checkbox("Изтегли целия плейлист (ако линкът е плейлист)", value=False)

# Падащо меню за бисквитки (полезно при грешка 403 / Cloudflare в Streamlit Cloud)
with st.expander("⚙️ Разширени настройки (при грешка 403 / Cloudflare)"):
    cookies_file = st.file_uploader(
        "Качи cookies.txt (Netscape формат)",
        type=["txt"],
        help="Използвай разширение като 'Get cookies.txt LOCALLY' за Chrome/Edge, за да експортираш бисквитките от сайта."
    )


def build_options(outdir: Path, progress_cb, cookie_path: Path | None = None):
    opts = {
        "outtmpl": str(outdir / "%(title).150B [%(id)s].%(ext)s"),
        "noplaylist": not playlist,
        "progress_hooks": [progress_cb],
        "quiet": True,
        "no_warnings": True,
        "js_runtimes": {"node": {}},
        "extractor_args": {
            "generic": {
                "impersonate": ["chrome"]
            }
        },
    }

    if cookie_path is not None:
        opts["cookiefile"] = str(cookie_path)

    if fmt == "MP3":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": quality}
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
    outdir = Path(tempfile.mkdtemp(prefix="urlconv_"))
    bar = st.progress(0.0)
    status = st.empty()

    # Записване на качения cookies.txt във временната папка, ако има такъв
    cookie_path = None
    if cookies_file is not None:
        cookie_path = outdir / "cookies.txt"
        cookie_path.write_bytes(cookies_file.getvalue())

    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            parts = ["Теглене..."]
            if total:
                frac = min(d["downloaded_bytes"] / total, 1.0)
                bar.progress(frac)
                parts.append(f"{frac * 100:.0f}%")
            speed = d.get("speed")
            if speed:
                parts.append(f"{speed / 1024 / 1024:.1f} MB/s")
            eta = d.get("eta")
            if eta is not None:
                m, s = divmod(int(eta), 60)
                parts.append(f"остават ~{m}:{s:02d} мин")
            status.text(" · ".join(parts))
        elif d["status"] == "finished":
            bar.progress(1.0)
            status.text("Обработка (конвертиране)...")

    try:
        with yt_dlp.YoutubeDL(build_options(outdir, hook, cookie_path)) as ydl:
            ydl.extract_info(url.strip(), download=True)
        ext = "mp3" if fmt == "MP3" else "mp4"
        files = sorted(outdir.glob(f"*.{ext}"))
        status.empty()
        if not files:
            st.error("Не е намерен готов файл. Опитай друг линк или формат.")
        else:
            if LOCAL_DIR.parent.exists():
                LOCAL_DIR.mkdir(parents=True, exist_ok=True)
                for f in files:
                    shutil.copy2(f, LOCAL_DIR / f.name)
            st.session_state["files"] = [str(f) for f in files]
            st.session_state["ext"] = ext
    except Exception as e:
        status.empty()
        st.error(f"Грешка: {e}")

for i, p in enumerate(st.session_state.get("files", [])):
    f = Path(p)
    if f.exists():
        st.success(f"Готово: {f.name}")
        st.download_button(
            "⬇️ Свали файла",
            data=f.read_bytes(),
            file_name=f.name,
            mime="audio/mpeg" if st.session_state.get("ext") == "mp3" else "video/mp4",
            key=f"dl_{i}",
        )
