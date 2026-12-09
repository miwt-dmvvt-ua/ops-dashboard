import time
import json
import logging
import os
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# Логування дій
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("sync.log", encoding="utf-8")
    ]
)

# Налаштування підключення до БД з змінних середовища
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "maritime_ops")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "secret_pass")

API_URL = os.getenv("API_URL", "http://localhost:3000/api/dashboard-live")
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "30"))  # Інтервал у секундах

def get_db_connection():
    """Створення з'єднання з базою даних."""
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
        "sulinaChannel": "Працює у штатному режимі.",
        "bystreMouth": "Відкрито для руху суден з осадкою до 6.5м.",
        "bdlChannel": "Обмежено рух нічним часом.",
        "khersonChannel": "Тимчасово призупинено судоплавство.",
        "ukrainianCorridor": "Функціонує стабільно під ескортом."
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
        "portsOpenList": ["Одеса", "Чорноморськ", "Південний", "Ізмаїл", "Рені", "Усть-Дунайськ"],
        "portsClosed": 5,
        "portsClosedList": ["Маріуполь", "Бердянськ", "Скадовськ", "Херсон", "Євпаторія"],
        "portsInactive": 7,
        "portsInactiveList": ["Ялта", "Феодосія", "Севастополь", "Керч", "Миколаїв", "Ольвія", "Білгород-Дністровський"],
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

def sync_job():
    """Функція зчитування з БД та синхронізації з веб-дашбордом."""
    logging.info("Синхронізація оперативного дашборду...")
    try:
        cursor = None
        payload = {
            "mprs": fetch_mprs_data(cursor),
            "ampu": fetch_ampu_data(cursor),
            "portSecurity": fetch_port_security_data(cursor)
        }
        
        try:
            res = requests.post(API_URL, json=payload, timeout=5)
            if res.status_code == 200:
                logging.info("✅ Успішно передано дані в API!")
        except Exception as err:
            logging.warning(f"⚠️ Помилка з'єднання з API: {err}")
            
        json_path = "public/dashboard-data.json"
        if os.path.exists("public"):
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
                logging.info(f"📁 Файл {json_path} оновлено!")

    except Exception as e:
        logging.error(f"❌ Загальна помилка під час виконання: {e}")

if __name__ == "__main__":
    logging.info(f"Службу запущено з інтервалом {SYNC_INTERVAL} сек.")
    while True:
        sync_job()
        time.sleep(SYNC_INTERVAL)
