using System;
using System.Reflection;
using HarmonyLib;
using SandBox.Conversation.MissionLogics;
using SandBox.Missions.MissionLogics.Hideout;
using TaleWorlds.Core;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    // The White Walker attacks at once. It does not talk or offer a duel like other hideout leaders.
    internal static class SilentBossPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo talk = AccessTools.Method(typeof(MissionConversationLogic), nameof(MissionConversationLogic.StartConversation));
            if (talk == null)
            {
                SubModule.Log("silent boss patch target not found");
                return;
            }
            harmony.Patch(talk, prefix: new HarmonyMethod(typeof(SilentBossPatch), nameof(AttackInstead)));
        }

        private static bool AttackInstead(Agent agent)
        {
            if (agent?.Character?.StringId != WhiteWalkers.Leader)
                return true;
            try
            {
                HideoutMissionController.StartBossFightBattleMode();
                GiveBackControl(agent.Mission);
                return false;
            }
            catch (Exception e)
            {
                SubModule.Log("the last fight could not start by itself: " + e);
                return true;
            }
        }

        // The game moves the player's character by itself in the scene before the fight, and normally only stops once the talk is over.
        private static void GiveBackControl(Mission mission)
        {
            Agent player = mission.MainAgentServer ?? Agent.Main;
            if (player != null && player.IsActive())
                player.Controller = AgentControllerType.Player;
        }
    }
}
