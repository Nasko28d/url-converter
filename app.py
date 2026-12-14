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

text = st.text_area("Постави линкове (по един на ред)", placeholder="https://...\nhttps://...", height=140)
fmt = st.radio("Формат", ["MP3", "MP4"], horizontal=True)

if fmt == "MP3":
    quality = st.selectbox("Качество (kbps)", ["320", "256", "192", "128"], index=2)
else:
    quality = st.selectbox("Максимална резолюция", ["1080", "720", "480", "360"], index=1)

playlist = st.checkbox("Изтегли целия плейлист (за линк към плейлист)", value=False)

urls = []
for u in text.split():
    if u.lower().startswith(("http://", "https://")) and u not in urls:
        urls.append(u)
if urls:
    st.caption(f"Разпознати линкове: {len(urls)}")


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


def make_hook(bar, status):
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

    return hook


if st.button("Конвертирай", type="primary", disabled=not urls):
    ext = "mp3" if fmt == "MP3" else "mp4"
    results = []
    overall = st.progress(0.0)
    for i, u in enumerate(urls, 1):
        st.markdown(f"**{i}/{len(urls)}** · {u}")
        bar = st.progress(0.0)
        status = st.empty()
        outdir = Path(tempfile.mkdtemp(prefix="urlconv_"))
        try:
            with yt_dlp.YoutubeDL(build_options(outdir, make_hook(bar, status))) as ydl:
                ydl.extract_info(u, download=True)
            files = sorted(outdir.glob(f"*.{ext}"))
            if not files:
                raise RuntimeError("Не е намерен готов файл.")
            if LOCAL_DIR.parent.exists():
                LOCAL_DIR.mkdir(parents=True, exist_ok=True)
                for f in files:
                    shutil.copy2(f, LOCAL_DIR / f.name)
            status.text("Готово ✔")
            for f in files:
                results.append({"url": u, "path": str(f), "ext": ext, "error": None})
        except Exception as e:
            status.text("")
            st.error(f"Грешка: {e}")
            results.append({"url": u, "path": None, "ext": ext, "error": str(e)})
        overall.progress(i / len(urls))
    st.session_state["results"] = results

results = st.session_state.get("results", [])
if results:
    st.divider()
    ok = [r for r in results if r["path"]]
    st.subheader(f"Готови файлове: {len(ok)} от {len(results)}")
    for i, r in enumerate(results):
        if r["path"] and Path(r["path"]).exists():
            f = Path(r["path"])
            st.download_button(
                f"⬇️ {f.name}",
                data=f.read_bytes(),
                file_name=f.name,
                mime="audio/mpeg" if r["ext"] == "mp3" else "video/mp4",
                key=f"dl_{i}",
            )
        elif r["error"]:
            st.warning(f"Неуспешен: {r['url']}")
