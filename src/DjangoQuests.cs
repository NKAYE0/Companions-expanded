using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Django's first two bounties: bandit leaders in one hideout or in three.
    public class HideoutBountyQuest : StagedQuest
    {
        internal const string Woodland = "woodland";
        internal const string Kingswood = "kingswood";

        private const int Bounty = 15000;

        private static readonly CampCrew WoodlandCrew = new CampCrew(Woodland, "forest_bandits_boss", 20, 4, new Dictionary<string, int>
        {
            { "forest_bandits_bandit", 10 }, { "forest_bandits_raider", 8 }, { "forest_bandits_chief", 5 }
        });

        private static readonly CampCrew KingswoodCrew = new CampCrew(Kingswood, "kingswood_boss", 22, 5, new Dictionary<string, int>
        {
            { "kingswood_thief", 10 }, { "kingswood_bandit", 9 }, { "kingswood_chief", 7 }
        });

        [SaveableField(1)]
        private readonly bool _isKingswood;

        // The hideouts that are left.
        [SaveableField(2)]
        private Settlement _first;

        [SaveableField(3)]
        private Settlement _second;

        [SaveableField(4)]
        private Settlement _third;

        [SaveableField(5)]
        private readonly int _needed;

        [SaveableField(6)]
        private JournalLog _count;

        internal HideoutBountyQuest(Hero django, bool isKingswood, List<Settlement> hideouts)
            : base(isKingswood ? "django_kingswood" : "django_woodland", django, Bounty * hideouts.Count)
        {
            _isKingswood = isKingswood;
            _needed = hideouts.Count;
            _first = hideouts.ElementAtOrDefault(0);
            _second = hideouts.ElementAtOrDefault(1);
            _third = hideouts.ElementAtOrDefault(2);
        }

        public override string Key => _isKingswood ? Kingswood : Woodland;

        public override string TextGroup => "ce_bounty";

        public override string Prefix => _isKingswood ? "king_" : "";

        internal override Settlement Place => Targets.FirstOrDefault();

        private CampCrew Crew => _isKingswood ? KingswoodCrew : WoodlandCrew;

        private IEnumerable<Settlement> Targets => new[] { _first, _second, _third }.Where(s => s != null);

        // Picks up to a number of hideouts of one kind, the nearest first.
        internal static List<Settlement> FindHideouts(bool isKingswood)
        {
            string culture = isKingswood ? "kingswood_outlaw" : "forest_bandits";
            return Hideout.All.Select(h => h.Settlement)
                .Where(s => s.Culture?.StringId == culture && !CampQuestBehavior.IsReserved(s) && !CampQuestBehavior.IsUsedByAnotherQuest(s))
                .OrderBy(s => s.GetPosition2D.DistanceSquared(MobileParty.MainParty.GetPosition2D)).Take(isKingswood ? 3 : 1).ToList();
        }

        internal override void Fill(TextObject text)
        {
            if (Place != null)
                QuestText.DescribePlace(text, Place);
            text.SetTextVariable("COUNT", Targets.Count());
        }

        public override void Begin()
        {
            base.Begin();
            foreach (Settlement hideout in Targets)
            {
                AddTrackedObject(hideout);
                // The player may have cleared it not long ago.
                hideout.Hideout?.SetNextPossibleAttackTime(CampaignTime.Zero);
            }
            if (_needed > 1)
                _count = AddQuietCount(Line("log_task"), Line("task"), 0, _needed);
            KeepManned();
        }

        // Keeps every hideout that is left at full strength.
        public void KeepManned()
        {
            if (!IsOpen || PlayerEncounter.Current != null)
                return;
            foreach (Settlement hideout in Targets.Where(s => s.Party.MapEvent == null))
            {
                if (!Crew.IsFull(hideout))
                    Crew.Assemble(hideout);
                hideout.IsVisible = true;
            }
        }

        // Counts a hideout the player has cleared.
        public void Clear(Settlement hideout)
        {
            if (!IsOpen || !Targets.Contains(hideout))
                return;
            RemoveTrackedObject(hideout);
            _first = _first == hideout ? null : _first;
            _second = _second == hideout ? null : _second;
            _third = _third == hideout ? null : _third;
            if (_count != null)
                UpdateQuestTaskStage(_count, _needed - Targets.Count());
            if (!Targets.Any())
                Win();
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Bounty * _needed);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 10);
        }

        protected override void CleanUp()
        {
            Crew.Disband();
        }
    }

    // Django's third bounty: the self-made king of the brigands.
    public class VultureQuest : ArmyQuest
    {
        private const int Bounty = 100000;

        public VultureQuest(Hero django) : base("django_vulture", django, Bounty)
        {
        }

        public override string Key => "vulture";

        public override string TextGroup => "ce_bounty";

        public override string Prefix => "big_";

        internal override QuestArmy Plan => QuestArmy.Vulture;

        internal static Settlement Lair => QuestCamps.FindPlace("vulture");

        internal override Settlement Home => Lair;

        internal override Settlement Place => Lair;

        public override void Begin()
        {
            base.Begin();
            Muster();
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Bounty);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 10);
        }
    }

    // Runs Django's bounties.
    internal class DjangoQuestBehavior : StagedQuestBehavior
    {
        // How long it takes for word of the next bounty to reach him, in days.
        private const int DaysBetween = 2;

        // What he is talking about before the player has agreed to anything.
        private Settlement _woodland;
        private Settlement _feast;

        public DjangoQuestBehavior() : base("ce_django", "ce_bounty")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            List<QuestStep> steps = new List<QuestStep>
            {
                new QuestStep(HideoutBountyQuest.Woodland, "", hero => new HideoutBountyQuest(hero, false, new List<Settlement> { FindWoodland() }))
                {
                    IsPossible = () => FindWoodland() != null
                }
            };
            // The kingswood is only in Realm of Thrones.
            if (Hideout.All.Any(h => h.Settlement.Culture?.StringId == "kingswood_outlaw"))
                steps.Add(new QuestStep(HideoutBountyQuest.Kingswood, "king_", hero => new HideoutBountyQuest(hero, true, HideoutBountyQuest.FindHideouts(true)))
                {
                    IsPossible = () => HideoutBountyQuest.FindHideouts(true).Count > 0
                });
            if (VultureQuest.Lair != null)
                steps.Add(new QuestStep("vulture", "big_", hero => new VultureQuest(hero)));
            steps.Add(new QuestStep("feast", "feast_", hero => new FeastQuest(hero, FindFeast())));
            foreach (QuestStep step in steps)
            {
                step.Wait = DaysBetween * CampaignTime.HoursInDay;
                step.IsVolunteered = true;
            }
            steps[0].Wait = CampaignTime.HoursInDay;
            return steps.ToArray();
        }

        private Settlement FindWoodland()
        {
            if (_woodland == null || CampQuestBehavior.IsUsedByAnotherQuest(_woodland))
                _woodland = HideoutBountyQuest.FindHideouts(false).FirstOrDefault();
            return _woodland;
        }

        private Settlement FindFeast()
        {
            if (_feast == null || _feast.MapFaction.IsAtWarWith(Clan.PlayerClan.MapFaction))
                _feast = FeastQuest.FindTown();
            return _feast;
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.OnHideoutBattleCompletedEvent.AddNonSerializedListener(this, (winner, battle, state) => Try(() => OnHideoutCleared(winner, battle)));
        }

        // Django has to be there, or nobody can claim the bounty.
        private void OnHideoutCleared(BattleSideEnum winner, HideoutEventComponent battle)
        {
            if (Quest is HideoutBountyQuest quest && IsHere && battle.MapEvent.IsPlayerMapEvent && winner == BattleSideEnum.Attacker)
            {
                HasTalked = false;
                quest.Clear(battle.MapEvent.MapEventSettlement);
            }
        }

        protected override void Fill(TextObject text)
        {
            string offered = Offered?.Key;
            if (offered == HideoutBountyQuest.Woodland)
                QuestText.DescribePlace(text, FindWoodland());
            else if (offered == "vulture")
                text.SetTextVariable("TOWN", VultureQuest.Lair.Name);
            else if (offered == "feast")
                text.SetTextVariable("TOWN", FindFeast().Name);
        }

        protected override void OnHour()
        {
            base.OnHour();
            (Quest as HideoutBountyQuest)?.KeepManned();
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            AddLeader(lines, "big_");
            FeastFight.AddMenus(starter);
        }
    }
}
