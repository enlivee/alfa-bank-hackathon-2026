import React, { useState } from 'react';
import type { Interpretation, RankedEvent, Trace } from '../types/schemas';
import { ClaimItem } from './ClaimItem';
import {
  FileText,
  AlertCircle,
  TrendingUp,
  Briefcase,
  Layers,
  ChevronDown,
  ChevronUp,
  Send,
  MessageSquare,
  ThumbsUp,
  ThumbsDown,
  Bot,
  User,
  ExternalLink,
  Cpu,
  Clock,
  Banknote
} from 'lucide-react';
import { api } from '../services/api';

interface EventDetailsModalProps {
  event: RankedEvent;
  interpretation: Interpretation | null;
  loading?: boolean;
  trace?: Trace;
  onClose: () => void;
  companyId: string;
}

export const EventDetailsModal: React.FC<EventDetailsModalProps> = ({
  event,
  interpretation,
  loading = false,
  trace,
  onClose,
  companyId,
}) => {
  const [activeTab, setActiveTab] = useState<'interpretation' | 'trace' | 'chat'>('interpretation');
  const [chatMessages, setChatMessages] = useState<Array<{ sender: 'user' | 'agent'; text: string }>>([
    {
      sender: 'agent',
      text: `Разбор подготовлен для компании ${companyId}. Вы можете задать уточняющий вопрос по расчетам, рискам контрагентов или банковским продуктам.`,
    },
  ]);
  const [inputQuestion, setInputQuestion] = useState('');
  const [isLoadingChat, setIsLoadingChat] = useState(false);
  const [feedback, setFeedback] = useState<'up' | 'down' | null>(null);
  const [showFullCluster, setShowFullCluster] = useState(false);

  const mainNews = event.cluster[0];

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputQuestion.trim() || isLoadingChat) return;

    const userText = inputQuestion;
    setInputQuestion('');
    setChatMessages((prev) => [...prev, { sender: 'user', text: userText }]);
    setIsLoadingChat(true);

    try {
      const reply = await api.askFollowUp(event.event_id, userText, companyId);
      setChatMessages((prev) => [...prev, { sender: 'agent', text: reply }]);
    } catch {
      setChatMessages((prev) => [
        ...prev,
        { sender: 'agent', text: 'Ошибка соединения с сервисом аналитики.' },
      ]);
    } finally {
      setIsLoadingChat(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6 animate-in fade-in duration-150">
      <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[92vh] flex flex-col overflow-hidden border border-slate-200">
        
        {/* Шапка модалки */}
        <div className="border-b border-slate-200 bg-slate-50 p-5 flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
              <span className="bg-red-50 text-[#f83a2a] border border-red-200 text-xs font-bold px-2 py-0.5 rounded-md">
                Событие #{event.event_id}
              </span>
              <span className="text-xs text-slate-600 font-medium">
                Индекс влияния: <strong className="text-slate-900">{Math.round(event.relevance_score * 100)}%</strong>
              </span>
              {mainNews?.event_type && (
                <span className="bg-slate-200 text-slate-800 text-xs px-2 py-0.5 rounded-md font-medium">
                  {mainNews.event_type}
                </span>
              )}
            </div>
            <h2 className="text-lg font-bold text-slate-900 leading-snug">
              {mainNews?.title || 'Интерпретация события'}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 hover:bg-slate-200 p-2 rounded-xl transition-all cursor-pointer"
          >
            ✕
          </button>
        </div>

        {/* Навигация по табам */}
        <div className="flex border-b border-slate-200 px-5 bg-white shrink-0">
          <button
            onClick={() => setActiveTab('interpretation')}
            className={`py-3 px-4 font-semibold text-xs border-b-2 transition-all cursor-pointer flex items-center gap-2 ${
              activeTab === 'interpretation'
                ? 'border-[#f83a2a] text-[#f83a2a]'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <FileText className="w-4 h-4" />
            Интерпретация (6 блоков)
          </button>
          <button
            onClick={() => setActiveTab('trace')}
            disabled={loading || !interpretation}
            className={`py-3 px-4 font-semibold text-xs border-b-2 transition-all flex items-center gap-2 ${
              loading || !interpretation
                ? 'opacity-40 cursor-not-allowed border-transparent text-slate-400'
                : activeTab === 'trace'
                ? 'border-[#f83a2a] text-[#f83a2a] cursor-pointer'
                : 'border-transparent text-slate-500 hover:text-slate-800 cursor-pointer'
            }`}
          >
            <Cpu className="w-4 h-4" />
            Трассировка шагов модели ({trace?.steps.length || 0})
          </button>
          <button
            onClick={() => setActiveTab('chat')}
            disabled={loading || !interpretation}
            className={`py-3 px-4 font-semibold text-xs border-b-2 transition-all flex items-center gap-2 ${
              loading || !interpretation
                ? 'opacity-40 cursor-not-allowed border-transparent text-slate-400'
                : activeTab === 'chat'
                ? 'border-[#f83a2a] text-[#f83a2a] cursor-pointer'
                : 'border-transparent text-slate-500 hover:text-slate-800 cursor-pointer'
            }`}
          >
            <MessageSquare className="w-4 h-4" />
            Уточняющие вопросы
          </button>
        </div>

        {/* Тело модалки */}
        <div className="p-6 overflow-y-auto grow space-y-6">
          {loading || !interpretation ? (
            /* Состояние загрузки LLM-интерпретации */
            <div className="py-8 px-4 flex flex-col items-center justify-center text-center space-y-5">
              <div className="w-12 h-12 rounded-2xl bg-red-50 border border-red-200 flex items-center justify-center text-[#f83a2a] shadow-xs">
                <Cpu className="w-6 h-6 animate-spin" />
              </div>

              <div className="space-y-1.5 max-w-lg">
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-red-50 text-[#f83a2a] text-[11px] font-bold border border-red-200 mb-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#f83a2a] animate-ping"></span>
                  <span>Генерация ответа LLM-агентом</span>
                </div>
                <h3 className="text-base font-bold text-slate-900">
                  Формирование 6 блоков интерпретации...
                </h3>
                <p className="text-xs text-slate-500 leading-relaxed">
                  Модель сопоставляет параметры события с профилем компании {companyId}, анализирует кредитные риски, цепочки контрагентов и подтягивает экспертную позицию Альфа-Банка.
                </p>
              </div>

              {/* Скелетоны 6 блоков */}
              <div className="w-full max-w-2xl space-y-3 pt-2 text-left">
                {[
                  '1. Что произошло (факты)',
                  `2. Почему важно для компании ${companyId}`,
                  '3. Возможные последствия (риски и возможности)',
                ].map((title, i) => (
                  <div key={i} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2.5 animate-pulse">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-400">{title}</span>
                      <div className="h-4 bg-slate-200 rounded-md w-16"></div>
                    </div>
                    <div className="h-3 bg-slate-200 rounded-md w-full"></div>
                    <div className="h-3 bg-slate-200 rounded-md w-4/5"></div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <>
              {activeTab === 'interpretation' && (
                <div className="space-y-6">
                  
                  {/* Блок 1 */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <FileText className="w-4 h-4 text-emerald-600" />
                      1. Что произошло (факты)
                    </h3>
                    <div className="space-y-2">
                      {interpretation.what_happened.map((c, i) => (
                        <ClaimItem key={i} {...c} />
                      ))}
                    </div>
                  </div>

                  {/* Блок 2 */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <Briefcase className="w-4 h-4 text-blue-600" />
                      2. Почему важно для компании {companyId}
                    </h3>
                    <div className="space-y-2">
                      {interpretation.why_important.map((c, i) => (
                        <ClaimItem key={i} {...c} />
                      ))}
                    </div>
                  </div>

                  {/* Блок 3 */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <AlertCircle className="w-4 h-4 text-amber-600" />
                      3. Возможные последствия (риски и возможности)
                    </h3>
                    <div className="space-y-2">
                      {interpretation.consequences.map((c, i) => (
                        <ClaimItem key={i} {...c} />
                      ))}
                    </div>
                  </div>

                  {/* Блок 4 */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <TrendingUp className="w-4 h-4 text-indigo-600" />
                      4. Релевантные действия и сценарии
                    </h3>
                    <div className="space-y-2">
                      {interpretation.suggested_actions.map((c, i) => (
                        <ClaimItem key={i} {...c} />
                      ))}
                    </div>
                  </div>

                  {/* Блок 5 */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                      <Layers className="w-4 h-4 text-[#f83a2a]" />
                      5. Экспертная оценка Альфа-Банка
                    </h3>
                    <div className="space-y-2">
                      {interpretation.bank_assessment.map((c, i) => (
                        <ClaimItem key={i} {...c} />
                      ))}
                    </div>
                  </div>

                  {/* Блок 6 */}
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      6. На чем основан вывод (первоисточники)
                    </h3>
                    <div className="flex flex-wrap gap-2">
                      {interpretation.basis.map((src, idx) => (
                        <div
                          key={idx}
                          className="inline-flex items-center gap-1.5 text-xs bg-white text-slate-700 px-3 py-1.5 rounded-lg border border-slate-200 font-medium shadow-2xs"
                        >
                          <span>{src.title || src.source_id}</span>
                          {src.url && (
                            <a href={src.url} target="_blank" rel="noreferrer" className="text-[#f83a2a] hover:underline">
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Кластер новостей */}
                  {event.cluster.length > 1 && (
                    <div className="border border-slate-200 rounded-xl overflow-hidden">
                      <button
                        onClick={() => setShowFullCluster(!showFullCluster)}
                        className="w-full flex items-center justify-between p-3.5 bg-slate-50 hover:bg-slate-100 text-xs font-bold text-slate-700 transition-colors cursor-pointer"
                      >
                        <span>Связанные источники ({event.cluster.length})</span>
                        {showFullCluster ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                      {showFullCluster && (
                        <div className="p-4 space-y-3 bg-white divide-y divide-slate-100">
                          {event.cluster.slice(1).map((news, idx) => (
                            <div key={idx} className="pt-2 first:pt-0 space-y-1">
                              <div className="flex items-center justify-between text-xs text-slate-400">
                                <span>{news.source_name || 'Источник'}</span>
                                <span>{news.published_at ? new Date(news.published_at).toLocaleDateString('ru-RU') : ''}</span>
                              </div>
                              <div className="text-xs font-bold text-slate-800">{news.title}</div>
                              <p className="text-xs text-slate-600">{news.text}</p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'trace' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-slate-50 border border-slate-200 rounded-xl">
                    <div>
                      <div className="text-xs text-slate-500 font-medium">Идентификатор запуска (Run ID)</div>
                      <div className="text-xs font-mono font-bold text-slate-800">{trace?.run_id || 'LOCAL_RUN_001'}</div>
                    </div>
                    <div className="flex items-center gap-4 text-xs font-semibold">
                      <span className="flex items-center gap-1 text-slate-700">
                        <Banknote className="w-4 h-4 text-emerald-600" />
                        Затраты: {trace?.total_cost_rub.toFixed(2)} ₽
                      </span>
                      <span className="bg-emerald-50 text-emerald-700 border border-emerald-200 px-2.5 py-1 rounded-md">
                        {trace?.status || 'completed'}
                      </span>
                    </div>
                  </div>

                  {/* Учтенные признаки */}
                  <div className="space-y-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Учтенные признаки компании:
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {(trace?.used_features || event.matched_features).map((feat, idx) => (
                        <span key={idx} className="text-xs bg-slate-100 text-slate-700 px-2.5 py-1 rounded-md font-mono border border-slate-200">
                          {feat}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Шаги */}
                  <div className="space-y-3 pt-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Журнал вызовов инструментов:
                    </h4>
                    {trace?.steps.map((step) => (
                      <div key={step.step_no} className="border border-slate-200 rounded-xl p-3.5 bg-white space-y-2">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="w-5 h-5 rounded-md bg-slate-800 text-white text-xs flex items-center justify-center font-bold">
                              {step.step_no}
                            </span>
                            <span className="font-mono text-xs font-bold text-blue-700">{step.tool_name}</span>
                          </div>
                          <div className="flex items-center gap-2 text-xs text-slate-500">
                            {step.latency_ms && (
                              <span className="flex items-center gap-0.5">
                                <Clock className="w-3 h-3 text-slate-400" />
                                {step.latency_ms} ms
                              </span>
                            )}
                            {step.cost_rub !== undefined && step.cost_rub !== null && (
                              <span className="text-slate-700 font-semibold">{step.cost_rub} ₽</span>
                            )}
                          </div>
                        </div>

                        <div className="text-xs bg-slate-50 p-2.5 rounded-lg font-mono space-y-1 text-slate-700 border border-slate-200/60">
                          <div>
                            <strong className="text-slate-500">args:</strong> {JSON.stringify(step.args)}
                          </div>
                          <div>
                            <strong className="text-slate-500">summary:</strong> {JSON.stringify(step.output_summary)}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {activeTab === 'chat' && (
                <div className="flex flex-col h-[480px]">
                  <div className="grow overflow-y-auto space-y-3 p-3 bg-slate-50 rounded-xl border border-slate-200 mb-4">
                    {chatMessages.map((msg, idx) => (
                      <div
                        key={idx}
                        className={`flex gap-3 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                      >
                        {msg.sender === 'agent' && (
                          <div className="w-7 h-7 rounded-lg bg-[#f83a2a] text-white flex items-center justify-center shrink-0">
                            <Bot className="w-4 h-4" />
                          </div>
                        )}
                        <div
                          className={`max-w-[75%] p-3 rounded-xl text-xs leading-relaxed ${
                            msg.sender === 'user'
                          ? 'bg-[#f83a2a] text-white rounded-tr-none'
                          : 'bg-white border border-slate-200 text-slate-800 rounded-tl-none shadow-2xs'
                          }`}
                        >
                          {msg.text}
                        </div>
                        {msg.sender === 'user' && (
                          <div className="w-7 h-7 rounded-lg bg-slate-800 text-white flex items-center justify-center shrink-0">
                            <User className="w-4 h-4" />
                          </div>
                        )}
                      </div>
                    ))}
                    {isLoadingChat && (
                      <div className="flex gap-2 items-center text-xs text-slate-500 p-2">
                        <Bot className="w-4 h-4 text-[#f83a2a] animate-spin" />
                        Формирование ответа с учетом аналитики банка...
                      </div>
                    )}
                  </div>

                  {/* Форма ввода вопроса */}
                  <form onSubmit={handleSendMessage} className="flex gap-2">
                    <input
                      type="text"
                      value={inputQuestion}
                      onChange={(e) => setInputQuestion(e.target.value)}
                      placeholder="Задайте вопрос по событию (например: как изменится платеж по факторингу?)..."
                      className="grow px-4 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-[#f83a2a] bg-white"
                    />
                    <button
                      type="submit"
                      disabled={isLoadingChat || !inputQuestion.trim()}
                      className="px-4 py-2 bg-[#f83a2a] hover:bg-[#d92213] disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer shadow-xs"
                    >
                      <Send className="w-3.5 h-3.5" />
                      Отправить
                    </button>
                  </form>
                </div>
              )}
            </>
          )}
        </div>

        {/* Футер */}
        <div className="border-t border-slate-200 bg-slate-50 px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-600 font-medium">Оценка полезности инсайта:</span>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setFeedback('up')}
                disabled={loading || !interpretation}
                className={`p-1.5 rounded-md border transition-all ${
                  loading || !interpretation
                    ? 'opacity-40 cursor-not-allowed text-slate-400 bg-white border-slate-200'
                    : feedback === 'up'
                    ? 'text-emerald-700 bg-emerald-50 border-emerald-300 cursor-pointer'
                    : 'text-slate-500 bg-white border-slate-200 hover:bg-slate-100 cursor-pointer'
                }`}
                title="Полезно"
              >
                <ThumbsUp className="w-3.5 h-3.5" />
              </button>
              <button
                onClick={() => setFeedback('down')}
                disabled={loading || !interpretation}
                className={`p-1.5 rounded-md border transition-all ${
                  loading || !interpretation
                    ? 'opacity-40 cursor-not-allowed text-slate-400 bg-white border-slate-200'
                    : feedback === 'down'
                    ? 'text-red-700 bg-red-50 border-red-300 cursor-pointer'
                    : 'text-slate-500 bg-white border-slate-200 hover:bg-slate-100 cursor-pointer'
                }`}
                title="Не актуально"
              >
                <ThumbsDown className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-slate-200 hover:bg-slate-300 text-slate-800 text-xs font-semibold rounded-lg transition-all cursor-pointer"
          >
            Закрыть
          </button>
        </div>

      </div>
    </div>
  );
};
