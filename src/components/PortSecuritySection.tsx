import React, { useState } from 'react';
import { PortSecurityData } from '../types/dashboard';
import { ModalList } from './ModalList';

interface PortSecurityProps {
  data: PortSecurityData;
}

export const PortSecuritySection: React.FC<PortSecurityProps> = ({ data }) => {
  const [modalState, setModalState] = useState<{ isOpen: boolean; title: string; items: string[] }>({
    isOpen: false,
    title: '',
    items: []
  });

  const openModal = (title: string, items: string[]) => {
    setModalState({ isOpen: true, title, items });
  };

  const closeModal = () => {
    setModalState({ ...modalState, isOpen: false });
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 flex flex-col justify-between h-full shadow-lg relative overflow-hidden group hover:border-slate-700 transition-all">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-2">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full bg-blue-500 animate-pulse"></div>
          <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
            2. PortSecurity — Зведена інформація стану охорони портів та Реєстр конвенційних суден
          </h2>
        </div>
        <div className="flex items-center gap-3 text-[11px] font-mono text-slate-400">
          <div>Поточна дата: <span className="text-slate-200 font-semibold">{data.currentDate}</span></div>
          <div className="bg-slate-950/60 px-2 py-0.5 rounded border border-slate-800">
            Оновлено: <span className="text-blue-400 font-semibold">{data.lastUpdated}</span>
          </div>
        </div>
      </div>

      {/* Main 4 Sub-Sections Grid */}
      <div className="grid grid-cols-4 gap-2.5 flex-1">
        {/* 2.1 Порти */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2.5 flex flex-col justify-between">
          <div className="flex items-center justify-between border-b border-slate-800 pb-1 mb-2">
            <span className="text-xs font-bold text-slate-200">2.1 Порти</span>
            <span className="text-xs font-mono font-extrabold text-blue-400">Всього: {data.ports.total}</span>
          </div>

          <div className="space-y-1.5 flex-1 flex flex-col justify-center">
            {/* Відкриті */}
            <div className="flex items-center justify-between bg-emerald-950/20 border border-emerald-900/40 p-1.5 rounded">
              <span className="text-[11px] text-emerald-300 font-medium">Відкриті: {data.ports.open.count}</span>
              <button
                onClick={() => openModal('Перелік відкритих портів', data.ports.open.items)}
                className="text-[10px] bg-emerald-900/40 hover:bg-emerald-800/60 text-emerald-200 font-semibold px-2 py-0.5 rounded transition-colors"
              >
                Список 📋
              </button>
            </div>

            {/* Закриті */}
            <div className="flex items-center justify-between bg-rose-950/20 border border-rose-900/40 p-1.5 rounded">
              <span className="text-[11px] text-rose-300 font-medium">Закриті: {data.ports.closed.count}</span>
              <button
                onClick={() => openModal('Перелік закритих портів', data.ports.closed.items)}
                className="text-[10px] bg-rose-900/40 hover:bg-rose-800/60 text-rose-200 font-semibold px-2 py-0.5 rounded transition-colors"
              >
                Список 📋
              </button>
            </div>

            {/* Недіючі */}
            <div className="flex items-center justify-between bg-amber-950/20 border border-amber-900/40 p-1.5 rounded">
              <span className="text-[11px] text-amber-300 font-medium">Недіючі: {data.ports.inactive.count}</span>
              <button
                onClick={() => openModal('Перелік недіючих портів', data.ports.inactive.items)}
                className="text-[10px] bg-amber-900/40 hover:bg-amber-800/60 text-amber-200 font-semibold px-2 py-0.5 rounded transition-colors"
              >
                Список 📋
              </button>
            </div>
          </div>
        </div>

        {/* 2.2 Портові засоби */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2.5 flex flex-col justify-between">
          <div className="flex items-center justify-between border-b border-slate-800 pb-1 mb-2">
            <span className="text-xs font-bold text-slate-200">2.2 Портові засоби</span>
            <span className="text-xs font-mono font-extrabold text-blue-400">Всього: {data.portFacilities.total}</span>
          </div>

          <div className="space-y-2 flex-1 flex flex-col justify-center">
            {/* Відкриті */}
            <div className="flex items-center justify-between bg-emerald-950/20 border border-emerald-900/40 p-2 rounded">
              <span className="text-[11px] text-emerald-300 font-medium">Відкриті: {data.portFacilities.open.count}</span>
              <button
                onClick={() => openModal('Перелік відкритих портових засобів', data.portFacilities.open.items)}
                className="text-[10px] bg-emerald-900/40 hover:bg-emerald-800/60 text-emerald-200 font-semibold px-2 py-0.5 rounded transition-colors"
              >
                Список 📋
              </button>
            </div>

            {/* Недіючі */}
            <div className="flex items-center justify-between bg-amber-950/20 border border-amber-900/40 p-2 rounded">
              <span className="text-[11px] text-amber-300 font-medium">Недіючі: {data.portFacilities.inactive.count}</span>
              <button
                onClick={() => openModal('Перелік недіючих портових засобів', data.portFacilities.inactive.items)}
                className="text-[10px] bg-amber-900/40 hover:bg-amber-800/60 text-amber-200 font-semibold px-2 py-0.5 rounded transition-colors"
              >
                Список 📋
              </button>
            </div>
          </div>
        </div>

        {/* 2.3 Акти про відповідність & Плани охорони */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2.5 flex flex-col justify-between">
          <div className="text-xs font-bold text-slate-200 border-b border-slate-800 pb-1 mb-2">
            2.3 Документи охорони
          </div>

          <div className="space-y-1.5 flex-1 flex flex-col justify-center">
            <div className="bg-slate-900/80 p-1.5 rounded border border-slate-800 flex justify-between items-center">
              <span className="text-[10px] text-slate-400">Акти про відповідність:</span>
              <span className="text-sm font-extrabold text-cyan-400 font-mono">{data.complianceActsCount}</span>
            </div>

            <div className="bg-slate-900/80 p-1.5 rounded border border-slate-800 flex justify-between items-center">
              <span className="text-[10px] text-slate-400">Діючі плани охорони:</span>
              <span className="text-sm font-extrabold text-emerald-400 font-mono">{data.securityPlans.activeCount}</span>
            </div>

            <div className="bg-slate-900/80 p-1.5 rounded border border-slate-800 flex justify-between items-center">
              <span className="text-[10px] text-slate-400">Недіючі плани:</span>
              <span className="text-sm font-extrabold text-rose-400 font-mono">{data.securityPlans.inactiveCount}</span>
            </div>
          </div>
        </div>

        {/* 2.4 Реєстр конвенційних суден */}
        <div className="bg-slate-950/50 border border-slate-800/80 rounded-lg p-2.5 flex flex-col justify-between">
          <div className="text-xs font-bold text-slate-200 border-b border-slate-800 pb-1 mb-2">
            2.4 Конвенційні судна
          </div>

          <div className="space-y-2 flex-1 flex flex-col justify-center">
            <div className="bg-slate-900/80 p-2 rounded border border-slate-800 flex flex-col">
              <span className="text-[10px] text-slate-400 leading-tight">Судна під прапором України:</span>
              <span className="text-xl font-extrabold text-blue-400 font-mono mt-0.5">{data.vessels.uaFlagConventionalCount}</span>
            </div>

            <div className="bg-slate-900/80 p-2 rounded border border-slate-800 flex flex-col">
              <span className="text-[10px] text-slate-400 leading-tight">Міжнародні свідоцтва охорони:</span>
              <span className="text-xl font-extrabold text-emerald-400 font-mono mt-0.5">{data.vessels.issuedCertificatesCount}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Modal for lists */}
      <ModalList
        isOpen={modalState.isOpen}
        onClose={closeModal}
        title={modalState.title}
        items={modalState.items}
      />
    </div>
  );
};
