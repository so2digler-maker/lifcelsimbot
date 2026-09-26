import os
import re
import time
import requests
from playwright.sync_api import sync_playwright

URL = "https://shop.lifecell.ua/uk/esim-checkout/"
CHECK_INTERVAL = 10

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

seen_numbers = set()

def find_phone(text):
    pattern = r"\b(0\d{2})[\s-]?(\d{3})[\s-]?(\d{2})[\s-]?(\d{2})\b"

    for parts in re.findall(pattern, text):
        number = "".join(parts)
        if number.startswith((
            "050", "063", "066", "067", "068",
            "073", "093", "095", "096", "097",
            "098", "099"
        )):
            return number
    return None

def find_repeated(number):
    for length in (4, 3):
        for digit in "0123456789":
            sequence = digit * length
            if sequence in number:
                return sequence
    return None

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": message},
        timeout=15
    )
    response.raise_for_status()

def main():
    print("Lifecell monitor started")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(URL, wait_until="domcontentloaded", timeout=60000)

        while True:
            try:
                time.sleep(3)
                text = page.locator("body").inner_text()

                captcha_words = [
                    "captcha",
                    "Я не робот",
                    "I’m not a robot",
                    "I'm not a robot"
                ]

                if any(word.lower() in text.lower() for word in captcha_words):
                    send_telegram(
                        "⚠️ lifecell: обнаружена CAPTCHA. Монитор остановлен."
                    )
                    break

                number = find_phone(text)

                if number:
                    repeated = find_repeated(number)

                    formatted = (
                        f"{number[:3]} "
                        f"{number[3:6]} "
                        f"{number[6:8]} "
                        f"{number[8:]}"
                    )

                    print("Проверено:", formatted)

                    if repeated and number not in seen_numbers:
                        seen_numbers.add(number)

                        message = (
                            "🔥 НАЙДЕН КРАСИВЫЙ НОМЕР\n\n"
                            f"📱 {formatted}\n"
                            f"🔢 Повтор: {repeated}\n"
                            "💰 eSIM: 50 грн\n\n"
                            "Проверь номер на сайте lifecell."
                        )

                        send_telegram(message)
                        print(message)
                else:
                    print("Номер не найден")

                page.reload(
                    wait_until="domcontentloaded",
                    timeout=60000
                )
                time.sleep(CHECK_INTERVAL)

            except Exception as e:
                print("Ошибка:", e)
                time.sleep(15)

        browser.close()

if __name__ == "__main__":
    main()
