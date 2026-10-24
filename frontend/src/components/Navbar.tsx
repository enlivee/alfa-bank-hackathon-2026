import React, { useState, useRef, useEffect } from 'react';
import type { CompanyListItem } from '../types/schemas';
import { Building2, User, ChevronDown, Check, LogOut } from 'lucide-react';

interface NavbarProps {
  selectedCompanyId: string;
  onSelectCompany: (companyId: string) => void;
  availableCompanies: CompanyListItem[];
  userRole: string;
  userName: string;
  activeSection: string;
  onSelectSection: (section: string) => void;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  selectedCompanyId,
  onSelectCompany,
  availableCompanies,
  userRole,
  userName,
  activeSection,
  onSelectSection,
  onLogout,
}) => {
  const currentCompany = availableCompanies.find((c) => c.company_id === selectedCompanyId);

  const [isCompanyOpen, setIsCompanyOpen] = useState(false);
  const companyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (companyRef.current && !companyRef.current.contains(e.target as Node)) {
        setIsCompanyOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const menuItems = [
    { id: 'insights', label: 'AI Аналитика рынка' },
    { id: 'accounts', label: 'Счета и платежи' },
    { id: 'credits', label: 'Кредиты и факторинг' },
    { id: 'ved', label: 'ВЭД' },
  ];

  return (
    <header className="bg-white text-slate-900 border-b border-slate-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Логотип */}
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => onSelectSection('insights')}>
            <div className="w-8 h-8 rounded-lg bg-[#f83a2a] flex flex-col items-center justify-center text-white shadow-xs leading-none select-none">
              <span className="font-black text-sm leading-none">А</span>
              <span className="w-2.5 h-0.5 bg-white rounded-full mt-0.5"></span>
            </div>
            <div className="leading-none">
              <span className="font-extrabold text-base tracking-tight text-slate-900">Альфа-Бизнес</span>
            </div>
          </div>

          <nav className="hidden md:flex items-center gap-1 text-xs font-semibold">
            {menuItems.map((item) => (
              <button
                key={item.id}
                onClick={() => onSelectSection(item.id)}
                className={`px-3 py-2 rounded-lg transition-all cursor-pointer ${
                  activeSection === item.id
                    ? 'bg-[#f83a2a] text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Профиль и выбор юрлица */}
        <div className="flex items-center gap-3">
          
          {/* Селектор компании */}
          <div className="relative" ref={companyRef}>
            <button
              type="button"
              onClick={() => setIsCompanyOpen(!isCompanyOpen)}
              className="flex items-center gap-2 bg-slate-50 hover:bg-slate-100 border border-slate-300 px-3 py-1.5 rounded-xl text-xs cursor-pointer transition-colors"
            >
              <Building2 className="w-3.5 h-3.5 text-[#f83a2a]" />
              <div className="text-left">
                <div className="text-[10px] text-slate-500 uppercase font-semibold">Компания</div>
                <div className="font-bold text-slate-900 truncate max-w-[150px] sm:max-w-[190px]">
                  {currentCompany?.okved_name || currentCompany?.company_id || selectedCompanyId}
                </div>
              </div>
              <ChevronDown className={`w-3.5 h-3.5 text-slate-500 ml-1 transition-transform ${isCompanyOpen ? 'rotate-180' : ''}`} />
            </button>

            {isCompanyOpen && (
              <div className="absolute right-0 mt-2 w-80 bg-white border border-slate-200 rounded-xl shadow-xl py-2 z-50">
                <div className="px-3 py-1 text-[11px] font-bold text-slate-400 uppercase border-b border-slate-100 pb-2 mb-1">
                  Выбор компании из БД (FastAPI /companies):
                </div>
                {availableCompanies.length > 0 ? (
                  availableCompanies.map((comp) => (
                    <button
                      key={comp.company_id}
                      onClick={() => {
                        onSelectCompany(comp.company_id);
                        setIsCompanyOpen(false);
                      }}
                      className={`w-full text-left px-3 py-2.5 text-xs hover:bg-slate-50 flex items-center justify-between cursor-pointer transition-colors ${
                        comp.company_id === selectedCompanyId ? 'bg-red-50/60 text-[#f83a2a] font-bold' : 'text-slate-800'
                      }`}
                    >
                      <div className="truncate mr-2">
                        <div className="font-semibold">{comp.company_id}</div>
                        <div className="text-[11px] text-slate-500 font-normal truncate">{comp.okved_name || 'Без названия'}</div>
                      </div>
                      {comp.company_id === selectedCompanyId && <Check className="w-4 h-4 text-[#f83a2a] shrink-0" />}
                    </button>
                  ))
                ) : (
                  <div className="px-3 py-2 text-xs text-slate-400">Нет доступных компаний в БД</div>
                )}
              </div>
            )}
          </div>

          {/* Карточка пользователя */}
          <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 px-3 py-1.5 rounded-xl text-xs">
            <User className="w-3.5 h-3.5 text-slate-600" />
            <div className="text-left">
              <div className="text-[10px] text-slate-500 uppercase font-semibold">{userRole}</div>
              <div className="font-bold text-slate-900 truncate max-w-[110px]">{userName}</div>
            </div>
          </div>

          {/* Кнопка выхода */}
          <button
            onClick={onLogout}
            title="Выйти из аккаунта"
            className="p-2 text-slate-400 hover:text-[#f83a2a] hover:bg-slate-100 rounded-xl transition-all cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
          </button>

        </div>

      </div>
    </header>
  );
};
