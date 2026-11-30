export function mercadoPagoPaymentStatus(value: string): string {
  const labels: Record<string, string> = {
    approved: 'Aprovado',
    pending: 'Pendente',
    in_process: 'Em análise',
    authorized: 'Autorizado',
    rejected: 'Recusado',
    cancelled: 'Cancelado',
    refunded: 'Estornado',
    charged_back: 'Contestado',
  };
  return labels[value] || value;
}

export function mercadoPagoReleaseDate(value: string): string {
  return value.split('-').reverse().join('/');
}

export function isPositiveAmount(value: string): boolean {
  return Number(value) > 0;
}
