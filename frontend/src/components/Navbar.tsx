import React from 'react';
import { MOCK_COMPANIES } from '../services/mockData';
import { Building2, User, ChevronDown } from 'lucide-react';

interface NavbarProps {
  selectedCompanyId: string;
  onSelectCompany: (companyId: string) => void;
  userRole: string;
  onSelectRole: (role: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  selectedCompanyId,
  onSelectCompany,
  userRole,
  onSelectRole,
}) => {
  const currentCompany = MOCK_COMPANIES.find((c) => c.id === selectedCompanyId) || MOCK_COMPANIES[0];

  const roles = [
    'Собственник бизнеса',
    'Генеральный директор',
    'Финансовый директор',
    'Руководитель казначейства',
  ];

  return (
    <header className="bg-[#0b1f33] text-white border-b border-slate-800 sticky top-0 z-40 shadow-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Логотип Альфа-Бизнес */}
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#ef3124] flex items-center justify-center font-bold text-white text-lg tracking-tighter shadow-sm">
              А
            </div>
            <div className="leading-none">
              <span className="font-bold text-base tracking-wide text-white">АЛЬФА</span>
              <span className="text-xs text-red-400 font-semibold ml-1.5 uppercase">Бизнес</span>
            </div>
          </div>

          <nav className="hidden md:flex items-center gap-1 text-xs font-medium text-slate-300">
            <a href="#" className="px-3 py-1.5 rounded-lg text-slate-400 hover:text-white transition-colors">
              Счета и платежи
            </a>
            <a href="#" className="px-3 py-1.5 rounded-lg text-slate-400 hover:text-white transition-colors">
              Кредиты и факторинг
            </a>
            <a href="#" className="px-3 py-1.5 rounded-lg text-slate-400 hover:text-white transition-colors">
              ВЭД
            </a>
            <a href="#" className="px-3 py-1.5 rounded-lg bg-red-600/20 text-red-400 border border-red-500/30 font-bold transition-colors">
              AI Аналитика рынка
            </a>
          </nav>
        </div>

        {/* Выбор клиента и роли (Требование ТЗ!) */}
        <div className="flex items-center gap-3">
          
          {/* Селектор компании */}
          <div className="relative group">
            <div className="flex items-center gap-2 bg-slate-800/80 hover:bg-slate-800 border border-slate-700 px-3 py-1.5 rounded-xl text-xs cursor-pointer transition-colors">
              <Building2 className="w-3.5 h-3.5 text-red-400" />
              <div className="text-left">
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Клиент (Юрлицо)</div>
                <div className="font-bold text-slate-200 truncate max-w-[160px] sm:max-w-[200px]">
                  {currentCompany.name}
                </div>
              </div>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400 ml-1" />
            </div>

            {/* Выпадающий список */}
            <div className="absolute right-0 mt-1 w-72 bg-slate-900 border border-slate-700 rounded-xl shadow-xl py-2 hidden group-hover:block z-50">
              <div className="px-3 py-1 text-[11px] font-bold text-slate-400 uppercase">
                Выберите компанию (кейс Альфы):
              </div>
              {MOCK_COMPANIES.map((comp) => (
                <button
                  key={comp.id}
                  onClick={() => onSelectCompany(comp.id)}
                  className={`w-full text-left px-3 py-2 text-xs hover:bg-slate-800 flex flex-col cursor-pointer transition-colors ${
                    comp.id === selectedCompanyId ? 'bg-red-950/40 border-l-2 border-red-500 text-white' : 'text-slate-300'
                  }`}
                >
                  <span className="font-bold">{comp.name}</span>
                  <span className="text-[11px] text-slate-400">{comp.industry}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Селектор роли */}
          <div className="relative group">
            <div className="flex items-center gap-2 bg-slate-800/80 hover:bg-slate-800 border border-slate-700 px-3 py-1.5 rounded-xl text-xs cursor-pointer transition-colors">
              <User className="w-3.5 h-3.5 text-blue-400" />
              <div className="text-left">
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Роль ЛПР</div>
                <div className="font-bold text-slate-200 truncate max-w-[130px]">
                  {userRole}
                </div>
              </div>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400 ml-1" />
            </div>

            <div className="absolute right-0 mt-1 w-56 bg-slate-900 border border-slate-700 rounded-xl shadow-xl py-2 hidden group-hover:block z-50">
              <div className="px-3 py-1 text-[11px] font-bold text-slate-400 uppercase">
                Переключить роль ЛПР:
              </div>
              {roles.map((r) => (
                <button
                  key={r}
                  onClick={() => onSelectRole(r)}
                  className={`w-full text-left px-3 py-2 text-xs hover:bg-slate-800 cursor-pointer transition-colors ${
                    r === userRole ? 'bg-red-950/40 border-l-2 border-red-500 font-bold text-white' : 'text-slate-300'
                  }`}
                >
                  {r}
                </button>
              ))}
            </div>
          </div>

        </div>

      </div>
    </header>
  );
};
