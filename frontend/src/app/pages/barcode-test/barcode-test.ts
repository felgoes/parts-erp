import {
  Component,
  ElementRef,
  HostListener,
  OnDestroy,
  ViewChild,
  computed,
  inject,
  signal,
} from '@angular/core';
import { Subscription } from 'rxjs';
import { ProductsApi, FullCodeMatch } from '../../core/api/products-api';
import { Capacitor } from '@capacitor/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { PageHeader } from '../../shared/page-header';
import { BarcodeCamera, BarcodeReading, cameraError } from './barcode-camera';
import { NATIVE_BARCODE_SCANNER } from './native-barcode-scanner';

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
  @ViewChild('resultPanel', { static: true }) resultPanel!: ElementRef<HTMLElement>;
  private readonly api = inject(ProductsApi);
  private lookup?: Subscription;
  private revealTimer?: ReturnType<typeof setTimeout>;
  readonly identification = signal<FullCodeMatch | null>(null);
  readonly lookingUp = signal(false);
  readonly lookupError = signal('');
  private readonly camera = new BarcodeCamera();
  private readonly nativeScanner = inject(NATIVE_BARCODE_SCANNER);
  private attempt = 0;
  private nativeScanning = false;
  readonly nativeApp = Capacitor.isNativePlatform();
  readonly nativeReady = Capacitor.isPluginAvailable('BarcodeScanner');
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
    if (this.nativeApp && !this.nativeReady) {
      this.error.set('Atualize o aplicativo para a versão 1.23 para usar o leitor integrado.');
      return;
    }
    this.scanning.set(true);
    try {
      if (this.nativeApp) {
        this.nativeScanning = true;
        const reading = await this.nativeScanner.scan();
        if (attempt === this.attempt && !reading.cancelled) {
          this.addReading({ text: reading.text, format: reading.format, source: 'camera' });
        }
      } else {
        await this.camera.start(this.preview.nativeElement, (reading) => {
          if (attempt !== this.attempt) return;
          this.scanning.set(false);
          this.addReading({ ...reading, source: 'camera' });
        });
      }
    } catch (error) {
      if (attempt !== this.attempt) return;
      const message = error instanceof Error ? error.message : '';
      this.error.set(
        this.nativeApp
          ? message ||
              'Não foi possível abrir a câmera no aplicativo. Confira a permissão de câmera e tente novamente.'
          : cameraError(error),
      );
      this.scanning.set(false);
    } finally {
      if (attempt === this.attempt && this.nativeApp) {
        this.nativeScanning = false;
        this.scanning.set(false);
      }
    }
  }

  stopCamera(): void {
    this.attempt++;
    this.camera.stop();
    if (this.nativeScanning) {
      this.nativeScanning = false;
      void this.nativeScanner.cancel().catch(() => {});
    }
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
    this.codeInput.nativeElement.blur();
  }

  clear(): void {
    clearTimeout(this.revealTimer);
    this.stopCamera();
    this.error.set('');
    this.lookup?.unsubscribe();
    this.identification.set(null);
    this.lookingUp.set(false);
    this.lookupError.set('');
    this.readings.set([]);
    this.input.set('');
    this.codeInput.nativeElement.focus();
  }

  private addReading(reading: TestReading): void {
    this.readings.update((items) => [reading, ...items].slice(0, 10));
    this.identify();
    clearTimeout(this.revealTimer);
    this.revealTimer = setTimeout(() => {
      this.resultPanel.nativeElement.scrollIntoView?.({ block: 'start', behavior: 'instant' });
    }, 200);
  }

  identify(): void {
    this.lookup?.unsubscribe();
    this.identification.set(null);
    this.lookupError.set('');
    const code = this.result()?.text;
    if (!code) return;
    this.lookingUp.set(true);
    this.lookup = this.api.lookupFullCode(code).subscribe({
      next: (match) => { this.identification.set(match); this.lookingUp.set(false); },
      error: () => {
        this.lookingUp.set(false);
        this.lookupError.set('Não foi possível identificar o produto. Confira a conexão.');
      },
    });
  }

  @HostListener('document:visibilitychange')
  onVisibilityChange(): void {
    // The native activity temporarily covers the WebView while scanning.
    if (document.hidden && !this.nativeScanning) this.stopCamera();
  }

  @HostListener('window:pagehide')
  ngOnDestroy(): void {
    this.lookup?.unsubscribe();
    clearTimeout(this.revealTimer);
    this.stopCamera();
  }
}
