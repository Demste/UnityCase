using UnityEngine;

namespace SmartCompanion
{
    public sealed class CompanionBrain : MonoBehaviour
    {
        [Header("References")]
        [SerializeField] private Transform player;
        [SerializeField] private CompanionContextProvider contextProvider;

        [Header("Follow Settings")]
        [SerializeField] private float moveSpeed = 3f;
        [SerializeField] private float stopDistance = 1.6f;
        [SerializeField] private float rotationSpeed = 8f;

        private CompanionAction _currentAction = CompanionAction.None;
        private Vector3 _waitPosition;

        public void ApplyCommand(CompanionCommandResult result)
        {
            if (result == null)
            {
                return;
            }

            if (contextProvider != null && result.emotion_delta != 0)
            {
                contextProvider.ApplyEmotionDelta(result.emotion_delta);
            }

            if (result.decision != "accepted")
            {
                Debug.Log($"[SmartCompanion] Command not accepted. Intent={result.intent}, Reason={result.reason}, Reply={result.reply}");
                return;
            }

            CompanionAction action = CompanionActionMapper.FromUnityAction(result.unity_action);

            switch (action)
            {
                case CompanionAction.FollowPlayer:
                    _currentAction = CompanionAction.FollowPlayer;
                    break;

                case CompanionAction.WaitHere:
                    _currentAction = CompanionAction.WaitHere;
                    _waitPosition = transform.position;
                    break;

                case CompanionAction.Stop:
                    _currentAction = CompanionAction.Stop;
                    break;

                case CompanionAction.AttackEnemy:
                    Debug.Log("[SmartCompanion] AttackEnemy action requested. Hook this into your combat system.");
                    break;

                case CompanionAction.CastFire:
                    Debug.Log("[SmartCompanion] CastFire action requested. Hook this into your element/combat system.");
                    break;

                case CompanionAction.CastWater:
                    Debug.Log("[SmartCompanion] CastWater action requested. Hook this into your element/combat system.");
                    break;

                case CompanionAction.OpenDoor:
                    Debug.Log("[SmartCompanion] OpenDoor action requested. Hook this into your interactable system.");
                    break;

                case CompanionAction.ComfortPlayer:
                    Debug.Log("[SmartCompanion] ComfortPlayer action requested. Hook this into your dialogue/emote system.");
                    break;
            }
        }

        private void Update()
        {
            if (_currentAction == CompanionAction.FollowPlayer)
            {
                TickFollowPlayer();
            }
        }

        private void TickFollowPlayer()
        {
            if (player == null)
            {
                return;
            }

            Vector3 toPlayer = player.position - transform.position;
            toPlayer.y = 0f;

            float distance = toPlayer.magnitude;
            if (distance <= stopDistance)
            {
                return;
            }

            Vector3 direction = toPlayer.normalized;
            transform.position += direction * moveSpeed * Time.deltaTime;

            if (direction.sqrMagnitude > 0.001f)
            {
                Quaternion targetRotation = Quaternion.LookRotation(direction);
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRotation, rotationSpeed * Time.deltaTime);
            }
        }
    }
}
