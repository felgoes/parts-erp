package br.com.goesautoparts.erp;

import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Size;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;
import androidx.camera.camera2.interop.Camera2Interop;
import androidx.camera.core.Camera;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.FocusMeteringAction;
import androidx.camera.core.ImageAnalysis;
import androidx.camera.core.ImageProxy;
import androidx.camera.core.Preview;
import androidx.camera.core.resolutionselector.AspectRatioStrategy;
import androidx.camera.core.resolutionselector.ResolutionSelector;
import androidx.camera.core.resolutionselector.ResolutionStrategy;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScannerOptions;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import java.lang.ref.WeakReference;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import android.hardware.camera2.CaptureRequest;

/** A landscape-only camera surface owned by the app; no browser, lens chooser or capture controls. */
public class BarcodeScanActivity extends AppCompatActivity {
    private static WeakReference<BarcodeScanActivity> active = new WeakReference<>(null);
    private final ExecutorService analyzer = Executors.newSingleThreadExecutor();
    private final AtomicBoolean processing = new AtomicBoolean(false);
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final BarcodeConfirmation confirmation = new BarcodeConfirmation();
    private PreviewView preview;
    private BarcodeScanner scanner;
    private ProcessCameraProvider provider;
    private ImageAnalysis analysis;
    private Camera camera;
    private boolean completed;

    static void cancelActive() {
        BarcodeScanActivity activity = active.get();
        if (activity != null) activity.runOnUiThread(activity::finish);
    }

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        active = new WeakReference<>(this);
        setResult(RESULT_CANCELED);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        WindowInsetsControllerCompat bars = WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
        bars.hide(WindowInsetsCompat.Type.systemBars());
        bars.setSystemBarsBehavior(WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        preview = new PreviewView(this);
        preview.setImplementationMode(PreviewView.ImplementationMode.COMPATIBLE);
        preview.setScaleType(PreviewView.ScaleType.FILL_CENTER);
        root.addView(preview, new FrameLayout.LayoutParams(-1, -1));
        root.addView(new BarcodeViewfinder(this), new FrameLayout.LayoutParams(-1, -1));
        TextView hint = text("Enquadre o código de barras · foco automático", 18);
        FrameLayout.LayoutParams hintParams = new FrameLayout.LayoutParams(-1, dp(64), Gravity.TOP);
        hint.setGravity(Gravity.CENTER);
        root.addView(hint, hintParams);
        TextView back = text("‹  Voltar", 18);
        back.setContentDescription("Fechar leitor de código de barras");
        back.setGravity(Gravity.CENTER);
        back.setBackgroundColor(0x66000000);
        back.setOnClickListener(view -> finish());
        root.addView(back, new FrameLayout.LayoutParams(dp(120), dp(56), Gravity.BOTTOM | Gravity.START));
        setContentView(root);
        scanner = BarcodeScanning.getClient(new BarcodeScannerOptions.Builder().setBarcodeFormats(
            Barcode.FORMAT_CODE_128, Barcode.FORMAT_CODE_39, Barcode.FORMAT_CODE_93,
            Barcode.FORMAT_EAN_13, Barcode.FORMAT_EAN_8, Barcode.FORMAT_UPC_A,
            Barcode.FORMAT_UPC_E, Barcode.FORMAT_ITF, Barcode.FORMAT_CODABAR
        ).build());
        preview.post(this::bindCamera);
    }

    private TextView text(String value, int size) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextColor(Color.WHITE);
        view.setTextSize(size);
        return view;
    }

    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    @androidx.annotation.OptIn(markerClass = {androidx.camera.camera2.interop.ExperimentalCamera2Interop.class, androidx.camera.core.ExperimentalGetImage.class})
    private void bindCamera() {
        var future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            if (isFinishing() || isDestroyed()) return;
            try {
                provider = future.get();
                if (!provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)) {
                    fail("Nenhuma câmera traseira disponível neste aparelho.");
                    return;
                }
                ResolutionSelector resolution = new ResolutionSelector.Builder()
                    .setAspectRatioStrategy(AspectRatioStrategy.RATIO_16_9_FALLBACK_AUTO_STRATEGY)
                    .setResolutionStrategy(new ResolutionStrategy(new Size(1920, 1080),
                        ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build();
                int rotation = preview.getDisplay().getRotation();
                Preview.Builder previewBuilder = new Preview.Builder().setResolutionSelector(resolution)
                    .setTargetRotation(rotation);
                new Camera2Interop.Extender<>(previewBuilder).setCaptureRequestOption(
                    CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
                Preview cameraPreview = previewBuilder.build();
                cameraPreview.setSurfaceProvider(preview.getSurfaceProvider());
                analysis = new ImageAnalysis.Builder().setResolutionSelector(resolution)
                    .setTargetRotation(rotation).setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build();
                analysis.setAnalyzer(analyzer, this::analyze);
                // The default logical back camera at 1x uses the main lens, rather than an ultrawide camera.
                camera = provider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, cameraPreview, analysis);
                camera.getCameraControl().setZoomRatio(1f);
                focusCenter();
            } catch (Exception error) {
                fail("Não foi possível abrir a câmera. Feche outros apps que estejam usando a câmera e tente novamente.");
            }
        }, ContextCompat.getMainExecutor(this));
    }

    private void focusCenter() {
        if (camera == null || isFinishing() || isDestroyed()) return;
        var point = preview.getMeteringPointFactory().createPoint(preview.getWidth() / 2f, preview.getHeight() / 2f);
        var action = new FocusMeteringAction.Builder(point, FocusMeteringAction.FLAG_AF | FocusMeteringAction.FLAG_AE)
            .setAutoCancelDuration(2, TimeUnit.SECONDS).build();
        if (camera.getCameraInfo().isFocusMeteringSupported(action)) camera.getCameraControl().startFocusAndMetering(action);
        handler.postDelayed(this::focusCenter, 3000);
    }

    @androidx.camera.core.ExperimentalGetImage
    private void analyze(ImageProxy frame) {
        if (!processing.compareAndSet(false, true)) { frame.close(); return; }
        if (frame.getImage() == null) { frame.close(); processing.set(false); return; }
        int rotation = frame.getImageInfo().getRotationDegrees();
        int width = rotation % 180 == 0 ? frame.getWidth() : frame.getHeight();
        int height = rotation % 180 == 0 ? frame.getHeight() : frame.getWidth();
        InputImage image = InputImage.fromMediaImage(frame.getImage(), rotation);
        scanner.process(image).addOnSuccessListener(codes -> {
            if (isFinishing() || isDestroyed() || completed) return;
            Barcode nearest = null;
            double distance = Double.MAX_VALUE;
            for (Barcode code : codes) {
                if (code.getRawValue() == null || code.getRawValue().isEmpty() || code.getBoundingBox() == null) continue;
                var box = code.getBoundingBox();
                float x = box.exactCenterX() / width;
                float y = box.exactCenterY() / height;
                if (x < .12f || x > .88f || y < .25f || y > .75f) continue;
                double d = Math.pow(x - .5, 2) + Math.pow(y - .5, 2);
                if (d < distance) { nearest = code; distance = d; }
            }
            if (nearest != null && confirmation.accept(nearest.getRawValue(), nearest.getFormat(), SystemClock.elapsedRealtime())) {
                completed = true;
                preview.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
                setResult(RESULT_OK, new Intent().putExtra("text", nearest.getRawValue())
                    .putExtra("format", formatName(nearest.getFormat())));
                finish();
            }
        }).addOnFailureListener(error -> {
            if (!isFinishing() && !isDestroyed()) fail("Não foi possível processar a imagem. Feche o leitor e tente novamente.");
        }).addOnCompleteListener(task -> { frame.close(); processing.set(false); });
    }

    private String formatName(int format) {
        switch (format) {
            case Barcode.FORMAT_CODE_128: return "CODE_128";
            case Barcode.FORMAT_CODE_39: return "CODE_39";
            case Barcode.FORMAT_CODE_93: return "CODE_93";
            case Barcode.FORMAT_EAN_13: return "EAN_13";
            case Barcode.FORMAT_EAN_8: return "EAN_8";
            case Barcode.FORMAT_UPC_A: return "UPC_A";
            case Barcode.FORMAT_UPC_E: return "UPC_E";
            case Barcode.FORMAT_ITF: return "ITF";
            case Barcode.FORMAT_CODABAR: return "CODABAR";
            default: return "Código de barras";
        }
    }

    private void fail(String message) {
        if (isFinishing()) return;
        setResult(RESULT_CANCELED, new Intent().putExtra("error", message));
        finish();
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (!isFinishing() && !isChangingConfigurations()) finish();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (analysis != null) analysis.clearAnalyzer();
        if (provider != null) provider.unbindAll();
        if (scanner != null) scanner.close();
        analyzer.shutdown();
        if (active.get() == this) active.clear();
        super.onDestroy();
    }
}
