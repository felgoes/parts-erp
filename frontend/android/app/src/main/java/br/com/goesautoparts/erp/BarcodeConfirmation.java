package br.com.goesautoparts.erp;

/** Two matching frames prevent a transient, unchecksummed stripe read becoming a result. */
final class BarcodeConfirmation {
    private String text;
    private int format;
    private long seenAt;

    boolean accept(String candidate, int candidateFormat, long now) {
        if (candidate == null || candidate.isEmpty()) return false;
        boolean confirmed = candidate.equals(text) && candidateFormat == format
            && now - seenAt >= 0 && now - seenAt <= 1500;
        text = candidate;
        format = candidateFormat;
        seenAt = now;
        return confirmed;
    }
}
