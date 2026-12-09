'use client';

import React, { useState, useEffect } from 'react';
import { OpsReportingMPRS } from '../components/OpsReportingMPRS';
import { OpsReportingAMPU } from '../components/OpsReportingAMPU';
import { PortSecuritySection } from '../components/PortSecuritySection';
import { fetchDashboardData, initialDashboardData } from '../services/api';
import { DashboardFullData } from '../types/dashboard';

export default function OperationalDashboard() {
  const [data, setData] = useState<DashboardFullData>(initialDashboardData);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);

  const loadData = async () => {
    setIsRefreshing(true);
    const updated = await fetchDashboardData();
    setData(updated);
    setTimeout(() => setIsRefreshing(false), 400);
  };

  useEffect(() => {
    loadData();
    let interval: NodeJS.Timeout;
    if (autoRefresh) {
      interval = setInterval(() => {
        loadData();
      }, 30000); // Оперативне оновлення кожні 30 секунд
    }
    return () => clearInterval(interval);
  }, [autoRefresh]);

  return (
    <main className="w-screen h-screen bg-slate-950 text-slate-100 flex flex-col p-2.5 overflow-hidden select-none font-sans">
      {/* Top Header Bar */}
      <header className="flex items-center justify-between bg-slate-900 border border-slate-800 rounded-xl px-4 py-2 mb-2 shadow-md shrink-0">
        <div className="flex items-center gap-3">
          <div className="p-1.5 bg-cyan-600/20 border border-cyan-500/40 rounded-lg">
            <span className="text-xl">⚓</span>
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-wide uppercase text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400">
              Оперативний ситуаційний дашборд морської інфраструктури
            </h1>
            <p className="text-[11px] text-slate-400">
              Ops-Reporting (КП «МПРС», ДП «АМПУ») & PortSecurity (Охорона портів / Реєстр суден)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Auto Refresh Toggle */}
          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`px-2.5 py-1 rounded-lg text-xs font-semibold border flex items-center gap-1.5 transition-all ${
              autoRefresh
                ? 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60 hover:bg-emerald-900/40'
                : 'bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700'
            }`}
          >
            <span className={`w-2 h-2 rounded-full ${autoRefresh ? 'bg-emerald-400 animate-ping' : 'bg-slate-500'}`}></span>
            {autoRefresh ? 'Авто-оновлення (30с)' : 'Авто-оновлення вимкнено'}
          </button>

          {/* Manual Refresh Button */}
          <button
            onClick={loadData}
            disabled={isRefreshing}
            className="px-3 py-1 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition-all shadow-md flex items-center gap-1"
          >
            <span className={`inline-block ${isRefreshing ? 'animate-spin' : ''}`}>🔄</span>
            Оновити зараз
          </button>
        </div>
      </header>

      {/* Main Dashboard Layout (100vh Single Screen split) */}
      <div className="flex-1 grid grid-rows-12 gap-2 overflow-hidden">
        {/* Row 1: Ops-Reporting (КП МПРС + ДП АМПУ) - Takes 7 of 12 rows */}
        <div className="row-span-7 grid grid-cols-2 gap-2 overflow-hidden">
          <OpsReportingMPRS data={data.mprs} />
          <OpsReportingAMPU data={data.ampu} />
        </div>

        {/* Row 2: PortSecurity - Takes 5 of 12 rows */}
        <div className="row-span-5 overflow-hidden">
          <PortSecuritySection data={data.portSecurity} />
        </div>
      </div>
    </main>
  );
}
