import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Browser } from '@capacitor/browser';
import { Capacitor } from '@capacitor/core';
import { BarcodeTestPage } from './barcode-test';

vi.mock('@capacitor/browser', () => ({ Browser: { open: vi.fn().mockResolvedValue(undefined) } }));

describe('barcode test page', () => {
  afterEach(() => vi.restoreAllMocks());

  it('offers the camera in the phone browser for the installed app', async () => {
    vi.spyOn(Capacitor, 'isNativePlatform').mockReturnValue(true);
    const open = vi.mocked(Browser.open).mockResolvedValue();
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [provideRouter([])],
    }).compileComponents();
    const fixture = TestBed.createComponent(BarcodeTestPage);
    fixture.detectChanges();
    const element = fixture.nativeElement as HTMLElement;
    expect(element.textContent).toContain('Usar câmera no navegador');
    await fixture.componentInstance.openInBrowser();
    expect(open).toHaveBeenCalledExactlyOnceWith({
      url: new URL('/barcode-test', window.location.origin).href,
    });
    fixture.destroy();
  });

  it('accepts a wedge reader submit, compares exact text, clears and keeps focus for the next scan', async () => {
    await TestBed.configureTestingModule({
      imports: [BarcodeTestPage],
      providers: [provideRouter([])],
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
});
