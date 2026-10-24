import type { OriginType, SourceRef } from '../types/schemas';
import { CheckCircle2, Building2, Cpu, ExternalLink, ShieldCheck } from 'lucide-react';

interface ClaimItemProps {
  text: string;
  origin: OriginType;
  sourceRefs?: SourceRef[];
  confidence?: number | null;
}

export const ClaimItem: React.FC<ClaimItemProps> = ({ text, origin, sourceRefs, confidence }) => {
  const badgeConfig = {
    fact: {
      label: 'Факт',
      bg: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      icon: CheckCircle2,
    },
    bank_position: {
      label: 'Аналитика Альфа-Банка',
      bg: 'bg-red-50 text-[#f83a2a] border-red-200',
      icon: Building2,
    },
    ai_inference: {
      label: 'Вывод AI-модели',
      bg: 'bg-blue-50 text-blue-700 border-blue-200',
      icon: Cpu,
    },
  }[origin];

  const Icon = badgeConfig.icon;

  return (
    <div className="p-3.5 rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-all space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md text-xs font-semibold border ${badgeConfig.bg}`}>
          <Icon className="w-3.5 h-3.5" />
          {badgeConfig.label}
        </span>
        {confidence !== undefined && confidence !== null && (
          <span className="text-[11px] font-medium text-slate-500 flex items-center gap-1">
            <ShieldCheck className="w-3 h-3 text-emerald-600" />
            Достоверность: {Math.round(confidence * 100)}%
          </span>
        )}
      </div>

      <p className="text-slate-900 text-sm leading-relaxed font-normal">{text}</p>

      {sourceRefs && sourceRefs.length > 0 && (
        <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-medium text-slate-400">Источник:</span>
          {sourceRefs.map((src, idx) => (
            <span
              key={idx}
              className="inline-flex items-center gap-1 text-[11px] bg-slate-50 hover:bg-slate-100 text-slate-700 px-2 py-0.5 rounded-md border border-slate-200"
            >
              <span className="max-w-[260px] truncate" title={src.title || src.source_id}>
                {src.title || src.source_id}
              </span>
              {src.url && (
                <a
                  href={src.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-[#f83a2a] hover:underline inline-flex items-center"
                >
                  <ExternalLink className="w-3 h-3 ml-0.5" />
                </a>
              )}
            </span>
          ))}
        </div>
      )}
    </div>
  );
};
