import time
import json
import logging
import os
import subprocess
import requests
from datetime import datetime

# Налаштування формату логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("sync.log", encoding="utf-8")
    ]
)

# Параметри конфігурації через змінні середовища
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "maritime_ops")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "secret")

# Автономне автооновлення у Git (True/False)
AUTO_GIT_PUSH = os.getenv("AUTO_GIT_PUSH", "false").lower() == "true"
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "30"))

def fetch_mprs_data(cursor=None) -> dict:
    """Збір оперативно-аналітичної інформації КП 'МПРС'."""
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    return {
        "lastUpdated": now_str,
        "distressSignals24h": 2,
        "distressSignalsYTD": 148,
        "sarOperations24h": 1,
        "sarOperationsYTD": 94,
        "rescuedPersons24h": 5,
        "rescuedPersonsYTD": 312,
        "vesselEscorts24h": 12,
        "vesselEscortsYTD": 1420,
        "safetyCalls24h": 34,
        "safetyCallsYTD": 4210,
        "readyUnitsOnDuty": 8,
        "readyUnitsTotal": 11
    }

def fetch_ampu_data(cursor=None) -> dict:
    """Збір інформації ДП 'АМПУ' щодо стану портів та каналів."""
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    return {
        "lastUpdated": now_str,
        "portsStatus": [
            {"name": "Одеса", "status": "без обмежень", "format": "24/7 повнофункціональний"},
            {"name": "Чорноморськ", "status": "без обмежень", "format": "24/7 повнофункціональний"},
            {"name": "Південний", "status": "без обмежень", "format": "24/7 повнофункціональний"},
            {"name": "Ізмаїл", "status": "з обмеженнями", "format": "штормове попередження"},
            {"name": "Рені", "status": "без обмежень", "format": "штатний режим"},
            {"name": "Усть-Дунайськ", "status": "з обмеженнями", "format": "світлий час доби"}
        ],
        "sulinaChannel": "Працює у штатному режимі. Проходження за графіком.",
        "bystreMouth": "Відкрито для руху суден з осадкою до 6.5м.",
        "bdlChannel": "Обмежено рух нічним часом через погодні умови.",
        "khersonChannel": "Тимчасово призупинено судоплавство.",
        "ukrainianCorridor": "Функціонує стабільно під ескортом та спостереженням."
    }

def fetch_port_security_data(cursor=None) -> dict:
    """Збір даних PortSecurity щодо охорони та реєстру суден."""
    now_str = datetime.now().strftime("%d.%m.%Y")
    now_time = datetime.now().strftime("%d.%m.%Y %H:%M")
    return {
        "currentDate": now_str,
        "lastUpdated": now_time,
        "portsTotal": 18,
        "portsOpen": 6,
        "portsOpenList": ["Одеса", "Чорноморськ", "Південний", "Ізмаїл", "Рені", "Усть-Дунайськ"],
        "portsClosed": 5,
        "portsClosedList": ["Маріуполь", "Бердянськ", "Скадовськ", "Херсон", "Євпаторія"],
        "portsInactive": 7,
        "portsInactiveList": ["Ялта", "Феодосія", "Севастополь", "Керч", "Миколаїв", "Ольвіія", "Білгород-Дністровський"],
        "facilitiesTotal": 142,
        "facilitiesOpen": 48,
        "facilitiesOpenList": ["Одеський ЗПК", "Чорноморський Т-1", "Південний ОПЗ", "Ізмаїльський Елеватор"],
        "facilitiesInactive": 94,
        "facilitiesInactiveList": ["Миколаївський Вport", "Херсонський Нафтогавань"],
        "complianceActsDate": 42,
        "activeSecurityPlansDate": 48,
        "inactiveSecurityPlansDate": 94,
        "uaConventionShips": 115,
        "internationalSecurityCerts": 98
    }

def git_auto_push():
    """Автоматичний push даних у GitHub репозиторій."""
    try:
        subprocess.run(["git", "add", "dashboard-data.json"], check=True)
        subprocess.run(["git", "commit", "-m", "auto: update dashboard data [skip ci]"], check=True)
        subprocess.run(["git", "push"], check=True)
        logging.info("🚀 Зміни успішно відправлено в GitHub!")
    except Exception as err:
        logging.warning(f"⚠️ Не вдалося відправити через Git: {err}")

def sync_job():
    """Основний цикл формування актуального зведення."""
    logging.info("Запуск циклу синхронізації...")
    try:
        cursor = None
        payload = {
            "mprs": fetch_mprs_data(cursor),
            "ampu": fetch_ampu_data(cursor),
            "portSecurity": fetch_port_security_data(cursor)
        }
        
        # 1. Збереження у файл dashboard-data.json
        json_filename = "dashboard-data.json"
        with open(json_filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logging.info(f"📁 Успішно збережено дані у {json_filename}")

        # 2. Автоматична відправка на GitHub, якщо увімкнено AUTO_GIT_PUSH
        if AUTO_GIT_PUSH:
            git_auto_push()

    except Exception as e:
        logging.error(f"❌ Помилка виконання синхронізації: {e}")

if __name__ == "__main__":
    logging.info(f"Службу запущено. Інтервал оновлення: {SYNC_INTERVAL} сек.")
    while True:
        sync_job()
        time.sleep(SYNC_INTERVAL)
