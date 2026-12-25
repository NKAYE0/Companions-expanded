using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.CampaignBehaviors;

namespace CompanionsExpanded
{
    // The base game only checks for one free companion slot. This asks for two when a pair is being hired.
    internal static class PairHirePatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo target = AccessTools.Method(typeof(LordConversationsCampaignBehavior), "too_many_companions");
            if (target == null)
            {
                SubModule.Log("pair hire patch target not found");
                return;
            }
            harmony.Patch(target, postfix: new HarmonyMethod(typeof(PairHirePatch), nameof(Postfix)));
        }

        private static void Postfix(ref bool __result)
        {
            Hero hero = Hero.OneToOneConversationHero;
            if (__result || hero == null || CompanionLoadouts.FindHireablePartner(hero) == null)
                return;
            __result = Clan.PlayerClan.Companions.Count + 2 > Clan.PlayerClan.CompanionLimit;
        }
    }
}
