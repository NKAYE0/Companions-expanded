using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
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

        protected CampQuest(string id, Hero companion, Settlement camp, int gold) : base(id, companion, gold)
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

        public bool IsProving => _stage == Proving;

        // True once the companion is ready to share the secret.
        public bool HasProven => IsProving && TrustLeft == 0;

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
            _trustLog = AddDiscreteLog(Text("log_trust"), Text("task"), TrustShown, TrustGoal);
        }

        // The companion has said where to look.
        public void BeginSearch()
        {
            _stage = Searching;
            _started = CampaignTime.Now;
            AddLog(Text("log_start").SetTextVariable("REGION", QuestText.Region(TextGroup, _camp)));
        }

        private int TrustShown => MBMath.ClampInt(Trust, 0, TrustGoal);

        // Keeps the progress in the journal up to date.
        public void ShowTrust()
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

        // The player has spotted the camp.
        public void Discover()
        {
            _stage = Found;
            AddTrackedObject(_camp);
            AddLog(Text("log_found"));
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

        // Ends the quest before paying out, so the reward can only be given once. Runs after the conversation has closed.
        public virtual void Finish()
        {
            Hero companion = QuestGiver;
            AddLog(Text("log_done"));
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
            AddLog(Text("log_alone"));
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

    // The Ashen Ghost's quest: win back the blades he threw away beyond the Wall.
    public class BladesQuest : CampQuest
    {
        public BladesQuest(Hero ghost, Settlement camp) : base("ce_ashen_blades", ghost, camp, 0)
        {
        }

        public override string Key => CampHunt.Ghost;

        public override string TextGroup => "ce_blades";

        protected override void GiveReward()
        {
            GiveItem("ce_chaos_blade_left");
            GiveItem("ce_chaos_blade_right");
        }
    }

    // Bulma's quest: recover the orb from the outlaws who have it.
    public class OrbQuest : CampQuest
    {
        public OrbQuest(Hero bulma, Settlement camp) : base("ce_bulma_orb", bulma, camp, 0)
        {
        }

        public override string Key => CampHunt.Bulma;

        public override string TextGroup => "ce_orb";

        protected override void GiveReward()
        {
            GiveItem("ce_star_orb");
        }
    }
}
