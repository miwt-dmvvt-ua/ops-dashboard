-- Ops-Reporting & PortSecurity schema (MIWT / DMVVT)
CREATE TABLE IF NOT EXISTS sar_metrics (
    id SERIAL PRIMARY KEY,
    reference_date TEXT NOT NULL,
    distress_24h INTEGER NOT NULL DEFAULT 0,
    distress_ytd INTEGER NOT NULL DEFAULT 0,
    ops_24h INTEGER NOT NULL DEFAULT 0,
    ops_ytd INTEGER NOT NULL DEFAULT 0,
    rescued_24h INTEGER NOT NULL DEFAULT 0,
    rescued_ytd INTEGER NOT NULL DEFAULT 0,
    escort_24h INTEGER NOT NULL DEFAULT 0,
    escort_ytd INTEGER NOT NULL DEFAULT 0,
    safety_24h INTEGER NOT NULL DEFAULT 0,
    safety_ytd INTEGER NOT NULL DEFAULT 0,
    units_on_duty INTEGER NOT NULL DEFAULT 0,
    units_total INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS seaports (
    locode VARCHAR(5) PRIMARY KEY,
    name TEXT NOT NULL,
    basin TEXT NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('open', 'closed', 'inactive')),
    facilities_count INTEGER NOT NULL DEFAULT 0,
    note TEXT
);

CREATE TABLE IF NOT EXISTS port_facilities (
    id VARCHAR(20) PRIMARY KEY,
    name TEXT NOT NULL,
    port_name TEXT NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('open', 'inactive')),
    security_level TEXT NOT NULL,
    act_code TEXT NOT NULL,
    act_valid BOOLEAN NOT NULL DEFAULT FALSE,
    plan_status VARCHAR(20) NOT NULL CHECK (plan_status IN ('active', 'inactive'))
);
