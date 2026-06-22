package com.mehmet.pythonbridge;

import android.app.Activity;
import android.speech.tts.TextToSpeech;

import java.util.Locale;

public final class TextToSpeechBridge {
    private static TextToSpeech textToSpeech;
    private static boolean initialized;
    private static String pendingText;
    private static String pendingLanguageTag;

    private TextToSpeechBridge() {}

    public static void speak(final Activity activity, final String text, final String languageTag) {
        if (activity == null || text == null || text.trim().isEmpty()) {
            return;
        }

        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    String safeLanguage = defaultLanguage(languageTag);
                    if (textToSpeech != null && initialized) {
                        speakNow(text, safeLanguage);
                        return;
                    }

                    pendingText = text;
                    pendingLanguageTag = safeLanguage;

                    if (textToSpeech == null) {
                        textToSpeech = new TextToSpeech(
                                activity.getApplicationContext(),
                                new TextToSpeech.OnInitListener() {
                                    @Override
                                    public void onInit(int status) {
                                        try {
                                            initialized = status == TextToSpeech.SUCCESS;
                                            if (initialized && pendingText != null) {
                                                String queuedText = pendingText;
                                                String queuedLanguage = pendingLanguageTag;
                                                pendingText = null;
                                                pendingLanguageTag = null;
                                                speakNow(queuedText, queuedLanguage);
                                            } else if (!initialized) {
                                                clearPending();
                                            }
                                        } catch (Exception ignored) {
                                            clearPending();
                                        }
                                    }
                                }
                        );
                    }
                } catch (Exception ignored) {
                    clearPending();
                }
            }
        });
    }

    public static void shutdown() {
        TextToSpeech instance = textToSpeech;
        textToSpeech = null;
        initialized = false;
        clearPending();

        if (instance == null) {
            return;
        }

        try {
            instance.stop();
            instance.shutdown();
        } catch (Exception ignored) {
            // Cleanup must never crash Unity.
        }
    }

    private static void speakNow(String text, String languageTag) {
        TextToSpeech instance = textToSpeech;
        if (instance == null || !initialized) {
            return;
        }

        Locale locale = Locale.forLanguageTag(defaultLanguage(languageTag));
        instance.setLanguage(locale);
        instance.speak(text, TextToSpeech.QUEUE_FLUSH, null, "smart_companion_reply");
    }

    private static String defaultLanguage(String languageTag) {
        return languageTag == null || languageTag.trim().isEmpty() ? "en-US" : languageTag;
    }

    private static void clearPending() {
        pendingText = null;
        pendingLanguageTag = null;
    }
}
