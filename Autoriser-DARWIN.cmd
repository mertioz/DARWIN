@echo off
setlocal
title DARWIN - autorisation unique sur le Raspberry Pi
echo Installation du compte isole darwin-lab, de son service et des droits USB du Pico.
echo Le mot de passe sudo du Pi se saisit ici sans affichage. Ne le partagez pas.
echo Vous pouvez fermer cette fenetre pour annuler.
echo.
cd /d "%~dp0"
python tools\pi.py authorize
if errorlevel 1 (echo Autorisation non terminee. Vous pouvez relancer ce fichier.) else (echo Acces pret. Vous pouvez fermer cette fenetre.)
pause
