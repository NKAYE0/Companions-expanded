using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Hit's quest: he and the player win five tournaments between them.
    public class CrownQuest : StagedQuest
    {
        private const int WinsNeeded = 5;
        private const int Levels = 5;
        private const int Respect = 30;

        [SaveableField(1)]
        private int _wins;

        [SaveableField(2)]
        private JournalLog _winsLog;

        public CrownQuest(Hero hit) : base("hit_crowns", hit, 0)
        {
        }

        public override string Key => "crowns";

        public override string TextGroup => "ce_duel";

        public int Wins => _wins;

        internal override bool HasShortcut => IsOpen;

        internal override void TakeShortcut()
        {
            _wins = WinsNeeded - 1;
            CountWin(null);
        }

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("WINS", WinsNeeded).SetTextVariable("WINS_LEFT", MathF.Max(0, WinsNeeded - _wins));
        }

        public override void Begin()
        {
            base.Begin();
            _winsLog = AddQuietCount(Line("log_wins"), Line("wins"), 0, WinsNeeded);
        }

        // It does not matter which of the two wins.
        public void OnTournamentWon(CharacterObject winner)
        {
            if (IsOpen && winner != null && IsCompanionHere && (winner.IsPlayerCharacter || winner == QuestGiver.CharacterObject))
                CountWin(winner);
        }

        private void CountWin(CharacterObject winner)
        {
            _wins++;
            if (_winsLog != null)
                UpdateQuestTaskStage(_winsLog, _wins);
            if (_wins >= WinsNeeded)
                Win();
            else if (winner != null)
                MBInformationManager.AddQuickInformation(Line(winner.IsPlayerCharacter ? "player_won" : "hit_won"), 0, QuestGiver.CharacterObject);
        }

        protected override void Thank(Hero companion)
        {
            LevelUp(companion, Levels);
            ChangeRelationAction.ApplyPlayerRelation(companion, Respect);
        }
    }

    // Runs Hit's quest.
    internal class HitQuestBehavior : StagedQuestBehavior
    {
        public HitQuestBehavior() : base("ce_hit", "ce_duel")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            return new[] { new QuestStep("crowns", "", hero => new CrownQuest(hero)) { IsVolunteered = true } };
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.TournamentFinished.AddNonSerializedListener(this, (winner, fighters, town, prize) => Try(() => (Quest as CrownQuest)?.OnTournamentWon(winner)));
        }
    }
}
