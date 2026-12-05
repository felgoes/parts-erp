import { InjectionToken } from '@angular/core';
import { registerPlugin } from '@capacitor/core';
import { BarcodeReading } from './barcode-camera';

type ScanResult = (BarcodeReading & { cancelled?: false }) | { cancelled: true };
export interface NativeScanner {
  scan(): Promise<ScanResult>;
  cancel(): Promise<void>;
}

export const NATIVE_BARCODE_SCANNER = new InjectionToken<NativeScanner>('NativeBarcodeScanner', {
  providedIn: 'root',
  factory: () => registerPlugin<NativeScanner>('BarcodeScanner'),
});
