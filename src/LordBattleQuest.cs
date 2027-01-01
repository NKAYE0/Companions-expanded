using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Library;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Lady Elizabeth's quest: beat the lord she ran away from, then decide what happens to him.
    public class LordBattleQuest : CompanionQuest
    {
        private const int Purse = 15000;
        private const int Ransom = 50000;
        private const int ExecutionThanks = 60;
        private const int RansomThanks = 20;

        private const int Waiting = 0;
        private const int Won = 1;
        private const int Settled = 2;
        private const int Lost = 3;

        private const int Undecided = 0;
        private const int Executed = 1;
        private const int Ransomed = 2;

        [SaveableField(1)]
        private int _stage;

        [SaveableField(2)]
        private Settlement _town;

        [SaveableField(3)]
        private MobileParty _army;

        // What the player did with the lord.
        [SaveableField(4)]
        private int _fate;

        // True when Elizabeth was there to insult the lord before the battle.
        [SaveableField(5)]
        private bool _isInsulted;

        public LordBattleQuest(Hero elizabeth, Settlement town) : base(Dated("ce_elizabeth_lord"), elizabeth, 0)
        {
            _town = town;
        }

        public override string TextGroup => "ce_lord";

        public Settlement Town => _town;

        public MobileParty Army => _army;

        public bool IsWaiting => _stage == Waiting;

        public bool IsWon => _stage == Won;

        public bool IsSettled => _stage == Settled;

        public bool IsLost => _stage == Lost;

        // True while the beaten lord waits to hear what happens to him.
        public bool IsUndecided => IsWon && _fate == Undecided;

        public bool WasExecuted => _fate == Executed;

        public void Begin()
        {
            StartQuest();
            Muster();
            AddQuietLog(Text("log_start").SetTextVariable("TOWN", _town.EncyclopediaLinkWithName));
        }

        // Puts the army on the map, or back to full strength if it is already there.
        public void Muster()
        {
            if (_army != null && _army.IsActive)
            {
                QuestArmy.Gorse.Fill(_army);
                return;
            }
            _army = QuestArmy.Gorse.Create(_town, _town.GatePosition);
            AddTrackedObject(_army);
        }

        public void Insult(bool isInsulted)
        {
            _isInsulted = isInsulted;
        }

        public void Win()
        {
            _stage = Won;
            RemoveTrackedObject(_army);
            AddLog(Text("log_won"));
        }

        public void Lose()
        {
            _stage = Lost;
        }

        // The lord is never seen again, whatever the player decides.
        public void Decide(bool isExecuted)
        {
            _fate = isExecuted ? Executed : Ransomed;
            QuestArmy.Gorse.ReleaseLeader();
            AddLog(Text(isExecuted ? "log_executed" : "log_ransomed"));
        }

        public void Settle()
        {
            _stage = Settled;
        }

        // Ends the quest before paying out, so the reward can only be given once. Runs after the conversation has closed.
        public void Finish()
        {
            Hero elizabeth = QuestGiver;
            End("log_done");
            ChangeRelationAction.ApplyPlayerRelation(elizabeth, WasExecuted ? ExecutionThanks : RansomThanks);
        }

        // Ends the quest when Elizabeth has died or left. A battle already won still pays.
        public void LoseCompanion()
        {
            if (IsWon)
            {
                End("log_alone");
                return;
            }
            MobileParty army = _army;
            CompleteQuestWithFail(Text("log_lost"));
            QuestArmy.Disband(army);
        }

        // Ends the quest after a defeat. The lord kills Elizabeth if she insulted him.
        public void Fail()
        {
            Hero elizabeth = QuestGiver;
            bool isKilled = _isInsulted && HasCompanion;
            CompleteQuestWithFail(Text(isKilled ? "log_killed" : "log_beaten"));
            if (!isKilled)
                return;

            KillCharacterAction.ApplyByMurder(elizabeth);
            // Some players turn off deaths, so she is taken out of the game another way.
            if (elizabeth.IsAlive)
                KillCharacterAction.ApplyByRemove(elizabeth);
            InformationManager.ShowInquiry(new InquiryData(Text("killed_title").ToString(), Text("killed").ToString(), true, false, Text("killed_close").ToString(), null, null, null), true);
        }

        private void End(string log)
        {
            MobileParty army = _army;
            AddQuietLog(Text(log));
            CompleteQuestWithSuccess();
            QuestArmy.Disband(army);
            QuestArmy.Gorse.ReleaseLeader();
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, WasExecuted ? Purse : Ransom);
        }
    }
}
