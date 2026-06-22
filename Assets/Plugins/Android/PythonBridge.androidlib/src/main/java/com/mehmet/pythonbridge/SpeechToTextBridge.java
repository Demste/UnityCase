package com.mehmet.pythonbridge;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;

import java.util.ArrayList;

public final class SpeechToTextBridge {
    private static final int RECORD_AUDIO_REQUEST_CODE = 9321;
    private static SpeechRecognizer speechRecognizer;

    private SpeechToTextBridge() {}

    public static void startListening(
            final Activity activity,
            final String unityGameObjectName,
            final String resultMethodName,
            final String errorMethodName,
            final String languageTag
    ) {
        if (activity == null) {
            sendError(unityGameObjectName, errorMethodName, "speech_error_activity_unavailable");
            return;
        }

        try {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M
                                && activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                                != PackageManager.PERMISSION_GRANTED) {
                            activity.requestPermissions(
                                    new String[]{Manifest.permission.RECORD_AUDIO},
                                    RECORD_AUDIO_REQUEST_CODE
                            );
                            sendError(
                                    unityGameObjectName,
                                    errorMethodName,
                                    "microphone_permission_requested"
                            );
                            return;
                        }

                        destroyRecognizer();

                        if (!SpeechRecognizer.isRecognitionAvailable(activity)) {
                            sendError(unityGameObjectName, errorMethodName, "speech_error_unavailable");
                            return;
                        }

                        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(activity);
                        speechRecognizer.setRecognitionListener(new RecognitionListener() {
                            @Override
                            public void onReadyForSpeech(Bundle params) {}

                            @Override
                            public void onBeginningOfSpeech() {}

                            @Override
                            public void onRmsChanged(float rmsdB) {}

                            @Override
                            public void onBufferReceived(byte[] buffer) {}

                            @Override
                            public void onEndOfSpeech() {}

                            @Override
                            public void onError(int errorCode) {
                                sendError(
                                        unityGameObjectName,
                                        errorMethodName,
                                        "speech_error_" + errorCode
                                );
                                destroyRecognizer();
                            }

                            @Override
                            public void onResults(Bundle results) {
                                ArrayList<String> matches = results == null
                                        ? null
                                        : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);

                                if (matches != null && !matches.isEmpty()
                                        && matches.get(0) != null && !matches.get(0).trim().isEmpty()) {
                                    sendUnityMessage(
                                            safeCallbackValue(unityGameObjectName),
                                            safeCallbackValue(resultMethodName),
                                            matches.get(0)
                                    );
                                } else {
                                    sendError(
                                            unityGameObjectName,
                                            errorMethodName,
                                            "speech_error_empty_result"
                                    );
                                }
                                destroyRecognizer();
                            }

                            @Override
                            public void onPartialResults(Bundle partialResults) {}

                            @Override
                            public void onEvent(int eventType, Bundle params) {}
                        });

                        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                        intent.putExtra(
                                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
                        );
                        intent.putExtra(
                                RecognizerIntent.EXTRA_LANGUAGE,
                                defaultLanguage(languageTag)
                        );
                        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
                        speechRecognizer.startListening(intent);
                    } catch (Exception e) {
                        destroyRecognizer();
                        sendError(
                                unityGameObjectName,
                                errorMethodName,
                                "speech_error_exception_" + safeMessage(e)
                        );
                    }
                }
            });
        } catch (Exception e) {
            sendError(
                    unityGameObjectName,
                    errorMethodName,
                    "speech_error_exception_" + safeMessage(e)
            );
        }
    }

    public static void stopListening() {
        destroyRecognizer();
    }

    private static void destroyRecognizer() {
        if (speechRecognizer == null) {
            return;
        }

        try {
            speechRecognizer.cancel();
            speechRecognizer.destroy();
        } catch (Exception ignored) {
            // Cleanup must never crash Unity.
        } finally {
            speechRecognizer = null;
        }
    }

    private static void sendError(String gameObjectName, String methodName, String error) {
        sendUnityMessage(
                gameObjectName,
                methodName,
                error == null ? "speech_error_unknown" : error
        );
    }

    private static String defaultLanguage(String languageTag) {
        return languageTag == null || languageTag.trim().isEmpty() ? "en-US" : languageTag;
    }

    private static String safeCallbackValue(String value) {
        return value == null ? "" : value;
    }

    private static String safeMessage(Exception exception) {
        String message = exception.getMessage();
        if (message == null || message.trim().isEmpty()) {
            return exception.getClass().getSimpleName();
        }
        return message.replace('\n', ' ').replace('\r', ' ');
    }
    private static void sendUnityMessage(String gameObjectName, String methodName, String message) {
        try {
            Class<?> unityPlayerClass = Class.forName("com.unity3d.player.UnityPlayer");
            java.lang.reflect.Method unitySendMessage = unityPlayerClass.getMethod(
                    "UnitySendMessage",
                    String.class,
                    String.class,
                    String.class
            );

            unitySendMessage.invoke(
                    null,
                    safeCallbackValue(gameObjectName),
                    safeCallbackValue(methodName),
                    message == null ? "" : message
            );
        } catch (Exception ignored) {
            // If Unity callback fails, there is no safer callback channel here.
        }
    }
}
