@echo off
pip install -r requirements.txt || exit /b 1
pyinstaller --noconfirm --clean --onedir --noconsole --name ParcelTracker --collect-all customtkinter --collect-all reportlab --collect-all numpy --collect-all python_calamine --hidden-import lxml.html main.py || exit /b 1
start /wait "" dist\ParcelTracker\ParcelTracker.exe --selftest tests\samples
if errorlevel 1 exit /b 1
