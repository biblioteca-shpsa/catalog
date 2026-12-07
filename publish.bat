@echo off
chcp 65001 >nul
cd /d E:\BibCatalog

echo ============================================================
echo   Публикация каталога библиотеки ШПСА
echo   %date% %time%
echo ============================================================
echo.

echo [1/5] Пересборка index.html...
REM Используем Python 3.15 для сборки (там есть pandas)
C:\Python315\python.exe update_catalog_from_xlsx.py Каталог.xlsx catalog_template.html index.html
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при сборке index.html! Проверьте сообщения выше.
    pause
    exit /b
)
echo.

echo [2/5] Шифрование книг...
REM Используем Python 3.15 для шифрования (там есть pymupdf)
C:\Python315\python.exe protect_books.py
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при шифровании книг! Проверьте сообщения выше.
    pause
    exit /b
)
echo.

echo [3/5] git add ...
git add -A
echo.

echo [4/5] git commit ...
git commit -m "Update catalog and encrypted pages"
echo.

echo [5/5] git push ...
git push
echo.

echo ============================================================
echo   Готово! Сайт обновится через 1-2 минуты:
echo   https://library-shpsa.pages.dev
echo ============================================================
echo.

pause