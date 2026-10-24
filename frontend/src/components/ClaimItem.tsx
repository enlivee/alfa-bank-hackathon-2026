import type { OriginType, SourceRef } from '../types/schemas';
import { CheckCircle2, Building2, Sparkles, ExternalLink, ShieldCheck } from 'lucide-react';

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
      dot: 'bg-emerald-500',
    },
    bank_position: {
      label: 'Аналитика Альфа-Банка',
      bg: 'bg-red-50 text-red-700 border-red-200',
      icon: Building2,
      dot: 'bg-red-500',
    },
    ai_inference: {
      label: 'Вывод AI-агента',
      bg: 'bg-blue-50 text-blue-700 border-blue-200',
      icon: Sparkles,
      dot: 'bg-blue-500',
    },
  }[origin];

  const Icon = badgeConfig.icon;

  return (
    <div className="p-3.5 rounded-xl border border-slate-100 bg-white shadow-xs hover:border-slate-200 transition-all space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${badgeConfig.bg}`}>
          <Icon className="w-3.5 h-3.5" />
          {badgeConfig.label}
        </span>
        {confidence !== undefined && confidence !== null && (
          <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1" title="Уверенность модели">
            <ShieldCheck className="w-3 h-3 text-emerald-500" />
            {Math.round(confidence * 100)}%
          </span>
        )}
      </div>

      <p className="text-slate-800 text-sm leading-relaxed font-normal">{text}</p>

      {sourceRefs && sourceRefs.length > 0 && (
        <div className="pt-2 border-t border-slate-50 flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-medium text-slate-400">Источник:</span>
          {sourceRefs.map((src, idx) => (
            <span
              key={idx}
              className="inline-flex items-center gap-1 text-[11px] bg-slate-50 hover:bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md border border-slate-200/60"
            >
              <span className="max-w-[240px] truncate" title={src.title || src.source_id}>
                {src.title || src.source_id}
              </span>
              {src.url && (
                <a
                  href={src.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-red-600 hover:text-red-700 inline-flex items-center"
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
