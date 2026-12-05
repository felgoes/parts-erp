import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { CurrencyPipe, DatePipe } from '@angular/common';
import { Component, DestroyRef, computed, inject, input, signal } from '@angular/core';
import { InvoicesApi } from '../../core/api/invoices-api';
import { InvoiceFinancials } from '../../core/models/invoices';

@Component({
  selector: 'app-invoice-financials',
  imports: [CurrencyPipe, DatePipe],
  templateUrl: './invoice-financials.html',
  styleUrl: './invoice-financials.scss',
})
export class InvoiceFinancialsPanel {
  readonly invoiceId = input.required<string>();
  readonly source = input.required<string>();
  readonly financials = input<InvoiceFinancials | null>(null);
  private readonly updated = signal<{ id: string; value: InvoiceFinancials } | null>(null);
  readonly value = computed(() => {
    const updated = this.updated();
    const current = this.financials();
    if (!updated || updated.id !== this.invoiceId()) return current;
    if (current?.synced_at && updated.value.synced_at && current.synced_at > updated.value.synced_at) return current;
    return updated.value;
  });
  readonly busy = signal(false);
  readonly error = signal('');
  private readonly api = inject(InvoicesApi);
  private readonly destroyRef = inject(DestroyRef);
  refresh(): void {
    const id = this.invoiceId();
    this.busy.set(true); this.error.set('');
    this.api.refreshInvoiceFinancials(id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (value) => { this.updated.set({ id, value }); this.busy.set(false); },
      error: () => { this.error.set('Não foi possível atualizar. Confira a conexão e tente novamente.'); this.busy.set(false); },
    });
  }
}
