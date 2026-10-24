import React, { useState } from 'react';
import { api } from '../services/api';
import type { UserSession } from '../types/schemas';
import { Lock, User } from 'lucide-react';

interface LoginModalProps {
  onSuccess: (session: UserSession) => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({ onSuccess }) => {
  const [login, setLogin] = useState('owner');
  const [password, setPassword] = useState('owner123');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const session = await api.login(login, password);
      onSuccess(session);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Не удалось войти. Проверьте запуск backend API и верность учетных данных.');
    } finally {
      setLoading(false);
    }
  };

  const setDemoAccount = (u: string, p: string) => {
    setLogin(u);
    setPassword(p);
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-6 border border-slate-200">
        
        <div className="text-center space-y-1">
          <div className="inline-flex flex-col items-center justify-center w-12 h-12 rounded-xl bg-[#f83a2a] text-white shadow-xs mb-2">
            <span className="font-black text-xl leading-none">А</span>
            <span className="w-4 h-0.5 bg-white rounded-full mt-1"></span>
          </div>
          <h2 className="text-xl font-bold text-slate-900">Вход в Альфа-Бизнес</h2>
          <p className="text-xs text-slate-500">Авторизация в реальном backend API сервиса</p>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-xs text-red-700 rounded-xl leading-relaxed">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700">Логин пользователя</label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                value={login}
                onChange={(e) => setLogin(e.target.value)}
                required
                className="w-full pl-9 pr-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#f83a2a] bg-slate-50/50"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-700">Пароль</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full pl-9 pr-3 py-2 text-xs border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#f83a2a] bg-slate-50/50"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-[#f83a2a] hover:bg-[#d92213] disabled:opacity-50 text-white rounded-xl text-xs font-bold transition-all shadow-xs cursor-pointer"
          >
            {loading ? 'Авторизация в API...' : 'Войти в личный кабинет'}
          </button>
        </form>

        <div className="pt-2 border-t border-slate-100">
          <div className="text-[11px] font-bold text-slate-400 uppercase mb-2">
            Тестовые учетные записи из README:
          </div>
          <div className="grid grid-cols-2 gap-1.5 text-xs">
            <button
              type="button"
              onClick={() => setDemoAccount('owner', 'owner123')}
              className="p-1.5 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg text-left text-[11px] text-slate-700 cursor-pointer"
            >
              <div className="font-bold">owner</div>
              <div className="text-slate-400">Собственник (СеверСталь)</div>
            </button>

            <button
              type="button"
              onClick={() => setDemoAccount('cfo', 'cfo123')}
              className="p-1.5 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg text-left text-[11px] text-slate-700 cursor-pointer"
            >
              <div className="font-bold">cfo</div>
              <div className="text-slate-400">Финдиректор (СеверСталь)</div>
            </button>

            <button
              type="button"
              onClick={() => setDemoAccount('ceo_agro', 'ceo123')}
              className="p-1.5 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg text-left text-[11px] text-slate-700 cursor-pointer"
            >
              <div className="font-bold">ceo_agro</div>
              <div className="text-slate-400">Гендиректор (Агро)</div>
            </button>

            <button
              type="button"
              onClick={() => setDemoAccount('treasurer', 'treasury123')}
              className="p-1.5 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg text-left text-[11px] text-slate-700 cursor-pointer"
            >
              <div className="font-bold">treasurer</div>
              <div className="text-slate-400">Казначей (Нефтехим)</div>
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};
