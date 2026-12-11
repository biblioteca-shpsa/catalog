@echo off
chcp 65001 >nul
cd /d E:\BibCatalog

echo ============================================================
echo   Публикация каталога библиотеки ШПСА
echo   %date% %time%
echo ============================================================
echo.

echo [1/6] Пересборка index.html...
REM Используем Python 3.15 для сборки (там есть pandas)
C:\Python315\python.exe update_catalog_from_xlsx.py Каталог.xlsx catalog_template.html index.html
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при сборке index.html! Проверьте сообщения выше.
    pause
    exit /b 1
)
echo.

echo [2/6] Шифрование книг...
REM Используем Python 3.15 для шифрования (там есть pymupdf)
C:\Python315\python.exe protect_books.py
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при шифровании книг! Проверьте сообщения выше.
    pause
    exit /b 1
)
echo.

echo [3/6] Проверка каталога (check_site.py)...
C:\Python315\python.exe check_site.py
echo   (замечания со знаком ! не блокируют публикацию, но их стоит просмотреть)
echo.

echo [4/6] git add ...
git add -A
if %errorlevel% neq 0 (
    echo ОШИБКА git add!
    pause
    exit /b 1
)

REM --- Защита: исходные PDF и незашифрованные страницы НЕ должны попасть на сайт ---
git ls-files --cached protected_pages files > "%TEMP%\bib_leak.txt" 2>nul
for %%A in ("%TEMP%\bib_leak.txt") do set LEAKSIZE=%%~zA
if not "%LEAKSIZE%"=="0" (
    echo.
    echo !!! СТОП: в git попали protected_pages/ или files/ ^(незашифрованные книги^)!
    echo !!! Выполните:  git rm -r --cached protected_pages files
    echo !!! и запустите publish.bat снова. Публикация отменена.
    git reset >nul 2>&1
    pause
    exit /b 1
)
echo.

echo [5/6] git commit ...
git commit -m "Update catalog and encrypted pages"
echo.

echo [6/6] git push ...
git push
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА git push! Сайт НЕ обновлён. Проверьте сообщения выше.
    pause
    exit /b 1
)
echo.

echo ============================================================
echo   Готово! Сайт обновится через 1-2 минуты:
echo   https://library-shpsa.pages.dev
echo   ^(если кнопок нет - нажмите Ctrl+F5, чтобы сбросить кэш^)
echo ============================================================
echo.

pause
