# web-slot-checker

Мониторинг веб-страницы на наличие текста

---

## Возможности

- **Поиск** точного совпадения текста в HTML
- **Повторные попытки** при неудачных сценариях через Selenium
- Поддержкой пользовательской **сессии Chrome**
- **Звуковой сигнал** (winsound на Windows)
- Автоматическая установка **ChromeDriver** через webdriver-manager
- **Уведомление** в Telegram при удачных сценариях
- Полная настройка через .env
- Удобная разработка: **uv** для зависимостей и **pre-commit** для линтинга

---

## Требования

- Google Chrome или Chromium (установленный в системе)
- uv менеджер пакетов для Python

---

## Запуск

1. Клонируйте проект

```bash
git clone git@github.com:tatitrif/web-slot-checker.git
cd web-slot-checker
```

2. Запустите приложение

```bash
uv run --python 3.12 main.py
```

---

## Pre-commit

Проект использует .pre-commit-config.yaml для обеспечения стиля и типобезопасности:

```bash

# установить pre-commit на устройство
pip install pre-commit==3.8.0

# установить pre-commit в репозитории
pre-commit install

# выполнение pre-commit без коммита
pre-commit run --all-files

# выполнение коммита без pre-commit
git commit --no-verify -m "<message>"

```
