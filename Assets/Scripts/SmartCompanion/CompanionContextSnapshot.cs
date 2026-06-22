using System;

namespace SmartCompanion
{
    [Serializable]
    public sealed class CompanionContextSnapshot
    {
        public int relationship = 50;
        public int trust = 50;
        public string mood = "neutral";
        public bool enemy_nearby = false;
        public float player_health = 1f;
        public float companion_health = 1f;
    }
}
