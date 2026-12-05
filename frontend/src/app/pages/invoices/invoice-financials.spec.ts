import { LOCALE_ID } from '@angular/core';
import { registerLocaleData } from '@angular/common';
import localePt from '@angular/common/locales/pt';
import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { InvoicesApi } from '../../core/api/invoices-api';
import { InvoiceFinancials } from '../../core/models/invoices';
import { InvoiceFinancialsPanel } from './invoice-financials';

registerLocaleData(localePt);
const confirmed: InvoiceFinancials = {
  gross: '137.40', marketplace_fee: '23.36', seller_shipping: '16.70', deductions: '40.06',
  net: '97.34', buyer_paid: '137.40', product_discount: '0', refund_amount: '0',
  released_amount: null, release_date: null, release_status: 'unknown', status: 'complete',
  issues: [], synced_at: '2026-12-05T12:00:00Z',
};

async function panel(value: InvoiceFinancials) {
  const api = { refreshInvoiceFinancials: vi.fn(() => of(confirmed)) };
  await TestBed.configureTestingModule({ imports: [InvoiceFinancialsPanel], providers: [{provide: LOCALE_ID, useValue: 'pt-BR'}, {provide: InvoicesApi, useValue: api}] }).compileComponents();
  const fixture = TestBed.createComponent(InvoiceFinancialsPanel);
  fixture.componentRef.setInput('invoiceId', 'qa-sale');
  fixture.componentRef.setInput('source', 'mercadolivre');
  fixture.componentRef.setInput('financials', value);
  fixture.detectChanges();
  return { fixture, api };
}

describe('sale monetary composition', () => {
  it('shows real deductions and net without claiming the money has been released', async () => {
    const { fixture } = await panel(confirmed);
    const text = fixture.nativeElement.textContent;
    expect(text).toContain('137,40'); expect(text).toContain('23,36');
    expect(text).toContain('16,70'); expect(text).toContain('97,34');
    expect(text).toContain('ainda não informou a liberação');
    expect(text).not.toContain('Liberação informada pela plataforma:');
    fixture.destroy();
  });
  it('keeps unknown costs unknown and refreshes the authoritative composition', async () => {
    const { fixture, api } = await panel({ ...confirmed, seller_shipping: null, net: null, deductions: null, status: 'pending', issues: ['Custo pendente.'] });
    expect(fixture.nativeElement.querySelector('.net').textContent).toContain('A confirmar');
    expect(fixture.nativeElement.querySelector('.net').textContent).not.toContain('0,00');
    fixture.nativeElement.querySelector('button').click();
    fixture.detectChanges();
    expect(api.refreshInvoiceFinancials).toHaveBeenCalledWith('qa-sale');
    expect(fixture.nativeElement.querySelector('.net').textContent).toContain('97,34');
    fixture.componentRef.setInput('invoiceId', 'qa-other');
    fixture.componentRef.setInput('financials', { ...confirmed, net: null });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.net').textContent).toContain('A confirmar');
    fixture.destroy();
  });
});
