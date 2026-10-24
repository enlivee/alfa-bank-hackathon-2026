import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Navbar } from '../components/Navbar';
import { ClaimItem } from '../components/ClaimItem';

describe('Frontend UI Tests', () => {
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
        userRole="Финансовый директор"
        onSelectRole={() => {}}
        activeSection="insights"
        onSelectSection={() => {}}
      />
    );

    const companyButton = screen.getByText('ООО "СеверСтальИнвест"');
    fireEvent.click(companyButton);

    // Должно открыться меню со списком компаний
    const agroOption = screen.getByText('АО "АгроХолдинг Юг"');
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
        userRole="Финансовый директор"
        onSelectRole={() => {}}
        activeSection={currentSection}
        onSelectSection={handleSection}
      />
    );

    const accountsButton = screen.getByText('Счета и платежи');
    fireEvent.click(accountsButton);
    expect(currentSection).toBe('accounts');
  });
});
