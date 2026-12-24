using System;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Lets a hired pair share one companion slot and passes everything else through.
    internal class CompanionLimitModel : ClanTierModel
    {
        public override int GetCompanionLimit(Clan clan)
        {
            return BaseModel.GetCompanionLimit(clan) + CountPairs(clan);
        }

        private static int CountPairs(Clan clan)
        {
            if (clan == null || clan != Clan.PlayerClan)
                return 0;

            int partnersPresent = 0;
            foreach (Hero hero in clan.Companions)
            {
                string partnerId = CompanionLoadouts.Find(hero)?.PartnerId;
                if (!string.IsNullOrEmpty(partnerId) && clan.Companions.Exists(h => h.Template?.StringId == partnerId))
                    partnersPresent++;
            }
            return partnersPresent / 2;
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
        public override int GetRequiredRenownForTier(int tier) => BaseModel.GetRequiredRenownForTier(tier);
        public override int GetPartyLimitForTier(Clan clan, int clanTierToCheck) => BaseModel.GetPartyLimitForTier(clan, clanTierToCheck);

        public override ValueTuple<ExplainedNumber, bool> HasUpcomingTier(Clan clan, out TextObject extraExplanation, bool includeDescriptions = false)
        {
            return BaseModel.HasUpcomingTier(clan, out extraExplanation, includeDescriptions);
        }
    }
}
