using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;

namespace CompanionsExpanded
{
    // Runs Lady Elizabeth's quest: her dialogue, the lord's hunt, the battle and what follows it.
    internal class LordBattleBehavior : CampaignBehaviorBase, IReplayable
    {
        public const string Quest = "elizabeth";

        private const string ElizabethId = "ce_elizabeth";
        private const float CheckEvery = 0.2f;

        private bool _isDone;
        private bool _hasTalked;
        private bool _isBeaten;
        private bool _hasFailed;
        private float _sinceCheck;

        // The lord's army stays on the map after a defeat for as long as it holds the player.
        private MobileParty _captor;

        private static LordBattleQuest Running => CompanionQuest.Running<LordBattleQuest>();

        public IEnumerable<QuestReplay> Replays
        {
            get
            {
                if (QuestCamps.FindTown(Quest) != null)
                    yield return new QuestReplay(ElizabethId, QuestText.Find("ce_lord", "title"), Reset);
            }
        }

        private void Reset()
        {
            LordBattleQuest quest = Running;
            if (quest != null)
            {
                MobileParty army = quest.Army;
                quest.CompleteQuestWithCancel();
                QuestArmy.Disband(army);
            }
            QuestArmy.Disband(_captor);
            QuestArmy.Gorse.ReleaseLeader();
            _captor = null;
            _isDone = false;
            _isBeaten = false;
            _hasTalked = false;
            _hasFailed = false;
        }

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, AddDialogue);
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, () => Try(WatchCompanion));
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, () => Try(RefillArmy));
            CampaignEvents.MapEventEnded.AddNonSerializedListener(this, OnBattleEnded);
        }

        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData("ce_elizabeth_quest_done", ref _isDone);
            dataStore.SyncData("ce_elizabeth_captor", ref _captor);
        }

        private static void Try(Action action)
        {
            try
            {
                action();
            }
            catch (Exception e)
            {
                SubModule.Log("Elizabeth's quest check failed: " + e);
            }
        }

        private void WatchCompanion()
        {
            LordBattleQuest quest = Running;
            if (quest == null || quest.IsSettled || quest.IsLost || quest.IsUndecided || quest.HasCompanion || PlayerEncounter.Current != null || quest.Army?.MapEvent != null)
                return;
            _isDone = true;
            quest.LoseCompanion();
        }

        // The lord replaces his losses overnight.
        private static void RefillArmy()
        {
            LordBattleQuest quest = Running;
            if (quest != null && quest.IsWaiting && PlayerEncounter.Current == null && quest.Army?.MapEvent == null)
                quest.Muster();
        }

        private void OnBattleEnded(MapEvent battle)
        {
            LordBattleQuest quest = Running;
            if (quest == null || !quest.IsWaiting || quest.Army == null || !battle.IsPlayerMapEvent || !battle.HasWinner || !battle.InvolvedParties.Contains(quest.Army.Party))
                return;
            _hasTalked = false;
            // Getting away also counts as a win for the lord, so the quest is only lost once the player is a prisoner.
            _isBeaten = battle.WinningSide != battle.PlayerSide;
            if (!_isBeaten)
                quest.Win();
        }

        private void OnTick(float dt)
        {
            _sinceCheck += dt;
            if (_hasFailed || _sinceCheck < CheckEvery)
                return;
            _sinceCheck = 0f;
            try
            {
                CheckMap();
            }
            catch (Exception e)
            {
                // Stops trying until the save is loaded again.
                _hasFailed = true;
                SubModule.Log("Elizabeth's quest failed: " + e);
            }
        }

        private void CheckMap()
        {
            LordBattleQuest quest = Running;
            if (quest == null)
            {
                SendCaptorAway();
                return;
            }
            if (quest.IsWaiting)
            {
                WatchLord(quest);
                return;
            }
            if (quest.IsLost)
            {
                EndInDefeat(quest);
                return;
            }
            if (!QuestMap.IsFree())
                return;

            if (quest.IsUndecided)
            {
                if (_hasTalked)
                    return;
                _hasTalked = true;
                QuestMap.Talk(QuestArmy.Gorse.Leader);
            }
            else if (quest.IsSettled)
            {
                _isDone = true;
                quest.Finish();
            }
            else if (!_hasTalked && QuestDialogue.IsHere(quest.QuestGiver, ElizabethId))
            {
                _hasTalked = true;
                QuestMap.Talk(quest.QuestGiver);
            }
        }

        private void WatchLord(LordBattleQuest quest)
        {
            if (quest.Army == null)
                return;
            // Giving up without a fight counts as a defeat too.
            if (Hero.MainHero.IsPrisoner && (_isBeaten || Hero.MainHero.PartyBelongedToAsPrisoner == quest.Army.Party))
            {
                quest.Lose();
                return;
            }
            if (!quest.Army.IsActive || quest.Army.MapEvent != null || PlayerEncounter.Current != null)
                return;
            _isBeaten = false;
            QuestArmy.Gorse.Hunt(quest.Army, quest.Town);
        }

        private void EndInDefeat(LordBattleQuest quest)
        {
            if (PlayerEncounter.Current != null || MobileParty.MainParty.MapEvent != null || quest.Army?.MapEvent != null)
                return;
            _isDone = true;
            _captor = quest.Army;
            if (_captor != null && _captor.IsActive)
                QuestArmy.Patrol(_captor, quest.Town);
            quest.Fail();
        }

        private void SendCaptorAway()
        {
            if (_captor == null || !QuestMap.IsFree())
                return;
            QuestArmy.Disband(_captor);
            _captor = null;
        }

        private void Decide(bool isExecuted)
        {
            Running?.Decide(isExecuted);
            // Lets Elizabeth speak up next.
            _hasTalked = false;
        }

        private static bool IsLord()
        {
            return CharacterObject.OneToOneConversationCharacter?.StringId == QuestArmy.Gorse.LeaderId;
        }

        private void AddDialogue(CampaignGameStarter starter)
        {
            QuestDialogue lines = new QuestDialogue(starter, "ce_lord", ElizabethId, text =>
            {
                Settlement town = Running?.Town ?? QuestCamps.FindTown(Quest);
                if (town != null)
                    text.SetTextVariable("TOWN", town.Name);
            });
            Func<bool> canOffer = () => !_isDone && Running == null && QuestCamps.FindTown(Quest) != null;
            lines.Announce(canOffer);
            lines.Player("ask", QuestDialogue.MainOptions, "ce_story", () => lines.IsTalking && canOffer());
            lines.Npc("story", "ce_story", "ce_why");
            lines.Player("why", "ce_why", "ce_because");
            lines.Npc("because", "ce_because", "ce_place");
            lines.Npc("place", "ce_place", "ce_answer");
            lines.Player("accept", "ce_answer", "ce_accepted");
            lines.Player("refuse", "ce_answer", "ce_refused");
            lines.Npc("accepted", "ce_accepted", QuestDialogue.MainOptions, null, () => new LordBattleQuest(Hero.OneToOneConversationHero, QuestCamps.FindTown(Quest)).Begin());
            lines.Npc("refused", "ce_refused", QuestDialogue.MainOptions);

            lines.Player("remind", QuestDialogue.MainOptions, "ce_reminded", () => lines.IsTalking && Running?.IsWaiting == true);
            lines.Npc("reminded", "ce_reminded", QuestDialogue.MainOptions);

            // The lord himself, before the battle. Elizabeth gives her own answer if she is there.
            lines.Npc("lord", QuestDialogue.Start, "ce_challenge", () => IsLord() && Running?.IsWaiting == true);
            lines.Player("fight", "ce_challenge", "ce_answered");
            lines.Npc("insult", "ce_answered", "ce_rage", () => IsElizabethHere());
            lines.Npc("defiance", "ce_answered", QuestDialogue.Close, () => !IsElizabethHere(), () => Running?.Insult(false));
            lines.Npc("rage", "ce_rage", QuestDialogue.Close, null, () => Running?.Insult(true));

            // The lord again, once he is beaten.
            lines.Npc("beaten", QuestDialogue.Start, "ce_fate", () => IsLord() && Running?.IsUndecided == true);
            lines.Player("execute", "ce_fate", "ce_executed");
            lines.Player("ransom", "ce_fate", "ce_ransomed");
            lines.Npc("executed", "ce_executed", QuestDialogue.Close, null, () => Decide(true));
            lines.Npc("ransomed", "ce_ransomed", QuestDialogue.Close, null, () => Decide(false));

            // Elizabeth reacts to the choice, and the quest ends.
            lines.Npc("won_executed", QuestDialogue.Start, "ce_thanks", () => lines.IsTalking && IsOver() && Running.WasExecuted);
            lines.Npc("won_ransomed", QuestDialogue.Start, "ce_thanks", () => lines.IsTalking && IsOver() && !Running.WasExecuted);
            lines.Player("thanks", "ce_thanks", QuestDialogue.Close, null, () => Running?.Settle());
        }

        private static bool IsElizabethHere()
        {
            return Running != null && QuestDialogue.IsHere(Running.QuestGiver, ElizabethId);
        }

        private static bool IsOver()
        {
            return Running != null && Running.IsWon && !Running.IsUndecided;
        }
    }
}
