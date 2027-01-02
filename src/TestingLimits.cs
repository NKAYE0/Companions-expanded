using System;
using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.Naval;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Makes room for every companion while testing. It only works in cheat mode.
    internal static class TestingLimits
    {
        public const int Companions = 99;
        public const int ExtraTroops = 100;

        private const string SettingFile = "companions_expanded_testing.txt";
        private const string On = "on";

        private static bool _isOn;

        private static PlatformFilePath SettingPath => new PlatformFilePath(EngineFilePaths.ConfigsPath, SettingFile);

        public static bool IsOn => _isOn;

        public static bool IsActive => _isOn && Game.Current != null && Game.Current.CheatMode;

        // Remembers the choice between games.
        public static void Load()
        {
            _isOn = false;
            try
            {
                _isOn = FileHelper.FileExists(SettingPath) && FileHelper.GetFileContentString(SettingPath)?.Trim() == On;
            }
            catch (Exception e)
            {
                SubModule.Log("could not read the testing setting: " + e);
            }
        }

        public static bool Set(bool on)
        {
            if (FileHelper.SaveFileString(SettingPath, on ? On : "off") != SaveResult.Success)
                return false;
            _isOn = on;
            // Makes the game work out the party size again.
            MobileParty.MainParty?.MemberRoster.UpdateVersion();
            return true;
        }
    }

    // Raises the player's companion limit while testing and leaves the rest unchanged.
    internal class TestingClanModel : ClanTierModel
    {
        public override int GetCompanionLimit(Clan clan)
        {
            int limit = BaseModel.GetCompanionLimit(clan);
            return TestingLimits.IsActive && clan == Clan.PlayerClan ? Math.Max(limit, TestingLimits.Companions) : limit;
        }

        public override int MinClanTier => BaseModel.MinClanTier;

        public override int MaxClanTier => BaseModel.MaxClanTier;

        public override int MercenaryEligibleTier => BaseModel.MercenaryEligibleTier;

        public override int VassalEligibleTier => BaseModel.VassalEligibleTier;

        public override int BannerEligibleTier => BaseModel.BannerEligibleTier;

        public override int RebelClanStartingTier => BaseModel.RebelClanStartingTier;

        public override int CompanionToLordClanStartingTier => BaseModel.CompanionToLordClanStartingTier;

        public override int CalculateInitialRenown(Clan clan) => BaseModel.CalculateInitialRenown(clan);

        public override int CalculateInitialInfluence(Clan clan) => BaseModel.CalculateInitialInfluence(clan);

        public override int CalculateTier(Clan clan) => BaseModel.CalculateTier(clan);

        public override (ExplainedNumber, bool) HasUpcomingTier(Clan clan, out TextObject extraExplanation, bool includeDescriptions = false) =>
            BaseModel.HasUpcomingTier(clan, out extraExplanation, includeDescriptions);

        public override int GetRequiredRenownForTier(int tier) => BaseModel.GetRequiredRenownForTier(tier);

        public override int GetPartyLimitForTier(Clan clan, int clanTierToCheck) => BaseModel.GetPartyLimitForTier(clan, clanTierToCheck);
    }

    // Gives the player's party room for them while testing and leaves the rest unchanged.
    internal class TestingPartyModel : PartySizeLimitModel
    {
        public override ExplainedNumber GetPartyMemberSizeLimit(PartyBase party, bool isCurrentlyAtSea, bool includeDescriptions = false)
        {
            ExplainedNumber limit = BaseModel.GetPartyMemberSizeLimit(party, isCurrentlyAtSea, includeDescriptions);
            if (TestingLimits.IsActive && party != null && party == PartyBase.MainParty)
                limit.Add(TestingLimits.ExtraTroops, new TextObject("{=ce_tool_limit_reason}Companion testing"));
            int room = StormClan.FindExtraRoom(party);
            if (room > 0)
                limit.Add(room, StormClan.Name);
            return limit;
        }

        public override int MinimumNumberOfVillagersAtVillagerParty => BaseModel.MinimumNumberOfVillagersAtVillagerParty;

        public override ExplainedNumber GetPartyPrisonerSizeLimit(PartyBase party, bool includeDescriptions = false) => BaseModel.GetPartyPrisonerSizeLimit(party, includeDescriptions);

        public override ExplainedNumber CalculateGarrisonPartySizeLimit(Settlement settlement, bool includeDescriptions = false) => BaseModel.CalculateGarrisonPartySizeLimit(settlement, includeDescriptions);

        public override int GetClanTierPartySizeEffectForHero(Hero hero) => BaseModel.GetClanTierPartySizeEffectForHero(hero);

        public override int GetNextClanTierPartySizeEffectChangeForHero(Hero hero) => BaseModel.GetNextClanTierPartySizeEffectChangeForHero(hero);

        public override int GetAssumedPartySizeForLordParty(Hero leaderHero, IFaction partyMapFaction, Clan actualClan) => BaseModel.GetAssumedPartySizeForLordParty(leaderHero, partyMapFaction, actualClan);

        public override int GetIdealVillagerPartySize(Village village) => BaseModel.GetIdealVillagerPartySize(village);

        public override TroopRoster FindAppropriateInitialRosterForMobileParty(MobileParty party, PartyTemplateObject partyTemplate) => BaseModel.FindAppropriateInitialRosterForMobileParty(party, partyTemplate);

        public override List<Ship> FindAppropriateInitialShipsForMobileParty(MobileParty party, PartyTemplateObject partyTemplate) => BaseModel.FindAppropriateInitialShipsForMobileParty(party, partyTemplate);
    }
}
