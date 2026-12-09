import React from 'react';

interface ModalListProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  items: string[];
}

export const ModalList: React.FC<ModalListProps> = ({ isOpen, onClose, title, items }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-700 rounded-xl shadow-2xl max-w-md w-full overflow-hidden flex flex-col max-h-[80vh]">
        <div className="px-5 py-3.5 border-b border-slate-800 flex justify-between items-center bg-slate-800/50">
          <h3 className="font-bold text-slate-100 text-sm flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
            {title} ({items.length})
          </h3>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg p-1 transition-colors text-xs font-bold px-2.5 py-1"
          >
            ✕ Закрити
          </button>
        </div>
        
        <div className="p-4 overflow-y-auto flex-1 space-y-1.5 custom-scrollbar">
          {items.map((item, idx) => (
            <div key={idx} className="p-2.5 rounded-lg bg-slate-800/40 border border-slate-700/50 text-xs text-slate-200 flex items-center gap-2">
              <span className="text-slate-500 text-[10px] font-mono w-5">#{idx + 1}</span>
              <span className="font-medium">{item}</span>
            </div>
          ))}
        </div>
        
        <div className="px-4 py-2.5 bg-slate-950/50 border-t border-slate-800 text-right">
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-md text-xs font-semibold transition-colors"
          >
            Зрозуміло
          </button>
        </div>
      </div>
    </div>
  );
};
