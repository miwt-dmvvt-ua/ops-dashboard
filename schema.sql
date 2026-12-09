-- ==============================================================================
-- СХЕМА БАЗИ ДАНИХ ОПЕРАТИВНОГО ДАШБОРДУ МОРСЬКОЇ ІНФРАСТРУКТУРИ
-- Підтримка PostgreSQL / MySQL
-- ==============================================================================

-- 1. Таблиця оперативно-аналітичної звітності КП "МПРС"
CREATE TABLE IF NOT EXISTS mprs_reporting (
    id SERIAL PRIMARY KEY,
    report_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    distress_signals_24h INT NOT NULL DEFAULT 0,
    distress_signals_ytd INT NOT NULL DEFAULT 0,
    sar_operations_24h INT NOT NULL DEFAULT 0,
    sar_operations_ytd INT NOT NULL DEFAULT 0,
    rescued_persons_24h INT NOT NULL DEFAULT 0,
    rescued_persons_ytd INT NOT NULL DEFAULT 0,
    vessel_escorts_24h INT NOT NULL DEFAULT 0,
    vessel_escorts_ytd INT NOT NULL DEFAULT 0,
    safety_calls_24h INT NOT NULL DEFAULT 0,
    safety_calls_ytd INT NOT NULL DEFAULT 0,
    ready_units_on_duty INT NOT NULL DEFAULT 0,
    ready_units_total INT NOT NULL DEFAULT 0
);

-- 2. Таблиця стану портів та каналів ДП "АМПУ"
CREATE TABLE IF NOT EXISTS ampu_ports (
    id SERIAL PRIMARY KEY,
    port_name VARCHAR(100) NOT NULL UNIQUE,
    status VARCHAR(50) NOT NULL, -- "без обмежень" / "з обмеженнями"
    work_format VARCHAR(150) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ampu_channels (
    id SERIAL PRIMARY KEY,
    channel_name VARCHAR(150) NOT NULL UNIQUE,
    channel_status TEXT NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Таблиця PortSecurity (охорона портів та реєстрація суден)
CREATE TABLE IF NOT EXISTS port_security_summary (
    id SERIAL PRIMARY KEY,
    report_date DATE DEFAULT CURRENT_DATE,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ports_total INT DEFAULT 18,
    ports_open_count INT DEFAULT 6,
    ports_closed_count INT DEFAULT 5,
    ports_inactive_count INT DEFAULT 7,
    facilities_total INT DEFAULT 142,
    facilities_open_count INT DEFAULT 48,
    facilities_inactive_count INT DEFAULT 94,
    compliance_acts_count INT DEFAULT 42,
    active_security_plans INT DEFAULT 48,
    inactive_security_plans INT DEFAULT 94,
    ua_convention_vessels INT DEFAULT 115,
    international_security_certs INT DEFAULT 98
);

-- Первинне заповнення демонстраційними даними
INSERT INTO mprs_reporting (
    distress_signals_24h, distress_signals_ytd, 
    sar_operations_24h, sar_operations_ytd, 
    rescued_persons_24h, rescued_persons_ytd, 
    vessel_escorts_24h, vessel_escorts_ytd, 
    safety_calls_24h, safety_calls_ytd, 
    ready_units_on_duty, ready_units_total
) VALUES (2, 148, 1, 94, 5, 312, 12, 1420, 34, 4210, 8, 11);
