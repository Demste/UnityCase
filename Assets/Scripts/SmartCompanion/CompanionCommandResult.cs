using System;

namespace SmartCompanion
{
    [Serializable]
    public sealed class CompanionCommandResult
    {
        public string intent;
        public float confidence;
        public string decision;
        public string reason;
        public string target;
        public string reply;
        public string unity_action;
        public string detected_tone;
        public int emotion_delta;
    }
}
