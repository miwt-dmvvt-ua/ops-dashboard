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

# API URL (залиште порожнім, якщо використовуєте статичний JSON для GitHub Pages)
API_URL = os.getenv("API_URL", "")
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "30")) # Секунди між оновленнями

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
    
    # Приклад SQL запиту (розкоментуйте для реальної БД):
    # cursor.execute("SELECT signals_24h, signals_ytd, ops_24h, ops_ytd, rescued_24h, rescued_ytd, escort_24h, escort_ytd, safety_24h, safety_ytd, ready_units, total_units FROM mprs_stats ORDER BY created_at DESC LIMIT 1;")
    # row = cursor.fetchone()
    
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
    """Збір даних PortSecurity (охорона портів та реєстр)."""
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

def sync_job():
    """Основна функція зчитування з БД та збереження у JSON / відправки в API."""
    logging.info("Розпочато процес синхронізації...")
    
    try:
        # Розкоментуйте для реалього підключення до БД:
        # conn = get_db_connection()
        # cursor = conn.cursor()
        cursor = None
        
        mprs_data = fetch_mprs_data(cursor)
        ampu_data = fetch_ampu_data(cursor)
        security_data = fetch_port_security_data(cursor)
        
        payload = {
            "mprs": mprs_data,
            "ampu": ampu_data,
            "portSecurity": security_data
        }
        
        # 1. Запис у локальний JSON файл для GitHub Pages / статики
        json_filename = "dashboard-data.json"
        with open(json_filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logging.info(f"📁 Успішно оновлено файл {json_filename}")
        
        # 2. Якщо задано HTTP API_URL — надсилаємо POST запит
        if API_URL:
            try:
                response = requests.post(API_URL, json=payload, timeout=10)
                if response.status_code == 200:
                    logging.info("✅ Успішно передано дані в API!")
                else:
                    logging.warning(f"⚠️ API відповіло кодом {response.status_code}")
            except Exception as net_err:
                logging.warning(f"⚠️ Мережева помилка підключення до API: {net_err}")

    except Exception as e:
        logging.error(f"❌ Помилка під час виконання синхронізації: {e}")

if __name__ == "__main__":
    logging.info(f"Службу синхронізації запущено. Інтервал: {SYNC_INTERVAL}сек.")
    while True:
        sync_job()
        time.sleep(SYNC_INTERVAL)
