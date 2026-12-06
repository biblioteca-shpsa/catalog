@echo off
chcp 65001 >nul
cd /d E:\BibCatalog

echo =================================================================
echo   Публикация каталога библиотеки ШПСА
echo   %date% %time%
echo =================================================================
echo.

echo [1/5] Пересборка index.html...
"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe" update_catalog_from_xlsx.py Каталог.xlsx catalog_template.html index.html
if errorlevel 1 goto error

echo.
echo [2/5] Шифрование книг...
"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe" protect_books.py
if errorlevel 1 goto error

echo.
echo [3/5] git add ...
git add -A
if errorlevel 1 goto error

echo.
echo [4/5] git commit ...
git commit -m "Update catalog and encrypted pages"

echo.
echo [5/5] git push ...
git push origin main
if errorlevel 1 goto error

echo.
echo =================================================================
echo   Готово! Сайт обновится через 1-2 минуты:
echo   https://library-shpsa.pages.dev
echo =================================================================
pause
exit

:error
echo.
echo ОШИБКА! Выполнение остановлено. Проверьте сообщения выше.
pause