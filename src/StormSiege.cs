using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.MapEvents;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.CampaignSystem.Siege;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The second part of Rodrick Storm's quest: the Stormborn gather six hundred men, meet the player, and besiege Storm's End with them.
    public class StormSiegeQuest : StagedQuest
    {
        internal const string QuestKey = "storm_siege";

        internal const int SoonDays = 10;
        internal const int LateDays = 20;

        private const int News = 0;
        private const int Gathering = 1;
        private const int Waiting = 2;
        private const int Marching = 3;

        // How long the Stormborn need to gather again after a defeat, in days.
        private const int RegroupDays = 5;

        // How close the player has to come to the meeting place.
        private const float MeetingRange = 5f;

        [SaveableField(1)]
        private CampaignTime _date;

        [SaveableField(2)]
        private bool _hasLost;

        public StormSiegeQuest(Hero rodrick) : base("rodrick_siege", rodrick, 0)
        {
        }

        public override string Key => QuestKey;

        public override string TextGroup => "ce_storm";

        public override string Prefix => "siege_";

        internal static Settlement Meeting => QuestCamps.FindPlace("storm_meet") ?? StormQuest.Seat;

        internal override Settlement Place => IsMarching ? StormQuest.Seat : Meeting;

        public bool IsNew => Stage == News;

        public bool IsWaiting => Stage == Waiting;

        public bool IsMarching => Stage == Marching;

        // True when the Stormborn have been beaten before Storm's End.
        public bool HasLost => _hasLost;

        public bool IsAtMeeting => MobileParty.MainParty.GetPosition2D.Distance(Meeting.GatePosition.ToVec2()) < MeetingRange;

        public override string Reminder => !IsOpen || IsNew ? null : IsMarching ? "reminded_march" : IsWaiting ? "reminded_ready" : "reminded";

        internal override bool HasShortcut => Stage == Gathering;

        internal override void TakeShortcut()
        {
            _date = CampaignTime.Now;
        }

        internal override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", StormQuest.Seat.EncyclopediaLinkWithName).SetTextVariable("PLACE", Meeting.EncyclopediaLinkWithName)
                .SetTextVariable("DATE", _date.ToString()).SetTextVariable("LEADER", StormClan.LeaderName);
        }

        // The journal stays quiet until the leader of the Stormborn has spoken.
        public override void Begin()
        {
            StartQuest();
        }

        // The player has chosen when to meet.
        public void Agree(int days)
        {
            if (!IsNew)
                return;
            Gather(days);
            AddQuietLog(Line("log_start"));
            AddTrackedObject(Meeting);
        }

        private void Gather(int days)
        {
            _date = CampaignTime.DaysFromNow(days);
            Stage = Gathering;
        }

        // Runs every hour.
        public void Tick()
        {
            if (!IsOpen || IsNew || !(StormClan.Find() is Clan clan))
                return;
            if (IsMarching && Hero.MainHero.IsPrisoner)
                Regroup();
            if (Stage == Gathering && _date.IsPast)
            {
                Stage = Waiting;
                StormClan.Call(clan, StormClan.GreatHost);
                AddLog(Line("log_ready"));
            }
            if (!IsMarching)
                StormClan.Gather(clan, Meeting);
            else if (IsBesieging)
                StormClan.Encamp(clan);
            else
                StormClan.Follow(clan);
        }

        private static bool IsBesieging => MobileParty.MainParty.BesiegerCamp != null && MobileParty.MainParty.BesiegedSettlement == StormQuest.Seat;

        // Runs every day. Losses are replaced until the siege begins.
        public void Refill()
        {
            if (!IsOpen || IsNew || IsBesieging || MobileParty.MainParty.MapEvent != null || !(StormClan.Find() is Clan clan))
                return;
            StormClan.Call(clan, Stage == Gathering ? StormClan.SmallHost : StormClan.GreatHost);
            if (IsMarching)
                StormClan.Follow(clan);
            else
                StormClan.Gather(clan, Meeting);
        }

        // Everybody sets out for Storm's End.
        public void March()
        {
            if (!IsWaiting || !(StormClan.Find() is Clan clan))
                return;
            Stage = Marching;
            StormQuest.GoToWar(clan);
            StormClan.Call(clan, StormClan.GreatHost);
            StormClan.Follow(clan);
            RemoveTrackedObject(Meeting);
            AddTrackedObject(StormQuest.Seat);
            AddQuietLog(Line(StormQuest.IsAtWar ? "log_march" : "log_no_war"));
        }

        // The player was captured, so the Stormborn go back to where they met and call more men.
        private void Regroup()
        {
            _hasLost = true;
            Gather(RegroupDays);
            RemoveTrackedObject(StormQuest.Seat);
            AddTrackedObject(Meeting);
            AddLog(Line("log_regroup"));
        }

        // The Stormborn pitch their tents next to the player's.
        public void OnSiegeStarted()
        {
            if (IsMarching && IsBesieging && StormClan.Find() is Clan clan)
                StormClan.Encamp(clan);
        }

        // They leave as soon as the player gives up the siege, and never storm the walls alone.
        public void OnMap()
        {
            if (IsMarching && !IsBesieging && StormClan.Find() is Clan clan && StormClan.IsEncamped(clan))
                StormClan.Follow(clan);
        }

        // They also help against Aegon's men on the way.
        public void OnBattleStarted(MapEvent battle)
        {
            if (IsMarching && battle.IsPlayerMapEvent && battle.IsFieldBattle && battle.InvolvedParties.Any(p => p.MapFaction == StormQuest.Aegon)
                && !StormQuest.IsPlayerWithAegon && StormClan.Find() is Clan clan)
                StormClan.Join(clan);
        }

        // True when Storm's End was taken by the player or with their help.
        public static bool IsTakenByPlayer(Hero capturer)
        {
            MobileParty player = MobileParty.MainParty;
            return capturer != null && (capturer.Clan == Clan.PlayerClan || StormClan.IsIt(capturer.Clan))
                || player.MapEvent?.MapEventSettlement == StormQuest.Seat || player.BesiegedSettlement == StormQuest.Seat;
        }

        // Somebody else has driven Aegon out.
        public void OnFreedByOthers()
        {
            AddLog(Line("log_freed"));
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 50);
        }

        protected override void CleanUp()
        {
            if (StormClan.Find() is Clan clan)
                StormClan.Release(clan);
        }
    }
}
