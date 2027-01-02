using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Rodrick Storm's quest: raise the last loyal men of the Stormlands, then beat the host that Aegon sends after them.
    public class StormQuest : ArmyQuest
    {
        private const int Calling = 0;
        private const int Raised = 1;

        // How long Rodrick needs to find his old friends, in days.
        private const int CallDays = 5;

        private const int Gratitude = 100;

        private const string AegonKingdom = "valyrian";
        private const string AegonClan = "ROTclan_84";

        [SaveableField(1)]
        private CampaignTime _answer;

        public StormQuest(Hero rodrick) : base("rodrick_storm", rodrick, 0)
        {
        }

        public override string Key => "storm";

        public override string TextGroup => "ce_storm";

        internal override QuestArmy Plan => QuestArmy.StormHost;

        // Storm's End.
        internal static Settlement Seat => CompanionLoadouts.IsRotActive ? QuestCamps.FindPlace("storm") : null;

        internal static Kingdom Aegon => Kingdom.All.FirstOrDefault(k => k.StringId == AegonKingdom);

        // Nobody rides against the king they serve.
        internal static bool IsPlayerWithAegon => Clan.PlayerClan.Kingdom != null && Clan.PlayerClan.Kingdom == Aegon;

        // True while Aegon holds Storm's End, and the player does not serve him.
        internal static bool HasFallen => Aegon is Kingdom aegon && !aegon.IsEliminated && Seat?.MapFaction == aegon && !IsPlayerWithAegon;

        internal static TaleWorlds.Core.Banner FindBanner()
        {
            return (Clan.All.FirstOrDefault(c => c.StringId == AegonClan) ?? Aegon?.RulingClan)?.Banner;
        }

        internal override Settlement Home => Seat;

        internal override Settlement Place => IsCalling ? null : Seat;

        public bool IsCalling => Stage == Calling;

        // True once the answers have come back.
        public bool IsAnswered => IsCalling && _answer.IsPast;

        public override string Reminder => !IsOpen ? null : IsCalling ? "reminded" : "reminded_host";

        internal override bool HasShortcut => IsCalling;

        internal override void TakeShortcut()
        {
            _answer = CampaignTime.Now;
        }

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", Seat.EncyclopediaLinkWithName).SetTextVariable("LEADER", StormClan.LeaderName);
        }

        public override void Begin()
        {
            HandOver();
            _answer = CampaignTime.DaysFromNow(CallDays);
            base.Begin();
        }

        // The Stormborn raise their banner, and Aegon's host comes to tear it down.
        public void Raise()
        {
            if (!IsCalling)
                return;
            Stage = Raised;
            Clan clan = StormClan.Find() ?? StormClan.Found(Seat);
            bool isNewWar = GoToWar(clan);
            Muster();
            AddQuietLog(Line("log_raised"));
            if (isNewWar)
                AddQuietLog(Line("log_war"));
        }

        // The player goes to war as well, unless somebody else decides that for them.
        internal static bool GoToWar(Clan clan)
        {
            Kingdom aegon = Aegon;
            if (aegon == null || aegon.IsEliminated)
                return false;
            if (!clan.MapFaction.IsAtWarWith(aegon))
                DeclareWarAction.ApplyByDefault(clan.MapFaction, aegon);
            Kingdom own = Clan.PlayerClan.Kingdom;
            if (own != null && own.RulingClan != Clan.PlayerClan || own == aegon || Clan.PlayerClan.MapFaction.IsAtWarWith(aegon))
                return false;
            DeclareWarAction.ApplyByDefault(Clan.PlayerClan.MapFaction, aegon);
            return true;
        }

        internal static bool IsAtWar => Aegon is Kingdom aegon && Clan.PlayerClan.MapFaction.IsAtWarWith(aegon);

        // Gives Storm's End to Aegon when the quest is played from the cheat menu without his invasion.
        internal static void HandOver()
        {
            if (Aegon is Kingdom aegon && !aegon.IsEliminated && aegon.Leader != null && Seat.MapFaction != aegon)
                ChangeOwnerOfSettlementAction.ApplyByDefault(aegon.Leader, Seat);
        }

        // Both sides are at full strength again.
        public override void Muster()
        {
            base.Muster();
            if (Hero.MainHero.IsPrisoner || !(StormClan.Find() is Clan clan))
                return;
            StormClan.Call(clan, StormClan.SmallHost);
            StormClan.Follow(clan);
        }

        public void KeepTogether()
        {
            if (IsHunting && !Hero.MainHero.IsPrisoner && StormClan.Find() is Clan clan)
                StormClan.Follow(clan);
        }

        // The Stormborn stand beside the player when the battle begins.
        public void OnBattleStarted(MapEvent battle)
        {
            if (IsHunting && battle.IsPlayerMapEvent && battle.InvolvedParties.Contains(Army.Party) && StormClan.Find() is Clan clan)
                StormClan.Join(clan);
        }

        public override void OnVictory()
        {
            base.OnVictory();
            if (StormClan.Find()?.Leader is Hero leader)
                ChangeRelationAction.ApplyPlayerRelation(leader, Gratitude);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 50);
        }

        protected override void CleanUp()
        {
            base.CleanUp();
            if (StormClan.Find() is Clan clan)
                StormClan.Release(clan);
        }
    }

    // Waits for Aegon to take Storm's End, then runs Rodrick Storm's quests.
    internal class StormQuestBehavior : StagedQuestBehavior
    {
        // How long Rodrick broods before he speaks up, in days.
        private const int DaysAfterFall = 3;

        // The day Storm's End was lost, or less than zero while it is not.
        private float _fallenOn = -1f;

        // True when the cheat menu has made the quest ready without the invasion.
        private bool _isForced;

        private bool _isRaising;

        public StormQuestBehavior() : base("ce_rodrick", "ce_storm")
        {
        }

        private StormQuest Running => Quest as StormQuest;

        private StormSiegeQuest Siege => Quest as StormSiegeQuest;

        private bool IsReady => _isForced || StormQuest.HasFallen && _fallenOn >= 0f && Today >= _fallenOn + DaysAfterFall;

        private static float Today => (float)CampaignTime.Now.ToDays;

        protected override QuestStep[] CreateSteps()
        {
            if (StormQuest.Seat == null)
                return new QuestStep[0];
            return new[]
            {
                new QuestStep("storm", "", hero => new StormQuest(hero)) { IsVolunteered = true, IsPossible = () => IsReady, Reminders = new[] { "reminded", "reminded_host" } },
                // The leader of the Stormborn brings this one up as soon as the first is over.
                new QuestStep(StormSiegeQuest.QuestKey, "siege_", hero => new StormSiegeQuest(hero)) { IsOffered = false, IsPossible = () => StormQuest.HasFallen && StormClan.Find() != null,
                    Reminders = new[] { "reminded", "reminded_ready", "reminded_march" } }
            };
        }

        // Played again from the cheat menu, the quests do not wait for the invasion.
        public override IEnumerable<QuestReplay> Replays => base.Replays.Select((r, i) => new QuestReplay(r.CompanionId, r.Title, () =>
        {
            r.Restart();
            if (i == 0)
            {
                _isForced = true;
                return;
            }
            if (StormClan.Find() == null)
                StormClan.Found(StormQuest.Seat);
            StormQuest.HandOver();
        }));

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.MapEventStarted.AddNonSerializedListener(this, (battle, attacker, defender) => Try(() =>
            {
                Running?.OnBattleStarted(battle);
                Siege?.OnBattleStarted(battle);
            }));
            CampaignEvents.OnPlayerSiegeStartedEvent.AddNonSerializedListener(this, () => Try(() => Siege?.OnSiegeStarted()));
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, () => Try(() => Siege?.Refill()));
            CampaignEvents.OnSettlementOwnerChangedEvent.AddNonSerializedListener(this, (town, openToClaim, owner, oldOwner, capturer, detail) => Try(() => OnNewOwner(town, owner, capturer)));
        }

        public override void SyncData(IDataStore dataStore)
        {
            base.SyncData(dataStore);
            dataStore.SyncData("ce_storm_fallen_on", ref _fallenOn);
            dataStore.SyncData("ce_storm_forced", ref _isForced);
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", StormQuest.Seat?.Name).SetTextVariable("LEADER", StormClan.LeaderName).SetTextVariable("NAME", Hero.OneToOneConversationHero?.Name);
        }

        // Storm's End has left Aegon's hands.
        private void OnNewOwner(Settlement town, Hero owner, Hero capturer)
        {
            if (town != StormQuest.Seat || Siege?.IsOpen != true || owner?.MapFaction == StormQuest.Aegon)
                return;
            if (!Siege.IsNew && StormSiegeQuest.IsTakenByPlayer(capturer))
            {
                HasTalked = false;
                Siege.Win();
                return;
            }
            Siege.OnFreedByOthers();
            GoToEnd();
        }

        protected override void OnHour()
        {
            if (!StormQuest.HasFallen)
                _fallenOn = -1f;
            else if (_fallenOn < 0f)
                _fallenOn = Today;
            base.OnHour();
            Running?.KeepTogether();
            Siege?.Tick();
            if (Quest == null && IsHere && QuestMap.IsFree() && Offered?.Key == StormSiegeQuest.QuestKey)
                new StormSiegeQuest(Companion).Begin();
        }

        // The leader of the Stormborn names the day, and later waits at the meeting place.
        private void MeetLeader(StormSiegeQuest siege)
        {
            siege.OnMap();
            if (siege.IsWaiting && !siege.IsAtMeeting)
                HasTalked = false;
            else if (!HasTalked && (siege.IsNew || siege.IsWaiting) && StormClan.Find()?.Leader is Hero leader)
                Speak(leader.CharacterObject);
        }

        private static bool IsLeader => StormClan.Find()?.Leader is Hero leader && leader == Hero.OneToOneConversationHero;

        protected override void OnMap(StagedQuest quest)
        {
            if (quest is StormSiegeQuest siege)
                MeetLeader(siege);
            if (!(quest is StormQuest storm) || !storm.IsAnswered || !IsHere || StormQuest.IsPlayerWithAegon)
                return;
            storm.Raise();
            _isForced = false;
            _isRaising = true;
            Speak(storm.QuestGiver.CharacterObject);
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            if (StormQuest.Seat == null)
                return;
            StormClan.Dress();
            QuestTroops.Equip(QuestArmy.StormHost.LeaderId, null, GoldenCaptain);
            AddLeader(lines, "");

            lines.Npc("raised", QuestDialogue.Start, "ce_raised", () => lines.IsTalking && _isRaising);
            lines.Player("raised_ask", "ce_raised", "ce_host");
            lines.Npc("raised_host", "ce_host", "ce_raised_end");
            lines.Player("raised_ride", "ce_raised_end", QuestDialogue.Close, null, () => _isRaising = false);

            lines.Npc("siege_news", QuestDialogue.Start, "ce_siege_news", () => IsLeader && Siege?.IsNew == true);
            lines.Player("siege_ask", "ce_siege_news", "ce_siege_plan");
            lines.Npc("siege_plan", "ce_siege_plan", "ce_siege_date");
            lines.Player("siege_soon", "ce_siege_date", "ce_siege_agreed", null, () => Siege?.Agree(StormSiegeQuest.SoonDays));
            lines.Player("siege_later", "ce_siege_date", "ce_siege_agreed", null, () => Siege?.Agree(StormSiegeQuest.LateDays));
            lines.Npc("siege_agreed", "ce_siege_agreed", QuestDialogue.Close);

            lines.Npc("siege_meet", QuestDialogue.Start, "ce_siege_met", () => IsLeader && Siege?.IsWaiting == true && !Siege.HasLost);
            lines.Npc("siege_meet_again", QuestDialogue.Start, "ce_siege_met", () => IsLeader && Siege?.IsWaiting == true && Siege.HasLost);
            lines.Player("siege_march", "ce_siege_met", "ce_siege_marching");
            lines.Player("siege_wait", "ce_siege_met", "ce_siege_waiting");
            lines.Npc("siege_marching", "ce_siege_marching", QuestDialogue.Close, null, () => Later.Run(() => Siege?.March()));
            lines.Npc("siege_waiting", "ce_siege_waiting", QuestDialogue.Close);

            lines.Player("join", QuestDialogue.MainOptions, "ce_joining", CanAskToJoin, null, () => StormClan.CanJoin(Clan.PlayerClan.Kingdom) && Clan.PlayerClan.Kingdom != null ? null : "join_no_kingdom");
            lines.Npc("joined", "ce_joining", "ce_joined");
            lines.Player("join_thanks", "ce_joined", QuestDialogue.Close, null, () => Later.Run(Join));
        }

        private static readonly Dictionary<TaleWorlds.Core.EquipmentIndex, string> GoldenCaptain = new Dictionary<TaleWorlds.Core.EquipmentIndex, string>
        {
            { TaleWorlds.Core.EquipmentIndex.Weapon0, "golden_company_sword" },
            { TaleWorlds.Core.EquipmentIndex.Weapon1, "golden_company_shield" },
            { TaleWorlds.Core.EquipmentIndex.Weapon2, "golden_company_spear" },
            { TaleWorlds.Core.EquipmentIndex.Head, "golden_company_helmet" },
            { TaleWorlds.Core.EquipmentIndex.Body, "golden_company_armor" },
            { TaleWorlds.Core.EquipmentIndex.Cape, "golden_company_shoulders" },
            { TaleWorlds.Core.EquipmentIndex.Leg, "golden_company_boots2" }
        };

        // Once Aegon's host is beaten, the leader of the Stormborn follows the player without a price.
        private bool CanAskToJoin()
        {
            Hero leader = Hero.OneToOneConversationHero;
            return leader != null && StormClan.IsIt(leader.Clan) && leader.Clan.Leader == leader && !StormClan.IsWithPlayer(leader.Clan) && !leader.IsPrisoner
                && (IsDone("storm") && Siege == null || Siege?.IsWon == true);
        }

        private static void Join()
        {
            Kingdom kingdom = Clan.PlayerClan.Kingdom;
            if (StormClan.Find() is Clan clan && kingdom != null && StormClan.CanJoin(kingdom))
                ChangeKingdomAction.ApplyByJoinToKingdom(clan, kingdom, default(CampaignTime), true);
        }
    }
}
