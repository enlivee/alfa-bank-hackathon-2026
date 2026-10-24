import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Navbar } from '../components/Navbar';
import { ClaimItem } from '../components/ClaimItem';
import type { CompanyListItem } from '../types/schemas';

describe('Frontend UI Tests', () => {
  const mockCompanies: CompanyListItem[] = [
    { company_id: 'U_STEEL_01', okved_name: 'СеверСтальИнвест', region: 'Вологодская обл' },
    { company_id: 'U_AGRO_01', okved_name: 'АгроХолдинг Юг', region: 'Краснодарский край' },
  ];

  it('renders ClaimItem correctly with fact origin and source', () => {
    render(
      <ClaimItem
        text="Банк России сохранил ставку на 14.0%"
        origin="fact"
        confidence={1.0}
        sourceRefs={[{ source_id: 'CBR_01', source_type: 'news', title: 'Пресс-релиз ЦБ РФ' }]}
      />
    );

    expect(screen.getByText('Факт')).toBeInTheDocument();
    expect(screen.getByText('Банк России сохранил ставку на 14.0%')).toBeInTheDocument();
    expect(screen.getByText('Пресс-релиз ЦБ РФ')).toBeInTheDocument();
  });

  it('renders ClaimItem with bank analytics badge', () => {
    render(
      <ClaimItem
        text="Позиция ЦМИ Альфа-Банка"
        origin="bank_position"
      />
    );

    expect(screen.getByText('Аналитика Альфа-Банка')).toBeInTheDocument();
  });

  it('toggles company selector in Navbar on click and allows selection', () => {
    let selected = 'U_STEEL_01';
    const handleSelect = (id: string) => {
      selected = id;
    };

    render(
      <Navbar
        selectedCompanyId={selected}
        onSelectCompany={handleSelect}
        availableCompanies={mockCompanies}
        userRole="Финансовый директор"
        userName="owner"
        activeSection="insights"
        onSelectSection={() => {}}
        onLogout={() => {}}
      />
    );

    const companyButton = screen.getByText('СеверСтальИнвест');
    fireEvent.click(companyButton);

    const agroOption = screen.getByText('АгроХолдинг Юг');
    expect(agroOption).toBeInTheDocument();

    fireEvent.click(agroOption);
    expect(selected).toBe('U_AGRO_01');
  });

  it('switches top navigation sections', () => {
    let currentSection = 'insights';
    const handleSection = (sec: string) => {
      currentSection = sec;
    };

    render(
      <Navbar
        selectedCompanyId="U_STEEL_01"
        onSelectCompany={() => {}}
        availableCompanies={mockCompanies}
        userRole="Финансовый директор"
        userName="owner"
        activeSection={currentSection}
        onSelectSection={handleSection}
        onLogout={() => {}}
      />
    );

    const accountsButton = screen.getByText('Счета и платежи');
    fireEvent.click(accountsButton);
    expect(currentSection).toBe('accounts');
  });
});
