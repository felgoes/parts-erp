import { afterEach, describe, expect, it, vi } from 'vitest';
import { BrowserMultiFormatReader } from '@zxing/browser';
import {
  BarcodeFormat,
  BinaryBitmap,
  HybridBinarizer,
  RGBLuminanceSource,
  Result,
} from '@zxing/library';
import { BarcodeCamera, cameraError, preferredBackCamera } from './barcode-camera';

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function mockStream() {
  const stop = vi.fn();
  const track = { stop };
  return {
    stop,
    stream: { getTracks: () => [track], getVideoTracks: () => [track] } as unknown as MediaStream,
  };
}

function mockMedia(getUserMedia: ReturnType<typeof vi.fn>) {
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia } });
}

describe('barcode camera', () => {
  it('chooses the main back camera instead of ultrawide, panorama or telephoto', () => {
    const devices = [
      'Ultra Wide Back Camera',
      'Back Telephoto Camera',
      'Back Camera',
      'Front Camera',
    ].map(
      (label, index) => ({ label, kind: 'videoinput', deviceId: String(index) }) as MediaDeviceInfo,
    );
    expect(preferredBackCamera(devices)?.deviceId).toBe('2');
    expect(
      preferredBackCamera(devices.filter((device) => device.deviceId !== '2')),
    ).toBeUndefined();
  });

  it('decodes a real Code 128 fixture preserving leading zeros and letters', () => {
    // Independent fixture: ReportLab Code128("001234FULL").decomposed, including checksum.
    const pattern = 'BaAbCbBaBbBbAaBbCbAcAaBcAaDaCaAcBcAaBaCaCaAcBaCaAcBaCaCaCaBaBcCaAaB';
    const widths = [...pattern].map((char) => char.toLowerCase().charCodeAt(0) - 96);
    const width = (widths.reduce((a, b) => a + b, 0) + 40) * 3;
    const height = 90;
    const pixels = new Uint8ClampedArray(width * height).fill(255);
    let x = 60;
    [...pattern].forEach((char, index) => {
      const barWidth = widths[index] * 3;
      if (char === char.toUpperCase()) {
        for (let y = 0; y < height; y++) pixels.fill(0, y * width + x, y * width + x + barWidth);
      }
      x += barWidth;
    });
    const bitmap = new BinaryBitmap(
      new HybridBinarizer(new RGBLuminanceSource(pixels, width, height)),
    );
    const result = new BrowserMultiFormatReader().decodeBitmap(bitmap);
    expect(result.getText()).toBe('001234FULL');
    expect(result.getBarcodeFormat()).toBe(BarcodeFormat.CODE_128);
  });

  it('stops a camera granted after the page was closed', async () => {
    const { stream, stop } = mockStream();
    let grant!: (stream: MediaStream) => void;
    const getUserMedia = vi.fn(
      () =>
        new Promise<MediaStream>((resolve) => {
          grant = resolve;
        }),
    );
    mockMedia(getUserMedia);
    const decode = vi.spyOn(BrowserMultiFormatReader.prototype, 'decodeFromStream');
    const camera = new BarcodeCamera();
    const read = vi.fn();
    const starting = camera.start(document.createElement('video'), read);
    await vi.waitFor(() => expect(getUserMedia).toHaveBeenCalledOnce());
    camera.stop();
    grant(stream);
    await starting;
    expect(stop).toHaveBeenCalledOnce();
    expect(decode).not.toHaveBeenCalled();
    expect(read).not.toHaveBeenCalled();
  });

  it('delivers one result and releases the owned stream and scanner', async () => {
    const { stream, stop } = mockStream();
    mockMedia(vi.fn().mockResolvedValue(stream));
    const controls = { stop: vi.fn() };
    const decode = vi
      .spyOn(BrowserMultiFormatReader.prototype, 'decodeFromStream')
      .mockResolvedValue(controls);
    const read = vi.fn();
    const camera = new BarcodeCamera();
    const video = document.createElement('video');
    await camera.start(video, read);
    const callback = decode.mock.calls[0][2];
    const result = new Result('001234FULL', new Uint8Array(), 0, [], BarcodeFormat.CODE_128);
    callback(result, undefined, controls);
    callback(result, undefined, controls);
    expect(read).toHaveBeenCalledExactlyOnceWith({ text: '001234FULL', format: 'CODE_128' });
    expect(stop).toHaveBeenCalled();
    expect(controls.stop).toHaveBeenCalled();
    expect(video.srcObject).toBeNull();
  });

  it('releases the stream if preview startup fails', async () => {
    const { stream, stop } = mockStream();
    mockMedia(vi.fn().mockResolvedValue(stream));
    vi.spyOn(BrowserMultiFormatReader.prototype, 'decodeFromStream').mockRejectedValue(
      new Error('preview'),
    );
    const camera = new BarcodeCamera();
    await expect(camera.start(document.createElement('video'), vi.fn())).rejects.toThrow('preview');
    expect(stop).toHaveBeenCalled();
  });

  it('offers a useful recovery message for denied permission and missing cameras', () => {
    expect(cameraError(new DOMException('', 'NotAllowedError'))).toContain('permissão');
    expect(cameraError(new DOMException('', 'NotFoundError'))).toContain('Nenhuma câmera');
    expect(cameraError(new DOMException('', 'NotReadableError'))).toContain('outros apps');
  });
});
