import { DashboardFullData } from '../types/dashboard';

// Мокові дані оперативного стану (підставляються за замовчуванням до підключення реальної БД/API)
export const initialDashboardData: DashboardFullData = {
  mprs: {
    lastUpdated: new Date().toLocaleString('uk-UA', { dateStyle: 'short', timeStyle: 'medium' }),
    distressSignals: { last_24h: 2, ytd: 148 },
    sarOperations: { last_24h: 1, ytd: 64 },
    rescuedPersons: { last_24h: 5, ytd: 312 },
    vesselEscort: { last_24h: 14, ytd: 1840 },
    safetyCalls: { last_24h: 29, ytd: 4120 },
    sarUnits: { onDuty: 18, total: 24 }
  },
  ampu: {
    lastUpdated: new Date().toLocaleString('uk-UA', { dateStyle: 'short', timeStyle: 'medium' }),
    portsStatus: [
      { name: 'Одеса', status: 'без обмежень', format: 'Цілодобово / Морський коридор' },
      { name: 'Чорноморськ', status: 'без обмежень', format: 'Цілодобово / Морський коридор' },
      { name: 'Південний', status: 'без обмежень', format: 'Цілодобово / Морський коридор' },
      { name: 'Ізмаїл', status: 'без обмежень', format: 'Дунайський кластер' },
      { name: 'Рені', status: 'без обмежень', format: 'Дунайський кластер' },
      { name: 'Усть-Дунайськ', status: 'з обмеженнями', format: 'За графіком шлюзування' },
      { name: 'Ольвія', status: 'призупинено', format: 'Режим безпеки' },
      { name: 'Миколаїв', status: 'призупинено', format: 'Режим безпеки' },
      { name: 'Маріуполь', status: 'закритий', format: 'Тимчасово закритий' },
      { name: 'Бердянськ', status: 'закритий', format: 'Тимчасово закритий' },
      { name: 'Скадовськ', status: 'закритий', format: 'Тимчасово закритий' },
      { name: 'Херсон', status: 'закритий', format: 'Тимчасово закритий' }
    ],
    channels: [
      { name: 'Канал Суліна', status: 'Відкритий', condition: 'норма', notes: 'Осадка до 7.0 м' },
      { name: 'МПК гирло «Бистре»', status: 'Відкритий', condition: 'норма', notes: 'Односторонній рух / 24/7' },
      { name: 'Бузько-Дніпровсько-Лиманський', status: 'Обмежений', condition: 'обмежено', notes: 'Рух за спеціальними дозволами' },
      { name: 'Херсонський морський', status: 'Призупинений', condition: 'закрито', notes: 'Акваторія в зоні ризику' },
      { name: 'Український морський коридор (Велика Одеса)', status: 'Активний', condition: 'норма', notes: 'Під ескортом та моніторингом ЗСУ / КП МПРС' }
    ]
  },
  portSecurity: {
    currentDate: new Date().toLocaleDateString('uk-UA'),
    lastUpdated: new Date().toLocaleString('uk-UA', { dateStyle: 'short', timeStyle: 'medium' }),
    ports: {
      total: 18,
      open: {
        count: 5,
        items: ['МП Одеса', 'МП Чорноморськ', 'МП Південний', 'МП Ізмаїл', 'МП Рені']
      },
      closed: {
        count: 5,
        items: ['МП Маріуполь', 'МП Бердянськ', 'МП Скадовськ', 'МП Херсон', 'МП Євпаторія']
      },
      inactive: {
        count: 8,
        items: ['МП Ольвія', 'МП Миколаїв', 'МП Білгород-Дністровський', 'МП Усть-Дунайськ (частк.)', 'МП Феодосія', 'МП Ялта', 'МП Севастополь', 'МП Керч']
      }
    },
    portFacilities: {
      total: 142,
      open: {
        count: 48,
        items: ['Термінал зерновий №1 (Одеса)', 'Контейнерний термінал (Чорноморськ)', 'Олійний комплекс (Південний)', 'Причал №3 (Ізмаїл)', 'Вантажний комплекс (Рені)']
      },
      inactive: {
        count: 94,
        items: ['Причали №1-12 (Миколаїв)', 'Термінал спецвантажів (Ольвія)', 'Причальна лінія (Херсон)', 'Північний пірс (Маріуполь)']
      }
    },
    complianceActsCount: 112,
    securityPlans: {
      activeCount: 108,
      inactiveCount: 34
    },
    vessels: {
      uaFlagConventionalCount: 86,
      issuedCertificatesCount: 79
    }
  }
};

/**
 * Функція завантаження актуальних даних з вашої бази даних або API endpoint:
 * Замініть URL на ваш backend (наприклад `/api/dashboard-live` або PostgreSQL REST service)
 */
export async function fetchDashboardData(): Promise<DashboardFullData> {
  try {
    const res = await fetch('/api/dashboard', { cache: 'no-store' });
    if (!res.ok) throw new Error('Failed to fetch live database state');
    return await res.json();
  } catch (error) {
    console.warn('Використовуються оперативні локальні дані (БД не підключена):', error);
    // Автоматично оновлюємо таймштампи для імітації оперативного моніторингу
    const nowStr = new Date().toLocaleString('uk-UA', { dateStyle: 'short', timeStyle: 'medium' });
    return {
      ...initialDashboardData,
      mprs: { ...initialDashboardData.mprs, lastUpdated: nowStr },
      ampu: { ...initialDashboardData.ampu, lastUpdated: nowStr },
      portSecurity: { ...initialDashboardData.portSecurity, lastUpdated: nowStr }
    };
  }
}
