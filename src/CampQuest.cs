using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // A quest to find a hidden camp and beat everyone in it.
    public abstract class CampQuest : CompanionQuest
    {
        protected const int Proving = -1;
        protected const int Searching = 0;
        protected const int Found = 1;
        protected const int Won = 2;
        protected const int Settled = 3;

        // Days of searching before the companion remembers more.
        private const float DaysUntilClue = 10f;

        [SaveableField(1)]
        private int _stage;

        [SaveableField(2)]
        private Settlement _camp;

        [SaveableField(3)]
        private CampaignTime _started;

        [SaveableField(4)]
        private JournalLog _trustLog;

        protected CampQuest(string id, Hero companion, Settlement camp, int gold) : base(Dated(id), companion, gold)
        {
            _camp = camp;
            _started = CampaignTime.Now;
        }

        // Matches the quest to its camp in CampHunt.
        public abstract string Key { get; }

        public Settlement Camp => _camp;

        protected int Stage => _stage;

        // How much trust the player has to earn before the companion shares the secret. Zero when none is needed.
        protected virtual int TrustGoal => 0;

        protected virtual int Trust => 0;

        public int TrustLeft => MathF.Max(0, TrustGoal - Trust);

        // True when the companion marks the camp on the map, so there is nothing to search for.
        public virtual bool IsPlaceKnown => false;

        public bool IsProving => _stage == Proving;

        // True once the companion is ready to share the secret.
        public virtual bool HasProven => IsProving && TrustLeft == 0;

        public bool IsSearching => _stage == Searching;

        public bool IsFound => _stage == Found;

        public bool IsWon => _stage == Won;

        public bool HasClue => IsSearching && _started.ElapsedDaysUntilNow >= DaysUntilClue;

        // True once the last conversation is over and the quest can end.
        public bool IsSettled => _stage >= Settled;

        public void Begin()
        {
            StartQuest();
            if (TrustGoal == 0)
            {
                BeginSearch();
                return;
            }
            _stage = Proving;
            TrackTrust("log_trust", "task");
        }

        // Starts a progress bar in the journal for what the companion wants first.
        protected void TrackTrust(string logId, string taskId)
        {
            _trustLog = AddQuietCount(Text(logId), Text(taskId), TrustShown, TrustGoal);
        }

        // Uses another camp, as long as the player has not been told about this one.
        public void MoveTo(Settlement camp)
        {
            if (IsProving)
                _camp = camp;
        }

        // The companion has said where to look.
        public virtual void BeginSearch()
        {
            _stage = Searching;
            _started = CampaignTime.Now;
            if (!IsPlaceKnown)
                AddLog(Text("log_start").SetTextVariable("REGION", QuestText.Region(TextGroup, _camp)));
        }

        private int TrustShown => MBMath.ClampInt(Trust, 0, TrustGoal);

        // Keeps the progress in the journal up to date.
        public virtual void ShowTrust()
        {
            if (IsProving && _trustLog != null && _trustLog.CurrentProgress != TrustShown)
                UpdateQuestTaskStage(_trustLog, TrustShown);
        }

        // Called when the player wins a battle with everyone the quest needs in the party.
        public virtual void OnVictory(bool atSea)
        {
        }

        // Fills up the trust straight away. Used by the cheat menu.
        public virtual void EarnTrust()
        {
        }

        // Adds something special to the spoils of the camp.
        public virtual void AddLoot(ItemRoster loot)
        {
        }

        // The player knows where the camp is.
        public void Discover()
        {
            _stage = Found;
            AddTrackedObject(_camp);
            TextObject found = Text("log_found").SetTextVariable("REGION", QuestText.Region(TextGroup, _camp));
            // The companion calls out when a camp is found by searching.
            if (IsPlaceKnown)
                AddLog(found);
            else
                AddQuietLog(found);
        }

        public void Win()
        {
            _stage = Won;
            RemoveTrackedObject(_camp);
            AddLog(Text("log_won"));
        }

        public void Settle()
        {
            Settle(Settled);
        }

        protected void Settle(int stage)
        {
            _stage = stage;
        }

        protected abstract void GiveReward();

        // Runs once the player is back on the map after the fight, before anyone speaks up.
        public virtual void Return()
        {
        }

        // Ends the quest before paying out, so the reward can only be given once. Runs after the conversation has closed.
        public virtual void Finish()
        {
            Hero companion = QuestGiver;
            AddQuietLog(Text("log_done"));
            CompleteQuestWithSuccess();
            GiveReward();
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }

        // Ends the quest when the companion has died or left. A fight already won still pays.
        public void LoseCompanion()
        {
            if (!IsWon)
            {
                CompleteQuestWithFail(Text("log_lost"));
                return;
            }
            AddQuietLog(Text("log_alone"));
            CompleteQuestWithSuccess();
            GiveReward();
        }

        protected static void GiveItem(string id)
        {
            ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(id);
            if (item == null)
                SubModule.Log("quest reward not found: " + id);
            else
                PartyBase.MainParty.ItemRoster.AddToCounts(item, 1);
        }
    }

    // The first version of Bulma's quest. Only kept so that older saves still load.
    public class OrbQuest : CampQuest
    {
        public OrbQuest(Hero bulma, Settlement camp) : base("ce_bulma_orb", bulma, camp, 0)
        {
        }

        public override string Key => "bulma";

        public override string TextGroup => "ce_orb";

        protected override void GiveReward()
        {
            GiveItem("ce_star_orb");
        }
    }
}
