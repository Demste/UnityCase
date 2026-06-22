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
        [SerializeField] private TMP_Text replyText;
        [SerializeField] private TMP_Text debugJsonText;

        [Header("Companion")]
        [SerializeField] private CompanionBrain companionBrain;
        [SerializeField] private CompanionContextProvider contextProvider;

        private const string BridgeClassName = "com.mehmet.pythonbridge.PythonBridge";

        private void Awake()
        {
            if (analyzeButton != null)
            {
                analyzeButton.onClick.AddListener(OnAnalyzeClicked);
            }
        }

        private void OnDestroy()
        {
            if (analyzeButton != null)
            {
                analyzeButton.onClick.RemoveListener(OnAnalyzeClicked);
            }
        }

        private void OnAnalyzeClicked()
        {
            string command = commandInput != null ? commandInput.text : string.Empty;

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