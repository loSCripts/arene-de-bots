@echo off
chcp 65001 >nul
cd /d "%~dp0"
git add config.json
git diff --cached --quiet && (echo Aucun changement à envoyer.& pause & exit /b)
git commit --quiet -m "Nouveaux réglages" && git pull --quiet --rebase && git push --quiet && echo Réglages envoyés. Ils serviront à la prochaine partie.
pause
