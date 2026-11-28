@echo off
cd /d "%~dp0"
python -m pip install bleak pillow pystray==0.19.5 pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --noconsole --optimize 2 --name="Eli 10i Fit Utility" --icon=favicon.ico --add-data "favicon.ico;." --exclude-module PIL._avif --exclude-module PIL._webp --exclude-module PIL._imagingcms --exclude-module PIL._imagingft --exclude-module PIL._imagingmath --exclude-module numpy --exclude-module ssl --exclude-module unittest --exclude-module pydoc --exclude-module doctest --exclude-module sqlite3 --exclude-module lzma --exclude-module bz2 eli10i_utility.py
set "APP=dist\Eli 10i Fit Utility\_internal"
if exist "%APP%\_tcl_data\tzdata" rmdir /s /q "%APP%\_tcl_data\tzdata"
if exist "%APP%\_tcl_data\msgs" rmdir /s /q "%APP%\_tcl_data\msgs"
if exist "%APP%\_tk_data\msgs" rmdir /s /q "%APP%\_tk_data\msgs"
pause
