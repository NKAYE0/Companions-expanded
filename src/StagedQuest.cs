using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.Core;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // One quest in a companion's line. It is won, then talked about, then over.
    public abstract class StagedQuest : CompanionQuest
    {
        private const int Won = 100;
        private const int Settled = 101;

        // Below 100, the number means something different for each quest.
        [SaveableField(1)]
        private int _stage;

        protected StagedQuest(string id, Hero companion, int gold) : base(Dated("ce_" + id), companion, gold)
        {
        }

        // Tells the companion's quests apart.
        public abstract string Key { get; }

        // Goes in front of the names of this quest's lines.
        public virtual string Prefix => "";

        public override TextObject Title => Line("title");

        public int Stage
        {
            get => _stage;
            protected set => _stage = value;
        }

        public bool IsOpen => _stage < Won;

        public bool IsWon => _stage == Won;

        // True once the last conversation is over and the quest can end.
        public bool IsSettled => _stage == Settled;

        // Which answer the companion gives when asked what is left to do, or null for none.
        public virtual string Reminder => IsOpen ? "reminded" : null;

        // Where the player has to go next. Used by the cheat menu.
        internal virtual Settlement Place => null;

        // The fighters who never run from a battle, or null.
        internal virtual MobileParty FearlessParty => null;

        // Skips the slow part of the quest. Used by the cheat menu.
        internal virtual bool HasShortcut => false;

        internal virtual void TakeShortcut()
        {
        }

        protected TextObject Line(string id)
        {
            TextObject text = Text(Prefix + id);
            Fill(text);
            return text;
        }

        // Adds names of places and numbers to the quest's words.
        internal virtual void Fill(TextObject text)
        {
            if (Place != null)
                text.SetTextVariable("TOWN", Place.EncyclopediaLinkWithName);
        }

        public virtual void Begin()
        {
            StartQuest();
            AddQuietLog(Line("log_start"));
        }

        public void Win()
        {
            if (!IsOpen)
                return;
            AddLog(Line("log_won"));
            _stage = Won;
        }

        public void Settle()
        {
            if (IsWon)
                _stage = Settled;
        }

        // Ends the quest before paying out, so the reward can only be given once.
        public void Finish()
        {
            Hero companion = QuestGiver;
            bool isHere = HasCompanion;
            AddQuietLog(Line(isHere ? "log_done" : "log_lost"));
            CompleteQuestWithSuccess();
            CleanUp();
            GiveReward();
            if (isHere)
                Thank(companion);
        }

        // Closes the quest without failing it. It is offered again if the companion is hired back.
        public void LoseCompanion()
        {
            CompleteQuestWithCancel(Line("log_lost"));
            CleanUp();
        }

        // Takes the quest away so it can be played again. Used by the cheat menu.
        internal void Abandon()
        {
            CompleteQuestWithCancel();
            CleanUp();
        }

        // What the player gets.
        protected virtual void GiveReward()
        {
        }

        // What it does for the companion.
        protected virtual void Thank(Hero companion)
        {
        }

        // Removes what the quest put on the map.
        protected virtual void CleanUp()
        {
        }

        protected static void GiveItem(string id, int count = 1)
        {
            ItemObject item = MBObjectManager.Instance.GetObject<ItemObject>(id);
            if (item == null)
                SubModule.Log("quest reward not found: " + id);
            else
                PartyBase.MainParty.ItemRoster.AddToCounts(item, count);
        }
    }

    // A quest with an army on the map that has to be beaten in one battle.
    public abstract class ArmyQuest : StagedQuest
    {
        // How long the army leaves the player alone after a defeat, in hours.
        protected const int RestHours = 48;

        [SaveableField(1)]
        private MobileParty _army;

        protected ArmyQuest(string id, Hero companion, int gold) : base(id, companion, gold)
        {
        }

        internal abstract QuestArmy Plan { get; }

        // The place the army rides around.
        internal abstract Settlement Home { get; }

        public MobileParty Army => _army;

        public virtual bool IsHunting => IsOpen && _army != null;

        // True when the leader is not let go after the quest.
        protected virtual bool KeepsLeader => false;

        // Puts the army on the map, or back to full strength if it is already there.
        public virtual void Muster()
        {
            Muster(Home.GatePosition);
        }

        protected void Muster(CampaignVec2 near)
        {
            if (_army != null && _army.IsActive)
            {
                Plan.Fill(_army);
                return;
            }
            _army = Plan.Create(Home, near);
            AddTrackedObject(_army);
        }

        public void Hunt()
        {
            if (!_army.IsActive || _army.MapEvent != null)
                return;
            if (Hero.MainHero.IsPrisoner)
                _army.Ai.SetDoNotAttackMainParty(RestHours);
            else if (PlayerEncounter.Current != null)
                return;
            Wander();
            Plan.Hunt(_army, Home);
        }

        // Picks a new home for an army that never stays in one place.
        protected virtual void Wander()
        {
        }

        // The player has beaten the army.
        public virtual void OnVictory()
        {
            RemoveTrackedObject(_army);
            Win();
        }

        // The army has beaten the player. Runs before anyone is captured.
        public virtual void OnDefeat()
        {
        }

        protected override void CleanUp()
        {
            QuestArmy.Disband(_army);
            if (!KeepsLeader)
                Plan.ReleaseLeader();
        }
    }

    // When a quest in a companion's line is offered, and how it begins.
    internal class QuestStep
    {
        public readonly string Key;
        public readonly string Prefix;
        public readonly System.Func<Hero, StagedQuest> Create;

        public QuestStep(string key, string prefix, System.Func<Hero, StagedQuest> create)
        {
            Key = key;
            Prefix = prefix;
            Create = create;
        }

        // How long the companion rides along before the quest is offered, in hours.
        public int Wait { get; set; }

        // True when the companion brings it up without being asked.
        public bool IsVolunteered { get; set; }

        // False while the map has no place for the quest.
        public System.Func<bool> IsPossible { get; set; } = () => true;

        // True when it begins as soon as the quest before it ends.
        public bool FollowsOn { get; set; }

        // False when the companion is not the one who offers it.
        public bool IsOffered { get; set; } = true;

        // True when there is nothing left to say once it is done.
        public bool EndsAtOnce { get; set; }

        // Every answer the companion can give when asked what is left to do.
        public string[] Reminders { get; set; } = { "reminded" };
    }
}
