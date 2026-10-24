import React from 'react';
import type { RankedEvent } from '../types/schemas';
import { TrendingUp, FileText, ArrowRight, BookOpen, Layers } from 'lucide-react';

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

        {/* Сработавшие признаки компании с красивыми отступами */}
        <div className="space-y-2 pt-1">
          <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1">
            <Layers className="w-3.5 h-3.5" />
            Сработавшие признаки профиля:
          </div>
          <div className="flex flex-wrap gap-2 items-center">
            {event.matched_features.slice(0, 3).map((feat, i) => (
              <span
                key={i}
                className="inline-flex items-center text-[11px] bg-slate-50 border border-slate-200 text-slate-700 px-2.5 py-1 rounded-md font-medium"
              >
                {feat}
              </span>
            ))}
            {event.matched_features.length > 3 && (
              <span className="inline-flex items-center text-[11px] bg-slate-100 text-slate-600 px-2 py-1 rounded-md font-semibold border border-slate-200">
                +{event.matched_features.length - 3}
              </span>
            )}
          </div>
        </div>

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
