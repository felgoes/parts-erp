export interface MercadoPagoConfig {
  client_id: string;
  client_secret_configured: boolean;
  webhook_secret_configured: boolean;
  redirect_uri: string;
}
export interface MercadoPagoConfigUpdate {
  client_id: string;
  client_secret?: string;
  webhook_secret?: string;
  redirect_uri: string;
}
export interface MercadoPagoStatus {
  configured: boolean;
  connected: boolean;
  seller_id: string | null;
  nickname: string | null;
  token_expires_at: string | null;
  last_sync_at: string | null;
}
export interface MercadoPagoReleaseDay {
  date: string;
  amount: string;
  count: number;
}
export interface MercadoPagoPayment {
  payment_id: string;
  status: string;
  status_detail: string | null;
  currency_id: string;
  gross_amount: string;
  net_amount: string | null;
  fee_amount: string;
  refunded_amount: string;
  payment_method_id: string | null;
  payment_type_id: string | null;
  date_created: string | null;
  date_approved: string | null;
  money_release_date: string | null;
}
export interface MercadoPagoMovement {
  date: string | null;
  record_type: string;
  description: string | null;
  net_credit_amount: string;
  net_debit_amount: string;
  gross_amount: string;
  fee_amount: string;
  payment_method: string | null;
}
export interface MercadoPagoReportStatus {
  status: string;
  created_at: string;
  error: string | null;
}
export interface MercadoPagoOverview {
  connected: boolean;
  period_start: string;
  period_end: string;
  gross_received: string;
  net_received: string;
  fees: string;
  refunded: string;
  pending_amount: string;
  upcoming_release_amount: string;
  upcoming_release_count: number;
  available_balance: string | null;
  wallet_credits: string;
  wallet_debits: string;
  report_status: string | null;
  report_updated_at: string | null;
  wallet_movements: MercadoPagoMovement[];
  last_sync_at: string | null;
  recent_payments: MercadoPagoPayment[];
  releases: MercadoPagoReleaseDay[];
}
