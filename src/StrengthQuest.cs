using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Flokmar's third and fourth quests: win battles and fight with the Sword of Kings, first at sea and then on land.
    public class StrengthQuest : StagedQuest
    {
        internal const string Sea = "sea";
        internal const string Land = "land";

        private const string Sword = "ce_sword_of_kings";

        [SaveableField(1)]
        private readonly bool _isOnLand;

        [SaveableField(2)]
        private int _wins;

        [SaveableField(3)]
        private int _kills;

        [SaveableField(4)]
        private JournalLog _winsLog;

        [SaveableField(5)]
        private JournalLog _killsLog;

        // True once everything is done and only the seeress has to hear of it.
        [SaveableField(6)]
        private bool _isProven;

        public StrengthQuest(Hero flokmar, bool isOnLand) : base("flokmar_" + (isOnLand ? Land : Sea), flokmar, 0)
        {
            _isOnLand = isOnLand;
        }

        public override string Key => _isOnLand ? Land : Sea;

        public override string TextGroup => "ce_boat";

        public override string Prefix => Key + "_";

        public override string Reminder => !IsOpen ? null : _isProven ? "reminded_ready" : "reminded";

        public bool IsOnLand => _isOnLand;

        public bool IsProven => _isProven;

        private int WinsNeeded => _isOnLand ? 20 : 10;

        private int KillsNeeded => _isOnLand ? 100 : 50;

        internal override TaleWorlds.CampaignSystem.Settlements.Settlement Place => _isProven ? VoyageQuest.Island : null;

        internal override bool HasShortcut => IsOpen && !_isProven;

        internal override void TakeShortcut()
        {
            _wins = WinsNeeded;
            _kills = KillsNeeded;
            ShowProgress();
        }

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", VoyageQuest.Island?.EncyclopediaLinkWithName ?? VoyageQuest.IslandName);
            text.SetTextVariable("WINS", WinsNeeded).SetTextVariable("KILLS", KillsNeeded);
            text.SetTextVariable("WINS_LEFT", MathF.Max(0, WinsNeeded - _wins)).SetTextVariable("KILLS_LEFT", MathF.Max(0, KillsNeeded - _kills));
        }

        public override void Begin()
        {
            base.Begin();
            _winsLog = AddQuietCount(Line("log_wins"), Line("wins"), 0, WinsNeeded);
            _killsLog = AddQuietCount(Line("log_kills"), Line("kills"), 0, KillsNeeded);
        }

        // Raiding a village is not a battle.
        public void CountWin(MapEvent battle)
        {
            if (IsOpen && battle.IsNavalMapEvent != _isOnLand && !battle.IsRaid && _wins < WinsNeeded)
                _wins++;
        }

        // Counts an enemy the player has beaten, if it was done with the sword in the right place.
        public void CountKill(Agent player)
        {
            if (IsOpen && MapEvent.PlayerMapEvent.IsNavalMapEvent != _isOnLand && player.WieldedWeapon.Item?.StringId == Sword && _kills < KillsNeeded)
                _kills++;
        }

        // Keeps the journal up to date, and sends the player to the seeress once it is done.
        public void ShowProgress()
        {
            if (!IsOpen || _isProven)
                return;
            Update(_winsLog, _wins);
            Update(_killsLog, _kills);
            if (_wins < WinsNeeded || _kills < KillsNeeded)
                return;
            _isProven = true;
            AddQuietLog(Line("log_proven"));
            AddTrackedObject(VoyageQuest.Island);
            MBInformationManager.AddQuickInformation(Line("proven"), 0, QuestGiver.CharacterObject);
        }

        private void Update(JournalLog log, int count)
        {
            if (log != null && log.CurrentProgress != count)
                UpdateQuestTaskStage(log, count);
        }
    }

    // Counts the enemies the player beats with the Sword of Kings.
    internal class RoyalKillCounter : MissionLogic
    {
        private readonly StrengthQuest _quest;

        private RoyalKillCounter(StrengthQuest quest)
        {
            _quest = quest;
        }

        public static void AddTo(Mission mission)
        {
            StrengthQuest quest = CompanionQuest.Running<StrengthQuest>();
            if (quest != null && !quest.IsProven)
                mission.AddMissionBehavior(new RoyalKillCounter(quest));
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            if (MeleeKillCounter.IsPlayerKill(affectedAgent, affectorAgent, agentState, blow))
                _quest.CountKill(affectorAgent);
        }
    }
}
