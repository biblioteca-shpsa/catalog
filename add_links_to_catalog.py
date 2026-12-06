import pandas as pd
import time
import random
import os
import warnings
import shutil
import requests
from requests.exceptions import RequestException
from ddgs import DDGS

warnings.filterwarnings('ignore')

# --- НАСТРОЙКИ ---
input_file = 'Каталог.xlsx'
column_name = 'Ссылка' 
local_file_column = 'Файл' 

# Увеличили паузу, чтобы поисковики не банили
MIN_SLEEP = 20 
MAX_SLEEP = 30

# Доверенные сайты (не проверяем их через requests, чтобы не получить 403)
TRUSTED_DOMAINS = [
    'litres.ru', 'ozon.ru', 'wildberries.ru', 'ast.ru', 'eksmo.ru', 
    'labirint.ru', 'book24.ru', 'chitai-gorod.ru', 'royallib.com', 
    'libking.ru', 'knijky.ru', 'avidreaders.ru', 'vk.com', 'yandex.ru', 
    'drive.google', 'mail.ru'
]

# Мусор (выкидываем сразу)
BLOCKED_DOMAINS = [
    'vedantu.com', 'ncert.nic.in', 'byjus.com', 'toppr.com', 
    'learncbse.in', 'doubtnut.com', 'brainly.in', 'scribd.com'
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

if not os.path.exists(input_file):
    print(f"ОШИБКА: Файл '{input_file}' не найден.")
    exit()

try:
    with open(input_file, 'a+b') as f:
        pass
except PermissionError:
    print(f"ОШИБКА: Файл '{input_file}' открыт в Excel. Закройте его.")
    exit()

backup_file = input_file.replace('.xlsx', '_backup.xlsx')
shutil.copy2(input_file, backup_file)
print(f"Создана резервная копия: {backup_file}")

print(f"Загружаю {input_file}...")
try:
    df = pd.read_excel(input_file, dtype=object)
except Exception as e:
    print(f"Ошибка чтения файла: {e}")
    exit()

needed_cols = ['Название', 'Автор', 'Издательство', 'Год', 'Шт', 'Раздел', 'Инв. номер', 'Дата', local_file_column]
actual_cols = [c for c in needed_cols if c in df.columns]
df = df[actual_cols]

df = df.dropna(subset=['Название'])
df = df[df['Название'].astype(str).str.strip() != '']

if column_name not in df.columns:
    df[column_name] = ''
    print(f"Создан новый столбец: '{column_name}'")
else:
    print(f"Столбец '{column_name}' уже существует.")

def is_bad_link(url):
    if pd.isna(url) or str(url).strip() == '':
        return True
    url_str = str(url).lower()
    if any(bad in url_str for bad in BLOCKED_DOMAINS):
        return True
    return False

df_to_process = df[df[column_name].apply(is_bad_link)]

print(f"Книг для поиска ссылок: {len(df_to_process)}")
print(f"Начинаю поиск. Пауза: {MIN_SLEEP}-{MAX_SLEEP} сек.\n")

def is_trusted(url):
    if not url: return False
    url_lower = url.lower()
    return any(domain in url_lower for domain in TRUSTED_DOMAINS)

def check_link(url):
    if not url or not str(url).startswith('http'):
        return False
    
    # Если это известный книжный сайт — доверяем без проверки (чтобы не получить 403)
    if is_trusted(url):
        return True

    try:
        response = requests.head(url, headers=HEADERS, timeout=5, allow_redirects=True)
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
        
        # Ищем везде, без ограничений
        queries = [
            f'"{title}" {author}',
            f'{title} {author} книга',
            f'"{title}" {author} читать',
            f'"{title}" {author} (pdf OR epub)'
        ]
        
        backend = random.choice(['google', 'bing', 'yandex', 'duckduckgo'])
        
        print(f"[{index+1}/{len(df_to_process)}] {title[:40]}...", end="", flush=True)
        
        found_link = None
        source = ""
        
        for query in queries:
            try:
                results = ddgs.text(query, max_results=5, backend=backend)
                if results:
                    for res in results:
                        link = res['href']
                        # Пропускаем мусор
                        if any(bad in link.lower() for bad in BLOCKED_DOMAINS):
                            continue
                        # Проверяем, открывается ли (или доверяем, если это магазин)
                        if check_link(link):
                            found_link = link
                            source = backend
                            break
                    if found_link:
                        break
            except Exception:
                pass
        
        if found_link:
            df.at[index, column_name] = found_link
            print(f" ✅ [{source}]")
        else:
            df.at[index, column_name] = ''
            print(f" ❌ (не найдено)")

        try:
            df.to_excel(input_file, index=False)
        except PermissionError:
            print("\n⚠️ ВНИМАНИЕ: Excel открыт! Закройте файл.")
            time.sleep(15)
            try:
                df.to_excel(input_file, index=False)
            except Exception as e:
                print(f"Не удалось сохранить: {e}")

        time.sleep(random.uniform(MIN_SLEEP, MAX_SLEEP))

print(f"\nГотово! Проверьте файл {input_file}.")
print(f"Резервная копия сохранена в {backup_file}")