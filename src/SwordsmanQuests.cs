using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The Black Swordsman's first two quests: beat enemies with two-handed weapons, and then while outnumbered.
    public class SwordsmanQuest : StagedQuest
    {
        internal const string TwoHanded = "twohanded";
        internal const string Outnumbered = "outnumbered";

        [SaveableField(1)]
        private readonly bool _isOutnumbered;

        [SaveableField(2)]
        private int _kills;

        [SaveableField(3)]
        private JournalLog _count;

        public SwordsmanQuest(Hero swordsman, bool isOutnumbered) : base("swordsman_" + (isOutnumbered ? Outnumbered : TwoHanded), swordsman, 0)
        {
            _isOutnumbered = isOutnumbered;
        }

        public override string Key => _isOutnumbered ? Outnumbered : TwoHanded;

        public override string TextGroup => "ce_slayer";

        public override string Prefix => _isOutnumbered ? "odds_" : "";

        // True when only battles against a bigger enemy count.
        public bool NeedsOdds => _isOutnumbered;

        private int Needed => NeededFor(Key);

        internal static int NeededFor(string key) => key == Outnumbered ? 200 : 500;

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

        // Keeps the journal up to date, and wins the quest once it is done.
        public void ShowProgress()
        {
            if (!IsOpen)
                return;
            if (_count != null && _count.CurrentProgress != _kills)
                UpdateQuestTaskStage(_count, _kills);
            if (_kills < Needed)
                return;
            Win();
            // The next quest follows the first one without a talk in between.
            if (!_isOutnumbered)
                Settle();
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // Counts the player's kills for the Black Swordsman.
    internal class SwordsmanKillCounter : MissionLogic
    {
        private readonly SwordsmanQuest _quest;
        private bool _hasTold;

        private SwordsmanKillCounter(SwordsmanQuest quest)
        {
            _quest = quest;
        }

        public static void AddTo(Mission mission)
        {
            SwordsmanQuest quest = CompanionQuest.Running<SwordsmanQuest>();
            if (quest != null && quest.IsOpen && quest.IsCompanionHere && (!quest.NeedsOdds || IsOutnumbered(MapEvent.PlayerMapEvent)))
                mission.AddMissionBehavior(new SwordsmanKillCounter(quest));
        }

        // Compares both sides as they are when the battle begins.
        private static bool IsOutnumbered(MapEvent battle)
        {
            if (battle == null)
                return false;
            int friends = battle.GetNumberOfInvolvedMen(battle.PlayerSide);
            // Only a few can follow the player into a hideout.
            if (battle.IsHideoutBattle)
                friends = MathF.Min(friends, Campaign.Current.Models.BanditDensityModel.GetMaximumTroopCountForHideoutMission(MobileParty.MainParty, false));
            return friends < battle.GetNumberOfInvolvedMen(battle.PlayerSide.GetOppositeSide());
        }

        public override void OnMissionTick(float dt)
        {
            if (_hasTold || !_quest.NeedsOdds || Agent.Main == null)
                return;
            _hasTold = true;
            MBInformationManager.AddQuickInformation(QuestText.Find(_quest.TextGroup, _quest.Prefix + "counts"), 0, _quest.QuestGiver?.CharacterObject);
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            // Riding somebody down counts too when any weapon will do.
            Agent player = _quest.NeedsOdds && affectorAgent != null && affectorAgent.IsMount ? affectorAgent.RiderAgent : affectorAgent;
            if (MeleeKillCounter.IsPlayerWin(affectedAgent, player, agentState) && (_quest.NeedsOdds || IsTwoHanded(blow)))
                _quest.CountKill();
        }

        // Two-handed swords, axes and maces.
        private static bool IsTwoHanded(KillingBlow blow)
        {
            return !blow.IsMissile && (blow.WeaponClass == (int)WeaponClass.TwoHandedSword || blow.WeaponClass == (int)WeaponClass.TwoHandedAxe || blow.WeaponClass == (int)WeaponClass.TwoHandedMace);
        }
    }

    // Runs the Black Swordsman's quests.
    internal class SwordsmanQuestBehavior : StagedQuestBehavior
    {
        // How long he needs to find his captain, in hours.
        private const int SearchHours = 48;

        public SwordsmanQuestBehavior() : base("ce_black_swordsman", "ce_slayer")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            return new[]
            {
                new QuestStep(SwordsmanQuest.TwoHanded, "", hero => new SwordsmanQuest(hero, false)) { EndsAtOnce = true },
                new QuestStep(SwordsmanQuest.Outnumbered, "odds_", hero => new SwordsmanQuest(hero, true)) { IsVolunteered = true },
                new QuestStep(TourneyQuest.Tourney, "tourney_", hero => new TourneyQuest(hero, TourneyQuest.FindTown())) { IsVolunteered = true, Wait = SearchHours, IsPossible = () => TourneyQuest.FindTown() != null }
            };
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("KILLS", SwordsmanQuest.NeededFor(Offered?.Key));
            if (Offered?.Key == TourneyQuest.Tourney)
                text.SetTextVariable("TOWN", TourneyQuest.FindTown().EncyclopediaLinkWithName);
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            new ArenaGate("ce_tourney", () => CompanionQuest.Running<TourneyQuest>()).AddMenus(starter);
        }

        protected override void OnMap(StagedQuest quest)
        {
            (quest as SwordsmanQuest)?.ShowProgress();
        }
    }
}
