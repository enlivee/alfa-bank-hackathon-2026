import React from 'react';
import type { RankedEvent } from '../types/schemas';
import { TrendingUp, FileText, ArrowRight, BookOpen } from 'lucide-react';

function formatFeature(feat: string): string {
  if (!feat) return '';
  const lower = feat.toLowerCase();

  if (lower.startsWith('scale')) {
    const val = feat.includes(':') ? feat.split(':')[1].trim() : 'Крупный бизнес';
    return `Масштаб: ${val}`;
  }
  if (lower.startsWith('has_loans')) {
    const detail = feat.includes('(') ? feat.substring(feat.indexOf('(')) : '';
    return `Кредитование ${detail}`.trim();
  }
  if (lower.startsWith('has_factoring')) {
    return 'Факторинг';
  }
  if (lower.startsWith('has_leasing')) {
    return 'Лизинг';
  }
  if (lower.startsWith('has_deposits')) {
    return 'Депозиты';
  }
  if (lower.startsWith('has_guarantees')) {
    return 'Банковские гарантии';
  }
  if (lower.startsWith('has_rko')) {
    return 'РКО';
  }
  if (lower.startsWith('has_payroll')) {
    return 'Зарплатный проект';
  }
  if (lower.startsWith('industry')) {
    const val = feat.includes(':') ? feat.split(':')[1].trim() : 'Отраслевой профиль';
    return `Отрасль: ${val}`;
  }
  if (lower.startsWith('region')) {
    const val = feat.includes(':') ? feat.split(':')[1].trim() : 'Регион компании';
    return `Регион: ${val}`;
  }
  if (lower.startsWith('foreign_trade') || lower.startsWith('is_exporter_importer')) {
    return 'Участник ВЭД';
  }
  if (lower.startsWith('network')) {
    return 'Связи контрагентов';
  }
  return feat;
}

interface EventCardProps {
  event: RankedEvent;
  onSelect: (event: RankedEvent) => void;
}

export const EventCard: React.FC<EventCardProps> = ({ event, onSelect }) => {
  const mainNews = event.cluster[0];
  const relevancePercent = Math.round(event.relevance_score * 100);

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-xs hover:border-[#f83a2a]/60 hover:shadow-md transition-all p-5 flex flex-col justify-between group">
      <div className="space-y-3">
        {/* Верхняя плашка */}
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 flex-wrap">
            {mainNews?.event_type && (
              <span className="bg-slate-100 text-slate-700 text-[11px] font-semibold px-2 py-0.5 rounded-md uppercase tracking-wider">
                {mainNews.event_type}
              </span>
            )}
            {mainNews?.source_name && (
              <span className="text-[11px] text-slate-500 font-medium">
                {mainNews.source_name}
              </span>
            )}
          </div>
          
          <div className="flex items-center gap-1 px-2.5 py-1 bg-red-50 text-[#f83a2a] rounded-lg text-xs font-bold border border-red-100">
            <TrendingUp className="w-3.5 h-3.5" />
            <span>{relevancePercent}% индекс влияния</span>
          </div>
        </div>

        {/* Заголовок */}
        <h3 className="font-bold text-slate-900 text-base group-hover:text-[#f83a2a] transition-colors line-clamp-2 leading-snug">
          {mainNews?.title}
        </h3>

        {/* Текст краткого содержания */}
        <p className="text-slate-600 text-xs line-clamp-3 leading-relaxed">
          {mainNews?.text}
        </p>

        {/* Сработавшие признаки компании */}
        {event.matched_features.length > 0 && (
          <div className="flex flex-wrap gap-2 items-center pt-1">
            {event.matched_features.slice(0, 4).map((feat, i) => (
              <span
                key={i}
                className="inline-flex items-center text-[11px] bg-slate-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-md font-medium"
              >
                {formatFeature(feat)}
              </span>
            ))}
            {event.matched_features.length > 4 && (
              <span className="inline-flex items-center text-[11px] bg-slate-100 text-slate-600 px-2 py-1 rounded-md font-semibold border border-slate-200">
                +{event.matched_features.length - 4}
              </span>
            )}
          </div>
        )}

        {/* Наличие аналитики Альфа-Банка */}
        {event.bank_analytics_refs.length > 0 && (
          <div className="flex items-center gap-1.5 text-xs text-[#f83a2a] font-medium bg-red-50/50 p-2 rounded-lg border border-red-100">
            <BookOpen className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">Экспертиза Альфа-Банка: {event.bank_analytics_refs[0].title}</span>
          </div>
        )}
      </div>

      {/* Футер карточки */}
      <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
        <div className="flex items-center gap-1 text-xs text-slate-500">
          <FileText className="w-3.5 h-3.5" />
          <span>{event.cluster.length} {event.cluster.length === 1 ? 'материал' : 'материала'} в событии</span>
        </div>

        <button
          onClick={() => onSelect(event)}
          className="inline-flex items-center gap-1.5 text-xs font-bold text-white bg-[#f83a2a] hover:bg-[#d92213] px-3.5 py-1.5 rounded-lg transition-colors cursor-pointer shadow-xs"
        >
          <span>Открыть разбор</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};
