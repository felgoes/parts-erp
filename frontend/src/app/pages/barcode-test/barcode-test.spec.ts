import { of, Subject } from 'rxjs';
import { ProductsApi, FullCodeMatch } from '../../core/api/products-api';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NATIVE_BARCODE_SCANNER } from './native-barcode-scanner';
import { Capacitor } from '@capacitor/core';
import { BarcodeTestPage } from './barcode-test';

const productsApi = { lookupFullCode: vi.fn(() => of<FullCodeMatch>({ status: 'not_found', products: [] })) };
const nativeScanner = { scan: vi.fn(), cancel: vi.fn().mockResolvedValue(undefined) };

describe('barcode test page', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.clearAllMocks();
    productsApi.lookupFullCode.mockImplementation(() => of<FullCodeMatch>({ status: 'not_found', products: [] }));
  });

  it('reads inside the app, preserves zeros and tolerates the native activity covering the WebView', async () => {
    vi.spyOn(Capacitor, 'isNativePlatform').mockReturnValue(true);
    vi.spyOn(Capacitor, 'isPluginAvailable').mockReturnValue(true);
    let finish!: (value: { text: string; format: string }) => void;
    vi.mocked(nativeScanner.scan).mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [{ provide: ProductsApi, useValue: productsApi }, provideRouter([]), { provide: NATIVE_BARCODE_SCANNER, useValue: nativeScanner }],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    const page = fixture.componentInstance;
    const reading = page.startCamera();
    page.onVisibilityChange();
    expect(nativeScanner.cancel).not.toHaveBeenCalled();
    finish({ text: '001234FULL', format: 'CODE_128' });
    await reading;
    fixture.detectChanges();
    expect(page.result()?.text).toBe('001234FULL');
    expect(page.result()?.source).toBe('camera');
    expect(page.scanning()).toBe(false);
    expect(fixture.nativeElement.textContent).not.toContain('Usar câmera no navegador');
    fixture.destroy();
  });

  it('requires the updated APK instead of opening a browser on an old installation', async () => {
    vi.spyOn(Capacitor, 'isNativePlatform').mockReturnValue(true);
    vi.spyOn(Capacitor, 'isPluginAvailable').mockReturnValue(false);
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [{ provide: ProductsApi, useValue: productsApi }, provideRouter([]), { provide: NATIVE_BARCODE_SCANNER, useValue: nativeScanner }],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    await fixture.componentInstance.startCamera();
    expect(fixture.componentInstance.error()).toContain('1.23');
    expect(nativeScanner.scan).not.toHaveBeenCalled();
    fixture.destroy();
  });

  it('cancels the native camera when leaving and ignores a late result', async () => {
    vi.spyOn(Capacitor, 'isNativePlatform').mockReturnValue(true);
    vi.spyOn(Capacitor, 'isPluginAvailable').mockReturnValue(true);
    let finish!: (value: { text: string; format: string }) => void;
    vi.mocked(nativeScanner.scan).mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [{ provide: ProductsApi, useValue: productsApi }, provideRouter([]), { provide: NATIVE_BARCODE_SCANNER, useValue: nativeScanner }],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    const reading = fixture.componentInstance.startCamera();
    fixture.destroy();
    finish({ text: 'late', format: 'CODE_128' });
    await reading;
    expect(nativeScanner.cancel).toHaveBeenCalledOnce();
    expect(fixture.componentInstance.result()).toBeUndefined();
  });

  it('accepts a wedge reader submit, compares exact text, clears and keeps focus for the next scan', async () => {
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [{ provide: ProductsApi, useValue: productsApi }, provideRouter([]), { provide: NATIVE_BARCODE_SCANNER, useValue: nativeScanner }],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    await fixture.whenStable();
    const page = fixture.componentInstance;
    const element = fixture.nativeElement as HTMLElement;
    const input = element.querySelector<HTMLInputElement>('#barcode-input')!;
    page.expected.set('001234FULL');
    input.value = '001234FULL';
    input.dispatchEvent(new Event('input'));
    await fixture.whenStable();
    element.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    await fixture.whenStable();
    expect(element.querySelector('.code-result')?.textContent).toContain('001234FULL');
    expect(page.result()?.source).toBe('input');
    expect(page.matches()).toBe(true);
    page.expected.set('1234FULL');
    fixture.detectChanges();
    expect(element.querySelector('.mismatch')?.textContent).toContain('Diferente');
    page.clear();
    fixture.detectChanges();
    expect(page.readings()).toEqual([]);
    expect(input.value).toBe('');
    expect(element.querySelector('.code-result')).toBeNull();
    fixture.destroy();
  });
  it('identifies in the first card, reveals the result and ignores an older lookup', async () => {
    const first = new Subject<FullCodeMatch>();
    const second = new Subject<FullCodeMatch>();
    productsApi.lookupFullCode.mockReturnValueOnce(first).mockReturnValueOnce(second);
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [{ provide: ProductsApi, useValue: productsApi }, provideRouter([]), { provide: NATIVE_BARCODE_SCANNER, useValue: nativeScanner }],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    const page = fixture.componentInstance;
    const panel = fixture.nativeElement.querySelector('.result');
    panel.scrollIntoView = vi.fn();
    page.input.set('OLD'); page.submitInput();
    page.input.set('001FULL'); page.submitInput();
    first.next({ status: 'found', products: [{ id: 'old', name: 'Errado', sku: 'OLD', active: true, image: null }] });
    second.next({ status: 'found', products: [{ id: 'new', name: 'Sensor QA', sku: 'QA-SENSOR', active: true, image: null }] });
    fixture.detectChanges();
    expect(page.identification()?.products[0].id).toBe('new');
    expect(fixture.nativeElement.querySelector('.identified-product').textContent).toContain('Sensor QA');
    expect(fixture.nativeElement.querySelector('section')).toBe(panel);
    await new Promise((resolve) => setTimeout(resolve, 220));
    expect(panel.scrollIntoView).toHaveBeenCalledWith({ block: 'start', behavior: 'instant' });
    expect(productsApi.lookupFullCode).toHaveBeenLastCalledWith('001FULL');
    fixture.destroy();
  });

});
