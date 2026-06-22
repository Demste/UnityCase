package com.mehmet.pythonbridge;

import android.content.Context;

import com.chaquo.python.android.AndroidPlatform;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;

public final class PythonBridge {
    private PythonBridge() {}

    public static String analyzeCommand(Context context, String text) {
        return analyzeCommand(context, text, "");
    }

    public static String analyzeCommand(Context context, String text, String contextJson) {
        try {
            if (!Python.isStarted()) {
                Python.start(new AndroidPlatform(context.getApplicationContext()));
            }

            Python py = Python.getInstance();
            PyObject module = py.getModule("command_parser");
            PyObject result = module.callAttr(
                    "parse_command",
                    text == null ? "" : text,
                    contextJson == null ? "" : contextJson
            );

            return result.toString();
        } catch (Exception e) {
            return "{"
                    + "\"intent\":\"error\","
                    + "\"confidence\":0.0,"
                    + "\"decision\":\"error\","
                    + "\"reason\":\"python_bridge_error\","
                    + "\"target\":\"\","
                    + "\"reply\":\"Python bridge error: " + escape(e.getMessage()) + "\","
                    + "\"unity_action\":\"None\","
                    + "\"detected_tone\":\"neutral\","
                    + "\"emotion_delta\":0"
                    + "}";
        }
    }

    private static String escape(String value) {
        if (value == null) {
            return "";
        }

        return value
                .replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\n", " ")
                .replace("\r", " ");
    }
}
