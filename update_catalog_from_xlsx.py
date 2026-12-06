#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
update_catalog_from_xlsx.py
============================
Пересобирает HTML-каталог библиотеки из одного файла Excel.
...
"""

import sys
import os
import re
import json
import datetime

try:
    import pandas as pd
except ImportError:
    sys.exit(
        "ОШИБКА: не найден пакет pandas. Установите зависимости:\n"
        "    pip install pandas openpyxl --break-system-packages\n"
        "(или без флага --break-system-packages, если это ваш личный компьютер)"
    )

# ---------------------------------------------------------------------------
# Соответствие "смысл столбца" -> ключевые слова для поиска в заголовках xlsx
# ---------------------------------------------------------------------------
HEADER_HINTS = {
    "title": ["назв", "title", "книг"],
    "author": ["автор", "author"],
    "publisher": ["издат", "publisher"],
    "year": ["год", "year"],
    "copies": ["экземп", "кол-во", "количество", "copies"],
    "section": ["раздел", "секц", "section", "категор"],
    "inventory": ["инвентар", "инв.", "inventory", "номер"],
    "date_added": ["добавл", "дата", "date"],
    "cover": ["обложк", "cover", "фото", "изображ"],
    "read_link": ["читать", "скачать", "ссылк", "link"], # Новое поле
}
FIELD_ORDER = ["title", "author", "publisher", "year", "copies", "section", "inventory", "date_added", "cover", "read_link"]

SECTION_FIX = {
    "ESPA?OL": "ESPAÑOL",
    "FRAN?AIS": "FRANÇAIS",
    "Italiana": "ITALIANA",
    "Энциклопедии": "Энциклопедия",
    "НА иностр. Язык": "на иностр. язык",
}

STOP_WORDS = {
    "КАК", "ЕЁ", "ЕГО", "ИЛИ", "ДЛЯ", "ПРИ", "ОТ", "ДО", "ПО", "ИЗ", "НА",
    "И", "В", "К", "С", "О", "У", "ЙОГИ", "КНИГА", "ТОМ",
}


def detect_columns(df):
    header_row = [str(c).strip().lower() for c in df.columns]
    mapping = {}
    for field, hints in HEADER_HINTS.items():
        for i, col_name in enumerate(header_row):
            if any(h in col_name for h in hints):
                mapping[field] = i
                break

    if len(mapping) >= 3:
        print(f"Обнаружены заголовки столбцов, сопоставлено полей: {len(mapping)}")
        return mapping, True

    print("Заголовки не распознаны — использую порядок столбцов A-J (без строки заголовка).")
    mapping = {field: i for i, field in enumerate(FIELD_ORDER) if i < len(df.columns)}
    return mapping, False


def check_files_exist(xlsx_path, template_path):
    problems = []

    if not os.path.isfile(xlsx_path):
        problems.append(f"Не найден файл каталога: {xlsx_path}")
    elif not xlsx_path.lower().endswith((".xlsx", ".xlsm", ".xls")):
        problems.append(f"Файл '{xlsx_path}' не похож на Excel-файл (.xlsx/.xls).")

    if not os.path.isfile(template_path):
        problems.append(f"Не найден файл шаблона: {template_path}")

    if problems:
        print("ОШИБКА — скрипт остановлен, ничего не изменено:\n")
        for p in problems:
            print(" ✗ " + p)
        sys.exit(1)


def validate_mapping(df, mapping, has_header):
    warnings = []
    n = len(df)
    sample_n = min(n, 300)
    sample = df.iloc[:sample_n]

    def col_values(field):
        idx = mapping.get(field)
        if idx is None or idx >= len(df.columns):
            return None
        return sample.iloc[:, idx]

    title_vals = col_values("title")
    if title_vals is None:
        print("ОШИБКА — скрипт остановлен: не удалось определить столбец 'Название'.")
        sys.exit(1)
    non_empty_titles = title_vals.dropna().astype(str).str.strip()
    non_empty_titles = non_empty_titles[non_empty_titles != ""]
    if len(non_empty_titles) == 0:
        print("ОШИБКА — скрипт остановлен: столбец 'Название' пуст.")
        sys.exit(1)

    return warnings


def print_preview(records, limit=3):
    print("\nПроверьте на глаз, что поля не перепутаны (первые записи):")
    for r in records[:limit]:
        print(f"  • «{r['title']}» — {r['author'] or '(автор не указан)'}, "
              f"{r['year'] or 'год не указан'}, раздел: {r['section']}, "
              f"инв. № {r['inventory'] or '—'}")
    print()


def clean_year(raw):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return 0
    s = str(raw).strip()
    if not s or s.lower() == "nan":
        return 0
    m = re.search(r"\d{3,4}", s)
    return int(m.group()) if m else 0


def clean_copies(raw):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return 1
    s = str(raw).strip()
    m = re.search(r"\d+", s)
    return int(m.group()) if m else 1


def clean_date(raw):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return ""
    if isinstance(raw, (datetime.datetime, datetime.date)):
        return raw.strftime("%Y-%m-%d")
    s = str(raw).strip()
    if not s or s.lower() == "nan":
        return ""
    s = s.replace(".", "-").replace("/", "-").replace(" ", "-")
    parts = [p for p in s.split("-") if p]
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        y, m, d = parts
        if len(y) != 4:
            d, m, y = parts
        return f"{y}-{m.zfill(2)}-{d.zfill(2)}"
    return s


def clean_str(raw):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return ""
    return str(raw).strip()


def infer_type(section, title):
    s = section.lower()
    t = title.lower()
    if "курс" in s:
        return "курс"
    if "священ" in s:
        return "священный текст"
    if "агиограф" in s:
        return "биография"
    if "йога" in s and "курс" not in s:
        return "практическое руководство"
    if "аюрвед" in s:
        return "Аюрведа"
    if "медицин" in s:
        return "медицина"
    if "иностр" in s or "язык" in s:
        return "самоучитель"
    if "книги гуру" in s:
        return "книга гуру"
    if "детск" in s:
        return "для детей"
    if "словар" in s:
        return "словарь"
    if "журнал" in t or "issue" in t or "vol." in t:
        return "журнал"
    return "книга"


def extract_tags(title, section):
    tags = [section]
    words = re.findall(r"[А-ЯЁ][а-яёА-ЯЁ\-]{2,}", title)
    seen = set(tags)
    count = 0
    for w in words:
        if w.upper() in STOP_WORDS or w in seen:
            continue
        seen.add(w)
        tags.append(w)
        count += 1
        if count >= 3:
            break
    return tags


def make_auto_filename(xlsx_path):
    now = datetime.datetime.now()
    stamp = now.strftime("%Y %m %d %H %M")
    folder = os.path.dirname(os.path.abspath(xlsx_path))
    return os.path.join(folder, f"catalog {stamp}.html")


def main():
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        sys.exit(1)

    xlsx_path, template_path = sys.argv[1], sys.argv[2]
    output_path = sys.argv[3] if len(sys.argv) == 4 else make_auto_filename(xlsx_path)

    check_files_exist(xlsx_path, template_path)

    print(f"Читаю {xlsx_path} ...")
    try:
        raw = pd.read_excel(xlsx_path, sheet_name=0, header=None, dtype=object)
        with_header = pd.read_excel(xlsx_path, sheet_name=0, dtype=object)
    except Exception as e:
        print(f"ОШИБКА при чтении xlsx-файла: {e}")
        sys.exit(1)

    if len(with_header) == 0 and len(raw) == 0:
        print(f"ОШИБКА: файл '{xlsx_path}' не содержит данных на первом листе.")
        sys.exit(1)

    mapping, has_header = detect_columns(with_header)
    df = with_header if has_header else raw
    if has_header:
        df = df.reset_index(drop=True)
    else:
        df = raw

    warnings = validate_mapping(df, mapping, has_header)
    if warnings:
        print("\nВНИМАНИЕ — возможны проблемы с сопоставлением столбцов:")
        for w in warnings:
            print(" ⚠ " + w)
        print("Скрипт всё равно продолжит и создаст файл.\n")

    records = []
    seen_keys = set()
    skipped_empty = 0
    dupe_count = 0

    for _, row in df.iterrows():
        def get(field):
            idx = mapping.get(field)
            if idx is None or idx >= len(row):
                return None
            return row.iloc[idx]

        title = clean_str(get("title"))
        if not title or title.lower() in ("nan", "название", "title"):
            skipped_empty += 1
            continue

        author = clean_str(get("author"))
        publisher = clean_str(get("publisher"))
        year = clean_year(get("year"))
        copies = clean_copies(get("copies"))
        section = clean_str(get("section")) or "Без раздела"
        section = SECTION_FIX.get(section, section)
        inventory = clean_str(get("inventory"))
        date_added = clean_date(get("date_added"))
        cover = clean_str(get("cover"))
        read_link = clean_str(get("read_link")) # Читаем ссылку

        key = (title.lower(), author.lower(), inventory.lower())
        if key in seen_keys:
            dupe_count += 1
            continue
        seen_keys.add(key)

        records.append({
            "title": title,
            "author": author,
            "publisher": publisher,
            "year": year,
            "copies": copies,
            "section": section,
            "inventory": inventory,
            "date_added": date_added,
            "language": "ru",
            "type": infer_type(section, title),
            "tags": extract_tags(title, section),
            "cover": cover,
            "read_link": read_link, # Добавляем в словарь
        })

    records.sort(key=lambda r: r["title"].lower())

    print(f"Готово: {len(records)} книг. Пропущено пустых строк: {skipped_empty}. Дубликатов убрано: {dupe_count}.")

    if len(records) == 0:
        print("ОШИБКА: после обработки не осталось ни одной книги.")
        sys.exit(1)

    print_preview(records)

    if os.path.abspath(output_path) == os.path.abspath(template_path):
        print("ОШИБКА: имя итогового файла совпадает с именем шаблона.")
        sys.exit(1)

    try:
        with open(template_path, encoding="utf-8") as f:
            html = f.read()
    except Exception as e:
        print(f"ОШИБКА при чтении шаблона: {e}")
        sys.exit(1)

    if "__CATALOG_DATA__" not in html:
        print("ОШИБКА: в файле шаблона не найден маркер __CATALOG_DATA__.")
        sys.exit(1)

    data_json = json.dumps(records, ensure_ascii=False)
    html = html.replace("__CATALOG_DATA__", data_json)

    book_count = len(records)
    html = re.sub(r"\d+ книг[а]?,", f"{book_count} книг,", html)
    html = re.sub(r"\d+ книг[а]? с обложками", f"{book_count} книг с обложками", html)

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception as e:
        print(f"ОШИБКА при сохранении файла: {e}")
        sys.exit(1)

    print(f"Сохранено: {output_path}")


if __name__ == "__main__":
    main()