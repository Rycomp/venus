@echo off
cd /d "%~dp0"
py build.py
if errorlevel 1 pause
