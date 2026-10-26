import { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { CompanyContextCard } from './components/CompanyContextCard';
import { EventCard } from './components/EventCard';
import { EventDetailsModal } from './components/EventDetailsModal';
import { LoginModal } from './components/LoginModal';
import { MorningBriefing } from './components/MorningBriefing';
import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace, UserSession, CompanyListItem, CompanyBriefing } from './types/schemas';
import { api } from './services/api';
import { Filter, Layers, ShieldCheck, Wallet, CreditCard, Globe2, AlertCircle } from 'lucide-react';

export function App() {
  const [session, setSession] = useState<UserSession | null>(() => {
    const saved = localStorage.getItem('alfa_session');
    return saved ? JSON.parse(saved) : null;
  });

  const [availableCompanies, setAvailableCompanies] = useState<CompanyListItem[]>([]);
  const [selectedCompanyId, setSelectedCompanyId] = useState<string>('U_STEEL_01');
  const [activeSection, setActiveSection] = useState<string>('insights');

  const [profile, setProfile] = useState<CompanyProfile | null>(null);
  const [graph, setGraph] = useState<CompanyGraph | null>(null);
  const [feed, setFeed] = useState<RankedEvent[]>([]);
  const [briefing, setBriefing] = useState<CompanyBriefing | null>(null);
  const [briefingLoading, setBriefingLoading] = useState<boolean>(false);
  const [briefingError, setBriefingError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [apiError, setApiError] = useState<string | null>(null);

  // Для модалки детального разбора инсайта
  const [selectedEvent, setSelectedEvent] = useState<RankedEvent | null>(null);
  const [interpretation, setInterpretation] = useState<Interpretation | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);
  const [loadingModal, setLoadingModal] = useState<boolean>(false);

  // Фильтр типов событий
  const [selectedEventType, setSelectedEventType] = useState<string>('all');

  const handleLoginSuccess = (newSession: UserSession) => {
    setSession(newSession);
    localStorage.setItem('alfa_session', JSON.stringify(newSession));
    setSelectedCompanyId(newSession.companyId || 'U_STEEL_01');
  };

  const handleLogout = () => {
    localStorage.removeItem('alfa_session');
    setSession(null);
  };

  // Загрузка доступных компаний из backend API
  useEffect(() => {
    if (!session?.token) return;
    api.getCompanies(session.token)
      .then((data) => setAvailableCompanies(data))
      .catch((err) => console.error('Не удалось загрузить список компаний:', err));
  }, [session]);

  // Загрузка данных выбранной компании из backend API
  const loadCompanyData = async (companyId: string, token: string) => {
    setLoading(true);
    setApiError(null);
    setBriefing(null);
    setBriefingLoading(true);
    setBriefingError(null);
    try {
      const briefingRequest = api.getCompanyBriefing(companyId, token)
        .then((data) => ({ data, error: null as string | null }))
        .catch((err) => ({
          data: null,
          error: err.response?.data?.detail || 'Не удалось загрузить утренний дайджест.',
        }));
      const [profData, graphData, feedData, briefingResult] = await Promise.all([
        api.getCompanyProfile(companyId, token),
        api.getCompanyGraph(companyId, token),
        api.getFeed(companyId, token),
        briefingRequest,
      ]);
      setProfile(profData);
      setGraph(graphData);
      setFeed(feedData);
      setBriefing(briefingResult.data);
      setBriefingError(briefingResult.error);
    } catch (err: any) {
      console.error('Ошибка API при загрузке данных компании:', err);
      setApiError(err.response?.data?.detail || 'Ошибка загрузки данных из backend API.');
      setBriefingError('Не удалось загрузить дайджест компании.');
    } finally {
      setLoading(false);
      setBriefingLoading(false);
    }
  };

  useEffect(() => {
    if (session?.token && selectedCompanyId) {
      loadCompanyData(selectedCompanyId, session.token);
    }
  }, [selectedCompanyId, session]);

  const handleSelectCompany = async (newCompanyId: string) => {
    if (!session?.token) return;
    try {
      // Вызываем select-company в бэкенде для получения нового JWT
      const updatedSession = await api.selectCompany(newCompanyId, session.token);
      setSession(updatedSession);
      localStorage.setItem('alfa_session', JSON.stringify(updatedSession));
      setSelectedCompanyId(newCompanyId);
    } catch (err: any) {
      console.error('Ошибка смены компании:', err);
      setSelectedCompanyId(newCompanyId);
    }
  };

  const handleOpenEvent = async (event: RankedEvent) => {
    if (!session?.token) return;
    setSelectedEvent(event);
    setInterpretation(null);
    setTrace(null);
    setLoadingModal(true);
    try {
      const interpData = await api.getInterpretation(event.event_id, selectedCompanyId, session.token);
      setInterpretation(interpData);
      if (interpData.trace_id) {
        const traceData = await api.getTrace(interpData.trace_id, session.token).catch(() => null);
        setTrace(traceData);
      }
    } catch (err) {
      console.error('Ошибка загрузки интерпретации:', err);
    } finally {
      setLoadingModal(false);
    }
  };

  const filteredFeed = feed.filter((evt) => {
    if (selectedEventType === 'all') return true;
    const type = evt.cluster[0]?.event_type;
    return type?.toLowerCase() === selectedEventType.toLowerCase();
  });

  if (!session) {
    return <LoginModal onSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="min-h-screen bg-[#d6e6ff] text-slate-900 flex flex-col font-sans">
      <Navbar
        selectedCompanyId={selectedCompanyId}
        onSelectCompany={handleSelectCompany}
        availableCompanies={availableCompanies}
        userRole={session.role}
        userName={session.displayName}
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        onLogout={handleLogout}
      />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grow w-full space-y-6">
        
        {apiError && (
          <div className="p-4 rounded-xl bg-red-100 border border-red-300 text-xs text-red-800 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            <span>{apiError}</span>
          </div>
        )}

        {/* Баннер точки входа */}
        <div className="bg-white rounded-2xl border border-slate-200/90 p-6 sm:p-7 shadow-xs">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="space-y-2 max-w-2xl">
              <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-md bg-red-50 text-[#f83a2a] text-xs font-bold border border-red-200">
                <span className="w-1.5 h-1.5 rounded-full bg-[#f83a2a]"></span>
                <span>Сервис стратегической аналитики Альфа-Бизнес</span>
              </div>
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight text-slate-900">
                Оценка влияния рыночных событий на бизнес
              </h1>
              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
                Персонализированная интерпретация макроэкономических факторов, ставок и регуляторных изменений с привязкой к кредитному портфелю, ВЭД и контрагентам вашей компании.
              </p>
              <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-slate-500 font-medium">
                <span className="flex items-center gap-1">
                  <ShieldCheck className="w-4 h-4 text-emerald-600" />
                  Строгое разделение: Факт / Аналитика банка / Вывод модели
                </span>
                <span className="flex items-center gap-1">
                  <Layers className="w-4 h-4 text-blue-600" />
                  Прямые ссылки на первоисточники
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Раздел: Счета и платежи */}
        {activeSection === 'accounts' && (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 space-y-6 shadow-xs animate-in fade-in duration-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
                <Wallet className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">Счета и расчетно-кассовое обслуживание</h2>
                <p className="text-xs text-slate-500">Операционные счета компании {selectedCompanyId}</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-xs text-slate-500">Основной расчетный счет (RUB)</div>
                <div className="text-lg font-bold text-slate-900">142 850 000,00 ₽</div>
                <div className="text-[11px] text-emerald-600 font-medium">Доступно к платежам</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-xs text-slate-500">Депозит овернайт Альфа-Банк</div>
                <div className="text-lg font-bold text-slate-900">500 000 000,00 ₽</div>
                <div className="text-[11px] text-slate-500">Текущая ставка 13.6%</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <div className="text-xs text-slate-500">Валютный счет (CNY)</div>
                <div className="text-lg font-bold text-slate-900">18 420 500,00 ¥</div>
                <div className="text-[11px] text-blue-600 font-medium">ВЭД расчеты</div>
              </div>
            </div>
          </div>
        )}

        {/* Раздел: Кредиты и факторинг */}
        {activeSection === 'credits' && (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 space-y-6 shadow-xs animate-in fade-in duration-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-red-50 text-[#f83a2a] flex items-center justify-center">
                <CreditCard className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">Кредитные линии и факторинговые программы</h2>
                <p className="text-xs text-slate-500">Финансирование оборотного капитала и инвестпрограмм</p>
              </div>
            </div>

            <div className="space-y-3 pt-2">
              <div className="p-4 rounded-xl border border-slate-200 flex items-center justify-between">
                <div>
                  <div className="font-bold text-sm text-slate-900">Возобновляемая кредитная линия № 441/КЛ</div>
                  <div className="text-xs text-slate-500">Лимит: 4 200 000 000 ₽ • Ставка: КС ЦБ + 2.4% (плавающая)</div>
                </div>
                <span className="px-2.5 py-1 bg-amber-50 text-amber-800 border border-amber-200 text-xs font-semibold rounded-md">
                  В зоне риска при росте КС
                </span>
              </div>
              <div className="p-4 rounded-xl border border-slate-200 flex items-center justify-between">
                <div>
                  <div className="font-bold text-sm text-slate-900">Факторинг поставок с регрессом</div>
                  <div className="text-xs text-slate-500">Лимит дебиторов: 1 500 000 000 ₽ • Контрагент: U_BUILD_GIANT</div>
                </div>
                <span className="px-2.5 py-1 bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-semibold rounded-md">
                  Активен
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Раздел: ВЭД */}
        {activeSection === 'ved' && (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 space-y-6 shadow-xs animate-in fade-in duration-200">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
                <Globe2 className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">Внешнеэкономическая деятельность (ВЭД)</h2>
                <p className="text-xs text-slate-500">Таможенное оформление ФТС, валютные контракты и логистические коридоры</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                <div className="text-xs font-bold text-slate-700">География внешнеторговых контрактов:</div>
                <div className="flex flex-wrap gap-2">
                  {profile?.features.foreign_trade_countries?.map((country, idx) => (
                    <span key={idx} className="bg-white border border-slate-300 px-2.5 py-1 rounded-md text-xs font-semibold text-slate-800">
                      {country}
                    </span>
                  )) || <span className="text-xs text-slate-500">Нет активных данных</span>}
                </div>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                <div className="text-xs font-bold text-slate-700">Валютный контроль Альфа-Банка:</div>
                <p className="text-xs text-slate-600">
                  Все паспорта сделок зарегистрированы. Действует ускоренная конвертация юаней и дирхамов по межбанковскому курсу.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Главный экран: AI Аналитика рынка */}
        {activeSection === 'insights' && (
          <div className="space-y-6">
          <MorningBriefing briefing={briefing} loading={briefingLoading} error={briefingError} />
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            
            {/* Контекст клиента */}
            <aside className="lg:col-span-4 space-y-5">
              <div>
                <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-2.5 flex items-center justify-between">
                  <span>Профиль клиента в банке</span>
                  <span className="text-[11px] font-normal text-slate-500">Данные профиля</span>
                </h2>
                {profile ? (
                  <CompanyContextCard profile={profile} graph={graph || undefined} />
                ) : (
                  <div className="bg-white p-6 rounded-2xl border border-slate-200 text-center text-xs text-slate-400 animate-pulse">
                    Загрузка профиля компании...
                  </div>
                )}
              </div>
            </aside>

            {/* Персонализированная лента */}
            <section className="lg:col-span-8 space-y-4">
              {/* Панель фильтров */}
              <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-3 rounded-2xl border border-slate-200 shadow-xs">
                <div className="flex items-center gap-2">
                  <Filter className="w-4 h-4 text-slate-500" />
                  <span className="text-xs font-bold text-slate-700">Фильтр:</span>
                  <div className="flex gap-1.5 flex-wrap">
                    {['all', 'ставка', 'регуляторика', 'санкции'].map((cat) => (
                      <button
                        key={cat}
                        onClick={() => setSelectedEventType(cat)}
                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer transition-all ${
                          selectedEventType === cat
                            ? 'bg-[#f83a2a] text-white shadow-2xs'
                            : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                        }`}
                      >
                        {cat === 'all' ? 'Все события' : cat}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="text-xs text-slate-500 font-medium flex items-center gap-1.5">
                  <span>Мониторинг рисков</span>
                  <span className="inline-block w-2 h-2 rounded-full bg-emerald-500"></span>
                </div>
              </div>

              {/* Список событий */}
              {loading ? (
                <div className="space-y-4">
                  {[1, 2].map((i) => (
                    <div key={i} className="h-44 bg-white rounded-2xl border border-slate-200 animate-pulse p-6"></div>
                  ))}
                </div>
              ) : filteredFeed.length > 0 ? (
                <div className="space-y-4">
                  {filteredFeed.map((event) => (
                    <EventCard
                      key={event.event_id}
                      event={event}
                      onSelect={handleOpenEvent}
                    />
                  ))}
                </div>
              ) : (
                <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-2">
                  <p className="text-sm font-semibold text-slate-700">
                    Пока нет загруженных событий в ленте
                  </p>
                  <p className="text-xs text-slate-500">
                    По выбранным критериям новых событий не обнаружено. Выберите другой фильтр или обновите ленту.
                  </p>
                </div>
              )}
            </section>

          </div>
          </div>
        )}
      </main>

      {/* Модальное окно 6 блоков интерпретации */}
      {selectedEvent && (
        <EventDetailsModal
          event={selectedEvent}
          interpretation={interpretation}
          loading={loadingModal}
          trace={trace || undefined}
          onClose={() => {
            setSelectedEvent(null);
            setInterpretation(null);
            setTrace(null);
            setLoadingModal(false);
          }}
          companyId={selectedCompanyId}
        />
      )}
    </div>
  );
}

export default App;
