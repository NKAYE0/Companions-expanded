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
            // They wait on the road and let the player come to them.
            army.SetMoveModeHold();
            army.Ai.DisableAi();
            Fill(army);
            return army;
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
