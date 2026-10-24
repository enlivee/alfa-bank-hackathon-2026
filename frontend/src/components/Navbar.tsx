import React, { useState, useRef, useEffect } from 'react';
import { MOCK_COMPANIES } from '../services/mockData';
import { Building2, User, ChevronDown, Check } from 'lucide-react';

interface NavbarProps {
  selectedCompanyId: string;
  onSelectCompany: (companyId: string) => void;
  userRole: string;
  onSelectRole: (role: string) => void;
  activeSection: string;
  onSelectSection: (section: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  selectedCompanyId,
  onSelectCompany,
  userRole,
  onSelectRole,
  activeSection,
  onSelectSection,
}) => {
  const currentCompany = MOCK_COMPANIES.find((c) => c.id === selectedCompanyId) || MOCK_COMPANIES[0];

  const [isCompanyOpen, setIsCompanyOpen] = useState(false);
  const [isRoleOpen, setIsRoleOpen] = useState(false);

  const companyRef = useRef<HTMLDivElement>(null);
  const roleRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (companyRef.current && !companyRef.current.contains(e.target as Node)) {
        setIsCompanyOpen(false);
      }
      if (roleRef.current && !roleRef.current.contains(e.target as Node)) {
        setIsRoleOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const roles = [
    'Собственник бизнеса',
    'Генеральный директор',
    'Финансовый директор',
    'Руководитель казначейства',
  ];

  const menuItems = [
    { id: 'insights', label: 'AI Аналитика рынка' },
    { id: 'accounts', label: 'Счета и платежи' },
    { id: 'credits', label: 'Кредиты и факторинг' },
    { id: 'ved', label: 'ВЭД' },
  ];

  return (
    <header className="bg-white text-slate-900 border-b border-slate-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Логотип Альфа-Бизнес */}
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2.5 cursor-pointer" onClick={() => onSelectSection('insights')}>
            <div className="w-8 h-8 rounded-lg bg-[#f83a2a] flex items-center justify-center font-bold text-white text-lg tracking-tighter shadow-xs">
              А
            </div>
            <div className="leading-none">
              <span className="font-extrabold text-base tracking-wide text-slate-900">АЛЬФА</span>
              <span className="text-xs text-[#f83a2a] font-bold ml-1.5 uppercase">Бизнес</span>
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

        {/* Выбор клиента и роли */}
        <div className="flex items-center gap-3">
          
          {/* Селектор компании (по клику с фиксацией) */}
          <div className="relative" ref={companyRef}>
            <button
              type="button"
              onClick={() => {
                setIsCompanyOpen(!isCompanyOpen);
                setIsRoleOpen(false);
              }}
              className="flex items-center gap-2 bg-slate-50 hover:bg-slate-100 border border-slate-300 px-3 py-1.5 rounded-xl text-xs cursor-pointer transition-colors"
            >
              <Building2 className="w-3.5 h-3.5 text-[#f83a2a]" />
              <div className="text-left">
                <div className="text-[10px] text-slate-500 uppercase font-semibold">Компания</div>
                <div className="font-bold text-slate-900 truncate max-w-[150px] sm:max-w-[190px]">
                  {currentCompany.name}
                </div>
              </div>
              <ChevronDown className={`w-3.5 h-3.5 text-slate-500 ml-1 transition-transform ${isCompanyOpen ? 'rotate-180' : ''}`} />
            </button>

            {isCompanyOpen && (
              <div className="absolute right-0 mt-2 w-80 bg-white border border-slate-200 rounded-xl shadow-xl py-2 z-50">
                <div className="px-3 py-1 text-[11px] font-bold text-slate-400 uppercase border-b border-slate-100 pb-2 mb-1">
                  Выбор компании (кейс Альфа-Банка)
                </div>
                {MOCK_COMPANIES.map((comp) => (
                  <button
                    key={comp.id}
                    onClick={() => {
                      onSelectCompany(comp.id);
                      setIsCompanyOpen(false);
                    }}
                    className={`w-full text-left px-3 py-2.5 text-xs hover:bg-slate-50 flex items-center justify-between cursor-pointer transition-colors ${
                      comp.id === selectedCompanyId ? 'bg-red-50/60 text-[#f83a2a] font-bold' : 'text-slate-800'
                    }`}
                  >
                    <div>
                      <div className="font-semibold">{comp.name}</div>
                      <div className="text-[11px] text-slate-500 font-normal">{comp.industry}</div>
                    </div>
                    {comp.id === selectedCompanyId && <Check className="w-4 h-4 text-[#f83a2a] shrink-0" />}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Селектор роли (по клику с фиксацией) */}
          <div className="relative" ref={roleRef}>
            <button
              type="button"
              onClick={() => {
                setIsRoleOpen(!isRoleOpen);
                setIsCompanyOpen(false);
              }}
              className="flex items-center gap-2 bg-slate-50 hover:bg-slate-100 border border-slate-300 px-3 py-1.5 rounded-xl text-xs cursor-pointer transition-colors"
            >
              <User className="w-3.5 h-3.5 text-slate-600" />
              <div className="text-left">
                <div className="text-[10px] text-slate-500 uppercase font-semibold">Роль ЛПР</div>
                <div className="font-bold text-slate-900 truncate max-w-[130px]">
                  {userRole}
                </div>
              </div>
              <ChevronDown className={`w-3.5 h-3.5 text-slate-500 ml-1 transition-transform ${isRoleOpen ? 'rotate-180' : ''}`} />
            </button>

            {isRoleOpen && (
              <div className="absolute right-0 mt-2 w-64 bg-white border border-slate-200 rounded-xl shadow-xl py-2 z-50">
                <div className="px-3 py-1 text-[11px] font-bold text-slate-400 uppercase border-b border-slate-100 pb-2 mb-1">
                  Переключить роль пользователя
                </div>
                {roles.map((r) => (
                  <button
                    key={r}
                    onClick={() => {
                      onSelectRole(r);
                      setIsRoleOpen(false);
                    }}
                    className={`w-full text-left px-3 py-2 text-xs hover:bg-slate-50 flex items-center justify-between cursor-pointer transition-colors ${
                      r === userRole ? 'bg-red-50/60 text-[#f83a2a] font-bold' : 'text-slate-700'
                    }`}
                  >
                    <span>{r}</span>
                    {r === userRole && <Check className="w-4 h-4 text-[#f83a2a] shrink-0" />}
                  </button>
                ))}
              </div>
            )}
          </div>

        </div>

      </div>
    </header>
  );
};
