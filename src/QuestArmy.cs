using System;
using System.Collections.Generic;
using System.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Party.PartyComponents;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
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
        public static readonly QuestArmy Horde = new QuestArmy("ce_horde", "ce_dead", "army", WhiteWalkers.Rider, () => Dead);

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

        private static readonly Dictionary<string, int> Dead = new Dictionary<string, int>
        {
            { "wight_recruit", 400 }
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

        public CharacterObject Leader => MBObjectManager.Instance.GetObject<CharacterObject>(LeaderId);

        // Places the army a short ride away from a spot.
        public MobileParty Create(Settlement home, CampaignVec2 near)
        {
            MobileParty army = Spawn(_partyId, QuestText.Find(_textGroup, _nameId), home, NavigationHelper.FindReachablePointAroundPosition(near, MobileParty.NavigationType.Default, 9f, 5f, false));
            Fill(army);
            Patrol(army, home);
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

        // The army circles its home and attacks the player on sight, whatever the odds. It leaves everyone else alone.
        public void Hunt(MobileParty army, Settlement home)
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

            float distance = army.GetPosition2D.Distance(home.GatePosition.ToVec2());
            bool isReturning = army.DefaultBehavior == AiBehavior.GoToPoint;
            if (distance > FarFromHome)
            {
                if (!isReturning)
                    army.SetMoveGoToPoint(home.GatePosition, MobileParty.NavigationType.Default);
            }
            else if (army.DefaultBehavior != AiBehavior.PatrolAroundPoint && (!isReturning || distance < NearHome))
            {
                Patrol(army, home);
            }
        }

        public static void Patrol(MobileParty army, Settlement home)
        {
            army.Ai.EnableAi();
            army.Ai.SetDoNotMakeNewDecisions(true);
            army.Ai.SetInitiative(0f, 0f, CampaignTime.HoursInDay * 1000f);
            army.SetMovePatrolAroundSettlement(home, MobileParty.NavigationType.Default, false);
        }

        // Brings the army back to full strength.
        public void Fill(MobileParty army)
        {
            army.MemberRoster.Clear();
            Add(army, LeaderId, 1);
            foreach (KeyValuePair<string, int> troop in _troops())
                Add(army, troop.Key, troop.Value);
            army.Party.SetVisualAsDirty();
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
