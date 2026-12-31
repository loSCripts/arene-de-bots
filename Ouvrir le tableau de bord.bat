@echo off
chcp 65001 >nul
cd /d "%~dp0"
python tableau\serveur.py
if errorlevel 1 pause
