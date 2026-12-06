import pandas as pd
import time
import random
import os
import warnings
import shutil
import requests
from requests.exceptions import RequestException
from ddgs import DDGS

# Отключаем системные предупреждения
warnings.filterwarnings('ignore')

# --- НАСТРОЙКИ ---
input_file = 'Каталог.xlsx'
column_name = 'Читать/Скачать'
MIN_SLEEP = 10 
MAX_SLEEP = 20

# Заголовки для запроса, чтобы сайты не блокировали как бота
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

# Проверка существования файла
if not os.path.exists(input_file):
    print(f"ОШИБКА: Файл '{input_file}' не найден в папке {os.getcwd()}")
    exit()

# Проверка на возможность записи (не открыт ли Excel)
try:
    with open(input_file, 'a+b') as f:
        pass
except PermissionError:
    print(f"ОШИБКА: Файл '{input_file}' защищен от записи или открыт в Excel. Закройте его и попробуйте снова.")
    exit()

# Резервная копия
backup_file = input_file.replace('.xlsx', '_backup.xlsx')
shutil.copy2(input_file, backup_file)
print(f"Создана резервная копия: {backup_file}")

print(f"Загружаю {input_file}...")
try:
    df = pd.read_excel(input_file, dtype=object)
except Exception as e:
    print(f"Ошибка чтения файла: {e}")
    exit()

# Оставляем только нужные столбцы (чтобы не тащить мусор)
needed_cols = ['Название', 'Автор', 'Издательство', 'Год', 'Шт', 'Раздел', 'Инв. номер', 'Дата']
actual_cols = [c for c in needed_cols if c in df.columns]
df = df[actual_cols]

# Удаляем пустые названия
df = df.dropna(subset=['Название'])
df = df[df['Название'].astype(str).str.strip() != '']

# Создаем столбец, если его нет
if column_name not in df.columns:
    df[column_name] = ''
    print(f"Создан новый столбец: '{column_name}'")
else:
    print(f"Столбец '{column_name}' уже существует.")

# Фильтруем только те строки, где ссылки еще нет
df_to_process = df[df[column_name].isna() | (df[column_name].astype(str).str.strip() == '')]

print(f"Книг для поиска (без готовых ссылок): {len(df_to_process)}")
print(f"Начинаю поиск с проверкой ссылок. Пауза: {MIN_SLEEP}-{MAX_SLEEP} сек.\n")

def check_link(url):
    """Проверяет, открывается ли ссылка. Возвращает True, если код ответа 200-399."""
    if not url or not str(url).startswith('http'):
        return False
    try:
        # Делаем HEAD-запрос (легче, чем GET). Разрешаем редиректы.
        response = requests.head(url, headers=HEADERS, timeout=5, allow_redirects=True)
        # Некоторые сайты не поддерживают HEAD, тогда пробуем GET (первые байты)
        if response.status_code == 405:
             response = requests.get(url, headers=HEADERS, timeout=5, stream=True)
             response.close()
        
        return response.status_code < 400
    except RequestException:
        return False

with DDGS() as ddgs:
    for index, row in df_to_process.iterrows():
        title = str(row.get('Название', '')).strip()
        author = str(row.get('Автор', '')).strip()
        
        # Формируем варианты запросов
        queries = [
            f'"{title}" {author} (pdf OR epub)',
            f'"{title}" {author} "читать онлайн"',
            f'{title} {author} скачать книгу'
        ]
        
        backend = random.choice(['google', 'bing', 'yandex', 'duckduckgo'])
        
        print(f"[{index+1}/{len(df)}] {title[:40]}...", end="", flush=True)
        
        found_link = None
        source = ""
        
        for query in queries:
            try:
                results = ddgs.text(query, max_results=3, backend=backend) # Берем 3 результата для проверки
                if results:
                    # Проверяем ссылки по очереди, пока не найдем рабочую
                    for res in results:
                        link = res['href']
                        if check_link(link):
                            found_link = link
                            source = backend
                            break
                    if found_link:
                        break
            except Exception:
                pass
        
        # Записываем результат
        if found_link:
            df.at[index, column_name] = found_link
            print(f" ✅ [{source}] (проверено)")
        else:
            print(f" ❌ (не найдено)")

        # Сохраняем файл после каждой книги
        try:
            df.to_excel(input_file, index=False)
        except PermissionError:
            print("\n⚠️ ВНИМАНИЕ: Excel открыт! Закройте файл, чтобы сохранить прогресс.")
            time.sleep(15)
            try:
                df.to_excel(input_file, index=False)
            except Exception as e:
                print(f"Не удалось сохранить: {e}")

        # Случайная пауза
        time.sleep(random.uniform(MIN_SLEEP, MAX_SLEEP))

print(f"\nГотово! Проверьте файл {input_file}.")
print(f"Резервная копия сохранена в {backup_file}")