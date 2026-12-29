import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest';
import { AuthService } from './auth.service';
import { NetworkActivityService } from './network-activity.service';
import { authInterceptor } from './auth.interceptor';

describe('API authentication scope', () => {
  const auth = { token: 'qa-token', logout: vi.fn() };
  let client: HttpClient;
  let http: HttpTestingController;
  beforeEach(() => {
    auth.logout.mockClear();
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        { provide: AuthService, useValue: auth },
        { provide: NetworkActivityService, useValue: { started: vi.fn(), settled: vi.fn() } },
      ],
    });
    client = TestBed.inject(HttpClient);
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => http.verify());

  it('authenticates the ERP API', () => {
    client.get('/api/v1/users').subscribe();
    const req = http.expectOne('/api/v1/users');
    expect(req.request.headers.get('Authorization')).toBe('Bearer qa-token');
    req.flush([]);
  });

  it.each(['/assets/config.json', 'https://example.invalid/api/v1/users'])(
    'keeps credentials out of %s and preserves the ERP session on its errors',
    (url) => {
      client.get(url).subscribe({ error: () => {} });
      const req = http.expectOne(url);
      expect(req.request.headers.has('Authorization')).toBe(false);
      req.flush({}, { status: 401, statusText: 'Unauthorized' });
      expect(auth.logout).not.toHaveBeenCalled();
    },
  );

  it('handles an expired ERP session', () => {
    client.get('/api/v1/users').subscribe({ error: () => {} });
    http.expectOne('/api/v1/users').flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(auth.logout).toHaveBeenCalledWith(false);
  });
});
