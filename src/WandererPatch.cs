using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.CampaignBehaviors;

namespace CompanionsExpanded
{
    // The base game counts and randomly removes unhired wanderers. This keeps this mod's companions out of that list.
    internal static class WandererPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo target = AccessTools.Method(typeof(CompanionsCampaignBehavior), "AddToAliveCompanions");
            if (target == null)
            {
                SubModule.Log("wanderer patch target not found");
                return;
            }
            harmony.Patch(target, prefix: new HarmonyMethod(typeof(WandererPatch), nameof(Prefix)));
        }

        // Returning false skips the base game method.
        private static bool Prefix(Hero __0)
        {
            return CompanionLoadouts.Find(__0) == null;
        }
    }
}
