using System;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Conversation;
using TaleWorlds.CampaignSystem.GameComponents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.CampaignSystem.ViewModelCollection;
using TaleWorlds.Core;
using TaleWorlds.Core.ViewModelCollection.Information;

namespace CompanionsExpanded
{
    // Shows a quest camp's own people on the map, in place of the bandits who used to live there.
    internal static class CampTooltipPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo tooltip = AccessTools.Method(typeof(TooltipRefresherCollection), nameof(TooltipRefresherCollection.RefreshSettlementTooltip));
            if (tooltip == null)
                SubModule.Log("camp tooltip patch target not found");
            else
                harmony.Patch(tooltip, postfix: new HarmonyMethod(typeof(CampTooltipPatch), nameof(ShowPeople)));
        }

        private static void ShowPeople(PropertyBasedTooltipVM propertyBasedTooltipVM, object[] args)
        {
            try
            {
                Settlement camp = args?.FirstOrDefault() as Settlement;
                CampHunt hunt = camp == null || !camp.IsHideout ? null : CampHunt.All.FirstOrDefault(h => h.Crew.HasOwnPeople && h.Quest?.Camp == camp);
                if (hunt == null)
                    return;
                string people = QuestText.Find(hunt.Crew.PeopleText, "people").ToString();
                Replace(propertyBasedTooltipVM, "str_clan", people);
                Replace(propertyBasedTooltipVM, "str_faction", people);
                Replace(propertyBasedTooltipVM, "str_culture", QuestText.Find(hunt.Crew.PeopleText, "culture").ToString());
            }
            catch (Exception e)
            {
                SubModule.Log("could not describe the quest camp: " + e);
            }
        }

        public static void Replace(PropertyBasedTooltipVM tooltip, string label, string value)
        {
            string name = GameTexts.FindText(label).ToString();
            TooltipProperty row = tooltip.TooltipPropertyList.FirstOrDefault(p => p.DefinitionLabel == name);
            if (row != null)
                row.ValueLabel = value;
        }
    }

    // Shows who a quest's army belongs to on the map, in place of the outlaws it counts as.
    internal static class PartyTooltipPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo tooltip = AccessTools.Method(typeof(TooltipRefresherCollection), nameof(TooltipRefresherCollection.RefreshMobilePartyTooltip));
            if (tooltip == null)
                SubModule.Log("party tooltip patch target not found");
            else
                harmony.Patch(tooltip, postfix: new HarmonyMethod(typeof(PartyTooltipPatch), nameof(ShowPeople)));
        }

        private static void ShowPeople(PropertyBasedTooltipVM propertyBasedTooltipVM, object[] args)
        {
            try
            {
                QuestArmy army = QuestArmy.FindOwnPeople(args?.FirstOrDefault() as MobileParty);
                if (army == null)
                    return;
                string people = QuestText.Find(army.PeopleText, "people").ToString();
                CampTooltipPatch.Replace(propertyBasedTooltipVM, "str_clan", people);
                CampTooltipPatch.Replace(propertyBasedTooltipVM, "str_faction", people);
            }
            catch (Exception e)
            {
                SubModule.Log("could not describe the quest army: " + e);
            }
        }
    }

    // The leaders of quest camps and of some quest armies are never taken prisoner. Their men can be.
    internal static class LeaderPrisonerPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo capture = AccessTools.Method(typeof(DefaultBattleRewardModel), nameof(DefaultBattleRewardModel.CanTroopBeTakenPrisoner));
            if (capture == null)
                SubModule.Log("leader prisoner patch target not found");
            else
                harmony.Patch(capture, postfix: new HarmonyMethod(typeof(LeaderPrisonerPatch), nameof(LetGo)));
        }

        private static void LetGo(CharacterObject troop, ref bool __result)
        {
            if (__result && troop != null && (QuestArmy.IsNeverPrisoner(troop.StringId) || CampHunt.All.Any(h => h.Crew.IsNeverPrisoner(troop.StringId))))
                __result = false;
        }
    }

    // Bjarka always stands in the snow, whatever the weather on the map.
    internal static class SnowyTalkPatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo create = AccessTools.Method(AccessTools.TypeByName("SandBox.View.Map.MapConversationTableauData"), "CreateFrom");
            if (create == null)
                SubModule.Log("snowy talk patch target not found");
            else
                harmony.Patch(create, prefix: new HarmonyMethod(typeof(SnowyTalkPatch), nameof(AddSnow)));
        }

        private static void AddSnow(ConversationCharacterData conversationPartnerData, ref bool isCurrentTerrainUnderSnow, ref Settlement settlement)
        {
            if (conversationPartnerData.Character?.StringId != FlokmarQuestBehavior.Seeress)
                return;
            isCurrentTerrainUnderSnow = true;
            // The game would show the town itself otherwise.
            settlement = null;
        }
    }
}
