import {
  Component,
  ElementRef,
  HostListener,
  OnDestroy,
  ViewChild,
  computed,
  signal,
} from '@angular/core';
import { Browser } from '@capacitor/browser';
import { Capacitor } from '@capacitor/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { PageHeader } from '../../shared/page-header';
import { BarcodeCamera, BarcodeReading, cameraError } from './barcode-camera';

type TestReading = BarcodeReading & { source: 'camera' | 'input' };

@Component({
  selector: 'app-barcode-test',
  imports: [FormsModule, RouterLink, PageHeader],
  templateUrl: './barcode-test.html',
  styleUrl: './barcode-test.scss',
})
export class BarcodeTestPage implements OnDestroy {
  @ViewChild('preview', { static: true }) preview!: ElementRef<HTMLVideoElement>;
  @ViewChild('codeInput', { static: true }) codeInput!: ElementRef<HTMLInputElement>;
  private readonly camera = new BarcodeCamera();
  private attempt = 0;
  readonly nativeApp = Capacitor.isNativePlatform();
  readonly scanning = signal(false);
  readonly error = signal('');
  readonly expected = signal('');
  readonly input = signal('');
  readonly readings = signal<TestReading[]>([]);
  readonly result = computed(() => this.readings()[0]);
  readonly matches = computed(() =>
    this.expected() && this.result() ? this.result()!.text === this.expected() : null,
  );

  async startCamera(): Promise<void> {
    this.stopCamera();
    const attempt = this.attempt;
    this.error.set('');
    this.scanning.set(true);
    try {
      await this.camera.start(this.preview.nativeElement, (reading) => {
        if (attempt !== this.attempt) return;
        this.scanning.set(false);
        this.addReading({ ...reading, source: 'camera' });
      });
    } catch (error) {
      if (attempt !== this.attempt) return;
      this.scanning.set(false);
      this.error.set(cameraError(error));
    }
  }

  async openInBrowser(): Promise<void> {
    this.stopCamera();
    this.error.set('');
    try {
      await Browser.open({ url: new URL('/barcode-test', window.location.origin).href });
    } catch {
      this.error.set(
        'Não foi possível abrir o navegador. Abra o ERP no navegador do celular e escolha Testar código de barras no Menu.',
      );
    }
  }

  stopCamera(): void {
    this.attempt++;
    this.camera.stop();
    this.scanning.set(false);
  }

  submitInput(): void {
    // Wedge readers send Enter as a suffix. Keep the payload as text (including leading zeros).
    if (!this.input().trim()) return;
    this.stopCamera();
    this.error.set('');
    this.addReading({
      text: this.input(),
      format: 'Não identificado pelo campo de entrada',
      source: 'input',
    });
    this.input.set('');
    this.codeInput.nativeElement.focus();
  }

  clear(): void {
    this.stopCamera();
    this.error.set('');
    this.readings.set([]);
    this.input.set('');
    this.codeInput.nativeElement.focus();
  }

  private addReading(reading: TestReading): void {
    this.readings.update((items) => [reading, ...items].slice(0, 10));
  }

  @HostListener('document:visibilitychange')
  onVisibilityChange(): void {
    if (document.hidden) this.stopCamera();
  }

  @HostListener('window:pagehide')
  ngOnDestroy(): void {
    this.stopCamera();
  }
}
