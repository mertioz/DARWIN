@echo off
setlocal
title Connexion privee
cd /d "%~dp0"
python tools\observatory.py
if errorlevel 1 pause
