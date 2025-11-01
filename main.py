"""
Основной модуль мониторинга веб-страницы на наличие заданного текста.

При обнаружении текста отправляется уведомление в Telegram и воспроизводится звуковой
сигнал.
"""

import logging
import os
import time

import requests
from dotenv import load_dotenv
from selenium import webdriver
from selenium.common.exceptions import WebDriverException, TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
TARGET_URL = os.getenv("TARGET_URL", "").strip()
SEARCH_TEXT = os.getenv("SEARCH_TEXT", "").strip()

# Валидация обязательных параметров
if not all([TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, TARGET_URL, SEARCH_TEXT]):
    logger.error(
        "Отсутствуют обязательные переменные в .env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, TARGET_URL, SEARCH_TEXT"
    )
    exit(1)

CHROME_USER_DATA_DIR = os.getenv("CHROME_USER_DATA_DIR", r"C:\TempProfile")
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "10"))
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "10"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "144"))  # 24 часа * 6
ALARM_SOUND_PATH = os.getenv("ALARM_SOUND_PATH")


def escape_html(text: str) -> str:
    """Экранирует HTML-символы для безопасной отправки в Telegram с parse_mode=HTML."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def send_telegram_message(text: str) -> bool:
    """Отправляет сообщение в Telegram."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    safe_text = escape_html(text)
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": safe_text, "parse_mode": "HTML"}
    try:
        response = requests.post(url, data=payload, timeout=10)
        response.raise_for_status()
        logger.info("Сообщение отправлено в Telegram.")
        return True
    except requests.RequestException as e:
        logger.error(f"Ошибка отправки в Telegram: {e}")
        return False


def play_alarm(sound_path: str = ALARM_SOUND_PATH, repeat: int = 5) -> None:
    """Проигрывает звуковой сигнал."""
    try:
        # Попытка на Windows
        if os.name == "nt":
            import winsound

            for _ in range(repeat):
                winsound.PlaySound(
                    sound_path, winsound.SND_FILENAME | winsound.SND_NODEFAULT
                )
    except Exception as e:
        logger.warning(f"Не удалось воспроизвести звук: {e}")


def create_driver() -> webdriver.Chrome:
    """Создаёт экземпляр Chrome с заданным профилем."""
    options = Options()
    options.add_argument(f"--user-data-dir={CHROME_USER_DATA_DIR}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        return driver
    except WebDriverException as e:
        logger.error(f"Не удалось запустить Chrome: {e}")
        raise


def check_page(driver: webdriver.Chrome, url: str, search_text: str) -> bool:
    """Проверяет наличие текста на странице."""
    try:
        driver.get(url)
        # Ждём, пока страница полностью загрузится
        WebDriverWait(driver, PAGE_LOAD_TIMEOUT).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        page_source = driver.page_source
        logger.debug(page_source)
        found = search_text in page_source
        return found
    except TimeoutException:
        logger.warning("Таймаут загрузки страницы")
        return False
    except Exception as e:
        logger.error(f"Ошибка при проверке страницы: {e}")
        return False


def check_with_retry(driver: webdriver.Chrome) -> bool:
    """Основной цикл проверки с повторами."""
    wait_seconds = CHECK_INTERVAL_MINUTES * 60
    for attempt in range(1, MAX_RETRIES + 1):
        logger.info(f"Попытка {attempt}/{MAX_RETRIES}")
        found = check_page(driver, TARGET_URL, SEARCH_TEXT)
        message = f"Поиск '{SEARCH_TEXT}': {'найдено' if found else 'не найдено'} на {TARGET_URL}"
        logger.info(message)
        if found:
            send_telegram_message(message)
            play_alarm()
            return True

        if attempt < MAX_RETRIES:
            logger.info(
                f"🕒 Следующая проверка через {CHECK_INTERVAL_MINUTES} мин...\n"
            )
            time.sleep(wait_seconds)

    logger.error("Все попытки исчерпаны. Текст не найден.")
    return False


def main() -> None:
    """Главная функция скрипта."""
    driver = None
    try:
        driver = create_driver()
        check_with_retry(driver)
    except KeyboardInterrupt:
        logger.info("Работа прервана пользователем.")
    except Exception as e:
        logger.exception(f"Критическая ошибка: {e}")
    finally:
        if driver:
            driver.quit()
            logger.info("WebDriver завершён.")


if __name__ == "__main__":
    main()
