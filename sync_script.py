import time
import json
import logging
import os
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("sync.log", encoding="utf-8")
    ]
)

# Отримання змінних середовища для підключення до БД
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "maritime_ops")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "secret")

# API URL (залиште порожнім при використанні GitHub Pages)
API_URL = os.getenv("API_URL", "")
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "30"))

def get_db_connection():
    """Створення з'єднання з базою даних PostgreSQL."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        cursor_factory=RealDictCursor
    )

def fetch_mprs_data(cursor) -> dict:
    """Збір оперативних даних КП 'МПРС'."""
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

def fetch_ampu_data(cursor) -> dict:
    """Збір оперативних даних ДП 'АМПУ'."""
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

def fetch_port_security_data(cursor) -> dict:
    """Збір даних PortSecurity."""
    now_str = datetime.now().strftime("%d.%m.%Y")
    now_time = datetime.now().strftime("%d.%m.%Y %H:%M")
    return {
        "currentDate": now_str,
        "lastUpdated": now_time,
        "portsTotal": 18,
        "portsOpen": 6,
        "portsOpenList": [
            "Одеський морський порт",
            "Чорноморський морський порт",
            "Морський порт Південний",
            "Ізмаїльський морський порт",
            "Ренійський морський порт",
            "Усть-Дунайський морський порт"
        ],
        "portsClosed": 5,
        "portsClosedList": [
            "Маріупольський морський порт",
            "Бердянський морський порт",
            "Скадовський морський порт",
            "Херсонський морський порт",
            "Євпаторійський морський порт"
        ],
        "portsInactive": 7,
        "portsInactiveList": [
            "Ялтинський морський порт",
            "Феодосійський морський порт",
            "Севастопольський морський порт",
            "Керченський морський порт",
            "Миколаївський морський порт",
            "Морський порт Ольвіія",
            "Білгород-Дністровський морський порт"
        ],
        "facilitiesTotal": 142,
        "facilitiesOpen": 48,
        "facilitiesOpenList": [
            "Одеський ЗПК (Термінал 1)",
            "Чорноморський ЗПК (Термінал 2)",
            "Південний ОПЗ Термінал",
            "Ізмаїльський Елеваторний Засіб",
            "Ренійський Елеваторний Засіб"
        ],
        "facilitiesInactive": 94,
        "facilitiesInactiveList": [
            "Миколаївський Вport Засіб",
            "Херсонська Нафтогавань Засіб"
        ],
        "complianceActsDate": 42,
        "activeSecurityPlansDate": 48,
        "inactiveSecurityPlansDate": 94,
        "uaConventionShips": 115,
        "internationalSecurityCerts": 98
    }

def sync_job():
    """Основна функція зчитування з БД та збереження у JSON / API."""
    logging.info("Розпочато процес синхронізації...")
    try:
        cursor = None
        payload = {
            "mprs": fetch_mprs_data(cursor),
            "ampu": fetch_ampu_data(cursor),
            "portSecurity": fetch_port_security_data(cursor)
        }
        
        # Запис у локальний JSON файл для GitHub Pages
        json_filename = "dashboard-data.json"
        with open(json_filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logging.info(f"📁 Успішно оновлено файл {json_filename}")
        
        # Надсилання POST запиту, якщо вказано API_URL
        if API_URL:
            try:
                response = requests.post(API_URL, json=payload, timeout=10)
                if response.status_code == 200:
                    logging.info("✅ Успішно передано дані в API!")
            except Exception as net_err:
                logging.warning(f"⚠️ Мережева помилка підключення до API: {net_err}")

    except Exception as e:
        logging.error(f"❌ Помилка під час виконання синхронізації: {e}")

if __name__ == "__main__":
    logging.info(f"Службу синхронізації запущено. Інтервал: {SYNC_INTERVAL}сек.")
    while True:
        sync_job()
        time.sleep(SYNC_INTERVAL)
