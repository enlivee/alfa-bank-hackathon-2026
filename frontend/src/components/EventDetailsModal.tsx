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
  Coins
} from 'lucide-react';
import { api } from '../services/api';

interface EventDetailsModalProps {
  event: RankedEvent;
  interpretation: Interpretation;
  trace?: Trace;
  onClose: () => void;
  companyId: string;
}

export const EventDetailsModal: React.FC<EventDetailsModalProps> = ({
  event,
  interpretation,
  trace,
  onClose,
  companyId,
}) => {
  const [activeTab, setActiveTab] = useState<'interpretation' | 'trace' | 'chat'>('interpretation');
  const [chatMessages, setChatMessages] = useState<Array<{ sender: 'user' | 'agent'; text: string }>>([
    {
      sender: 'agent',
      text: `Здравствуйте! Я подготовил детальный разбор события для компании ${companyId}. Чем я могу помочь дополнительно? Вы можете спросить о влиянии на конкретные договоры или о сценариях хеджирования.`,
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
        { sender: 'agent', text: 'Произошла ошибка при получении ответа. Попробуйте еще раз.' },
      ]);
    } finally {
      setIsLoadingChat(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6">
      <div className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[92vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        
        {/* Шапка модалки */}
        <div className="border-b border-slate-100 bg-slate-50/70 p-5 flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
              <span className="bg-red-100 text-red-700 text-xs font-bold px-2.5 py-0.5 rounded-md">
                Событие #{event.event_id}
              </span>
              <span className="text-xs text-slate-500 font-medium">
                Релевантность: <strong className="text-slate-800">{Math.round(event.relevance_score * 100)}%</strong>
              </span>
              {mainNews?.event_type && (
                <span className="bg-slate-200 text-slate-700 text-xs px-2 py-0.5 rounded-md font-medium">
                  {mainNews.event_type}
                </span>
              )}
            </div>
            <h2 className="text-xl font-bold text-slate-900 leading-snug">
              {mainNews?.title || 'Интерпретация события'}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 hover:bg-slate-100 p-2 rounded-xl transition-all cursor-pointer"
          >
            ✕
          </button>
        </div>

        {/* Навигация по табам */}
        <div className="flex border-b border-slate-200 px-5 bg-white shrink-0">
          <button
            onClick={() => setActiveTab('interpretation')}
            className={`py-3 px-4 font-semibold text-sm border-b-2 transition-all cursor-pointer flex items-center gap-2 ${
              activeTab === 'interpretation'
                ? 'border-red-600 text-red-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <FileText className="w-4 h-4" />
            Интерпретация (6 блоков)
          </button>
          <button
            onClick={() => setActiveTab('trace')}
            className={`py-3 px-4 font-semibold text-sm border-b-2 transition-all cursor-pointer flex items-center gap-2 ${
              activeTab === 'trace'
                ? 'border-red-600 text-red-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Cpu className="w-4 h-4" />
            Трейс агента и шаги ({trace?.steps.length || 0})
          </button>
          <button
            onClick={() => setActiveTab('chat')}
            className={`py-3 px-4 font-semibold text-sm border-b-2 transition-all cursor-pointer flex items-center gap-2 ${
              activeTab === 'chat'
                ? 'border-red-600 text-red-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <MessageSquare className="w-4 h-4" />
            Задать вопрос AI
          </button>
        </div>

        {/* Тело модалки */}
        <div className="p-6 overflow-y-auto grow space-y-6">
          {activeTab === 'interpretation' && (
            <div className="space-y-6">
              
              {/* Блок 1: Что произошло */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-emerald-600" />
                  1. Что произошло (факты)
                </h3>
                <div className="space-y-2">
                  {interpretation.what_happened.map((c, i) => (
                    <ClaimItem key={i} {...c} />
                  ))}
                </div>
              </div>

              {/* Блок 2: Почему это важно для компании */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-2">
                  <Briefcase className="w-4 h-4 text-blue-600" />
                  2. Почему важно именно этой компании ({companyId})
                </h3>
                <div className="space-y-2">
                  {interpretation.why_important.map((c, i) => (
                    <ClaimItem key={i} {...c} />
                  ))}
                </div>
              </div>

              {/* Блок 3: Последствия (риски и возможности) */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-amber-600" />
                  3. Возможные последствия (риски и возможности)
                </h3>
                <div className="space-y-2">
                  {interpretation.consequences.map((c, i) => (
                    <ClaimItem key={i} {...c} />
                  ))}
                </div>
              </div>

              {/* Блок 4: Релевантные действия */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-indigo-600" />
                  4. Релевантные действия и сценарии
                </h3>
                <div className="space-y-2">
                  {interpretation.suggested_actions.map((c, i) => (
                    <ClaimItem key={i} {...c} />
                  ))}
                </div>
              </div>

              {/* Блок 5: Оценка Альфа-Банка */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-500 flex items-center gap-2">
                  <Layers className="w-4 h-4 text-red-600" />
                  5. Экспертная позиция Альфа-Банка
                </h3>
                <div className="space-y-2">
                  {interpretation.bank_assessment.map((c, i) => (
                    <ClaimItem key={i} {...c} />
                  ))}
                </div>
              </div>

              {/* Блок 6: Первоисточники и основания */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/80 space-y-2.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  6. Основания вывода и первоисточники
                </h3>
                <div className="flex flex-wrap gap-2">
                  {interpretation.basis.map((src, idx) => (
                    <div
                      key={idx}
                      className="inline-flex items-center gap-1.5 text-xs bg-white text-slate-700 px-3 py-1.5 rounded-lg border border-slate-200 shadow-2xs font-medium"
                    >
                      <span>{src.title || src.source_id}</span>
                      {src.url && (
                        <a href={src.url} target="_blank" rel="noreferrer" className="text-red-600 hover:text-red-700">
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Кластер связанных материалов */}
              {event.cluster.length > 1 && (
                <div className="border border-slate-200 rounded-xl overflow-hidden">
                  <button
                    onClick={() => setShowFullCluster(!showFullCluster)}
                    className="w-full flex items-center justify-between p-3.5 bg-slate-50 hover:bg-slate-100 text-sm font-semibold text-slate-700 transition-colors"
                  >
                    <span>Связанные статьи в кластере ({event.cluster.length})</span>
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
                          <div className="text-sm font-semibold text-slate-800">{news.title}</div>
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
                  <div className="text-xs text-slate-400">Идентификатор запуска (Run ID)</div>
                  <div className="text-sm font-mono font-bold text-slate-800">{trace?.run_id || 'LOCAL_RUN_001'}</div>
                </div>
                <div className="flex items-center gap-4 text-sm">
                  <span className="flex items-center gap-1 text-slate-600">
                    <Coins className="w-4 h-4 text-amber-500" />
                    <strong>{trace?.total_cost_rub.toFixed(2)} ₽</strong>
                  </span>
                  <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-md font-semibold">
                    {trace?.status || 'completed'}
                  </span>
                </div>
              </div>

              {/* Учтенные признаки компании */}
              <div className="space-y-2">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Учтенные признаки компании:
                </h4>
                <div className="flex flex-wrap gap-1.5">
                  {(trace?.used_features || event.matched_features).map((feat, idx) => (
                    <span key={idx} className="text-xs bg-slate-100 text-slate-700 px-2.5 py-1 rounded-md font-mono">
                      {feat}
                    </span>
                  ))}
                </div>
              </div>

              {/* Шаги агента */}
              <div className="space-y-3 pt-2">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Цепочка вызовов инструментов (Multi-step Agent Process):
                </h4>
                {trace?.steps.map((step) => (
                  <div key={step.step_no} className="border border-slate-200 rounded-xl p-3.5 bg-white space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded-full bg-slate-800 text-white text-xs flex items-center justify-center font-bold">
                          {step.step_no}
                        </span>
                        <span className="font-mono text-sm font-bold text-blue-700">{step.tool_name}</span>
                      </div>
                      <div className="flex items-center gap-2 text-xs text-slate-400">
                        {step.latency_ms && (
                          <span className="flex items-center gap-0.5">
                            <Clock className="w-3 h-3" />
                            {step.latency_ms} ms
                          </span>
                        )}
                        {step.cost_rub !== undefined && step.cost_rub !== null && (
                          <span className="text-amber-600 font-semibold">{step.cost_rub} ₽</span>
                        )}
                      </div>
                    </div>

                    <div className="text-xs bg-slate-50 p-2.5 rounded-lg font-mono space-y-1 text-slate-700">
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
              <div className="grow overflow-y-auto space-y-3 p-3 bg-slate-50/50 rounded-xl border border-slate-200 mb-4">
                {chatMessages.map((msg, idx) => (
                  <div
                    key={idx}
                    className={`flex gap-3 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    {msg.sender === 'agent' && (
                      <div className="w-7 h-7 rounded-lg bg-red-600 text-white flex items-center justify-center shrink-0">
                        <Bot className="w-4 h-4" />
                      </div>
                    )}
                    <div
                      className={`max-w-[75%] p-3 rounded-xl text-sm leading-relaxed ${
                        msg.sender === 'user'
                          ? 'bg-red-600 text-white rounded-tr-none'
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
                  <div className="flex gap-2 items-center text-xs text-slate-400 p-2 animate-pulse">
                    <Bot className="w-4 h-4 text-red-500" />
                    AI-агент анализирует контекст события и данные компании...
                  </div>
                )}
              </div>

              {/* Форма ввода вопроса */}
              <form onSubmit={handleSendMessage} className="flex gap-2">
                <input
                  type="text"
                  value={inputQuestion}
                  onChange={(e) => setInputQuestion(e.target.value)}
                  placeholder="Задайте уточняющий вопрос (например: Как защититься от роста ставки?)..."
                  className="grow px-4 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-red-500"
                />
                <button
                  type="submit"
                  disabled={isLoadingChat || !inputQuestion.trim()}
                  className="px-4 py-2.5 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white rounded-xl text-sm font-semibold flex items-center gap-1.5 transition-all cursor-pointer"
                >
                  <Send className="w-4 h-4" />
                  Отправить
                </button>
              </form>
            </div>
          )}
        </div>

        {/* Футер с оценкой инсайта */}
        <div className="border-t border-slate-100 bg-slate-50 px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-500 font-medium">Полезен ли этот инсайт для вашей компании?</span>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setFeedback('up')}
                className={`p-1.5 rounded-md hover:bg-white transition-all cursor-pointer ${
                  feedback === 'up' ? 'text-emerald-600 bg-emerald-50' : 'text-slate-400'
                }`}
                title="Полезно"
              >
                <ThumbsUp className="w-4 h-4" />
              </button>
              <button
                onClick={() => setFeedback('down')}
                className={`p-1.5 rounded-md hover:bg-white transition-all cursor-pointer ${
                  feedback === 'down' ? 'text-red-600 bg-red-50' : 'text-slate-400'
                }`}
                title="Не актуально"
              >
                <ThumbsDown className="w-4 h-4" />
              </button>
            </div>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 text-sm font-semibold rounded-xl transition-all cursor-pointer"
          >
            Закрыть
          </button>
        </div>

      </div>
    </div>
  );
};
