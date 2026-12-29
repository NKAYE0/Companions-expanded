using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // Allows a bigger crew in a quest camp. Every other hideout keeps its usual numbers.
    internal class CampCrewModel : BanditDensityModel
    {
        private static CampCrew Crew => CampQuestBehavior.CurrentHunt?.Crew;

        public override int NumberOfMaximumTroopCountForFirstFightInHideout => Crew?.FirstWave ?? BaseModel.NumberOfMaximumTroopCountForFirstFightInHideout;

        public override int NumberOfMaximumTroopCountForBossFightInHideout => Crew?.LastWave ?? BaseModel.NumberOfMaximumTroopCountForBossFightInHideout;

        // A little over the exact share, because the game rounds down.
        public override float SpawnPercentageForFirstFightInHideoutMission =>
            Crew == null ? BaseModel.SpawnPercentageForFirstFightInHideoutMission : (Crew.FirstWave + 0.5f) / (Crew.FirstWave + Crew.LastWave);

        public override int NumberOfMinimumBanditPartiesInAHideoutToInfestIt => BaseModel.NumberOfMinimumBanditPartiesInAHideoutToInfestIt;

        public override int NumberOfMaximumBanditPartiesInEachHideout => BaseModel.NumberOfMaximumBanditPartiesInEachHideout;

        public override int NumberOfMaximumBanditPartiesAroundEachHideout => BaseModel.NumberOfMaximumBanditPartiesAroundEachHideout;

        public override int NumberOfMaximumHideoutsAtEachBanditFaction => BaseModel.NumberOfMaximumHideoutsAtEachBanditFaction;

        public override int NumberOfInitialHideoutsAtEachBanditFaction => BaseModel.NumberOfInitialHideoutsAtEachBanditFaction;

        public override int NumberOfMinimumBanditTroopsInHideoutMission => BaseModel.NumberOfMinimumBanditTroopsInHideoutMission;

        public override int GetMaxSupportedNumberOfLootersForClan(Clan clan) => BaseModel.GetMaxSupportedNumberOfLootersForClan(clan);

        public override int GetMinimumTroopCountForHideoutMission(MobileParty party, bool isAssault) => BaseModel.GetMinimumTroopCountForHideoutMission(party, isAssault);

        public override int GetMaximumTroopCountForHideoutMission(MobileParty party, bool isAssault) => BaseModel.GetMaximumTroopCountForHideoutMission(party, isAssault);

        public override bool IsPositionInsideNavalSafeZone(CampaignVec2 position) => BaseModel.IsPositionInsideNavalSafeZone(position);
    }

    // Opens our own menu at a quest camp in place of the usual hideout menu.
    internal class CampMenuModel : EncounterGameMenuModel
    {
        private const string HideoutMenu = "hideout_place";

        public override string GetEncounterMenu(PartyBase attackerParty, PartyBase defenderParty, out bool startBattle, out bool joinBattle)
        {
            string menu = BaseModel.GetEncounterMenu(attackerParty, defenderParty, out startBattle, out joinBattle);
            Settlement place = defenderParty != null && defenderParty.IsSettlement ? defenderParty.Settlement : null;
            return menu == HideoutMenu && CampQuestBehavior.FindHunt(place) != null ? CampQuestBehavior.CampMenu : menu;
        }

        public override string GetGenericStateMenu()
        {
            string menu = BaseModel.GetGenericStateMenu();
            return menu == HideoutMenu && CampQuestBehavior.CurrentHunt != null ? CampQuestBehavior.CampMenu : menu;
        }

        public override string GetRaidCompleteMenu() => BaseModel.GetRaidCompleteMenu();

        public override string GetNewPartyJoinMenu(MobileParty newParty) => BaseModel.GetNewPartyJoinMenu(newParty);

        public override bool IsPlunderMenu(string menuId) => BaseModel.IsPlunderMenu(menuId);
    }
}
