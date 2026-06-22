using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SmartCompanion
{
    public sealed class CompanionCommandUI : MonoBehaviour
    {
        [Header("UI")]
        [SerializeField] private TMP_InputField commandInput;
        [SerializeField] private Button analyzeButton;
        [SerializeField] private Button voiceButton;
        [SerializeField] private TMP_Text replyText;
        [SerializeField] private TMP_Text debugJsonText;
        [SerializeField] private TMP_Text voiceStatusText;

        [Header("Voice")]
        [SerializeField] private bool speakReplies = true;
        [SerializeField] private string speechLanguage = "en-US";
        [SerializeField] private string ttsLanguage = "en-US";

        [Header("Companion")]
        [SerializeField] private CompanionBrain companionBrain;
        [SerializeField] private CompanionContextProvider contextProvider;

        private const string BridgeClassName = "com.mehmet.pythonbridge.PythonBridge";
        private const string SpeechBridgeClassName = "com.mehmet.pythonbridge.SpeechToTextBridge";
        private const string TtsBridgeClassName = "com.mehmet.pythonbridge.TextToSpeechBridge";

        private void Awake()
        {
            if (analyzeButton != null)
            {
                analyzeButton.onClick.AddListener(OnAnalyzeClicked);
            }

            if (voiceButton != null)
            {
                voiceButton.onClick.AddListener(OnVoiceClicked);
            }
        }

        private void OnDestroy()
        {
            if (analyzeButton != null)
            {
                analyzeButton.onClick.RemoveListener(OnAnalyzeClicked);
            }

            if (voiceButton != null)
            {
                voiceButton.onClick.RemoveListener(OnVoiceClicked);
            }

#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using (AndroidJavaClass speechBridge = new AndroidJavaClass(SpeechBridgeClassName))
                {
                    speechBridge.CallStatic("stopListening");
                }

                using (AndroidJavaClass ttsBridge = new AndroidJavaClass(TtsBridgeClassName))
                {
                    ttsBridge.CallStatic("shutdown");
                }
            }
            catch (AndroidJavaException e)
            {
                Debug.LogWarning("[SmartCompanion] Voice bridge cleanup failed: " + e.Message);
            }
#endif
        }

        private void OnAnalyzeClicked()
        {
            string command = commandInput != null ? commandInput.text : string.Empty;

            ProcessCommandText(command);
        }

        private void ProcessCommandText(string command)
        {
            if (string.IsNullOrWhiteSpace(command))
            {
                SetReply("Type a command first.");
                return;
            }

            string contextJson = contextProvider != null ? contextProvider.BuildContextJson() : string.Empty;

            Debug.Log("[SmartCompanion] Sending command to PythonBridge: " + command);
            Debug.Log("[SmartCompanion] Context JSON: " + contextJson);

            string json = AnalyzeCommand(command, contextJson);

            Debug.Log("[SmartCompanion] PythonBridge result: " + json);

            if (debugJsonText != null)
            {
                debugJsonText.text = json;
            }

            CompanionCommandResult result;
            try
            {
                result = JsonUtility.FromJson<CompanionCommandResult>(json);
            }
            catch
            {
                SetReply("JSON parse failed.");
                return;
            }

            if (result == null)
            {
                SetReply("Empty command result.");
                return;
            }

            SetReply(result.reply);

            if (companionBrain != null)
            {
                companionBrain.ApplyCommand(result);
            }

            if (speakReplies && !string.IsNullOrWhiteSpace(result.reply))
            {
                SpeakReply(result.reply);
            }
        }

        public void OnVoiceClicked()
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            SetVoiceStatus("Listening...");

            try
            {
                using (AndroidJavaClass unityPlayer = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (AndroidJavaObject activity = unityPlayer.GetStatic<AndroidJavaObject>("currentActivity"))
                using (AndroidJavaClass bridge = new AndroidJavaClass(SpeechBridgeClassName))
                {
                    // UnitySendMessage targets by GameObject name, so this object's name must be unique in the scene.
                    bridge.CallStatic(
                        "startListening",
                        activity,
                        gameObject.name,
                        "OnSpeechResult",
                        "OnSpeechError",
                        speechLanguage
                    );
                }
            }
            catch (AndroidJavaException e)
            {
                OnSpeechError("speech_bridge_error: " + e.Message);
            }
#else
            const string message = "Voice input runs only on Android device build.";
            SetVoiceStatus(message);
            SetReply(message);
#endif
        }

        public void OnSpeechResult(string recognizedText)
        {
            if (string.IsNullOrWhiteSpace(recognizedText))
            {
                OnSpeechError("speech_empty_result");
                return;
            }

            SetVoiceStatus("Heard: " + recognizedText);

            if (commandInput != null)
            {
                commandInput.text = recognizedText;
            }

            ProcessCommandText(recognizedText);
        }

        public void OnSpeechError(string error)
        {
            string message;
            if (error == "microphone_permission_requested")
            {
                message = "Microphone permission requested. Grant it, then press the mic button again.";
            }
            else if (error == "microphone_permission_denied")
            {
                message = "Microphone permission is required for voice input.";
            }
            else
            {
                message = "Voice input error: " + (string.IsNullOrEmpty(error) ? "unknown" : error);
            }

            SetVoiceStatus(message);
            SetReply(message);
        }

        private void SpeakReply(string reply)
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using (AndroidJavaClass unityPlayer = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (AndroidJavaObject activity = unityPlayer.GetStatic<AndroidJavaObject>("currentActivity"))
                using (AndroidJavaClass bridge = new AndroidJavaClass(TtsBridgeClassName))
                {
                    bridge.CallStatic("speak", activity, reply, ttsLanguage);
                }
            }
            catch (AndroidJavaException e)
            {
                Debug.LogWarning("[SmartCompanion] Text-to-speech failed: " + e.Message);
            }
#endif
        }

        private string AnalyzeCommand(string command, string contextJson)
        {
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using (AndroidJavaClass unityPlayer = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (AndroidJavaObject activity = unityPlayer.GetStatic<AndroidJavaObject>("currentActivity"))
                using (AndroidJavaClass bridge = new AndroidJavaClass(BridgeClassName))
                {
                    return bridge.CallStatic<string>("analyzeCommand", activity, command, contextJson);
                }
            }
            catch (AndroidJavaException e)
            {
                return "{"
                    + "\"intent\":\"error\","
                    + "\"confidence\":0.0,"
                    + "\"decision\":\"error\","
                    + "\"reason\":\"android_bridge_error\","
                    + "\"target\":\"\","
                    + "\"reply\":\"Android bridge error: " + EscapeJson(e.Message) + "\","
                    + "\"unity_action\":\"None\","
                    + "\"detected_tone\":\"neutral\","
                    + "\"emotion_delta\":0"
                    + "}";
            }
#else
            return "{"
                + "\"intent\":\"error\","
                + "\"confidence\":0.0,"
                + "\"decision\":\"error\","
                + "\"reason\":\"not_android_runtime\","
                + "\"target\":\"\","
                + "\"reply\":\"Python bridge runs only on Android device build. Editor fallback is disabled.\","
                + "\"unity_action\":\"None\","
                + "\"detected_tone\":\"neutral\","
                + "\"emotion_delta\":0"
                + "}";
#endif
        }

        private void SetReply(string message)
        {
            if (replyText != null)
            {
                replyText.text = message;
            }
        }

        private void SetVoiceStatus(string message)
        {
            if (voiceStatusText != null)
            {
                voiceStatusText.text = message;
            }
        }

        private static string EscapeJson(string value)
        {
            if (string.IsNullOrEmpty(value))
            {
                return string.Empty;
            }

            return value
                .Replace("\\", "\\\\")
                .Replace("\"", "\\\"")
                .Replace("\n", " ")
                .Replace("\r", " ");
        }
    }
}
