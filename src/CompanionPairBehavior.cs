using System;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Library;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Keeps paired companions together when they are hired, dismissed or made a lord.
    internal class CompanionPairBehavior : CampaignBehaviorBase
    {
        public override void RegisterEvents()
        {
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, KeepPairsTogether);
            CampaignEvents.NewCompanionAdded.AddNonSerializedListener(this, OnNewCompanionAdded);
            CampaignEvents.CompanionRemoved.AddNonSerializedListener(this, OnCompanionRemoved);
            CampaignEvents.HeroKilledEvent.AddNonSerializedListener(this, OnHeroKilled);
            CampaignEvents.OnClanCreatedEvent.AddNonSerializedListener(this, OnClanCreated);
        }

        public override void SyncData(IDataStore dataStore)
        {
        }

        // Moves an unhired partner back to the other's town if they were separated.
        private static void KeepPairsTogether()
        {
            foreach (CompanionLoadout loadout in CompanionLoadouts.All)
            {
                // Each pair is listed twice, so only one side is handled.
                if (string.IsNullOrEmpty(loadout.PartnerId) || string.CompareOrdinal(loadout.Id, loadout.PartnerId) > 0)
                    continue;

                Hero first = CompanionLoadouts.FindHero(loadout.Id);
                if (first == null || !CompanionLoadouts.IsHireable(first) || first.CurrentSettlement == null)
                    continue;

                Hero second = CompanionLoadouts.FindHireablePartner(first);
                if (second == null || second.CurrentSettlement == first.CurrentSettlement)
                    continue;

                if (second.CurrentSettlement != null)
                    LeaveSettlementAction.ApplyForCharacterOnly(second);
                EnterSettlementAction.ApplyForCharacterOnly(second, first.CurrentSettlement);
            }
        }

        // Brings the partner along when one of a pair is hired.
        private static void OnNewCompanionAdded(Hero hero)
        {
            if (hero.CompanionOf != Clan.PlayerClan)
                return;

            Hero partner = CompanionLoadouts.FindHireablePartner(hero) ?? CompanionSpawnBehavior.Current?.CreateWaitingPartner(hero);
            if (partner == null)
                return;

            AddCompanionAction.Apply(Clan.PlayerClan, partner);
            AddHeroToPartyAction.Apply(partner, MobileParty.MainParty);
        }

        // Dismissing one of a pair dismisses the other.
        private static void OnCompanionRemoved(Hero hero, RemoveCompanionAction.RemoveCompanionDetail detail)
        {
            if (detail == RemoveCompanionAction.RemoveCompanionDetail.Fire)
                DismissPartner(hero);
        }

        // A companion who walks out on the player takes the partner along. A real death does not.
        private static void OnHeroKilled(Hero victim, Hero killer, KillCharacterAction.KillCharacterActionDetail detail, bool showNotification)
        {
            if (detail == KillCharacterAction.KillCharacterActionDetail.Lost && victim.CompanionOf == Clan.PlayerClan)
                DismissPartner(victim);
        }

        // Follows the same two steps as the base game's own dismissal.
        internal static void DismissPartner(Hero hero)
        {
            Hero partner = CompanionLoadouts.FindPartnerInPlayerClan(hero);
            if (partner == null)
                return;

            try
            {
                ShowMessage(new TextObject("{=ce_pair_left}{PARTNER} leaves your service together with {HERO}."), hero, partner);
                RemoveCompanionAction.ApplyByFire(Clan.PlayerClan, partner);
                KillCharacterAction.ApplyByRemove(partner, false, true);
            }
            catch (Exception e)
            {
                SubModule.Log("could not dismiss partner: " + e);
            }
        }

        // When one of a pair is made a lord, the other joins the new clan.
        private static void OnClanCreated(Clan clan, bool isCompanionClan)
        {
            if (!isCompanionClan || clan == null || clan == Clan.PlayerClan)
                return;

            Hero partner = CompanionLoadouts.FindPartnerInPlayerClan(clan.Leader);
            if (partner == null)
                return;

            try
            {
                // Becoming a lord first lets the partner keep their gear.
                partner.SetNewOccupation(Occupation.Lord);
                RemoveCompanionAction.ApplyByFire(Clan.PlayerClan, partner);
                partner.Clan = clan;

                Settlement home = clan.HomeSettlement ?? clan.Leader.HomeSettlement;
                if (home != null)
                    TeleportHeroAction.ApplyImmediateTeleportToSettlement(partner, home);
                ShowMessage(new TextObject("{=ce_pair_promoted}{PARTNER} leaves your service to join {HERO}'s new clan."), clan.Leader, partner);
            }
            catch (Exception e)
            {
                SubModule.Log("could not move partner to the new clan: " + e);
            }
        }

        private static void ShowMessage(TextObject message, Hero hero, Hero partner)
        {
            message.SetTextVariable("HERO", hero.Name);
            message.SetTextVariable("PARTNER", partner.Name);
            InformationManager.DisplayMessage(new InformationMessage(message.ToString(), Colors.Yellow));
        }
    }
}
