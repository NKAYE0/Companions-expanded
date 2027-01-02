using System;
using System.Collections.Generic;
using System.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Naval;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Party.PartyComponents;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // A quest's army on the campaign map: who leads it, who fights in it and how it hunts the player.
    // It counts as an outlaw band, so fighting it starts no wars.
    internal class QuestArmy
    {
        // The lord who hunts Lady Elizabeth, and his hundred soldiers.
        public static readonly QuestArmy Gorse = new QuestArmy("ce_lord_army", "ce_lord", "army", "ce_lord_gorse",
            () => CompanionLoadouts.IsRotActive ? ValeTroops : VlandianTroops);

        // The horde of the dead that Daryl asks about.
        public static readonly QuestArmy Horde = new QuestArmy("ce_horde", "ce_dead", "army", WhiteWalkers.Rider, () => Dead)
        {
            Banner = WhiteWalkers.FindBanner,
            PeopleText = "ce_blades"
        };

        // Valahor rides alone. He finds the player wherever they are on the peninsula.
        public static readonly QuestArmy Dragon = new QuestArmy("ce_dragon_rider", "ce_doom", "army", "ce_valahor", () => Nobody)
        {
            Sight = 45f,
            LostSight = 70f
        };

        // The so-called king of the brigands.
        public static readonly QuestArmy Vulture = new QuestArmy("ce_vulture_host", "ce_bounty", "big_army", "ce_vulture_king",
            () => CompanionLoadouts.IsRotActive ? DornishBrigands : SouthernBrigands)
        {
            FarFromHome = 30f,
            NearHome = 12f
        };

        // The rich warlord who carries the last starred orb. He travels with his goods and attacks nobody.
        public static readonly QuestArmy Convoy = new QuestArmy("ce_orb_convoy", "ce_orb", "convoy", "ce_gilded_warlord",
            () => CompanionLoadouts.IsRotActive ? RealmMercenaries : Mercenaries)
        {
            IsPeaceful = true,
            Goods = new Dictionary<string, int>
            {
                { "jewelry", 8 }, { "velvet", 10 }, { "fur", 15 }, { "spice", 15 }, { "oil", 15 }, { "wine", 30 }, { "silver", 30 }, { "mule", 40 }
            }
        };

        // The khalasar that Kozharo wants to fight. It rides after the player from far away.
        public static readonly QuestArmy Khalasar = new QuestArmy("ce_khalasar", "ce_khal", "khal_army", "ce_khal_vharo", () => Riders)
        {
            Sight = 30f,
            LostSight = 45f
        };

        // The rich caravan that Robin Hood wants to rob.
        public static readonly QuestArmy RichCaravan = new QuestArmy("ce_rich_caravan", "ce_robin", "army", "ce_caravan_master",
            () => CompanionLoadouts.IsRotActive ? RoyalTraders : Traders)
        {
            IsPeaceful = true,
            Goods = new Dictionary<string, int>
            {
                { "spice", 10 }, { "wine", 15 }, { "fur", 8 }, { "oil", 8 }, { "mule", 15 }
            }
        };

        // The next caravan, with a lord and his fifty soldiers.
        public static readonly QuestArmy LordsCaravan = new QuestArmy("ce_lords_caravan", "ce_robin", "lord_army", "ce_hunting_lord",
            () => CompanionLoadouts.IsRotActive ? RoyalTradersAndSoldiers : TradersAndSoldiers)
        {
            IsPeaceful = true,
            Goods = new Dictionary<string, int>
            {
                { "spice", 15 }, { "wine", 25 }, { "fur", 12 }, { "oil", 12 }, { "silver", 10 }, { "mule", 20 }
            }
        };

        // The samurai host that Jin Sakai wants to stop.
        public static readonly QuestArmy MoonHost = new QuestArmy("ce_moon_host", "ce_host", "army", "ce_moon_lord", () => Samurai)
        {
            Banner = () => new Banner(Shogun.MoonBanner),
            PeopleText = "ce_host"
        };

        // The host that Aegon sends after the Stormborn: sellswords from across the sea, some of them on elephants.
        public static readonly QuestArmy StormHost = new QuestArmy("ce_storm_host", "ce_storm", "army", "ce_storm_rivers", () => GoldenCompany)
        {
            Banner = StormQuest.FindBanner,
            PeopleText = "ce_storm"
        };

        // One of the sultan's caravans, on the road between two desert towns.
        public static readonly QuestArmy SultansCaravan = new QuestArmy("ce_sultans_caravan", "ce_riches", "army", "ce_sultan_trader",
            () => CompanionLoadouts.IsRotActive ? EssosiTraders : DesertTraders)
        {
            IsPeaceful = true,
            NearHome = 3f,
            Goods = new Dictionary<string, int>
            {
                { "jewelry", 6 }, { "velvet", 8 }, { "spice", 12 }, { "silver", 8 }, { "date_fruit", 15 }, { "mule", 15 }
            }
        };

        // The sultan's treasure ship, and the ship that guards it.
        public static readonly QuestArmy TreasureShip = new QuestArmy("ce_treasure_ship", "ce_riches", "ship_army", "ce_sultan_captain",
            () => CompanionLoadouts.IsRotActive ? EssosiCrew : DesertCrew)
        {
            IsPeaceful = true,
            Hulls = new[] { "aserai_heavy_ship", "eastern_medium_ship" },
            Goods = new Dictionary<string, int>
            {
                { "jewelry", 12 }, { "velvet", 15 }, { "spice", 20 }, { "silver", 15 }, { "wine", 20 }, { "oil", 15 }
            }
        };

        // The sultan himself, with 220 riders. He follows the player wherever they go.
        public static readonly QuestArmy SultansRiders = new QuestArmy(SultanQuest.PartyId, "ce_riches", "sultan_army", SultanQuest.Sultan,
            () => CompanionLoadouts.IsRotActive ? DornishAndEssosiRiders : DesertRiders)
        {
            Sight = 5000f,
            LostSight = 5000f,
            FirstDistance = 30f,
            Banner = () => new Banner(SultanQuest.Banner),
            PeopleText = "ce_riches"
        };

        private static readonly Dictionary<string, int> Nobody = new Dictionary<string, int>();

        private static readonly Dictionary<string, int> ValeTroops = new Dictionary<string, int>
        {
            { "vale_houseguard", 25 }, { "vale_man_at_arms", 20 }, { "vale_master_archer", 20 },
            { "vale_elite_lancer", 15 }, { "vale_elite_knight", 12 }, { "vale_knight_of", 8 }
        };

        private static readonly Dictionary<string, int> VlandianTroops = new Dictionary<string, int>
        {
            { "vlandian_sergeant", 25 }, { "vlandian_voulgier", 20 }, { "vlandian_sharpshooter", 20 },
            { "vlandian_vanguard", 15 }, { "vlandian_champion", 12 }, { "vlandian_banner_knight", 8 }
        };

        // Forty-nine of them ride, and so does the warlord.
        private static readonly Dictionary<string, int> RealmMercenaries = new Dictionary<string, int>
        {
            { "ROT_mercenary5", 25 }, { "ROT_mercenary4", 24 }, { "golden_pikeman", 50 }, { "golden_master_crossbowman", 45 },
            { "mercenary_7", 30 }, { "eastern_mercenary_t5", 25 }
        };

        private static readonly Dictionary<string, int> Mercenaries = new Dictionary<string, int>
        {
            { "mercenary_9", 25 }, { "eastern_mounted_mercenary_t5", 14 }, { "sword_sisters_sister_t5", 10 }, { "mercenary_7", 40 },
            { "western_mercenary_t5", 35 }, { "eastern_mercenary_t5", 25 }, { "western_crossbow_t5", 30 }, { "mercenary_8", 20 }
        };

        // All of them ride. With the khal they are three hundred.
        private static readonly Dictionary<string, int> Riders = new Dictionary<string, int>
        {
            { "khuzait_tribal_warrior", 50 }, { "khuzait_noble_son", 20 }, { "khuzait_horseman", 50 }, { "khuzait_raider", 45 }, { "khuzait_qanqli", 24 },
            { "khuzait_lancer", 30 }, { "khuzait_horse_archer", 25 }, { "khuzait_torguud", 15 }, { "khuzait_heavy_lancer", 15 },
            { "khuzait_heavy_horse_archer", 15 }, { "khuzait_khans_guard", 10 }
        };

        // A third rides, a third shoots and a third fights on foot. With their lord they are three hundred.
        private static readonly Dictionary<string, int> Samurai = new Dictionary<string, int>
        {
            { "ce_samurai_rider", 100 }, { "ce_samurai_archer", 100 }, { "ce_samurai", 50 }, { "ce_samurai_master", 49 }
        };

        // With their captain they are five hundred.
        private static readonly Dictionary<string, int> GoldenCompany = new Dictionary<string, int>
        {
            { "golden_elite_pikeman", 12 }, { "golden_pikeman", 110 }, { "golden_spearman", 90 }, { "golden_infantryman", 60 },
            { "golden_horseman", 70 }, { "golden_rider", 40 }, { "golden_master_crossbowman", 70 }, { "golden_veteran_crossbowman", 47 }
        };

        private static readonly Dictionary<string, int> RoyalTraders = new Dictionary<string, int>
        {
            { "armed_trader_crownlands", 12 }, { "caravan_guard_crownlands", 20 }, { "veteran_caravan_guard_crownlands", 10 }
        };

        private static readonly Dictionary<string, int> Traders = new Dictionary<string, int>
        {
            { "armed_trader_vlandia", 12 }, { "caravan_guard_vlandia", 20 }, { "veteran_caravan_guard_vlandia", 10 }
        };

        private static readonly Dictionary<string, int> RoyalTradersAndSoldiers = new Dictionary<string, int>
        {
            { "ce_caravan_master", 1 }, { "armed_trader_crownlands", 12 }, { "caravan_guard_crownlands", 20 }, { "veteran_caravan_guard_crownlands", 10 },
            { "stormlands_master_archer", 35 }, { "western_mercenary_t5", 8 }, { "eastern_mercenary_t5", 7 }
        };

        private static readonly Dictionary<string, int> TradersAndSoldiers = new Dictionary<string, int>
        {
            { "ce_caravan_master", 1 }, { "armed_trader_vlandia", 12 }, { "caravan_guard_vlandia", 20 }, { "veteran_caravan_guard_vlandia", 10 },
            { "battanian_fian", 35 }, { "western_mercenary_t5", 8 }, { "eastern_mercenary_t5", 7 }
        };

        private static readonly Dictionary<string, int> EssosiTraders = new Dictionary<string, int>
        {
            { "armed_trader_ghiscari", 14 }, { "caravan_guard_ghiscari", 22 }, { "qartheen_cameleer", 12 }, { "veteran_caravan_guard_ghiscari", 11 }
        };

        private static readonly Dictionary<string, int> DesertTraders = new Dictionary<string, int>
        {
            { "armed_trader_aserai", 14 }, { "caravan_guard_aserai", 34 }, { "veteran_caravan_guard_aserai", 11 }
        };

        private static readonly Dictionary<string, int> EssosiCrew = new Dictionary<string, int>
        {
            { "qartheen_hoplite", 45 }, { "ghiscari_soldier", 40 }, { "qartheen_elite_archer", 35 }, { "qartheen_elite_hoplite", 29 }
        };

        private static readonly Dictionary<string, int> DesertCrew = new Dictionary<string, int>
        {
            { "aserai_infantry", 50 }, { "aserai_mameluke_guard", 35 }, { "aserai_archer", 40 }, { "aserai_veteran_infantry", 24 }
        };

        // Both are 220 riders, without the sultan.
        private static readonly Dictionary<string, int> DornishAndEssosiRiders = new Dictionary<string, int>
        {
            { "garden_sentinel", 25 }, { "boneway_guardian", 25 }, { "dayne_starfall_knights", 25 }, { "martell_horseman", 25 }, { "yronwood_knight", 20 },
            { "qartheen_master_cameleer", 35 }, { "ghiscari_queens_guard", 25 }, { "magister_guard", 20 }, { "pentoshi_mounted_archer", 20 }
        };

        private static readonly Dictionary<string, int> DesertRiders = new Dictionary<string, int>
        {
            { "aserai_vanguard_faris", 80 }, { "aserai_veteran_faris", 70 }, { "aserai_mameluke_heavy_cavalry", 70 }
        };

        private static readonly Dictionary<string, int> Dead = new Dictionary<string, int>
        {
            { "wight_recruit", 500 }
        };

        private static readonly Dictionary<string, int> DornishBrigands = new Dictionary<string, int>
        {
            { "looter", 45 }, { "looter2", 20 }, { "looter3", 15 }, { "mountain_bandits_bandit", 30 }, { "desert_bandits_bandit", 25 },
            { "mountain_bandits_raider", 20 }, { "desert_bandits_raider", 15 }, { "mountain_bandits_chief", 10 }, { "desert_bandits_chief", 8 },
            { "robber_knight", 6 }, { "mountain_bandits_boss", 3 }, { "desert_bandits_boss", 2 }
        };

        private static readonly Dictionary<string, int> SouthernBrigands = new Dictionary<string, int>
        {
            { "looter", 80 }, { "mountain_bandits_bandit", 30 }, { "desert_bandits_bandit", 25 }, { "mountain_bandits_raider", 20 },
            { "desert_bandits_raider", 15 }, { "mountain_bandits_chief", 13 }, { "desert_bandits_chief", 11 },
            { "mountain_bandits_boss", 3 }, { "desert_bandits_boss", 2 }
        };

        public readonly string LeaderId;
        private readonly string _partyId;
        private readonly string _textGroup;
        private readonly string _nameId;
        private readonly Func<Dictionary<string, int>> _troops;

        // The troops are everyone except the leader.
        private QuestArmy(string partyId, string textGroup, string nameId, string leaderId, Func<Dictionary<string, int>> troops)
        {
            _partyId = partyId;
            _textGroup = textGroup;
            _nameId = nameId;
            LeaderId = leaderId;
            _troops = troops;
        }

        // How close the player has to be for the army to give chase, and how far away to be lost again.
        private float Sight { get; set; } = 12f;

        private float LostSight { get; set; } = 18f;

        // How far the army may stray from its home, and how close it comes back before turning again.
        private float FarFromHome { get; set; } = 15f;

        private float NearHome { get; set; } = 7f;

        // How far away the army first appears.
        private float FirstDistance { get; set; } = 9f;

        // The ships of an army that sails, or null for one on land.
        private string[] Hulls { get; set; }

        private MobileParty.NavigationType Way => Hulls == null ? MobileParty.NavigationType.Default : MobileParty.NavigationType.Naval;

        // True when the army only defends itself.
        private bool IsPeaceful { get; set; }

        // Gives the army's own banner, or null to use the outlaws' banner.
        private Func<Banner> Banner { get; set; }

        // Where the name of the army's people is kept, or null to use the outlaws' name.
        public string PeopleText { get; private set; }

        // What the army carries with it.
        private Dictionary<string, int> Goods { get; set; }

        public CharacterObject Leader => MBObjectManager.Instance.GetObject<CharacterObject>(LeaderId);

        // Places the army a short ride away from a spot.
        public MobileParty Create(Settlement home, CampaignVec2 near)
        {
            MobileParty army = Spawn(_partyId, QuestText.Find(_textGroup, _nameId), home, NavigationHelper.FindReachablePointAroundPosition(near, Way, FirstDistance, FirstDistance * 0.55f, false));
            Fill(army);
            Circle(army, home);
            return army;
        }

        // Makes an empty party of outlaws for a quest.
        public static MobileParty Spawn(string id, TextObject name, Settlement home, CampaignVec2 place)
        {
            Hideout hideout = Hideout.All.OrderBy(h => h.Settlement.GetPosition2D.DistanceSquared(home.GetPosition2D)).First();
            Clan clan = Clan.BanditFactions.FirstOrDefault(c => c.Culture == hideout.Settlement.Culture && !FactionHelper.IsLooterFaction(c)) ?? Clan.BanditFactions.First();
            MobileParty army = BanditPartyComponent.CreateBanditParty(id, clan, hideout, false, clan.DefaultPartyTemplate, place);
            army.ActualClan = clan;
            army.Party.SetCustomName(name);
            army.InitializePartyTrade(0);
            army.SetPartyUsedByQuest(true);
            army.IgnoreByOtherPartiesTill(CampaignTime.Never);
            army.MemberRoster.Clear();
            return army;
        }

        // The spot the army keeps to: the gate of its home, or the harbour.
        private CampaignVec2 Center(Settlement home)
        {
            return Hulls == null ? home.GatePosition : home.PortPosition;
        }

        // The army circles its home and attacks the player on sight, whatever the odds. It leaves everyone else alone.
        public void Hunt(MobileParty army, Settlement home)
        {
            MobileParty player = MobileParty.MainParty;
            bool isChasing = army.DefaultBehavior == AiBehavior.EngageParty && army.TargetParty == player;
            float range = isChasing ? LostSight : Sight;
            bool canChase = !IsPeaceful && player.IsActive && player.CurrentSettlement == null && !player.IsCurrentlyAtSea && army.Ai.DoNotAttackMainPartyUntil.IsPast
                && army.GetPosition2D.DistanceSquared(player.GetPosition2D) < range * range;
            if (canChase)
            {
                if (!isChasing)
                    army.SetMoveEngageParty(player, MobileParty.NavigationType.Default);
                return;
            }

            float distance = army.GetPosition2D.Distance(Center(home).ToVec2());
            bool isReturning = army.DefaultBehavior == AiBehavior.GoToPoint;
            if (distance > FarFromHome)
            {
                if (!isReturning)
                    army.SetMoveGoToPoint(Center(home), Way);
            }
            else if (army.DefaultBehavior != AiBehavior.PatrolAroundPoint && (!isReturning || distance < NearHome))
            {
                Circle(army, home);
            }
        }

        public static void Patrol(MobileParty army, Settlement home)
        {
            TakeOrders(army);
            army.SetMovePatrolAroundSettlement(home, MobileParty.NavigationType.Default, false);
        }

        private void Circle(MobileParty army, Settlement home)
        {
            if (Hulls == null)
            {
                Patrol(army, home);
                return;
            }
            TakeOrders(army);
            army.SetMovePatrolAroundPoint(Center(home), Way);
        }

        // Stops the army from making its own plans.
        private static void TakeOrders(MobileParty army)
        {
            army.Ai.EnableAi();
            army.Ai.SetDoNotMakeNewDecisions(true);
            army.Ai.SetInitiative(0f, 0f, CampaignTime.HoursInDay * 1000f);
        }

        // Brings the army back to full strength.
        public void Fill(MobileParty army)
        {
            army.MemberRoster.Clear();
            Add(army, LeaderId, 1);
            foreach (KeyValuePair<string, int> troop in _troops())
                Add(army, troop.Key, troop.Value);
            if (Goods != null)
                Load(army);
            if (Hulls != null)
                Launch(army);
            Banner banner = army.Party.CustomBanner == null ? Banner?.Invoke() : null;
            if (banner != null)
                army.Party.SetCustomBanner(new Banner(banner));
            army.Party.SetVisualAsDirty();
        }

        private void Load(MobileParty army)
        {
            army.ItemRoster.Clear();
            foreach (KeyValuePair<string, int> goods in Goods)
            {
                ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(goods.Key);
                if (item == null)
                    SubModule.Log("quest goods not found: " + goods.Key);
                else
                    army.ItemRoster.AddToCounts(item, goods.Value);
            }
        }

        // Gives the army new ships.
        private void Launch(MobileParty army)
        {
            foreach (Ship ship in army.Ships.ToList())
                DestroyShipAction.ApplyByDiscard(ship);
            foreach (string id in Hulls)
            {
                ShipHull hull = MBObjectManager.Instance.GetObject<ShipHull>(id);
                if (hull == null)
                    SubModule.Log("quest ship not found: " + id);
                else
                    ChangeShipOwnerAction.ApplyByMobilePartyCreation(army.Party, new Ship(hull));
            }
        }

        // True for a party of one of the armies that travel with goods.
        public static bool HasMules(MobileParty party)
        {
            return party != null && (Convoy.IsParty(party) || RichCaravan.IsParty(party) || LordsCaravan.IsParty(party) || SultansCaravan.IsParty(party));
        }

        // Gives the army that has its own people and banner, if this party is one.
        public static QuestArmy FindOwnPeople(MobileParty party)
        {
            return party == null ? null : new[] { Horde, MoonHost, StormHost, SultansRiders }.FirstOrDefault(a => a.IsParty(party));
        }

        // True for a leader who is never taken prisoner.
        public static bool IsNeverPrisoner(string troopId)
        {
            return MoonHost.LeaderId == troopId || SultansRiders.LeaderId == troopId;
        }

        private bool IsParty(MobileParty party)
        {
            return party.StringId.StartsWith(_partyId, StringComparison.Ordinal);
        }

        public static void Disband(MobileParty army)
        {
            if (army != null && army.IsActive && army.MapEvent == null)
                DestroyPartyAction.Apply(null, army);
        }

        // The leader is not kept as a prisoner after the quest.
        public void ReleaseLeader()
        {
            foreach (TroopRoster roster in new[] { MobileParty.MainParty.PrisonRoster, MobileParty.MainParty.MemberRoster })
            {
                foreach (TroopRosterElement troop in roster.GetTroopRoster().Where(t => t.Character?.StringId == LeaderId).ToList())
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

    // Keeps an army that knows no fear in the fight to the last.
    internal class NoRetreat : MissionLogic
    {
        private const float CheckEvery = 2f;

        private float _next;

        public static void AddTo(Mission mission)
        {
            MapEvent battle = MapEvent.PlayerMapEvent;
            if (battle != null && battle.InvolvedParties.Any(p => IsFearless(p.MobileParty)))
                mission.AddMissionBehavior(new NoRetreat());
        }

        private static bool IsFearless(MobileParty party)
        {
            return party != null && StagedQuestBehavior.All.Any(q => q.FearlessParty == party);
        }

        public override void OnMissionTick(float dt)
        {
            if (Mission.CurrentTime < _next || Mission.PlayerEnemyTeam == null)
                return;
            _next = Mission.CurrentTime + CheckEvery;
            foreach (Agent agent in Mission.PlayerEnemyTeam.ActiveAgents)
            {
                if (agent.IsHuman && agent.IsAIControlled)
                    agent.SetMorale(100f);
            }
        }
    }
}
