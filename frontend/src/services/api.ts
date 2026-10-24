import axios from 'axios';
import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace, UserSession } from '../types/schemas';
import { MOCK_PROFILES, MOCK_GRAPHS, MOCK_FEEDS, MOCK_INTERPRETATIONS, MOCK_TRACES } from './mockData';

const API_BASE = '/api';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 5000,
});

export const api = {
  // Аутентификация
  async login(login: string, password: string): Promise<UserSession> {
    try {
      const res = await client.post('/auth/login', { login, password });
      return {
        login: res.data.login,
        displayName: res.data.display_name || login,
        role: res.data.role,
        companyId: res.data.company_id || 'U_STEEL_01',
        token: res.data.access_token,
      };
    } catch {
      // Fallback на мок-сессию
      return {
        login,
        displayName: login === 'owner' ? 'Иванов А.С. (Собственник)' : 'Демо Пользователь',
        role: login === 'cfo' ? 'Финансовый директор' : 'Собственник',
        companyId: 'U_STEEL_01',
        token: 'mock-jwt-token',
      };
    }
  },

  // Профиль компании
  async getCompanyProfile(companyId: string, token?: string): Promise<CompanyProfile> {
    try {
      const res = await client.get(`/companies/${companyId}/profile`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      return res.data;
    } catch {
      return MOCK_PROFILES[companyId] || MOCK_PROFILES['U_STEEL_01'];
    }
  },

  // Граф компании
  async getCompanyGraph(companyId: string, token?: string): Promise<CompanyGraph> {
    try {
      const res = await client.get(`/companies/${companyId}/graph`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      return res.data;
    } catch {
      return MOCK_GRAPHS[companyId] || MOCK_GRAPHS['U_STEEL_01'];
    }
  },

  // Персонализированная лента
  async getFeed(companyId: string, token?: string): Promise<RankedEvent[]> {
    try {
      const res = await client.get(`/companies/${companyId}/feed`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (res.data.events && res.data.events.length > 0) {
        return res.data.events;
      }
      return MOCK_FEEDS[companyId] || MOCK_FEEDS['U_STEEL_01'];
    } catch {
      return MOCK_FEEDS[companyId] || MOCK_FEEDS['U_STEEL_01'];
    }
  },

  // Интерпретация события (6 блоков)
  async getInterpretation(eventId: string, companyId: string, token?: string): Promise<Interpretation> {
    try {
      const res = await client.get(`/events/${eventId}/interpretation`, {
        params: { company_id: companyId },
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      return res.data;
    } catch {
      return MOCK_INTERPRETATIONS[eventId] || MOCK_INTERPRETATIONS['EVT_KEY_RATE_HOLD_2026'];
    }
  },

  // Трейс агентного пайплайна
  async getTrace(runId: string, token?: string): Promise<Trace> {
    try {
      const res = await client.get(`/traces/${runId}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      return res.data;
    } catch {
      return MOCK_TRACES[runId] || MOCK_TRACES['RUN_TRACE_001_STEEL_RATE'];
    }
  },

  // Отправка follow-up вопроса агенту
  async askFollowUp(_eventId: string, _question: string, companyId: string): Promise<string> {
    // Симуляция обращения к LLM
    await new Promise((resolve) => setTimeout(resolve, 800));
    return `На основе профиля компании (${companyId}) и аналитики Альфа-Банка: При сохранении ставки 14% компания может использовать структурные депозиты Альфа-Банка с овернайт доходностью до 13.8% на остатки по экспортной выручке, либо запросить реструктуризацию флоатеров.`;
  }
};
