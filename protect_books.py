import os
import subprocess
import pandas as pd
import urllib.parse
import glob
import fitz  # PyMuPDF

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

# ВАЖНО: Мы НЕ удаляем файлы из output_dir (protected_pages), чтобы не стирать текстовые файлы.
# Но мы очищаем encrypted_dir, чтобы не было старых версий шифрования.
for f in os.listdir(encrypted_dir): 
    os.remove(os.path.join(encrypted_dir, f))

count = 0
processed_invs = set() # Чтобы не обрабатывать дубликаты инв. номеров

for index, row in df.iterrows():
    inv_num = str(row.get(inv_col, '')).strip()
    if not inv_num or inv_num.lower() == 'nan': continue
    if inv_num in processed_invs: continue
    
    # Ищем PDF в папке files
    found_file = None
    for f in os.listdir(files_dir):
        if f.startswith(inv_num) or f.startswith(inv_num.replace(' ', '_')):
            found_file = f
            break

    if not found_file: continue

    safe_inv_name = inv_num.replace(' ', '_').replace('?', '').replace('*', '')
    html_filename = f"read_{safe_inv_name}.html"
    html_path = os.path.join(output_dir, html_filename)
    
    # --- КОНВЕРТАЦИЯ PDF В ТЕКСТ ---
    pdf_path = os.path.join(files_dir, found_file)
    print(f"Извлекаю текст из {found_file}...", end=" ")
    
    try:
        doc = fitz.open(pdf_path)
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        doc.close()
    except Exception as e:
        print(f"❌ Ошибка чтения PDF: {e}")
        continue

    # Если текста нет (PDF - картинка), создаем заглушку с кнопкой скачивания
    if len(full_text.strip()) < 50:
        print(f"⚠️ PDF не содержит текста (картинка). Создаю кнопку скачивания.")
        file_url = f"/files/{urllib.parse.quote(found_file)}"
        html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head><meta charset="UTF-8"><title>Скачать: {inv_num}</title>
<style>body {{ font-family: sans-serif; text-align: center; padding: 50px; background: #1a1308; color: #f0e3c2; }} a {{ display: inline-block; padding: 15px 30px; background: #c9a24a; color: #000; text-decoration: none; border-radius: 8px; font-weight: bold; }} </style>
</head>
<body><h1>Файл: {inv_num}</h1><a href="{file_url}" target="_blank">Скачать файл</a></body></html>"""
    else:
        # Если текст есть, вставляем его
        print(f"✅ Текст извлечен ({len(full_text)} символов).")
        html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>{inv_num}</title>
    <style>
        body {{ font-family: serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; background: #fdf6e3; color: #2a2114; }}
        h1 {{ text-align: center; }}
        pre {{ white-space: pre-wrap; word-wrap: break-word; font-family: serif; }}
    </style>
</head>
<body>
    <h1>{inv_num}</h1>
    <pre>{full_text}</pre>
</body>
</html>"""

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    count += 1
    processed_invs.add(inv_num)

print(f"\nСоздано/обновлено HTML-файлов: {count}")

if count == 0:
    print("Нет новых файлов для шифрования.")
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