import type { CompanyProfile, CompanyGraph, RankedEvent, Interpretation, Trace } from '../types/schemas';

export const MOCK_COMPANIES: Array<{ id: string; name: string; industry: string; role: string }> = [
  { id: 'U_STEEL_01', name: 'ООО "СеверСтальИнвест"', industry: 'Металлургическое производство', role: 'Собственник / Финдир' },
  { id: 'U_AGRO_01', name: 'АО "АгроХолдинг Юг"', industry: 'Растениеводство и экспорт зерна', role: 'Генеральный директор' },
  { id: 'U_OIL_01', name: 'ПАО "ТрансНефтеХим"', industry: 'Добыча и транспортировка углеводородов', role: 'Руководитель казначейства' },
];

export const MOCK_PROFILES: Record<string, CompanyProfile> = {
  'U_STEEL_01': {
    company_id: 'U_STEEL_01',
    features: {
      industry_okved_code: '24.10',
      industry_okved_name: 'Производство чугуна, стали и ферросплавов',
      revenue: 18450000000,
      scale_gradation: 'Крупный бизнес (>15 млрд ₽)',
      business_stage: 'Зрелый бизнес',
      age_gradation: '> 10 лет',
      region: 'Вологодская область',
      city: 'Череповец',
      has_loans: true,
      has_leasing: true,
      has_deposits: false,
      has_guarantees: true,
      has_factoring: true,
      has_rko: true,
      has_payroll: true,
      is_exporter_importer: true,
      foreign_trade_countries: ['Китай', 'Турция', 'Индия'],
      group_size: 4,
      top_counterparties: ['U_COAL_MINING', 'U_TRANSPORT_LOGISTICS', 'U_RZD_LOG'],
    },
    confidence: { 'industry': 0.98, 'credit_risk': 0.92 }
  },
  'U_AGRO_01': {
    company_id: 'U_AGRO_01',
    features: {
      industry_okved_code: '01.11',
      industry_okved_name: 'Выращивание зерновых культур',
      revenue: 16200000000,
      scale_gradation: 'Крупный бизнес (>15 млрд ₽)',
      business_stage: 'Расширение',
      age_gradation: '7-10 лет',
      region: 'Краснодарский край',
      city: 'Краснодар',
      has_loans: true,
      has_leasing: true,
      has_deposits: true,
      has_guarantees: false,
      has_factoring: false,
      has_rko: true,
      has_payroll: true,
      is_exporter_importer: true,
      foreign_trade_countries: ['Египет', 'Турция', 'ОАЭ'],
      group_size: 2,
      top_counterparties: ['U_PORT_NOVOROS', 'U_FERTILIZERS_CHEM', 'U_GRAIN_ELEVATOR'],
    },
    confidence: { 'industry': 0.99, 'fts_activity': 0.95 }
  },
  'U_OIL_01': {
    company_id: 'U_OIL_01',
    features: {
      industry_okved_code: '19.20',
      industry_okved_name: 'Производство нефтепродуктов',
      revenue: 42000000000,
      scale_gradation: 'Крупнейший бизнес (>40 млрд ₽)',
      business_stage: 'Зрелый бизнес',
      age_gradation: '> 15 лет',
      region: 'Республика Татарстан',
      city: 'Нижнекамск',
      has_loans: false,
      has_leasing: true,
      has_deposits: true,
      has_guarantees: true,
      has_factoring: false,
      has_rko: true,
      has_payroll: true,
      is_exporter_importer: true,
      foreign_trade_countries: ['Китай', 'Индия', 'Казахстан'],
      group_size: 7,
      top_counterparties: ['U_PIPE_TRANS', 'U_TECH_SERVICE', 'U_CHEMICAL_EXPORT'],
    },
    confidence: { 'liquidity': 0.97, 'treasury_balance': 0.99 }
  }
};

export const MOCK_GRAPHS: Record<string, CompanyGraph> = {
  'U_STEEL_01': {
    company_id: 'U_STEEL_01',
    group_id: 'GRP_STEEL_HOLDING',
    group_companies: ['U_STEEL_01', 'U_STEEL_TRADING', 'U_MINING_ORE', 'U_TRANSPORT_LOG'],
    counterparties: [
      { company_id: 'U_COAL_MINING', direction: 'outgoing', pay_amt: 1250000000, pay_cnt: 14, okved_name: 'Добыча угля', region: 'Кемеровская область' },
      { company_id: 'U_RZD_LOG', direction: 'outgoing', pay_amt: 680000000, pay_cnt: 45, okved_name: 'Ж/Д перевозки', region: 'Москва' },
      { company_id: 'U_BUILD_GIANT', direction: 'incoming', pay_amt: 3100000000, pay_cnt: 28, okved_name: 'Строительство инфраструктуры', region: 'Санкт-Петербург' },
    ],
    linked_via_persons: ['Смирнов А.В. (Член совета директоров)', 'Ковалев Д.И. (Бенефициар)']
  },
  'U_AGRO_01': {
    company_id: 'U_AGRO_01',
    group_id: 'GRP_AGRO_SOUTH',
    group_companies: ['U_AGRO_01', 'U_AGRO_TRADING'],
    counterparties: [
      { company_id: 'U_PORT_NOVOROS', direction: 'outgoing', pay_amt: 450000000, pay_cnt: 19, okved_name: 'Стивидорные услуги', region: 'Краснодарский край' },
      { company_id: 'U_FERTILIZERS_CHEM', direction: 'outgoing', pay_amt: 890000000, pay_cnt: 12, okved_name: 'Производство удобрений', region: 'Пермский край' },
      { company_id: 'U_GLOBAL_GRAIN', direction: 'incoming', pay_amt: 4200000000, pay_cnt: 8, okved_name: 'Международная торговля зерном', region: 'Дубай / ОАЭ' }
    ],
    linked_via_persons: ['Ткаченко И.Н. (Гендиректор)', 'Воропаев С.М. (Совладелец)']
  },
  'U_OIL_01': {
    company_id: 'U_OIL_01',
    group_id: 'GRP_PETROCHEM',
    group_companies: ['U_OIL_01', 'U_REFINERY_2', 'U_LOGISTICS_FLOT', 'U_TRADE_HOUSE'],
    counterparties: [
      { company_id: 'U_PIPE_TRANS', direction: 'outgoing', pay_amt: 2400000000, pay_cnt: 60, okved_name: 'Транспортировка нефти', region: 'Москва' },
      { company_id: 'U_CHEMICAL_EXPORT', direction: 'incoming', pay_amt: 9500000000, pay_cnt: 33, okved_name: 'Экспорт химпродукции', region: 'Китай' }
    ],
    linked_via_persons: ['Хабибуллин Р.Ф. (Финансовый советник)']
  }
};

export const MOCK_FEEDS: Record<string, RankedEvent[]> = {
  'U_STEEL_01': [
    {
      event_id: 'EVT_KEY_RATE_HOLD_2026',
      relevance_score: 0.94,
      matched_features: [
        'has_loans: true (высокая закредитованность)',
        'scale: Крупный бизнес',
        'has_factoring: true',
        'industry: Металлургия (капиталоёмкая отрасль)'
      ],
      bank_analytics_refs: [
        {
          source_id: 'BANK_DOC_KEY_RATE',
          source_type: 'bank_analytics',
          title: 'Ключевая ставка ЦБ РФ: ставка без изменения на 14,0%, риторика стала жестче',
          published_at: '2026-09-15'
        },
        {
          source_id: 'BANK_DOC_BONDS',
          source_type: 'bank_analytics',
          title: 'Бонд Бриф: итоги недели и ожидания доходностей корпоративного долга',
          published_at: '2026-09-18'
        }
      ],
      cluster: [
        {
          news_id: 'N_CB_RATE_14',
          title: 'Банк России сохранил ключевую ставку на уровне 14,0% годовых и ужесточил сигнал',
          text: 'Совет директоров Банка России 15 сентября принял решение сохранить ключевую ставку на уровне 14,00% годовых. При этом регулятор подчеркнул сохранение повышенного инфляционного давления и готовность удерживать жесткие ДКП-условия дольше, чем прогнозировалось рынком.',
          url: 'https://cbr.ru/press/keyrate_sept2026',
          published_at: '2026-09-15T13:30:00Z',
          source_name: 'Пресс-служба Банка России',
          industries: ['Финансы', 'Металлургия', 'Тяжелая промышленность'],
          topics: ['Ключевая ставка', 'Кредитование', 'Макроэкономика'],
          event_type: 'ставка'
        },
        {
          news_id: 'N_METAL_DEBT_ANALYTICS',
          title: 'Стоимость обслуживания долга металлургов вырастет на фоне паузы в цикле смягчения',
          text: 'Аналитики предрекают удержание высоких ставок по флоатерам и оборотным кредитам до конца 2026 года. Компании с долговой нагрузкой выше 2.0х EBITDA вынуждены пересмотреть инвестпрограммы.',
          url: 'https://kommersant.ru/doc/metallurgy_rates',
          published_at: '2026-09-16T08:00:00Z',
          source_name: 'Коммерсантъ',
          industries: ['Металлургия'],
          topics: ['Инвестиции', 'Долговая нагрузка'],
          event_type: 'ставка'
        }
      ]
    },
    {
      event_id: 'EVT_CHINA_STEEL_TARIFFS',
      relevance_score: 0.88,
      matched_features: [
        'is_exporter_importer: true',
        'foreign_trade_countries: [Китай]',
        'industry_okved_code: 24.10'
      ],
      bank_analytics_refs: [
        {
          source_id: 'BANK_DOC_COMMODITIES',
          source_type: 'bank_analytics',
          title: 'Commodities performance: сырьевые рынки Азии и переориентация потоков',
          published_at: '2026-08-28'
        }
      ],
      cluster: [
        {
          news_id: 'N_CHINA_IMPORT_QUOTA',
          title: 'Китай вводит экологические квоты на импорт первичного чугуна и полуфабрикатов',
          text: 'Министерство коммерции КНР объявило о введении дифференцированных углеродных сборов и квот на поставки стального полуфабриката с IV квартала 2026 года.',
          url: 'https://reuters.com/commodities/china-steel-import-rules',
          published_at: '2026-09-20T10:15:00Z',
          source_name: 'Reuters',
          industries: ['Металлургия', 'ВЭД'],
          topics: ['Экспортные пошлины', 'Китай', 'Квоты'],
          event_type: 'регуляторика'
        }
      ]
    }
  ],
  'U_AGRO_01': [
    {
      event_id: 'EVT_GRAIN_EXPORT_DUTY',
      relevance_score: 0.96,
      matched_features: [
        'industry_okved: Выращивание зерновых культур',
        'is_exporter_importer: true',
        'foreign_trade_countries: [Египет, Турция]',
        'region: Краснодарский край'
      ],
      bank_analytics_refs: [
        {
          source_id: 'BANK_DOC_MACRO_1P26',
          source_type: 'bank_analytics',
          title: 'Макростатистика 1П26: агросектор сохраняет экспортную устойчивость',
          published_at: '2026-07-20'
        }
      ],
      cluster: [
        {
          news_id: 'N_AGRO_DUTY_OCT',
          title: 'Минсельхоз повышает базовую цену индикатива для расчета экспортной пошлины на пшеницу',
          text: 'С 1 октября изменяется формула плавающей экспортной пошлины. Для экспортеров через глубоководные порты Черного моря маржинальность может сократиться на $8-12 за тонну при текущих мировых котировках.',
          url: 'https://agroinvestor.ru/markets/news/wheat-duty-change',
          published_at: '2026-09-22T14:00:00Z',
          source_name: 'АгроИнвестор',
          industries: ['Сельское хозяйство', 'Экспорт'],
          topics: ['Зерно', 'Пошлины', 'ВЭД'],
          event_type: 'регуляторика'
        }
      ]
    }
  ],
  'U_OIL_01': [
    {
      event_id: 'EVT_ENERGY_TAX_CORRIDOR',
      relevance_score: 0.91,
      matched_features: [
        'industry: Производство нефтепродуктов',
        'has_deposits: true (избыточная рублевая ликвидность)',
        'region: Республика Татарстан'
      ],
      bank_analytics_refs: [
        {
          source_id: 'BANK_DOC_INFLATION',
          source_type: 'bank_analytics',
          title: 'Инфляция и налоговые корректировки: основные выводы для корпоративного сектора',
          published_at: '2026-08-31'
        }
      ],
      cluster: [
        {
          news_id: 'N_OIL_NDPI_UPDATE',
          title: 'Минфин скорректирует демпферный механизм и расчет НДПИ на сырье для НПЗ',
          text: 'В Госдуму внесен законопроект об уточнении формулы демпфера на моторные топлива с целью сдерживания цен на оптовом рынке при одновременной балансировке бюджетных поступлений.',
          url: 'https://rbc.ru/business/oil-tax-changes',
          published_at: '2026-09-21T11:00:00Z',
          source_name: 'РБК Экономика',
          industries: ['Нефтегаз', 'Нефтепереработка'],
          topics: ['Налоги', 'Демпфер', 'НПЗ'],
          event_type: 'регуляторика'
        }
      ]
    }
  ]
};

export const MOCK_INTERPRETATIONS: Record<string, Interpretation> = {
  'EVT_KEY_RATE_HOLD_2026': {
    event_id: 'EVT_KEY_RATE_HOLD_2026',
    company_id: 'U_STEEL_01',
    trace_id: 'RUN_TRACE_001_STEEL_RATE',
    what_happened: [
      {
        origin: 'fact',
        text: 'Совет директоров Банка России 15 сентября сохранил ключевую ставку на уровне 14,0% годовых, при этом риторика ужесточена: регулятор видит риски невозврата инфляции к таргету в 2026 г.',
        source_refs: [
          {
            source_id: 'N_CB_RATE_14',
            source_type: 'news',
            title: 'Пресс-релиз ЦБ РФ',
            url: 'https://cbr.ru/press/keyrate_sept2026'
          }
        ],
        confidence: 1.0
      }
    ],
    why_important: [
      {
        origin: 'fact',
        text: 'У ООО "СеверСтальИнвест" открыты кредитные линии с плавающей ставкой (КС + 2.5%) на сумму свыше 4.2 млрд ₽, а также активна факторинговая программа для расчетов с дебиторами.',
        source_refs: [
          {
            source_id: 'CLIENT_LOAN_CONTRACTS',
            source_type: 'client_data',
            title: 'Кредитный портфель и факторинг (CRM/АБС)'
          }
        ],
        confidence: 0.98
      },
      {
        origin: 'ai_inference',
        text: 'Пауза в смягчении ДКП означает, что надежды финансового директора на удешевление рефинансирования в IV квартале не оправдались. Нагрузка по процентным выплатам останется на пиковых уровнях.',
        source_refs: [],
        confidence: 0.89
      }
    ],
    consequences: [
      {
        origin: 'ai_inference',
        text: 'РИСК: Рост расходов на процентные платежи на ~45-60 млн ₽ в квартал относительно ранее заложенного оптимистичного бюджета 2026.',
        source_refs: [],
        confidence: 0.91
      },
      {
        origin: 'ai_inference',
        text: 'РИСК КОНТРАГЕНТОВ: Строительные компании (основные покупатели проката, входящие в топ-контрагентов) будут тормозить закупки металлоконструкций из-за охлаждения ипотеки.',
        source_refs: [
          {
            source_id: 'GRAPH_COUNTERPARTY_BUILD_GIANT',
            source_type: 'client_data',
            title: 'Граф платежей: U_BUILD_GIANT'
          }
        ],
        confidence: 0.85
      },
      {
        origin: 'ai_inference',
        text: 'ВОЗМОЖНОСТЬ: Закрепление условий поставки по предоплате или переход на факторинг с регрессом, перекладывающий риск фондирования.',
        source_refs: [],
        confidence: 0.84
      }
    ],
    suggested_actions: [
      {
        origin: 'ai_inference',
        text: 'Провести стресс-тест ликвидности на случай сохранения ставки 14% до середины 2027 года.',
        confidence: 0.95
      },
      {
        origin: 'ai_inference',
        text: 'Инициировать перевод части кредитного портфеля в инструменты с фиксированной ставкой либо процентный своп (IRS).',
        confidence: 0.92
      },
      {
        origin: 'bank_position',
        text: 'Альфа-Банк предлагает структурирование хеджирования процентного риска через процентные деривативы (IRS / Cap-опционы) с фиксацией ставки до конца года.',
        source_refs: [
          {
            source_id: 'BANK_DOC_KEY_RATE',
            source_type: 'bank_analytics',
            title: 'Экспертная позиция Центра макроэкономических исследований Альфа-Банка'
          }
        ],
        confidence: 0.97
      }
    ],
    bank_assessment: [
      {
        origin: 'bank_position',
        text: 'Аналитики Центра макроэкономических исследований Альфа-Банка подчеркивают: «Время собирать камни. Цикл смягчения остановлен всерьёз, окно дешевой ликвидности закрыто минимум на 2-3 квартала. Корпоративным заёмщикам рекомендуется сформировать подушку ликвидности и оптимизировать оборотный капитал».',
        source_refs: [
          {
            source_id: 'BANK_DOC_KEY_RATE',
            source_type: 'bank_analytics',
            title: 'Аналитический обзор Альфа-Банка: Ставка без изменения на 14.0%'
          },
          {
            source_id: 'BANK_DOC_TACTICAL_Q3',
            source_type: 'bank_analytics',
            title: 'Тактический взгляд на 3-й квартал 2026 года: время собирать камни'
          }
        ],
        confidence: 0.99
      }
    ],
    basis: [
      {
        source_id: 'N_CB_RATE_14',
        source_type: 'news',
        title: 'Решение СД Банка России по ставке 14%',
        url: 'https://cbr.ru/press/keyrate_sept2026',
        published_at: '2026-09-15'
      },
      {
        source_id: 'BANK_DOC_KEY_RATE',
        source_type: 'bank_analytics',
        title: 'Обзор ЦМИ Альфа-Банка: Ключевая ставка 14.0%',
        published_at: '2026-09-15'
      },
      {
        source_id: 'CLIENT_FEATURES_U_STEEL_01',
        source_type: 'client_data',
        title: 'Признаки компании: Долг 4.2 млрд ₽, ОКВЭД 24.10, ФТС: Экспорт'
      }
    ]
  },
  'EVT_GRAIN_EXPORT_DUTY': {
    event_id: 'EVT_GRAIN_EXPORT_DUTY',
    company_id: 'U_AGRO_01',
    trace_id: 'RUN_TRACE_002_AGRO_DUTY',
    what_happened: [
      {
        origin: 'fact',
        text: 'Минсельхоз РФ скорректировал базовые индикативные цены при расчете плавающей пошлины на пшеницу, повысив планку необлагаемой базы и пересмотрев шкалу удержания.',
        source_refs: [{ source_id: 'N_AGRO_DUTY_OCT', source_type: 'news', title: 'Приказ Минсельхоза РФ' }]
      }
    ],
    why_important: [
      {
        origin: 'fact',
        text: 'АО "АгроХолдинг Юг" поставляет зерновые в Египет и Турцию через порт Новороссийск (контрагент U_PORT_NOVOROS, платежи 450 млн ₽), доля экспорта в выручке компании превышает 65%.',
        source_refs: [{ source_id: 'CLIENT_FTS_AGRO', source_type: 'client_data', title: 'Декларации ФТС и платежи стивидорам' }]
      }
    ],
    consequences: [
      {
        origin: 'ai_inference',
        text: 'ВОЗМОЖНОСТЬ: Для контрактов с отгрузкой во 2-й половине октября чистая рентабельность тонны зерна вырастет на 4-6% за счет снижения эффективного сбора при текущих мировых ценах FOB.',
      },
      {
        origin: 'ai_inference',
        text: 'РИСК: Волатильность курса рубля и возможная перегрузка глубоководных терминалов из-за всплеска заявок на экспорт.',
      }
    ],
    suggested_actions: [
      {
        origin: 'ai_inference',
        text: 'Ускорить таможенное оформление уже накопленных партий на элеваторах в Новороссийске.',
      },
      {
        origin: 'bank_position',
        text: 'Подключить документарные аккредитивы Альфа-Банка для расчетов с покупателями в ОАЭ и Турции с опцией досрочного дисконтирования.',
        source_refs: [{ source_id: 'BANK_DOC_MACRO_1P26', source_type: 'bank_analytics', title: 'Аналитика ВЭД Альфа-Банка' }]
      }
    ],
    bank_assessment: [
      {
        origin: 'bank_position',
        text: 'Эксперты Альфа-Банка отмечают: «Агросектор Юга России сохраняет высокий запас прочности благодаря оптимизации логистических коридоров. Корректировка пошлины стимулирует довывоз зерна до наступления зимней навигации».',
        source_refs: [{ source_id: 'BANK_DOC_MACRO_1P26', source_type: 'bank_analytics', title: 'Макростатистика 1П26: агросектор' }]
      }
    ],
    basis: [
      { source_id: 'N_AGRO_DUTY_OCT', source_type: 'news', title: 'Постановление по экспортным пошлинам' },
      { source_id: 'CLIENT_DATA_AGRO', source_type: 'client_data', title: 'ФТС и контрагенты АО АгроХолдинг Юг' }
    ]
  }
};

export const MOCK_TRACES: Record<string, Trace> = {
  'RUN_TRACE_001_STEEL_RATE': {
    run_id: 'RUN_TRACE_001_STEEL_RATE',
    company_id: 'U_STEEL_01',
    kind: 'interpretation_pipeline',
    status: 'completed',
    total_cost_rub: 1.42,
    used_features: [
      'industry_okved_code: 24.10',
      'has_loans: true',
      'has_factoring: true',
      'revenue: 18.45B',
      'counterparty: U_BUILD_GIANT (строительство)'
    ],
    used_sources: [
      { source_id: 'N_CB_RATE_14', source_type: 'news', title: 'Решение ЦБ РФ 15.09.2026' },
      { source_id: 'BANK_DOC_KEY_RATE', source_type: 'bank_analytics', title: 'Аналитика Альфа-Банка: Ставка 14%' },
      { source_id: 'CRM_CREDIT_PORTFOLIO', source_type: 'client_data', title: 'Кредитные договоры компании' }
    ],
    steps: [
      {
        step_no: 1,
        tool_name: 'get_company_profile',
        args: { company_id: 'U_STEEL_01' },
        output_summary: { found: true, industry: 'Металлургия', debt_level: 'Высокий (кредиты+факторинг)' },
        source_ids: ['CLIENT_FEATURES_U_STEEL_01'],
        cost_rub: 0.0,
        latency_ms: 24
      },
      {
        step_no: 2,
        tool_name: 'get_counterparties',
        args: { company_id: 'U_STEEL_01', limit: 5 },
        output_summary: { total_counterparties: 3, top_buyer: 'U_BUILD_GIANT (3.1 млрд ₽ входящие)' },
        source_ids: ['PAYMENT_GRAPH_DB'],
        cost_rub: 0.0,
        latency_ms: 45
      },
      {
        step_no: 3,
        tool_name: 'search_bank_analytics',
        args: { query: 'ключевая ставка 14 влияние на кредиты бизнес' },
        output_summary: { matched_documents: 2, top_doc: 'Центр макроэкономических исследований: время собирать камни' },
        source_ids: ['BANK_DOC_KEY_RATE', 'BANK_DOC_TACTICAL_Q3'],
        cost_rub: 0.12,
        latency_ms: 180
      },
      {
        step_no: 4,
        tool_name: 'synthesize_6_blocks_glm',
        args: { model: 'z-ai/glm-5.3-flash', prompt_mode: 'structured_risk_actions' },
        output_summary: { validation_passed: true, hallucinations_detected: 0, claims_count: 8 },
        source_ids: ['N_CB_RATE_14', 'BANK_DOC_KEY_RATE'],
        cost_rub: 1.30,
        latency_ms: 1420
      }
    ]
  }
};
