using System.Collections.Generic;
using System.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Party.PartyComponents;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Library;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // The lord who hunts Lady Elizabeth, and his hundred soldiers.
    internal static class LordArmy
    {
        public const string LordId = "ce_lord_gorse";

        private const string PartyId = "ce_lord_army";

        // How close the player has to be for the lord to give chase, and how far away to lose him again.
        private const float Sight = 12f;
        private const float LostSight = 18f;

        // How far the lord may stray from the town, and how close he rides back before turning again.
        private const float FarFromTown = 15f;
        private const float NearTown = 7f;

        private static readonly KeyValuePair<string, int>[] ValeTroops =
        {
            new KeyValuePair<string, int>("vale_houseguard", 25),
            new KeyValuePair<string, int>("vale_man_at_arms", 20),
            new KeyValuePair<string, int>("vale_master_archer", 20),
            new KeyValuePair<string, int>("vale_elite_lancer", 15),
            new KeyValuePair<string, int>("vale_elite_knight", 12),
            new KeyValuePair<string, int>("vale_knight_of", 8)
        };

        private static readonly KeyValuePair<string, int>[] VlandianTroops =
        {
            new KeyValuePair<string, int>("vlandian_sergeant", 25),
            new KeyValuePair<string, int>("vlandian_voulgier", 20),
            new KeyValuePair<string, int>("vlandian_sharpshooter", 20),
            new KeyValuePair<string, int>("vlandian_vanguard", 15),
            new KeyValuePair<string, int>("vlandian_champion", 12),
            new KeyValuePair<string, int>("vlandian_banner_knight", 8)
        };

        // Places the army a short ride outside the town. It counts as an outlaw band, so fighting it starts no wars.
        public static MobileParty Create(Settlement town)
        {
            Hideout home = Hideout.All.OrderBy(h => h.Settlement.GetPosition2D.DistanceSquared(town.GetPosition2D)).First();
            Clan clan = Clan.BanditFactions.FirstOrDefault(c => c.Culture == home.Settlement.Culture && !FactionHelper.IsLooterFaction(c)) ?? Clan.BanditFactions.First();
            CampaignVec2 place = NavigationHelper.FindReachablePointAroundPosition(town.GatePosition, MobileParty.NavigationType.Default, 9f, 5f, false);
            MobileParty army = BanditPartyComponent.CreateBanditParty(PartyId, clan, home, false, clan.DefaultPartyTemplate, place);
            army.ActualClan = clan;
            army.Party.SetCustomName(QuestText.Find("ce_lord", "army"));
            army.InitializePartyTrade(0);
            army.SetPartyUsedByQuest(true);
            army.IgnoreByOtherPartiesTill(CampaignTime.Never);
            Fill(army);
            Patrol(army, town);
            return army;
        }

        // The lord rides around the town and attacks the player on sight, whatever the odds. He leaves everyone else alone.
        public static void Hunt(MobileParty army, Settlement town)
        {
            MobileParty player = MobileParty.MainParty;
            bool isChasing = army.DefaultBehavior == AiBehavior.EngageParty && army.TargetParty == player;
            float range = isChasing ? LostSight : Sight;
            bool canChase = player.IsActive && player.CurrentSettlement == null && !player.IsCurrentlyAtSea && army.Ai.DoNotAttackMainPartyUntil.IsPast
                && army.GetPosition2D.DistanceSquared(player.GetPosition2D) < range * range;
            if (canChase)
            {
                if (!isChasing)
                    army.SetMoveEngageParty(player, MobileParty.NavigationType.Default);
                return;
            }

            float distance = army.GetPosition2D.Distance(town.GatePosition.ToVec2());
            bool isReturning = army.DefaultBehavior == AiBehavior.GoToPoint;
            if (distance > FarFromTown)
            {
                if (!isReturning)
                    army.SetMoveGoToPoint(town.GatePosition, MobileParty.NavigationType.Default);
            }
            else if (army.DefaultBehavior != AiBehavior.PatrolAroundPoint && (!isReturning || distance < NearTown))
            {
                Patrol(army, town);
            }
        }

        public static void Patrol(MobileParty army, Settlement town)
        {
            army.Ai.EnableAi();
            army.Ai.SetDoNotMakeNewDecisions(true);
            army.Ai.SetInitiative(0f, 0f, CampaignTime.HoursInDay * 1000f);
            army.SetMovePatrolAroundSettlement(town, MobileParty.NavigationType.Default, false);
        }

        // Brings the army back to full strength.
        public static void Fill(MobileParty army)
        {
            army.MemberRoster.Clear();
            Add(army, LordId, 1);
            foreach (KeyValuePair<string, int> troop in CompanionLoadouts.IsRotActive ? ValeTroops : VlandianTroops)
                Add(army, troop.Key, troop.Value);
            army.Party.SetVisualAsDirty();
        }

        public static void Disband(MobileParty army)
        {
            if (army != null && army.IsActive && army.MapEvent == null)
                DestroyPartyAction.Apply(null, army);
        }

        // The lord goes home after the battle, so he is not kept as a prisoner.
        public static void ReleaseLord()
        {
            foreach (TroopRoster roster in new[] { MobileParty.MainParty.PrisonRoster, MobileParty.MainParty.MemberRoster })
            {
                foreach (TroopRosterElement troop in roster.GetTroopRoster().Where(t => t.Character?.StringId == LordId).ToList())
                    roster.AddToCounts(troop.Character, -troop.Number);
            }
        }

        private static void Add(MobileParty army, string id, int count)
        {
            CharacterObject troop = MBObjectManager.Instance.GetObject<CharacterObject>(id);
            if (troop == null)
                SubModule.Log("quest troop not found: " + id);
            else
                army.MemberRoster.AddToCounts(troop, count);
        }
    }
}
