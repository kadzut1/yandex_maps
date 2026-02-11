import time
import pandas as pd
from urllib.parse import quote
from playwright.sync_api import sync_playwright, TimeoutError


INPUT_CSV = "stomatology_vladivostok.csv"
OUTPUT_CSV = "stomatology_vladivostok_full.csv"

BASE_URL = "https://www.list-org.com"


def search_company(page, query):
    """
    Поиск компании на list-org
    """
    search_url = (
        f"{BASE_URL}/search?val={quote(query)}"
        "&type=all&okato=05&sort="
    )

    page.goto(search_url, timeout=30000)
    page.wait_for_timeout(2000)

    results = page.locator("a[href*='/company/']")

    if results.count() == 0:
        return None

    company_url = results.first.get_attribute("href")

    if not company_url.startswith("http"):
        company_url = BASE_URL + company_url

    return company_url


def get_inn_ogrn(page, company_url):

    inn = ""
    ogrn = ""

    try:
        page.goto(company_url, timeout=30000)

        page.wait_for_selector("table", timeout=10000)

        # ИНН
        inn_el = page.locator(
            "xpath=//td[contains(text(),'ИНН')]/following-sibling::td"
        )

        if inn_el.count():
            inn = inn_el.first.inner_text().strip()

        # ОГРН
        ogrn_el = page.locator(
            "xpath=//td[contains(text(),'ОГРН')]/following-sibling::td"
        )

        if ogrn_el.count():
            ogrn = ogrn_el.first.inner_text().strip()

    except TimeoutError:
        print("Timeout при открытии компании")

    return inn, ogrn


def main():

    df = pd.read_csv(INPUT_CSV)

    if "INN" not in df.columns:
        df["INN"] = ""

    if "OGRN" not in df.columns:
        df["OGRN"] = ""

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        total = len(df)

        for i, row in df.iterrows():

            name = str(row["name"])
            address = str(row.get("address", ""))

            print(f"{i+1}/{total}: {name}")

            company_url = None

            # -------- 1 попытка: name + address --------
            company_url = search_company(
                page, f"{name} {address}"
            )

            # -------- 2 попытка: только name --------
            if not company_url:
                print("Нет результата, ищем только по названию...")
                company_url = search_company(page, name)

            if company_url:
                inn, ogrn = get_inn_ogrn(page, company_url)
                df.at[i, "INN"] = inn
                df.at[i, "OGRN"] = ogrn
            else:
                print("Компания не найдена")

            time.sleep(2)

            # автосохранение
            if (i + 1) % 5 == 0:
                df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
                print("Сохранено...")

        browser.close()

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print("Готово!")


if __name__ == "__main__":
    main()
