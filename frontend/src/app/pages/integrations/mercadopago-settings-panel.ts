import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { MercadoPagoConfig, MercadoPagoStatus } from '../../core/models';

@Component({
  selector: 'app-mercado-pago-settings-panel',
  imports: [DatePipe, FormsModule],
  templateUrl: './mercadopago-settings-panel.html',
  styleUrl: './integrations.scss',
})
export class MercadoPagoSettingsPanel implements OnInit {
  private readonly api = inject(ApiService);
  readonly status = signal<MercadoPagoStatus | null>(null);
  readonly config = signal<MercadoPagoConfig | null>(null);
  readonly saving = signal(false);
  readonly connecting = signal(false);
  readonly message = signal('');
  form = { client_id: '', client_secret: '', webhook_secret: '', redirect_uri: '' };

  ngOnInit() {
    const query = new URLSearchParams(window.location.search);
    if (query.get('mercadopago_error')) {
      this.message.set('A autorização do Mercado Pago não foi concluída. Tente novamente.');
      window.history.replaceState({}, '', window.location.pathname);
    }
    this.api.mercadoPagoStatus().subscribe({
      next: (value) => {
        this.status.set(value);
        if (query.get('mercadopago_connected') === 'true' && value.connected) {
          this.message.set('Conta Mercado Pago conectada. A primeira sincronização começou.');
          window.history.replaceState({}, '', window.location.pathname);
        }
      },
      error: () => this.message.set('Não foi possível consultar o status do Mercado Pago.'),
    });
    this.api.mercadoPagoConfig().subscribe({
      next: (value) => {
        this.config.set(value);
        this.form = { ...this.form, client_id: value.client_id, redirect_uri: value.redirect_uri };
      },
      error: () => this.message.set('Não foi possível carregar a configuração do Mercado Pago.'),
    });
  }

  save() {
    this.saving.set(true);
    this.message.set('');
    this.api.saveMercadoPagoConfig({
      ...this.form,
      client_secret: this.form.client_secret || undefined,
      webhook_secret: this.form.webhook_secret || undefined,
    }).subscribe({
      next: (value) => {
        this.config.set(value);
        this.form = {
          ...this.form,
          client_id: value.client_id,
          redirect_uri: value.redirect_uri,
          client_secret: '',
          webhook_secret: '',
        };
        this.status.update((current) => current ? { ...current, configured: true } : current);
        this.message.set('Configuração salva com proteção no servidor.');
        this.saving.set(false);
      },
      error: (err) => {
        this.message.set(err?.error?.detail || 'Não foi possível salvar a configuração.');
        this.saving.set(false);
      },
    });
  }

  connect() {
    this.connecting.set(true);
    this.api.connectMercadoPago().subscribe({
      next: (value) => location.assign(value.authorization_url),
      error: (err) => {
        this.message.set(err?.error?.detail || 'Não foi possível iniciar a autorização.');
        this.connecting.set(false);
      },
    });
  }

  webhookUrl() {
    return window.location.origin + '/api/v1/webhooks/mercadopago';
  }
}
