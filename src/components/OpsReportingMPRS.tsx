import React from 'react';
import { MprsData } from '../types/dashboard';

interface MprsProps {
  data: MprsData;
}

export const OpsReportingMPRS: React.FC<MprsProps> = ({ data }) => {
  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex flex-col justify-between h-full shadow-lg relative overflow-hidden group hover:border-slate-700 transition-all">
      {/* Header with live timestamp */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-2">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></div>
          <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
            1.1 КП «МПРС»
          </h2>
        </div>
        <div className="text-[11px] font-mono text-slate-400 bg-slate-950/60 px-2 py-0.5 rounded border border-slate-800">
          Актуально станом на: <span className="text-emerald-400 font-semibold">{data.lastUpdated}</span>
        </div>
      </div>

      {/* Grid of metrics */}
      <div className="grid grid-cols-3 gap-2 flex-1">
        {/* Metric 1 */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between">
          <div className="text-[11px] text-slate-400 leading-tight">1.1.1 Сигнали лиха</div>
          <div className="flex items-baseline justify-between mt-1">
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">Добу</span>
              <span className="text-lg font-extrabold text-cyan-400">{data.distressSignals.last_24h}</span>
            </div>
            <div className="w-px h-6 bg-slate-800"></div>
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">З початку року</span>
              <span className="text-lg font-extrabold text-slate-200">{data.distressSignals.ytd}</span>
            </div>
          </div>
        </div>

        {/* Metric 2 */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between">
          <div className="text-[11px] text-slate-400 leading-tight">1.1.2 Пошуково-рятувальні оп.</div>
          <div className="flex items-baseline justify-between mt-1">
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">Добу</span>
              <span className="text-lg font-extrabold text-cyan-400">{data.sarOperations.last_24h}</span>
            </div>
            <div className="w-px h-6 bg-slate-800"></div>
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">З початку року</span>
              <span className="text-lg font-extrabold text-slate-200">{data.sarOperations.ytd}</span>
            </div>
          </div>
        </div>

        {/* Metric 3 */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between">
          <div className="text-[11px] text-slate-400 leading-tight">1.1.3 Врятовано / Допомога</div>
          <div className="flex items-baseline justify-between mt-1">
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">Добу</span>
              <span className="text-lg font-extrabold text-emerald-400">{data.rescuedPersons.last_24h}</span>
            </div>
            <div className="w-px h-6 bg-slate-800"></div>
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">З початку року</span>
              <span className="text-lg font-extrabold text-slate-200">{data.rescuedPersons.ytd}</span>
            </div>
          </div>
        </div>

        {/* Metric 4 */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between col-span-2">
          <div className="text-[11px] text-slate-400 leading-tight truncate">
            1.1.4 ПР забезпечення переходу суден (ескортування)
          </div>
          <div className="flex items-baseline justify-around mt-1">
            <div className="flex items-center gap-2">
              <span className="text-[10px] text-slate-500 uppercase">Минула доба:</span>
              <span className="text-base font-extrabold text-cyan-400">{data.vesselEscort.last_24h}</span>
            </div>
            <div className="w-px h-5 bg-slate-800"></div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] text-slate-500 uppercase">З початку року:</span>
              <span className="text-base font-extrabold text-slate-200">{data.vesselEscort.ytd}</span>
            </div>
          </div>
        </div>

        {/* Metric 5 */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between">
          <div className="text-[11px] text-slate-400 leading-tight">1.1.5 Виклики «Safety»</div>
          <div className="flex items-baseline justify-between mt-1">
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">Добу</span>
              <span className="text-lg font-extrabold text-amber-400">{data.safetyCalls.last_24h}</span>
            </div>
            <div className="w-px h-6 bg-slate-800"></div>
            <div className="text-center">
              <span className="text-[10px] text-slate-500 uppercase block">Рік</span>
              <span className="text-lg font-extrabold text-slate-200">{data.safetyCalls.ytd}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Footer metric: Ready SAR units */}
      <div className="mt-2 bg-slate-950/70 border border-slate-800 rounded-lg p-2 flex items-center justify-between">
        <div className="text-xs text-slate-300 font-medium flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
          1.1.6 ПР одиниці у постійній готовності
        </div>
        <div className="text-xs font-mono">
          <span className="text-emerald-400 font-bold text-sm">{data.sarUnits.onDuty}</span>
          <span className="text-slate-500 font-bold mx-1">/</span>
          <span className="text-slate-300 font-bold text-sm">{data.sarUnits.total}</span>
          <span className="text-[10px] text-slate-500 ml-1.5">(чергування / всього)</span>
        </div>
      </div>
    </div>
  );
};
