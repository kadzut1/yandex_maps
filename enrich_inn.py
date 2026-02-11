import time
import re
import requests
import pandas as pd


INPUT_CSV = "stomatology_vladivostok.csv"
OUTPUT_CSV = "stomatology_vladivostok_full.csv"


def normalize_name(name):
    if not isinstance(name, str):
        return ""

    name = name.upper()

    remove_words = [
        "СТОМАТОЛОГИЯ",
        "СТОМАТОЛОГИЧЕСКАЯ",
        "КЛИНИКА",
        "МЕДИЦИНСКИЙ ЦЕНТР",
        "ООО",
        "ИП",
        '"', "'", "«", "»"
    ]

    for w in remove_words:
        name = name.replace(w, "")

    name = re.sub(r"\s+", " ", name)
    return name.strip()


def get_inn_from_egrul(name):

    try:
        query = normalize_name(name)

        if not query:
            return "", ""

        # 1️⃣ получаем токен
        r = requests.post(
            "https://egrul.nalog.ru/",
            data={"query": query},
            timeout=10
        )

        token = r.json().get("t")
        if not token:
            return "", ""

        time.sleep(1)

        # 2️⃣ получаем результат
        result = requests.get(
            f"https://egrul.nalog.ru/search-result/{token}",
            timeout=10
        )

        rows = result.json().get("rows", [])
        if not rows:
            return "", ""

        company = rows[0]

        inn = company.get("i", "")
        ogrn = company.get("o", "")

        return inn, ogrn

    except Exception as e:
        print("Ошибка ЕГРЮЛ:", e)
        return "", ""

def main():

    df = pd.read_csv(INPUT_CSV)

    if "INN" not in df.columns:
        df["INN"] = ""

    if "OGRN" not in df.columns:
        df["OGRN"] = ""

    total = len(df)

    for i, row in df.iterrows():

        name = str(row.get("name", ""))

        print(f"{i+1}/{total} -> {name}")

        inn, ogrn = get_inn_from_egrul(name)

        df.at[i, "INN"] = inn
        df.at[i, "OGRN"] = ogrn

        print("INN:", inn)

        # чтобы не получить бан от ФНС
        time.sleep(1.2)

        # автосохранение
        if (i + 1) % 10 == 0:
            df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
            print("Сохранено...")

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print("✅ Готово!")


if __name__ == "__main__":
    main()
