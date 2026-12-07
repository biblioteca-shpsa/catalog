import os
import fitz  # PyMuPDF
import re

# --- НАСТРОЙКИ ---
files_dir = 'files'
output_dir = 'protected_pages'

if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Очистка папки protected_pages перед конвертацией
for f in os.listdir(output_dir):
    os.remove(os.path.join(output_dir, f))

count = 0
for filename in os.listdir(files_dir):
    if not filename.lower().endswith('.pdf'):
        continue

    pdf_path = os.path.join(files_dir, filename)
    
    # Формируем имя для HTML (как в protect_books.py)
    inv_name = os.path.splitext(filename)[0] # Имя без .pdf
    safe_inv_name = inv_name.replace(' ', '_').replace('?', '').replace('*', '')
    html_filename = f"read_{safe_inv_name}.html"
    html_path = os.path.join(output_dir, html_filename)

    print(f"Конвертирую: {filename}...", end="")
    
    try:
        doc = fitz.open(pdf_path)
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        doc.close()

        # Простейшая очистка текста (убираем лишние переносы)
        full_text = re.sub(r'\n+', '\n\n', full_text)

        # Простой HTML-шаблон
        html_content = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>{inv_name}</title>
    <style>
        body {{ font-family: serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; background: #fdf6e3; color: #2a2114; }}
        h1 {{ text-align: center; }}
        p {{ text-indent: 30px; margin-bottom: 10px; }}
    </style>
</head>
<body>
    <h1>{inv_name}</h1>
    <div style="white-space: pre-wrap;">{full_text}</div>
</body>
</html>"""

        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        count += 1
        print(" ✅")
    except Exception as e:
        print(f" ❌ Ошибка: {e}")

print(f"\nГотово! Сконвертировано файлов: {count}")
print("Теперь запустите publish.bat, чтобы зашифровать их.")