using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Runs one companion's line of quests, one after the other.
    internal abstract class StagedQuestBehavior : CampaignBehaviorBase, IReplayable
    {
        // How often the map is checked, in seconds.
        private const float CheckEvery = 0.2f;

        private readonly string _companionId;
        private readonly string _textGroup;
        private QuestStep[] _steps = new QuestStep[0];

        // The finished quests, and the last one the companion brought up.
        private string _done = "";
        private string _offered = "";

        // Hours the companion has been in the party since their last quest.
        private int _hours;

        private float _sinceCheck;
        private bool _hasFailed;
        private bool _isSpeaking;

        protected StagedQuestBehavior(string companionId, string textGroup)
        {
            _companionId = companionId;
            _textGroup = textGroup;
        }

        // True once somebody has spoken up about how the quest stands now.
        protected bool HasTalked { get; set; }

        // Every running quest of this kind, whoever it belongs to.
        public static IEnumerable<StagedQuest> All => Campaign.Current?.QuestManager?.Quests.OfType<StagedQuest>().Where(q => q.IsOngoing) ?? Enumerable.Empty<StagedQuest>();

        protected StagedQuest Quest => All.FirstOrDefault(q => _steps.Any(s => s.Key == q.Key));

        // The quests this game can have, in order.
        protected abstract QuestStep[] CreateSteps();

        // The quest that comes next, or null.
        private QuestStep Next
        {
            get
            {
                QuestStep next = Quest != null ? null : _steps.FirstOrDefault(s => !IsDone(s.Key));
                return next == null || next.FollowsOn ? null : next;
            }
        }

        protected QuestStep Offered => Next is QuestStep next && _hours >= next.Wait && next.IsPossible() ? next : null;

        // The title of a quest that is not offered yet. Used by the cheat menu.
        public TextObject Waiting => Next is QuestStep next && _hours < next.Wait && IsHere ? QuestText.Find(_textGroup, next.Prefix + "title") : null;

        public void SkipWait()
        {
            _hours = Next?.Wait ?? _hours;
        }

        // Every quest that is offered on its own. One that follows another is played by going back to the one before it.
        public virtual IEnumerable<QuestReplay> Replays => Enumerable.Range(0, _steps.Length).Where(i => !_steps[i].FollowsOn)
            .Select(i => new QuestReplay(_companionId, QuestText.Find(_textGroup, _steps[i].Prefix + "title"), () => GoTo(i)));

        // Makes one quest the next to be offered, without the wait. Those before it count as done.
        protected void GoTo(int step)
        {
            Quest?.Abandon();
            _done = string.Join(",", _steps.Take(step).Select(s => s.Key));
            _offered = "";
            _hours = step < _steps.Length ? _steps[step].Wait : 0;
            HasTalked = false;
            _isSpeaking = false;
            _hasFailed = false;
        }

        // Counts the whole line as done.
        protected void GoToEnd()
        {
            GoTo(_steps.Length);
        }

        protected Hero Companion => CompanionLoadouts.FindHero(_companionId);

        protected bool IsHere => Companion is Hero hero && QuestDialogue.IsHere(hero, _companionId);

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.TickEvent.AddNonSerializedListener(this, OnTick);
            CampaignEvents.HourlyTickEvent.AddNonSerializedListener(this, () => Try(OnHour));
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, () => Try(RefillArmy));
            CampaignEvents.MapEventEnded.AddNonSerializedListener(this, battle => Try(() => OnBattleEnded(battle)));
            CampaignEvents.OnPlayerBattleEndEvent.AddNonSerializedListener(this, battle => Try(() => OnBattleLost(battle)));
        }

        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData(_companionId + "_quests_done", ref _done);
            dataStore.SyncData(_companionId + "_quest_offered", ref _offered);
            dataStore.SyncData(_companionId + "_quest_hours", ref _hours);
            _done = _done ?? "";
            _offered = _offered ?? "";
        }

        protected void Try(Action action)
        {
            try
            {
                action();
            }
            catch (Exception e)
            {
                SubModule.Log("quest failed for " + _companionId + ": " + e);
            }
        }

        protected bool IsDone(string key)
        {
            return _done.Split(',').Contains(key);
        }

        // Adds place names to a line before a quest has begun.
        protected virtual void Fill(TextObject text)
        {
        }

        // Adds what is special about these quests, such as other people to talk to.
        protected virtual void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
        }

        // Runs often while a quest is open and nothing else is happening on the map.
        protected virtual void OnMap(StagedQuest quest)
        {
        }

        protected virtual void OnHour()
        {
            StagedQuest quest = Quest;
            if (quest == null)
            {
                if (IsHere)
                    _hours++;
                return;
            }
            if (quest.IsSettled || quest.HasCompanion || PlayerEncounter.Current != null || (quest as ArmyQuest)?.Army?.MapEvent != null)
                return;
            if (quest.IsWon)
            {
                End(quest);
                return;
            }
            // A quest that cannot be offered by itself starts again from the one before it.
            int step = Array.FindIndex(_steps, s => s.Key == quest.Key);
            if (step > 0 && _steps[step].FollowsOn)
                _done = string.Join(",", _done.Split(',').Where(k => k != _steps[step - 1].Key));
            HasTalked = false;
            _offered = "";
            quest.LoseCompanion();
        }

        // The enemy's losses are replaced every day.
        private void RefillArmy()
        {
            if (Quest is ArmyQuest quest && quest.IsHunting && PlayerEncounter.Current == null && quest.Army.MapEvent == null)
                quest.Muster();
        }

        private void OnBattleEnded(MapEvent battle)
        {
            if (!battle.IsPlayerMapEvent || !battle.HasWinner || battle.WinningSide != battle.PlayerSide)
                return;
            OnWin(battle);
            if (!(Quest is ArmyQuest quest) || !quest.IsHunting || !battle.InvolvedParties.Contains(quest.Army.Party))
                return;
            HasTalked = false;
            quest.OnVictory();
        }

        // The player has won a battle of any kind.
        protected virtual void OnWin(MapEvent battle)
        {
        }

        // Getting away is not a defeat.
        private void OnBattleLost(MapEvent battle)
        {
            if (Quest is ArmyQuest quest && quest.IsHunting && battle.HasWinner && !battle.EndedByRetreat
                && battle.WinningSide != battle.PlayerSide && battle.InvolvedParties.Contains(quest.Army.Party))
                quest.OnDefeat();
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
                SubModule.Log("quest check failed for " + _companionId + ": " + e);
            }
        }

        private void CheckMap()
        {
            StagedQuest quest = Quest;
            if (quest == null)
            {
                BringUpNext();
                return;
            }
            if (quest is ArmyQuest army && army.IsHunting)
                army.Hunt();
            if (!QuestMap.IsFree())
                return;
            if (quest.IsSettled)
                End(quest);
            else if (!quest.IsWon)
                OnMap(quest);
            else if (!HasTalked && IsHere)
                Speak(quest.QuestGiver.CharacterObject);
        }

        // Somebody speaks up once, without being asked.
        protected void Speak(CharacterObject person)
        {
            HasTalked = true;
            QuestMap.Talk(person);
        }

        private void BringUpNext()
        {
            QuestStep next = Next;
            if (next == null || !next.IsVolunteered || _offered == next.Key || !IsHere || !QuestMap.IsFree() || Offered == null)
                return;
            _offered = next.Key;
            _isSpeaking = true;
            QuestMap.Talk(Companion);
        }

        protected void End(StagedQuest quest)
        {
            _done += (_done.Length == 0 ? "" : ",") + quest.Key;
            _hours = 0;
            HasTalked = false;
            quest.Finish();
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            _steps = CreateSteps();
            QuestDialogue lines = new QuestDialogue(starter, _textGroup, _companionId, text =>
            {
                Fill(text);
                Quest?.Fill(text);
            });
            foreach (QuestStep step in _steps)
            {
                if (!step.FollowsOn && step.IsOffered)
                    lines.AddOffer(() => Offered == step, () => step.Create(Hero.OneToOneConversationHero).Begin(), step.Prefix,
                        () => Offered == step && (!step.IsVolunteered || _offered == step.Key));
                if (step.IsVolunteered)
                    lines.Npc(step.Prefix + "speak", QuestDialogue.Start, "ce_" + step.Prefix + "story", () => lines.IsTalking && _isSpeaking && Offered == step, () => _isSpeaking = false);
                lines.AddReminder(() => Quest?.Key == step.Key ? Quest.Reminder : null, step.Prefix, step.Reminders);
                if (!step.EndsAtOnce)
                    lines.AddEnding(() => Quest?.Key == step.Key && Quest.IsWon, () => Quest?.Settle(), step.Prefix);
            }
            Try(() => AddLines(starter, lines));
        }

        // What the leader of a quest's army says before the battle.
        protected void AddLeader(QuestDialogue lines, string prefix)
        {
            lines.Npc(prefix + "leader", QuestDialogue.Start, "ce_" + prefix + "challenge",
                () => Quest is ArmyQuest quest && quest.IsHunting && CharacterObject.OneToOneConversationCharacter?.StringId == quest.Plan.LeaderId);
            lines.Player(prefix + "fight", "ce_" + prefix + "challenge", QuestDialogue.Close);
        }
    }
}
