@echo off
chcp 65001 >nul
cd /d E:\BibCatalog

echo ============================================================
echo   Публикация каталога библиотеки ШПСА
echo   %date% %time%
echo ============================================================
echo.

echo [1/5] Пересборка index.html...
C:\Python315\python.exe update_catalog_from_xlsx.py Каталог.xlsx catalog_template.html index.html
if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при сборке index.html! Проверьте сообщения выше.
    pause
    exit /b 1
)
echo.

echo [2/5] Проверка на новые книги (шифрование)...
REM Считаем количество файлов в исходниках и в зашифрованной папке
set "SRC_DIR=protected_pages"
if not exist "%SRC_DIR%" set "SRC_DIR=files"

set "SRC_COUNT=0"
set "ENC_COUNT=0"

if exist "%SRC_DIR%" (
    for /f %%A in ('dir /b /a-d "%SRC_DIR%\*.*" 2^>nul ^| find /c /v ""') do set SRC_COUNT=%%A
)
if exist "encrypted_pages" (
    for /f %%A in ('dir /b /a-d "encrypted_pages\*.*" 2^>nul ^| find /c /v ""') do set ENC_COUNT=%%A
)

echo   Исходников в %SRC_DIR%: %SRC_COUNT%
echo   Зашифрованных страниц: %ENC_COUNT%

if %SRC_COUNT% GTR %ENC_COUNT% (
    echo   Найдены новые книги! Запускаю шифрование...
    C:\Python315\python.exe protect_books.py
    if %errorlevel% neq 0 (
        echo.
        echo ОШИБКА при шифровании книг! Проверьте сообщения выше.
        pause
        exit /b 1
    )
) else (
    echo   Новых книг нет. Пропускаю шифрование для экономии времени.
)
echo.

echo [3/5] Проверка каталога (check_site.py)...
C:\Python315\python.exe check_site.py
echo   (замечания со знаком ! не блокируют публикацию, но их стоит просмотреть)
echo.

echo [4/5] git add и защита от утечек...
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

echo [5/5] git commit и git push...
git commit -m "Update catalog and encrypted pages"
echo.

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