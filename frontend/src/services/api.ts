import axios from 'axios';
import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace, UserSession, CompanyListItem } from '../types/schemas';

const API_BASE = '/api';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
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

  // Вопрос агенту
  async askFollowUp(_eventId: string, _question: string, companyId: string): Promise<string> {
    await new Promise((resolve) => setTimeout(resolve, 600));
    return `По запросу для компании ${companyId}: Рекомендуется согласовать перевод плавающих ставок в фиксированные либо подать заявку на овернайт-размещение остатков.`;
  }
};
