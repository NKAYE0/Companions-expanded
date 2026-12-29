using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Lady Elizabeth's quest: beat the lord she ran away from in open battle.
    public class LordBattleQuest : CompanionQuest
    {
        private const int Reward = 25000;

        private const int Waiting = 0;
        private const int Won = 1;
        private const int Settled = 2;

        [SaveableField(1)]
        private int _stage;

        [SaveableField(2)]
        private Settlement _town;

        [SaveableField(3)]
        private MobileParty _army;

        public LordBattleQuest(Hero elizabeth, Settlement town) : base("ce_elizabeth_lord", elizabeth, Reward)
        {
            _town = town;
        }

        public override string TextGroup => "ce_lord";

        public Settlement Town => _town;

        public MobileParty Army => _army;

        public bool IsWaiting => _stage == Waiting;

        public bool IsWon => _stage == Won;

        public bool IsSettled => _stage == Settled;

        public void Begin()
        {
            StartQuest();
            Muster();
            AddLog(Text("log_start").SetTextVariable("TOWN", _town.EncyclopediaLinkWithName));
        }

        // Puts the army on the map, or back to full strength if it is already there.
        public void Muster()
        {
            if (_army != null && _army.IsActive)
            {
                LordArmy.Fill(_army);
                return;
            }
            _army = LordArmy.Create(_town);
            AddTrackedObject(_army);
        }

        public void Win()
        {
            _stage = Won;
            RemoveTrackedObject(_army);
            AddLog(Text("log_won"));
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
            ChangeRelationAction.ApplyPlayerRelation(elizabeth, 25);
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
            LordArmy.Disband(army);
        }

        private void End(string log)
        {
            MobileParty army = _army;
            AddLog(Text(log));
            CompleteQuestWithSuccess();
            LordArmy.Disband(army);
            LordArmy.ReleaseLord();
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Reward);
        }
    }
}
