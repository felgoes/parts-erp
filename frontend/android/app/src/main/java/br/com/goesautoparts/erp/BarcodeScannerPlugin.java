package br.com.goesautoparts.erp;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import androidx.activity.result.ActivityResult;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

@CapacitorPlugin(name = "BarcodeScanner", permissions = {
    @Permission(alias = "camera", strings = { Manifest.permission.CAMERA })
})
public class BarcodeScannerPlugin extends Plugin {
    private volatile boolean scanning;
    private volatile boolean cancelled;

    @PluginMethod
    public void scan(PluginCall call) {
        if (scanning) {
            call.reject("Uma leitura já está em andamento.", "SCAN_BUSY");
            return;
        }
        scanning = true;
        cancelled = false;
        if (getPermissionState("camera") != PermissionState.GRANTED) {
            requestPermissionForAlias("camera", call, "cameraPermission");
        } else {
            launch(call);
        }
    }

    @PermissionCallback
    private void cameraPermission(PluginCall call) {
        if (call == null) { scanning = false; return; }
        if (cancelled) { resolveCancelled(call); return; }
        if (getPermissionState("camera") == PermissionState.GRANTED) launch(call);
        else {
            scanning = false;
            call.reject("Autorize a câmera nas permissões do aplicativo para ler a etiqueta.", "CAMERA_DENIED");
        }
    }

    private void launch(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            if (cancelled) { resolveCancelled(call); return; }
            try {
                startActivityForResult(call, new Intent(getContext(), BarcodeScanActivity.class), "scanned");
            } catch (Exception error) {
                scanning = false;
                call.reject("Não foi possível iniciar o leitor no aplicativo.", "CAMERA_UNAVAILABLE");
            }
        });
    }

    @ActivityCallback
    private void scanned(PluginCall call, ActivityResult result) {
        scanning = false;
        if (call == null) return;
        if (cancelled) { resolveCancelled(call); return; }
        Intent data = result.getData();
        if (data != null && data.hasExtra("error")) {
            call.reject(data.getStringExtra("error"), "CAMERA_UNAVAILABLE");
            return;
        }
        JSObject response = new JSObject();
        if (result.getResultCode() == Activity.RESULT_OK && data != null) {
            response.put("text", data.getStringExtra("text"));
            response.put("format", data.getStringExtra("format"));
        } else response.put("cancelled", true);
        call.resolve(response);
    }

    private void resolveCancelled(PluginCall call) {
        scanning = false;
        JSObject response = new JSObject();
        response.put("cancelled", true);
        call.resolve(response);
    }

    @PluginMethod
    public void cancel(PluginCall call) {
        cancelled = true;
        BarcodeScanActivity.cancelActive();
        call.resolve();
    }

    @Override
    protected void handleOnDestroy() {
        cancelled = true;
        BarcodeScanActivity.cancelActive();
    }
}
