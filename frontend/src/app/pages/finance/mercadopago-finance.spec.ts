import { describe, expect, it } from 'vitest';
import {
  isPositiveAmount,
  mercadoPagoPaymentStatus,
  mercadoPagoReleaseDate,
} from './mercadopago-finance';

describe('Mercado Pago finance helpers', () => {
  it('formats release calendar dates without timezone shifts', () => {
    expect(mercadoPagoReleaseDate('2026-12-02')).toBe('02/12/2026');
  });

  it('labels payment states in Portuguese and preserves unknown provider values', () => {
    expect(mercadoPagoPaymentStatus('approved')).toBe('Aprovado');
    expect(mercadoPagoPaymentStatus('in_process')).toBe('Em análise');
    expect(mercadoPagoPaymentStatus('custom_state')).toBe('custom_state');
  });

  it('distinguishes account credit from a debit', () => {
    expect(isPositiveAmount('12.30')).toBe(true);
    expect(isPositiveAmount('0.00')).toBe(false);
  });
});
