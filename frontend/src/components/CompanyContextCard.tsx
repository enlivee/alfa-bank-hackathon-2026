import React from 'react';
import type { CompanyProfile, CompanyGraph } from '../types/schemas';
import { MapPin, CreditCard, Globe, Users } from 'lucide-react';

interface CompanyContextCardProps {
  profile: CompanyProfile;
  graph?: CompanyGraph;
}

export const CompanyContextCard: React.FC<CompanyContextCardProps> = ({ profile, graph }) => {
  const f = profile.features;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-4">
      {/* Шапка блока компании */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs bg-slate-100 text-slate-800 px-2 py-0.5 rounded-md font-bold">
              {profile.company_id}
            </span>
            <span className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-2 py-0.5 rounded-md font-medium">
              {f.business_stage || 'Действующий бизнес'}
            </span>
          </div>
          <h3 className="font-bold text-slate-900 text-sm mt-1.5 leading-snug">
            {f.industry_okved_name || 'Отраслевой профиль'}
          </h3>
          <div className="flex items-center gap-1.5 text-xs text-slate-500 mt-1">
            <MapPin className="w-3.5 h-3.5 text-slate-400" />
            <span>{f.city ? `${f.city}, ` : ''}{f.region || 'Регион не указан'}</span>
          </div>
        </div>
        <div className="text-right">
          <div className="text-[10px] text-slate-400 font-medium">Выручка (расчетная)</div>
          <div className="text-xs font-bold text-slate-900">
            {f.revenue ? `${(f.revenue / 1e9).toFixed(1)} млрд ₽` : 'Не указана'}
          </div>
          <div className="text-[10px] text-slate-500">{f.scale_gradation || 'Крупный бизнес'}</div>
        </div>
      </div>

      {/* Продукты Альфа-Банка */}
      <div className="pt-2 border-t border-slate-100">
        <div className="text-xs font-semibold text-slate-500 mb-2 flex items-center gap-1.5">
          <CreditCard className="w-3.5 h-3.5 text-[#f83a2a]" />
          Используемые продукты банка:
        </div>
        <div className="flex flex-wrap gap-1.5">
          {f.has_loans && (
            <span className="text-xs bg-red-50 text-[#f83a2a] border border-red-200 px-2 py-0.5 rounded-md font-medium">
              Кредитные линии
            </span>
          )}
          {f.has_leasing && (
            <span className="text-xs bg-slate-50 text-slate-700 border border-slate-200 px-2 py-0.5 rounded-md">
              Лизинг
            </span>
          )}
          {f.has_deposits && (
            <span className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-2 py-0.5 rounded-md">
              Депозиты / Овернайт
            </span>
          )}
          {f.has_factoring && (
            <span className="text-xs bg-blue-50 text-blue-700 border border-blue-200 px-2 py-0.5 rounded-md">
              Факторинг
            </span>
          )}
          {f.has_guarantees && (
            <span className="text-xs bg-amber-50 text-amber-800 border border-amber-200 px-2 py-0.5 rounded-md">
              Банковские гарантии
            </span>
          )}
          {f.has_rko && (
            <span className="text-xs bg-slate-50 text-slate-700 border border-slate-200 px-2 py-0.5 rounded-md">
              РКО
            </span>
          )}
          {f.has_payroll && (
            <span className="text-xs bg-slate-50 text-slate-700 border border-slate-200 px-2 py-0.5 rounded-md">
              Зарплатный проект
            </span>
          )}
        </div>
      </div>

      {/* ВЭД статус */}
      {f.is_exporter_importer && (
        <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-xs">
          <div className="flex items-center gap-1.5 text-slate-700">
            <Globe className="w-3.5 h-3.5 text-blue-600" />
            <span className="font-medium">Участник ВЭД (ФТС)</span>
          </div>
          <div className="flex gap-1">
            {f.foreign_trade_countries?.map((c, i) => (
              <span key={i} className="bg-slate-100 text-slate-800 px-2 py-0.5 rounded text-[11px] font-medium border border-slate-200">
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Контрагенты и связи из графа */}
      {graph && (
        <div className="pt-2 border-t border-slate-100 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600 font-semibold flex items-center gap-1">
              <Users className="w-3.5 h-3.5 text-slate-400" />
              Ключевые контрагенты из платежей:
            </span>
            <span className="text-[11px] text-slate-400">Группа: {graph.group_id || 'индивидуально'}</span>
          </div>
          <div className="space-y-1.5">
            {graph.counterparties.slice(0, 3).map((cp, idx) => (
              <div key={idx} className="flex items-center justify-between text-xs p-1.5 rounded-lg bg-slate-50 border border-slate-100">
                <span className="font-mono font-bold text-slate-800">{cp.company_id}</span>
                <span className="text-slate-500 text-[11px] truncate max-w-[140px]">{cp.okved_name}</span>
                <span className={`font-semibold ${cp.direction === 'incoming' ? 'text-emerald-700' : 'text-slate-700'}`}>
                  {cp.direction === 'incoming' ? '+' : '-'}{cp.pay_amt ? `${(cp.pay_amt / 1e6).toFixed(0)} млн ₽` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
