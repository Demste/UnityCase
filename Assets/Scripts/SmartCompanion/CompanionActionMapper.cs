namespace SmartCompanion
{
    public enum CompanionAction
    {
        None,
        FollowPlayer,
        WaitHere,
        Stop,
        AttackEnemy,
        CastFire,
        CastWater,
        OpenDoor,
        ComfortPlayer
    }

    public static class CompanionActionMapper
    {
        public static CompanionAction FromUnityAction(string action)
        {
            return action switch
            {
                "FollowPlayer" => CompanionAction.FollowPlayer,
                "WaitHere" => CompanionAction.WaitHere,
                "Stop" => CompanionAction.Stop,
                "AttackEnemy" => CompanionAction.AttackEnemy,
                "CastFire" => CompanionAction.CastFire,
                "CastWater" => CompanionAction.CastWater,
                "OpenDoor" => CompanionAction.OpenDoor,
                "ComfortPlayer" => CompanionAction.ComfortPlayer,
                _ => CompanionAction.None
            };
        }
    }
}
