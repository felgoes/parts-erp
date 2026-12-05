package br.com.goesautoparts.erp;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.View;

/** A static horizontal guide, without a laser animation or manual camera controls. */
final class BarcodeViewfinder extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

    BarcodeViewfinder(Context context) { super(context); setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO); }

    @Override
    protected void onDraw(Canvas canvas) {
        float w = getWidth(), h = getHeight();
        RectF frame = new RectF(w * .12f, h * .25f, w * .88f, h * .75f);
        paint.setColor(0x88000000);
        paint.setStyle(Paint.Style.FILL);
        canvas.drawRect(0, 0, w, frame.top, paint);
        canvas.drawRect(0, frame.bottom, w, h, paint);
        canvas.drawRect(0, frame.top, frame.left, frame.bottom, paint);
        canvas.drawRect(frame.right, frame.top, w, frame.bottom, paint);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(3 * getResources().getDisplayMetrics().density);
        paint.setColor(0xff9be25b);
        float c = 22 * getResources().getDisplayMetrics().density;
        canvas.drawLine(frame.left, frame.top + c, frame.left, frame.top, paint);
        canvas.drawLine(frame.left, frame.top, frame.left + c, frame.top, paint);
        canvas.drawLine(frame.right - c, frame.top, frame.right, frame.top, paint);
        canvas.drawLine(frame.right, frame.top, frame.right, frame.top + c, paint);
        canvas.drawLine(frame.left, frame.bottom - c, frame.left, frame.bottom, paint);
        canvas.drawLine(frame.left, frame.bottom, frame.left + c, frame.bottom, paint);
        canvas.drawLine(frame.right - c, frame.bottom, frame.right, frame.bottom, paint);
        canvas.drawLine(frame.right, frame.bottom, frame.right, frame.bottom - c, paint);
    }
}
