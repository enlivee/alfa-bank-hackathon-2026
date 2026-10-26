import { useState } from 'react';
import {
  AlertTriangle,
  ArrowUpRight,
  Check,
  Clipboard,
  Clock3,
  Lightbulb,
  LoaderCircle,
  Newspaper,
  Sparkles,
} from 'lucide-react';
import type { CompanyBriefing } from '../types/schemas';

interface MorningBriefingProps {
  briefing: CompanyBriefing | null;
  loading: boolean;
  error: string | null;
}

function formatGeneratedAt(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function MorningBriefing({ briefing, loading, error }: MorningBriefingProps) {
  const [copied, setCopied] = useState(false);

  const copyBriefing = async () => {
    if (!briefing) return;
    try {
      await navigator.clipboard.writeText(briefing.share_text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm" aria-labelledby="morning-briefing-title">
      <div className="relative overflow-hidden bg-gradient-to-br from-[#fff5f2] via-white to-orange-50 px-5 py-6 sm:px-7">
        <div className="pointer-events-none absolute -right-12 -top-20 h-56 w-56 rounded-full bg-red-100/60 blur-3xl" />
        <div className="relative flex flex-col justify-between gap-5 sm:flex-row sm:items-start">
          <div className="max-w-3xl">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-red-100 bg-white/80 px-3 py-1 text-[11px] font-bold uppercase tracking-wide text-[#e93425]">
              <Sparkles className="h-3.5 w-3.5" />
              Для финансового директора
            </div>
            <h2 id="morning-briefing-title" className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
              Утренний дайджест
            </h2>
            {briefing && <p className="mt-2 text-sm leading-relaxed text-slate-600">{briefing.summary}</p>}
            {briefing && (
              <div className="mt-3 flex items-center gap-1.5 text-[11px] font-medium text-slate-500">
                <Clock3 className="h-3.5 w-3.5" />
                Обновлено {formatGeneratedAt(briefing.generated_at)}
              </div>
            )}
          </div>

          {briefing && (
            <button
              type="button"
              onClick={copyBriefing}
              className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-xl bg-[#f83a2a] px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-[#d92213] focus:outline-none focus:ring-2 focus:ring-red-300 focus:ring-offset-2"
            >
              {copied ? <Check className="h-4 w-4" /> : <Clipboard className="h-4 w-4" />}
              {copied ? 'Скопировано' : 'Копировать для отправки'}
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center gap-2 px-6 py-10 text-sm text-slate-500" role="status">
          <LoaderCircle className="h-4 w-4 animate-spin" />
          Формируем сводку по событиям компании…
        </div>
      ) : error ? (
        <div className="m-5 flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" role="alert">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : briefing ? (
        <div className="grid gap-5 p-5 sm:p-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-slate-500">
              <Newspaper className="h-4 w-4 text-[#f83a2a]" />
              Важные события
            </div>
            <div className="space-y-2.5">
              {briefing.top_events.length ? briefing.top_events.map((event, index) => (
                <article key={event.event_id} className="flex gap-3 rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 transition hover:border-red-200 hover:bg-red-50/30">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-white text-xs font-extrabold text-[#f83a2a] shadow-sm">
                    {index + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="mb-1.5 flex flex-wrap items-center gap-2">
                      {event.event_type && <span className="rounded-md bg-white px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-500">{event.event_type}</span>}
                      <span className="text-[10px] font-bold text-[#e93425]">Релевантность {Math.round(event.relevance_score * 100)}%</span>
                      {event.published_at && <time className="text-[10px] text-slate-400">{event.published_at.slice(0, 10)}</time>}
                    </div>
                    <h3 className="text-sm font-bold leading-snug text-slate-800">{event.title}</h3>
                    {event.url && (
                      <a href={event.url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-blue-700 hover:text-blue-900">
                        Источник <ArrowUpRight className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </article>
              )) : (
                <p className="rounded-xl bg-slate-50 px-4 py-5 text-sm text-slate-500">Подходящих событий пока нет.</p>
              )}
            </div>
          </div>

          <div className="space-y-5 lg:col-span-5">
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-slate-500">
                <AlertTriangle className="h-4 w-4 text-amber-500" />
                Ключевые риски
              </div>
              {briefing.key_risks.length ? (
                <ul className="space-y-2">
                  {briefing.key_risks.map((risk, index) => (
                    <li key={`${risk}-${index}`} className="flex gap-2.5 text-xs leading-relaxed text-slate-700">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />{risk}
                    </li>
                  ))}
                </ul>
              ) : <p className="text-xs text-slate-500">Риски не выявлены.</p>}
            </div>

            <div className="rounded-2xl border border-red-100 bg-red-50/60 p-4">
              <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-[#b9271c]">
                <Lightbulb className="h-4 w-4" />
                Неотложные действия
              </div>
              {briefing.urgent_actions.length ? (
                <ol className="space-y-2.5">
                  {briefing.urgent_actions.map((action, index) => (
                    <li key={`${action}-${index}`} className="flex gap-2.5 text-xs leading-relaxed text-slate-700">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white text-[10px] font-extrabold text-[#f83a2a]">{index + 1}</span>
                      {action}
                    </li>
                  ))}
                </ol>
              ) : <p className="text-xs text-slate-500">Срочных действий нет.</p>}
            </div>
          </div>

          {briefing.focus_products.length > 0 && (
            <div className="border-t border-slate-100 pt-4 lg:col-span-12">
              <div className="mb-3 text-xs font-bold uppercase tracking-wide text-slate-500">Фокусные продукты Альфа-Банка</div>
              <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
                {briefing.focus_products.map((product) => (
                  <div key={product.name} className="rounded-xl border border-slate-200 bg-white p-3">
                    <div className="text-xs font-bold text-slate-800">{product.name}</div>
                    <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{product.reason}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
