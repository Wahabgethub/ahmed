@echo off
pip install -r requirements.txt || exit /b 1
pyinstaller --noconfirm --onedir --noconsole --name ParcelTracker --collect-all customtkinter --collect-all reportlab main.py || exit /b 1
