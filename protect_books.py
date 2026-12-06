import os
import subprocess
import pandas as pd
import urllib.parse
import glob

# --- НАСТРОЙКИ ---
input_file = 'Каталог.xlsx'
files_dir = 'files'              
output_dir = 'protected_pages'    
encrypted_dir = 'encrypted_pages' 
PASSWORD = "https://library-shpsa.pages.dev/1008" # <-- ВАШ ПАРОЛЬ

# --- ПРИНУДИТЕЛЬНАЯ НАСТРОЙКА ПУТЕЙ ---
NODE_PATH = r"C:\Program Files\nodejs"
if os.path.exists(NODE_PATH):
    os.environ["PATH"] = NODE_PATH + os.pathsep + os.environ.get("PATH", "")
else:
    print(f"ПРЕДУПРЕЖДЕНИЕ: Папка {NODE_PATH} не найдена.")

# Проверка Excel
try:
    with open(input_file, 'a+b') as f: pass
except PermissionError:
    print(f"ОШИБКА: Файл '{input_file}' открыт в Excel. Закройте его.")
    exit()
except FileNotFoundError:
    print(f"ОШИБКА: Файл '{input_file}' не найден.")
    exit()

os.makedirs(files_dir, exist_ok=True)
os.makedirs(output_dir, exist_ok=True)
os.makedirs(encrypted_dir, exist_ok=True)

print(f"Загружаю {input_file}...")
try:
    df = pd.read_excel(input_file, dtype=object)
except Exception as e:
    print(f"ОШИБКА при чтении Excel: {e}")
    exit()

inv_col = 'Инв. номер'
if inv_col not in df.columns:
    print(f"ОШИБКА: Столбец '{inv_col}' не найден.")
    exit()

# Очистка папок
for f in os.listdir(output_dir): os.remove(os.path.join(output_dir, f))
for f in os.listdir(encrypted_dir): os.remove(os.path.join(encrypted_dir, f))

count = 0
for index, row in df.iterrows():
    inv_num = str(row.get(inv_col, '')).strip()
    if not inv_num or inv_num.lower() == 'nan': continue

    found_file = None
    for f in os.listdir(files_dir):
        # Ищем файл, который начинается с инвентарного номера
        # (учитываем, что в папке files могут быть пробелы или подчеркивания)
        if f.startswith(inv_num) or f.startswith(inv_num.replace(' ', '_')):
            found_file = f
            break

    if not found_file: continue

    safe_inv_name = inv_num.replace(' ', '_').replace('?', '').replace('*', '')
    html_filename = f"read_{safe_inv_name}.html"
    html_path = os.path.join(output_dir, html_filename)
    
    # Кодируем имя файла для URL (чтобы русские буквы и пробелы работали)
    file_url = f"/files/{urllib.parse.quote(found_file)}"

    # --- ЗДЕСЬ МЫ ЗАМЕНИЛИ КНОПКУ НА IFRAME ---
    html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Чтение: {inv_num}</title>
    <style>
        body {{ margin: 0; padding: 0; background: #1a1308; }}
        iframe {{ width: 100%; height: 100vh; border: none; }}
    </style>
</head>
<body>
    <iframe src="{file_url}"></iframe>
</body>
</html>"""

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    count += 1
    print(f"Создана страница для чтения {inv_num}")

print(f"\nСоздано HTML-файлов: {count}")

if count == 0:
    print("Нет файлов для шифрования.")
    exit()

print("Запускаю шифрование...")

html_files = glob.glob(os.path.join(output_dir, '*.html'))
files_string = " ".join([f'"{f}"' for f in html_files])

NPX_PATH = r"C:\Program Files\nodejs\npx.cmd"
if not os.path.exists(NPX_PATH):
    NPX_PATH = r"C:\Program Files\nodejs\node_modules\npm\bin\npx-cli.js"
    cmd = f'node "{NPX_PATH}" staticrypt {files_string} -r -p "{PASSWORD}" -d {encrypted_dir}'
else:
    cmd = f'"{NPX_PATH}" staticrypt {files_string} -r -p "{PASSWORD}" -d {encrypted_dir}'

print(f"Выполняю: {cmd}\n")

try:
    subprocess.run(cmd, shell=True, check=True)
    print("\n✅ Шифрование завершено успешно!")
    print(f"Файлы лежат в папке: {encrypted_dir}")
except subprocess.CalledProcessError as e:
    print(f"\n❌ Ошибка при шифровании (код {e.returncode}).")
except Exception as e:
    print(f"\n❌ Системная ошибка: {e}")