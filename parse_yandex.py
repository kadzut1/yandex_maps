import time
import pandas as pd
from playwright.sync_api import sync_playwright

SEARCH_QUERY = "стоматологии владивосток"

def scroll_initial(page):
    """
    Первичная прокрутка списка организаций слева, чтобы подгрузились первые карточки
    """
    last_count = 0
    while True:
        cards = page.locator("div.search-business-snippet-view")
        current_count = cards.count()
        if current_count == last_count:
            break
        last_count = current_count
        page.locator("div.scroll__container").first.evaluate(
            "el => el.scrollBy(0, el.scrollHeight)"
        )
        time.sleep(1)


def parse_yandex():
    data = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # --- Открываем Яндекс.Карты ---
        page.goto("https://yandex.ru/maps", timeout=60000)

        # --- Ждем появления строки поиска ---
        page.wait_for_selector('input[placeholder*="Поиск"]')
        search_input = page.locator('input[placeholder*="Поиск"]').first
        search_input.click()
        page.keyboard.type(SEARCH_QUERY, delay=80)
        page.keyboard.press("Enter")
        page.wait_for_timeout(5000)

        # --- Первичная прокрутка списка ---
        print("Первичная прокрутка списка...")
        scroll_initial(page)

        i = 0
        while True:
            # --- Обновляем локатор карточек ---
            cards = page.locator("div.search-business-snippet-view")
            total = cards.count()
            if i >= total:
                break

            print(f"Обрабатываем {i+1}/{total}")

            # --- Скроллим список каждые 5 карточек ---
            if i != 0 and i % 5 == 0:
                page.locator("div.scroll__container").first.evaluate(
                    "el => el.scrollBy(0, 500)"
                )
                time.sleep(2)
                cards = page.locator("div.search-business-snippet-view")
                total = cards.count()

            try:
                # --- Открываем карточку ---
                cards.nth(i).click()
                page.wait_for_selector("div.business-card-view", timeout=8000)
                page.wait_for_timeout(1000)

                # --- Скроллим карточку чуть ниже для подгрузки контактов ---
                card_scroll = page.locator("div.business-card-view").first
                card_scroll.evaluate("el => el.scrollBy(0, 70)")
                page.wait_for_timeout(1000)

                # -------- Сбор данных --------
                name = page.locator("h1").inner_text() if page.locator("h1").count() else ""
                address = page.locator(".business-contacts-view__address").inner_text() if page.locator(".business-contacts-view__address").count() else ""
                site = page.locator(".business-urls-view__link").first.get_attribute("href") if page.locator(".business-urls-view__link").count() else ""
                phone = page.locator(".card-phones-view__phone-number").first.inner_text() if page.locator(".card-phones-view__phone-number").count() else ""

                data.append({
                    "name": name,
                    "address": address,
                    "site": site,
                    "phone": phone,
                    "yandex_url": page.url
                })

                print(name)

                # --- Возврат к списку ---
                page.go_back()
                page.wait_for_timeout(1500)
                i += 1

            except Exception as e:
                print("Ошибка при обработке карточки:", e)
                try:
                    page.go_back()
                    page.wait_for_timeout(1000)
                except:
                    pass
                i += 1
                continue

        browser.close()

    return pd.DataFrame(data)


if __name__ == "__main__":
    df = parse_yandex()
    df.to_csv("stomatology_vladivostok.csv", index=False, encoding="utf-8-sig")
    print("Готово! Данные сохранены в stomatology_vladivostok.csv")
