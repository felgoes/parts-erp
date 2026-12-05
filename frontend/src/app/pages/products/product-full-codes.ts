import { Component, inject, input, signal } from '@angular/core';
import { ProductsApi } from '../../core/api/products-api';
import { AuthService } from '../../core/auth.service';
import { canManageCatalog } from '../../core/user-access';
import { Product } from '../../core/models';
import { switchMap } from 'rxjs';

@Component({
  selector: 'app-product-full-codes',
  template: `
    <label>Código Full · Mercado Livre</label>
    @for (entry of refreshed() ?? codes(); track entry.code) {
      <input readonly [value]="entry.code" aria-label="Código Full do produto" />
    } @empty { <p>Ainda não importado do Mercado Livre.</p> }
    @if (canManage()) {
      <button type="button" class="secondary" [disabled]="busy()" (click)="sync()">
        {{ busy() ? 'Buscando códigos…' : 'Atualizar do Mercado Livre' }}
      </button>
    }
    <small role="status">{{ message() || 'Identificador da etiqueta Full, separado do código de barras do fabricante.' }}</small>
  `,
  styles: `:host { display: grid; gap: 10px; } label { font-weight: 600; }
    input { width: 100%; font-family: var(--font-mono); } p { margin: 0; }
    small { color: var(--text-secondary); } button { justify-self: start; }`,
})
export class ProductFullCodes {
  readonly productId = input.required<string>();
  readonly codes = input<NonNullable<Product['full_codes']>>([]);
  readonly refreshed = signal<Product['full_codes'] | null>(null);
  readonly busy = signal(false);
  readonly message = signal('');
  private readonly api = inject(ProductsApi);
  private readonly auth = inject(AuthService);
  canManage(): boolean { return canManageCatalog(this.auth.user()?.role); }
  sync(): void {
    this.busy.set(true);
    this.message.set('');
    this.api.syncFullCodes().pipe(switchMap(() => this.api.productDetail(this.productId()))).subscribe({
      next: (product) => {
        this.refreshed.set(product.full_codes ?? []);
        this.busy.set(false);
        this.message.set(product.full_codes?.length ? 'Código atualizado do Mercado Livre.' : 'O Mercado Livre não retornou código Full vinculado a este produto.');
      },
      error: (error) => {
        this.busy.set(false);
        this.message.set(error.error?.detail || 'Não foi possível atualizar. Tente novamente.');
      },
    });
  }
}
