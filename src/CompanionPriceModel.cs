using System;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.CharacterDevelopment;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;

namespace CompanionsExpanded
{
    // Gives this mod's companions a fixed price and leaves everyone else unchanged.
    internal class CompanionPriceModel : CompanionHiringPriceCalculationModel
    {
        public override int GetCompanionHiringPrice(Hero companion)
        {
            CompanionLoadout loadout = CompanionLoadouts.Find(companion);
            if (loadout == null)
                return BaseModel.GetCompanionHiringPrice(companion);

            float basePrice = loadout.Price;
            // Half price when the partner is no longer available.
            if (!string.IsNullOrEmpty(loadout.PartnerId) && CompanionLoadouts.FindHireablePartner(companion) == null)
                basePrice *= 0.5f;

            // Same perk discounts as the base game.
            ExplainedNumber price = new ExplainedNumber(basePrice);
            if (Hero.MainHero.IsPartyLeader && Hero.MainHero.GetPerkValue(DefaultPerks.Steward.PaidInPromise))
                price.AddFactor(DefaultPerks.Steward.PaidInPromise.PrimaryBonus);
            if (Hero.MainHero.PartyBelongedTo != null)
                PerkHelper.AddPerkBonusForParty(DefaultPerks.Trade.GreatInvestor, Hero.MainHero.PartyBelongedTo, false, ref price);
            return Math.Max(0, (int)price.ResultNumber);
        }
    }
}
