# URL → MP3 / MP4 конвертор

Streamlit приложение, което превръща линк (YouTube и хиляди други сайтове) в MP3 или MP4 чрез yt-dlp.

## Нужно
- Python 3.9+
- FFmpeg: `winget install Gyan.FFmpeg` (след това рестартирай cmd)

## Стартиране от cmd
```
cd път\до\url-converter
pip install -r requirements.txt
python -m streamlit run app.py
```
Или просто двоен клик / `run.bat`.

Браузърът се отваря на http://localhost:8501. Файловете се запазват в `Downloads\URL-Converter`.

## Качване в GitHub
```
git init
git add .
git commit -m "URL to MP3/MP4 converter"
git branch -M main
git remote add origin https://github.com/ТВОЕТО-ИМЕ/url-converter.git
git push -u origin main
```
(Първо създай празно repository на github.com.)

## Клониране на друг компютър
```
git clone https://github.com/ТВОЕТО-ИМЕ/url-converter.git
cd url-converter
pip install -r requirements.txt
python -m streamlit run app.py
```

## Бележка
Ако спре да работи за някой сайт, обнови yt-dlp: `pip install -U yt-dlp`.
