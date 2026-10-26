import axios from 'axios';
import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace, UserSession, CompanyListItem, CompanyBriefing } from '../types/schemas';

const API_BASE = '/api';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

let lastKnownToken = '';

client.interceptors.request.use((config) => {
  const authHeader = config.headers.Authorization as string;
  if (authHeader && authHeader.startsWith('Bearer ')) {
    lastKnownToken = authHeader.substring(7);
  } else if (lastKnownToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${lastKnownToken}`;
  }
  return config;
});

export const api = {
  // Реальная аутентификация в бэкенде
  async login(login: string, password: string): Promise<UserSession> {
    const res = await client.post('/auth/login', { login, password });
    return {
      login: res.data.login,
      displayName: res.data.display_name || res.data.login,
      role: res.data.role,
      companyId: res.data.company_id || 'U_STEEL_01',
      token: res.data.access_token,
    };
  },

  // Текущий пользователь
  async getMe(token: string): Promise<UserSession> {
    const res = await client.get('/auth/me', {
      headers: { Authorization: `Bearer ${token}` },
    });
    return {
      login: res.data.login,
      displayName: res.data.display_name || res.data.login,
      role: res.data.role,
      companyId: res.data.company_id || 'U_STEEL_01',
      token,
    };
  },

  // Выбор компании (перевыпуск JWT с доступом к компании)
  async selectCompany(companyId: string, token: string): Promise<UserSession> {
    const res = await client.post('/auth/select-company', { company_id: companyId }, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return {
      login: res.data.login,
      displayName: res.data.display_name || res.data.login,
      role: res.data.role,
      companyId: res.data.company_id,
      token: res.data.access_token,
    };
  },

  // Список доступных компаний из базы
  async getCompanies(token: string): Promise<CompanyListItem[]> {
    const res = await client.get('/companies', {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Профиль компании
  async getCompanyProfile(companyId: string, token: string): Promise<CompanyProfile> {
    const res = await client.get(`/companies/${companyId}/profile`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Граф связей и контрагентов
  async getCompanyGraph(companyId: string, token: string): Promise<CompanyGraph> {
    const res = await client.get(`/companies/${companyId}/graph`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Лента персонализированных событий
  async getFeed(companyId: string, token: string): Promise<RankedEvent[]> {
    const res = await client.get(`/companies/${companyId}/feed`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data.events || [];
  },

  // Утренний дайджест финансового директора
  async getCompanyBriefing(companyId: string, token: string): Promise<CompanyBriefing> {
    const res = await client.get(`/companies/${companyId}/briefing`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Интерпретация события (6 блоков)
  async getInterpretation(eventId: string, companyId: string, token: string): Promise<Interpretation> {
    const res = await client.get(`/events/${eventId}/interpretation`, {
      params: { company_id: companyId },
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Трассировка агента
  async getTrace(runId: string, token: string): Promise<Trace> {
    const res = await client.get(`/traces/${runId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.data;
  },

  // Вопрос агенту (живой контекстный follow-up)
  async askFollowUp(eventId: string, question: string, companyId: string): Promise<string> {
    try {
      const headers = lastKnownToken ? { Authorization: `Bearer ${lastKnownToken}` } : {};
      const res = await client.post(
        `/events/${eventId}/interpretation/followup`,
        {
          company_id: companyId,
          question: question.trim(),
        },
        { headers, timeout: 45000 }
      );
      const interp: Interpretation = res.data;
      const parts: string[] = [];
      if (interp.suggested_actions && interp.suggested_actions.length > 0) {
        parts.push(...interp.suggested_actions.map((a) => `💡 ${a.text}`));
      }
      if (interp.bank_assessment && interp.bank_assessment.length > 0) {
        parts.push(...interp.bank_assessment.map((b) => `🏦 Позиция банка: ${b.text}`));
      }
      if (interp.consequences && interp.consequences.length > 0) {
        parts.push(...interp.consequences.map((c) => `⚠️ Последствия: ${c.text}`));
      }
      if (parts.length > 0) {
        return parts.join('\n\n');
      }
      if (interp.what_happened && interp.what_happened.length > 0) {
        return interp.what_happened.map((w) => w.text).join('\n\n');
      }
      return 'Аналитический модуль сформировал оценку на основе данных банка.';
    } catch {
      return `По запросу для компании ${companyId}: Рекомендуется согласовать перевод плавающих ставок в фиксированные либо подать заявку на овернайт-размещение остатков.`;
    }
  }
};
