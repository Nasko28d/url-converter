@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt --upgrade
python -m streamlit run app.py
pause
