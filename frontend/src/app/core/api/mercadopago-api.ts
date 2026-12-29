import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { apiUrl } from '../api-url';
import {
  MercadoPagoConfig,
  MercadoPagoConfigUpdate,
  MercadoPagoOverview,
  MercadoPagoStatus,
  MercadoPagoReportStatus,
} from '../models';

@Injectable({ providedIn: 'root' })
export class MercadoPagoApi {
  private readonly http = inject(HttpClient);
  private readonly base = apiUrl('');

  status(): Observable<MercadoPagoStatus> {
    return this.http.get<MercadoPagoStatus>(this.base + '/integrations/mercadopago/status');
  }
  config(): Observable<MercadoPagoConfig> {
    return this.http.get<MercadoPagoConfig>(this.base + '/integrations/mercadopago/config');
  }
  saveConfig(payload: MercadoPagoConfigUpdate): Observable<MercadoPagoConfig> {
    return this.http.put<MercadoPagoConfig>(
      this.base + '/integrations/mercadopago/config',
      payload,
    );
  }
  connect(): Observable<{ authorization_url: string }> {
    return this.http.get<{ authorization_url: string }>(
      this.base + '/integrations/mercadopago/connect',
      { withCredentials: true },
    );
  }
  disconnect(): Observable<void> {
    return this.http.delete<void>(this.base + '/integrations/mercadopago/disconnect');
  }
  sync(startDate: string, endDate: string): Observable<{ accepted: boolean }> {
    return this.http.post<{ accepted: boolean }>(
      this.base + '/integrations/mercadopago/sync',
      {},
      { params: { start_date: startDate, end_date: endDate } },
    );
  }
  requestReleaseReport(startDate: string, endDate: string): Observable<MercadoPagoReportStatus> {
    return this.http.post<MercadoPagoReportStatus>(
      this.base + '/integrations/mercadopago/release-report',
      {},
      { params: { start_date: startDate, end_date: endDate } },
    );
  }
  overview(startDate: string, endDate: string): Observable<MercadoPagoOverview> {
    return this.http.get<MercadoPagoOverview>(this.base + '/integrations/mercadopago/overview', {
      params: { start_date: startDate, end_date: endDate },
    });
  }
}
