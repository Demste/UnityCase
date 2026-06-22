using UnityEngine;

namespace SmartCompanion
{
    public sealed class CompanionContextProvider : MonoBehaviour
    {
        [Header("Relationship")]
        [Range(0, 100)] [SerializeField] private int relationship = 50;
        [Range(0, 100)] [SerializeField] private int trust = 50;
        [SerializeField] private string mood = "neutral";

        [Header("World")]
        [SerializeField] private bool enemyNearby;
        [Range(0f, 1f)] [SerializeField] private float playerHealth = 1f;
        [Range(0f, 1f)] [SerializeField] private float companionHealth = 1f;

        public int Relationship => relationship;
        public int Trust => trust;
        public string Mood => mood;

        public string BuildContextJson()
        {
            var snapshot = new CompanionContextSnapshot
            {
                relationship = relationship,
                trust = trust,
                mood = mood,
                enemy_nearby = enemyNearby,
                player_health = playerHealth,
                companion_health = companionHealth
            };

            return JsonUtility.ToJson(snapshot);
        }

        public void ApplyEmotionDelta(int delta)
        {
            relationship = Mathf.Clamp(relationship + delta, 0, 100);
        }
    }
}
