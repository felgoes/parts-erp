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
    let stream = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: {
        facingMode: { ideal: 'environment' },
        width: { ideal: 1920 },
        height: { ideal: 1080 },
        aspectRatio: { ideal: 16 / 9 },
      },
    });
    if (generation !== this.generation) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    this.stream = stream;
    this.video = video;
    // Permission exposes device labels. Prefer the main rear camera, excluding ultrawide/telephoto.
    try {
      const device = preferredBackCamera(await navigator.mediaDevices.enumerateDevices());
      if (generation !== this.generation) return;
      if (device && device.deviceId !== stream.getVideoTracks()[0]?.getSettings().deviceId) {
        stream.getTracks().forEach((track) => track.stop());
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: {
              deviceId: { exact: device.deviceId },
              width: { ideal: 1920 },
              height: { ideal: 1080 },
            },
          });
        } catch {
          stream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: {
              facingMode: { ideal: 'environment' },
              width: { ideal: 1920 },
              height: { ideal: 1080 },
            },
          });
        }
        if (generation !== this.generation) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        this.stream = stream;
      }
    } catch (error) {
      if (stream.getVideoTracks().some((track) => track.readyState === 'ended')) {
        if (generation === this.generation) this.stop();
        throw error;
      }
      // Enumeration can be unavailable while the original capture remains usable.
    }
    if (generation !== this.generation) return;
    const track = stream.getVideoTracks()[0];
    const capabilities = track?.getCapabilities?.() as
      | (MediaTrackCapabilities & { focusMode?: string[]; zoom?: { min: number; max: number } })
      | undefined;
    const automatic: Record<string, unknown> = {};
    if (capabilities?.focusMode?.includes('continuous')) automatic['focusMode'] = 'continuous';
    if (capabilities?.zoom)
      automatic['zoom'] = Math.min(capabilities.zoom.max, Math.max(1, capabilities.zoom.min));
    if (Object.keys(automatic).length) {
      try {
        await track.applyConstraints({ advanced: [automatic as MediaTrackConstraintSet] });
      } catch {
        /* A device can advertise controls it does not implement; keep scanning. */
      }
    }
    if (generation !== this.generation) return;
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
      new Map<import('@zxing/library').DecodeHintType, unknown>([
        [DecodeHintType.POSSIBLE_FORMATS, formats],
        [DecodeHintType.TRY_HARDER, true],
      ]),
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

export function preferredBackCamera(devices: MediaDeviceInfo[]): MediaDeviceInfo | undefined {
  const back = devices.filter(
    (device) =>
      device.kind === 'videoinput' &&
      /back|rear|traseir|environment/i.test(device.label) &&
      !/ultra|panoram|telephoto|telefoto|macro|depth/i.test(device.label),
  );
  return (
    back.find((device) => /main|principal|camera 0|back camera$|wide camera/i.test(device.label)) ||
    back[0]
  );
}
