import React from 'react';
import { AmpuData } from '../types/dashboard';

interface AmpuProps {
  data: AmpuData;
}

export const OpsReportingAMPU: React.FC<AmpuProps> = ({ data }) => {
  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex flex-col justify-between h-full shadow-lg relative overflow-hidden group hover:border-slate-700 transition-all">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-2">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full bg-cyan-500 animate-pulse"></div>
          <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
            1.2 ДП «АМПУ»
          </h2>
        </div>
        <div className="text-[11px] font-mono text-slate-400 bg-slate-950/60 px-2 py-0.5 rounded border border-slate-800">
          Актуально станом на: <span className="text-cyan-400 font-semibold">{data.lastUpdated}</span>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-2 flex-1 overflow-hidden">
        {/* Ports operational status list */}
        <div className="col-span-6 bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col overflow-hidden">
          <div className="text-xs font-semibold text-slate-300 mb-1.5 flex items-center justify-between border-b border-slate-800 pb-1">
            <span>Статус портів (зі звіту):</span>
            <span className="text-[10px] text-slate-500">{data.portsStatus.length} об'єктів</span>
          </div>
          <div className="overflow-y-auto flex-1 space-y-1 pr-1 custom-scrollbar">
            {data.portsStatus.map((port, idx) => {
              let badgeColor = 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
              if (port.status === 'з обмеженнями') badgeColor = 'bg-amber-500/10 text-amber-400 border-amber-500/30';
              if (port.status === 'призупинено') badgeColor = 'bg-orange-500/10 text-orange-400 border-orange-500/30';
              if (port.status === 'закритий') badgeColor = 'bg-rose-500/10 text-rose-400 border-rose-500/30';

              return (
                <div key={idx} className="flex items-center justify-between p-1.5 rounded bg-slate-900/60 border border-slate-800 text-[11px]">
                  <span className="font-semibold text-slate-200">{port.name}</span>
                  <div className="flex items-center gap-1.5">
                    <span className="text-[10px] text-slate-400 hidden sm:inline">{port.format}</span>
                    <span className={`px-1.5 py-0.5 rounded border text-[9px] font-medium ${badgeColor}`}>
                      {port.status}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Channels operational status */}
        <div className="col-span-6 bg-slate-950/50 border border-slate-800/80 rounded-lg p-2 flex flex-col justify-between">
          <div className="text-xs font-semibold text-slate-300 mb-1.5 border-b border-slate-800 pb-1">
            Стан судноплавних каналів:
          </div>
          <div className="space-y-1.5 overflow-y-auto pr-1 flex-1 custom-scrollbar">
            {data.channels.map((chan, idx) => {
              let dotColor = 'bg-emerald-400';
              if (chan.condition === 'обмежено') dotColor = 'bg-amber-400';
              if (chan.condition === 'закрито') dotColor = 'bg-rose-500';

              return (
                <div key={idx} className="p-1.5 rounded bg-slate-900/60 border border-slate-800 flex flex-col justify-center">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-semibold text-slate-200 flex items-center gap-1.5">
                      <span className={`w-1.5 h-1.5 rounded-full ${dotColor}`}></span>
                      {chan.name}
                    </span>
                    <span className="font-mono text-[10px] text-slate-300 font-bold bg-slate-800/80 px-1.5 py-0.5 rounded">
                      {chan.status}
                    </span>
                  </div>
                  {chan.notes && (
                    <div className="text-[10px] text-slate-400 mt-0.5 pl-3 border-l border-slate-800 italic">
                      {chan.notes}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
