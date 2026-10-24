import { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { CompanyContextCard } from './components/CompanyContextCard';
import { EventCard } from './components/EventCard';
import { EventDetailsModal } from './components/EventDetailsModal';
import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace } from './types/schemas';
import { api } from './services/api';
import { Sparkles, Filter, Layers, ShieldCheck, HelpCircle } from 'lucide-react';

export function App() {
  const [selectedCompanyId, setSelectedCompanyId] = useState<string>('U_STEEL_01');
  const [userRole, setUserRole] = useState<string>('Финансовый директор');

  const [profile, setProfile] = useState<CompanyProfile | null>(null);
  const [graph, setGraph] = useState<CompanyGraph | null>(null);
  const [feed, setFeed] = useState<RankedEvent[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  // Для модалки детального разбора инсайта
  const [selectedEvent, setSelectedEvent] = useState<RankedEvent | null>(null);
  const [interpretation, setInterpretation] = useState<Interpretation | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);

  // Фильтр типов событий
  const [selectedEventType, setSelectedEventType] = useState<string>('all');

  const loadCompanyData = async (companyId: string) => {
    setLoading(true);
    try {
      const [profData, graphData, feedData] = await Promise.all([
        api.getCompanyProfile(companyId),
        api.getCompanyGraph(companyId),
        api.getFeed(companyId),
      ]);
      setProfile(profData);
      setGraph(graphData);
      setFeed(feedData);
    } catch (err) {
      console.error('Ошибка загрузки данных компании:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCompanyData(selectedCompanyId);
  }, [selectedCompanyId]);

  const handleOpenEvent = async (event: RankedEvent) => {
    setSelectedEvent(event);
    try {
      const [interpData, traceData] = await Promise.all([
        api.getInterpretation(event.event_id, selectedCompanyId),
        api.getTrace(`RUN_TRACE_001_${selectedCompanyId}`),
      ]);
      setInterpretation(interpData);
      setTrace(traceData);
    } catch (err) {
      console.error('Ошибка загрузки интерпретации:', err);
    }
  };

  const filteredFeed = feed.filter((evt) => {
    if (selectedEventType === 'all') return true;
    const type = evt.cluster[0]?.event_type;
    return type?.toLowerCase() === selectedEventType.toLowerCase();
  });

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-800 flex flex-col font-sans">
      <Navbar
        selectedCompanyId={selectedCompanyId}
        onSelectCompany={setSelectedCompanyId}
        userRole={userRole}
        onSelectRole={setUserRole}
      />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grow w-full space-y-8">
        
        {/* Баннер точки входа (Требование ТЗ: заметная постоянная точка входа) */}
        <div className="relative overflow-hidden rounded-3xl bg-linear-to-r from-[#0b1f33] via-[#142d4a] to-[#ef3124] text-white p-6 sm:p-8 shadow-xl">
          <div className="relative z-10 max-w-2xl space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-md text-xs font-semibold tracking-wide border border-white/20">
              <Sparkles className="w-3.5 h-3.5 text-amber-300" />
              <span>AI-Сервис персонализированных бизнес-инсайтов</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              Влияние внешних событий на ваш бизнес
            </h1>
            <p className="text-sm text-slate-200 leading-relaxed">
              Мы сопоставляем поток рыночных новостей и аналитику Центра макроэкономических исследований Альфа-Банка 
              с кредитным портфелем, контрагентами и географией поставок вашей компании.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2 text-xs text-slate-300">
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                Строгое разделение: Факт / Банк / AI
              </span>
              <span className="flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-blue-400" />
                Связь с первичными материалами
              </span>
            </div>
          </div>
          {/* Декоративный логотип на фоне */}
          <div className="absolute -right-8 -bottom-16 text-white/5 font-black text-[220px] select-none pointer-events-none">
            А
          </div>
        </div>

        {/* Сетка: левая колонка - контекст компании, правая колонка - лента */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          
          {/* Контекст клиента (4 колонки) */}
          <aside className="lg:col-span-4 space-y-6">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-3 flex items-center justify-between">
                <span>Профиль бизнеса</span>
                <span className="text-[11px] font-normal text-slate-400">Специфика клиента</span>
              </h2>
              {profile ? (
                <CompanyContextCard profile={profile} graph={graph || undefined} />
              ) : (
                <div className="bg-white p-6 rounded-2xl border border-slate-200 text-center text-sm text-slate-400 animate-pulse">
                  Загрузка профиля компании...
                </div>
              )}
            </div>

            {/* Подсказка для жюри и пользователя */}
            <div className="p-4 rounded-2xl bg-amber-50/70 border border-amber-200/80 text-xs text-amber-900 space-y-2">
              <div className="font-bold flex items-center gap-1.5 text-amber-800">
                <HelpCircle className="w-4 h-4 shrink-0" />
                Сценарий демонстрации жюри
              </div>
              <p className="leading-relaxed">
                Переключите компанию в шапке (Металлургия, АгроХолдинг или Нефтехим), чтобы увидеть, как лента мгновенно переранжируется под отрасль, долг и ВЭД компании!
              </p>
            </div>
          </aside>

          {/* Персонализированная лента инсайтов (8 колонок) */}
          <section className="lg:col-span-8 space-y-5">
            {/* Панель фильтров ленты */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-3.5 rounded-2xl border border-slate-200/80 shadow-2xs">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-slate-400" />
                <span className="text-xs font-bold text-slate-700">Фильтр тем:</span>
                <div className="flex gap-1.5 flex-wrap">
                  {['all', 'ставка', 'регуляторика', 'санкции'].map((cat) => (
                    <button
                      key={cat}
                      onClick={() => setSelectedEventType(cat)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-semibold cursor-pointer transition-all ${
                        selectedEventType === cat
                          ? 'bg-red-600 text-white shadow-2xs'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                    >
                      {cat === 'all' ? 'Все события' : cat}
                    </button>
                  ))}
                </div>
              </div>

              <div className="text-xs text-slate-400 font-medium flex items-center gap-1">
                <span>Ранжирование с весами факторов</span>
                <span className="inline-block w-2 h-2 rounded-full bg-emerald-500"></span>
              </div>
            </div>

            {/* Список карточек событий */}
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
                <p className="text-sm font-semibold text-slate-600">
                  По выбранному фильтру событий не найдено
                </p>
                <p className="text-xs text-slate-400">
                  Попробуйте переключить категорию событий или выбрать другую компанию.
                </p>
              </div>
            )}
          </section>

        </div>
      </main>

      {/* Модальное окно 6 блоков интерпретации */}
      {selectedEvent && interpretation && (
        <EventDetailsModal
          event={selectedEvent}
          interpretation={interpretation}
          trace={trace || undefined}
          onClose={() => {
            setSelectedEvent(null);
            setInterpretation(null);
            setTrace(null);
          }}
          companyId={selectedCompanyId}
        />
      )}
    </div>
  );
}

export default App;
