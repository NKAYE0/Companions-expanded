using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Kozharo's first quest: beat enemies from horseback while he is watching.
    public class RiderQuest : StagedQuest
    {
        private const int Needed = 500;

        [SaveableField(1)]
        private int _kills;

        [SaveableField(2)]
        private JournalLog _count;

        public RiderQuest(Hero kozharo) : base("kozharo_rider", kozharo, 0)
        {
        }

        public override string Key => "rider";

        public override string TextGroup => "ce_khal";

        internal override bool HasShortcut => IsOpen;

        internal override void TakeShortcut()
        {
            _kills = Needed;
            ShowProgress();
        }

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("KILLS", Needed).SetTextVariable("KILLS_LEFT", MathF.Max(0, Needed - _kills));
        }

        public override void Begin()
        {
            base.Begin();
            _count = AddQuietCount(Line("log_kills"), Line("kills"), 0, Needed);
        }

        public void CountKill()
        {
            if (IsOpen && _kills < Needed)
                _kills++;
        }

        // Keeps the journal up to date, and ends the quest once it is done.
        public void ShowProgress()
        {
            if (!IsOpen)
                return;
            if (_count != null && _count.CurrentProgress != _kills)
                UpdateQuestTaskStage(_count, _kills);
            if (_kills < Needed)
                return;
            Win();
            Settle();
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // Counts the enemies the player beats from horseback, with any weapon.
    internal class RiderKillCounter : MissionLogic
    {
        private readonly RiderQuest _quest;

        private RiderKillCounter(RiderQuest quest)
        {
            _quest = quest;
        }

        public static void AddTo(Mission mission)
        {
            RiderQuest quest = CompanionQuest.Running<RiderQuest>();
            if (quest != null && quest.IsCompanionHere)
                mission.AddMissionBehavior(new RiderKillCounter(quest));
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            // Riding somebody down counts too.
            Agent player = affectorAgent != null && affectorAgent.IsMount ? affectorAgent.RiderAgent : affectorAgent;
            if (MeleeKillCounter.IsPlayerWin(affectedAgent, player, agentState) && player.HasMount)
                _quest.CountKill();
        }
    }

    // Kozharo's last quest: beat another khalasar on the Grass Sea and take the khal's horse.
    public class KhalasarQuest : ArmyQuest
    {
        private const string Horse = "ce_great_stallion";

        // How close the khalasar comes to a place before it rides on.
        private const float AtStop = 10f;

        // Where the khalasar is riding to.
        [SaveableField(1)]
        private Settlement _stop;

        public KhalasarQuest(Hero kozharo) : base("kozharo_khalasar", kozharo, 0)
        {
        }

        public override string Key => "khalasar";

        public override string TextGroup => "ce_khal";

        public override string Prefix => "khal_";

        internal override QuestArmy Plan => QuestArmy.Khalasar;

        // The town the khalasar starts at.
        internal static Settlement Start => QuestCamps.FindPlace("khalasar");

        internal override Settlement Home => _stop ?? Start;

        internal override Settlement Place => Home;

        internal override MobileParty FearlessParty => Army;

        // Every town and castle of the Dothraki.
        private static IEnumerable<Settlement> Stops => Settlement.All.Where(s => s.IsFortification && s.Culture == Start.Culture);

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", Start?.Name);
        }

        public override void Begin()
        {
            base.Begin();
            Muster();
        }

        // Rides from one place to the next, all over the Dothraki lands.
        protected override void Wander()
        {
            if (Army.DefaultBehavior == AiBehavior.EngageParty || Army.GetPosition2D.Distance(Home.GatePosition.ToVec2()) > AtStop)
                return;
            List<Settlement> next = Stops.Where(s => s != Home).ToList();
            if (next.Count == 0)
                return;
            _stop = next[MBRandom.RandomInt(next.Count)];
            Army.SetMoveGoToPoint(_stop.GatePosition, MobileParty.NavigationType.Default);
        }

        protected override void GiveReward()
        {
            GiveItem(Horse);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 40);
        }
    }

    // Runs Kozharo's quests. The Dothraki are only in Realm of Thrones.
    internal class KozharoQuestBehavior : StagedQuestBehavior
    {
        public KozharoQuestBehavior() : base("ce_kozharo", "ce_khal")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            if (KhalasarQuest.Start == null)
                return new QuestStep[0];
            return new[]
            {
                new QuestStep("rider", "", hero => new RiderQuest(hero)) { EndsAtOnce = true },
                new QuestStep("khalasar", "khal_", hero => new KhalasarQuest(hero)) { IsVolunteered = true }
            };
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", KhalasarQuest.Start?.Name).SetTextVariable("KILLS", 500);
        }

        protected override void OnMap(StagedQuest quest)
        {
            (quest as RiderQuest)?.ShowProgress();
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            if (KhalasarQuest.Start == null)
                return;
            Dress();
            AddLeader(lines, "khal_");
        }

        // The khal wears the clothes of his people.
        private static void Dress()
        {
            QuestTroops.Equip(QuestArmy.Khalasar.LeaderId, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, "steppe_war_bow" },
                { EquipmentIndex.Weapon1, "steppe_arrows" },
                { EquipmentIndex.Weapon2, "steppe_arrows" },
                { EquipmentIndex.Weapon3, "arakh" },
                { EquipmentIndex.Head, "dothraki_hair" },
                { EquipmentIndex.Body, "dothraki_armor5" },
                { EquipmentIndex.Cape, "dothraki_shoulders3" },
                { EquipmentIndex.Gloves, "dothraki_bracers" },
                { EquipmentIndex.Leg, "dothraki_boots" },
                { EquipmentIndex.Horse, "noble_horse_eastern" },
                { EquipmentIndex.HorseHarness, "dothraki_saddle" }
            });
        }
    }
}
