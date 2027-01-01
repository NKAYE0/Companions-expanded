using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Party.PartyComponents;

namespace CompanionsExpanded
{
    // Shows a loaded mule behind the quests' caravans on the map, like the base game's caravans.
    internal static class PackMulePatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo animals = AccessTools.Method(typeof(PartyComponent), "GetMountAndHarnessVisualIdsForPartyIcon");
            if (animals == null)
                SubModule.Log("pack mule patch target not found");
            else
                harmony.Patch(animals, postfix: new HarmonyMethod(typeof(PackMulePatch), nameof(AddMule)));
        }

        private static void AddMule(PartyBase party, ref string mountStringId, ref string harnessStringId)
        {
            if (!QuestArmy.HasMules(party?.MobileParty))
                return;
            mountStringId = "mule";
            harnessStringId = "mule_load_c";
        }
    }
}
