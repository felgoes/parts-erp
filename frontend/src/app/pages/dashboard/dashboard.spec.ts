import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { NEVER } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiService } from '../../core/api.service';
import { UsersApi } from '../../core/api/users-api';
import { AuthService } from '../../core/auth.service';
import { LiveUpdatesService } from '../../core/live-updates.service';
import type { DashboardSummary } from '../../core/models';
import { DashboardPage } from './dashboard';

const summary: DashboardSummary = {
  revenue_month: 0,
  gross_revenue_month: 0,
  marketplace_fee_amount: 0,
  marketplace_shipping_amount: 0,
  marketplace_costs_pending: 0,
  confirmed_sales: 0,
  sales_to_ship: 0,
  cancelled_sales: 0,
  cancelled_amount: 0,
  products_count: 0,
  low_stock_count: 0,
  recent_invoices: [],
  daily: [],
};

describe('Visão geral', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('carrega o resumo ao abrir e ao trocar o período sem consultar métricas do Mercado Livre', async () => {
    vi.stubGlobal('matchMedia', () => ({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    }));
    await TestBed.configureTestingModule({
      imports: [DashboardPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ApiService, useValue: {} },
        { provide: UsersApi, useValue: {} },
        { provide: AuthService, useValue: { user: signal({ role: 'admin' }) } },
        { provide: LiveUpdatesService, useValue: { changes$: NEVER } },
      ],
    }).compileComponents();

    const fixture = TestBed.createComponent(DashboardPage);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();

    http.expectOne((request) => request.url.endsWith('/dashboard/summary')).flush(summary);
    fixture.detectChanges();
    http.verify();

    const day = '2026-01-15';
    fixture.componentInstance.applyDateFilter({ startDate: day, endDate: day });
    http.expectOne((request) =>
      request.url.endsWith('/dashboard/summary') &&
      request.params.get('start_date') === day &&
      request.params.get('end_date') === day &&
      request.params.get('recent_sales_page_size') === '6',
    ).flush(summary);
    fixture.detectChanges();

    const content = fixture.nativeElement as HTMLElement;
    expect(content.textContent).toContain('Valor das vendas');
    expect(content.querySelector('app-sales-trend')).toBeTruthy();
    expect(content.textContent).toContain('Para resolver');
    expect(content.textContent).toContain('Últimas vendas');
    expect(content.textContent).not.toContain('Desempenho no Mercado Livre');
    http.verify();
    fixture.destroy();
  });
});
