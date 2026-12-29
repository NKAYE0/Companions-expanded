using System.Linq;
using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.CampaignBehaviors;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;

namespace CompanionsExpanded
{
    // Stops ordinary bandits from picking a hideout that is kept for a quest.
    internal static class HideoutReservePatch
    {
        public static void Apply(Harmony harmony)
        {
            foreach (string name in new[] { "SelectANonInfestedHideoutOfSameCultureByWeight", "SelectAHideoutByCheckingCultureAndInfestedState" })
            {
                MethodInfo target = AccessTools.Method(typeof(BanditSpawnCampaignBehavior), name);
                if (target == null || target.ReturnType != typeof(Hideout))
                    SubModule.Log("hideout patch target not found: " + name);
                else
                    harmony.Patch(target, postfix: new HarmonyMethod(typeof(HideoutReservePatch), nameof(Postfix)));
            }
        }

        // Offers another hideout of the same kind.
        private static void Postfix(ref Hideout __result)
        {
            Hideout picked = __result;
            if (picked == null || !CampQuestBehavior.IsReserved(picked.Settlement))
                return;
            __result = Hideout.All.Where(h => h != picked && h.Settlement.Culture == picked.Settlement.Culture && h.IsInfested == picked.IsInfested).ToList().GetRandomElement() ?? picked;
        }
    }
}
