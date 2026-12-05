import type { IScannerControls } from '@zxing/browser';

export type BarcodeReading = { text: string; format: string };

/** Owns only this page's stream, including a permission request completed after leaving. */
export class BarcodeCamera {
  private generation = 0;
  private stream?: MediaStream;
  private controls?: IScannerControls;
  private video?: HTMLVideoElement;

  async start(video: HTMLVideoElement, onRead: (reading: BarcodeReading) => void): Promise<void> {
    this.stop();
    const generation = this.generation;
    const [{ BrowserMultiFormatReader }, { BarcodeFormat, DecodeHintType }] = await Promise.all([
      import('@zxing/browser'),
      import('@zxing/library'),
    ]);
    if (generation !== this.generation) return;
    if (!navigator.mediaDevices?.getUserMedia) {
      throw new Error('CameraUnavailable');
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: {
        facingMode: { ideal: 'environment' },
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
    });
    if (generation !== this.generation) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    this.stream = stream;
    this.video = video;
    const formats = [
      BarcodeFormat.CODE_128,
      BarcodeFormat.CODE_39,
      BarcodeFormat.CODE_93,
      BarcodeFormat.EAN_13,
      BarcodeFormat.EAN_8,
      BarcodeFormat.UPC_A,
      BarcodeFormat.UPC_E,
      BarcodeFormat.ITF,
      BarcodeFormat.CODABAR,
    ];
    const reader = new BrowserMultiFormatReader(
      new Map([[DecodeHintType.POSSIBLE_FORMATS, formats]]),
      {
        delayBetweenScanAttempts: 150,
      },
    );
    try {
      const controls = await reader.decodeFromStream(stream, video, (result, _error, active) => {
        if (!result || generation !== this.generation) return;
        active.stop();
        this.stop();
        onRead({ text: result.getText(), format: BarcodeFormat[result.getBarcodeFormat()] });
      });
      if (generation !== this.generation) controls.stop();
      else this.controls = controls;
    } catch (error) {
      if (generation === this.generation) this.stop();
      throw error;
    }
  }

  stop(): void {
    this.generation++;
    this.controls?.stop();
    this.controls = undefined;
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = undefined;
    if (this.video) this.video.srcObject = null;
    this.video = undefined;
  }
}

export function cameraError(error: unknown): string {
  const name = typeof error === 'object' && error !== null && 'name' in error ? error.name : '';
  if (name === 'NotAllowedError' || name === 'SecurityError') {
    return 'A câmera não foi autorizada. Libere a permissão no navegador e tente novamente, ou use um leitor USB/Bluetooth.';
  }
  if (name === 'NotFoundError' || name === 'OverconstrainedError') {
    return 'Nenhuma câmera disponível. Conecte uma câmera ou use um leitor USB/Bluetooth.';
  }
  if (name === 'NotReadableError' || name === 'AbortError') {
    return 'Não foi possível abrir a câmera. Feche outros apps que estejam usando a câmera e tente novamente.';
  }
  return 'Não foi possível iniciar a câmera neste dispositivo. Abra o ERP por HTTPS em um navegador com câmera, ou use um leitor USB/Bluetooth.';
}
