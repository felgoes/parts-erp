package br.com.goesautoparts.erp;

import org.junit.Test;
import static org.junit.Assert.*;

public class BarcodeConfirmationTest {
    @Test public void requiresTwoMatchingFramesAndKeepsLeadingZeros() {
        BarcodeConfirmation state = new BarcodeConfirmation();
        assertFalse(state.accept("001234FULL", 1, 100));
        assertTrue(state.accept("001234FULL", 1, 200));
    }
    @Test public void rejectsTransientDifferentReadingOrFormat() {
        BarcodeConfirmation state = new BarcodeConfirmation();
        assertFalse(state.accept("001234FULL", 1, 100));
        assertFalse(state.accept("1234FULL", 1, 200));
        assertFalse(state.accept("1234FULL", 2, 300));
        assertTrue(state.accept("1234FULL", 2, 400));
    }
    @Test public void doesNotConfirmAnOldFrameOrEmptyValue() {
        BarcodeConfirmation state = new BarcodeConfirmation();
        assertFalse(state.accept(null, 1, 0));
        assertFalse(state.accept("", 1, 0));
        assertFalse(state.accept("000123", 1, 100));
        assertFalse(state.accept("000123", 1, 1700));
        assertTrue(state.accept("000123", 1, 1800));
    }
}
