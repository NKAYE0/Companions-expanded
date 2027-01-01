using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.Source.Missions.Handlers;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Django's last bounty: kill a visiting lord and everyone at his feast.
    public class FeastQuest : StagedQuest
    {
        public const int NotFought = 0;
        public const int Clean = 1;
        public const int Fled = 2;
        public const int Caught = 3;

        private const int Bounty = 200000;

        // How long the hall stays on its guard after a failed attempt, in hours.
        private const int RestHours = 24;

        // A random town is picked from this many of the nearest.
        private const int NearbyTowns = 6;

        [SaveableField(1)]
        private readonly Settlement _town;

        [SaveableField(2)]
        private MobileParty _guests;

        [SaveableField(3)]
        private int _outcome;

        [SaveableField(4)]
        private CampaignTime _nextTry;

        public FeastQuest(Hero django, Settlement town) : base("django_feast", django, Bounty)
        {
            _town = town;
            _nextTry = CampaignTime.Now;
        }

        public override string Key => "feast";

        public override string TextGroup => "ce_bounty";

        public override string Prefix => "feast_";

        internal override Settlement Place => _town;

        internal override MobileParty FearlessParty => _guests;

        public MobileParty Guests => _guests;

        // How the last attempt ended.
        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        public bool CanTry => _nextTry.IsPast;

        // The map's own town for the feast, or a random one not too far from the player.
        internal static Settlement FindTown()
        {
            return QuestCamps.FindTown("feast")
                ?? Settlement.All.Where(s => s.IsTown && s != Settlement.CurrentSettlement && s.OwnerClan != Clan.PlayerClan && !s.MapFaction.IsAtWarWith(Clan.PlayerClan.MapFaction))
                    .OrderBy(s => s.GetPosition2D.DistanceSquared(MobileParty.MainParty.GetPosition2D)).Take(NearbyTowns).ToList().GetRandomElement()
                ?? Settlement.All.First(s => s.IsTown);
        }

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(_town);
        }

        // Fills the hall: the lord, his guests and his guards.
        public void Gather()
        {
            SendHome();
            _outcome = NotFought;
            _guests = QuestArmy.Spawn("ce_feast", Text("feast_party"), _town, _town.GatePosition);
            Add("ce_feast_lord", 1);
            Add("ce_feast_guest", 8);
            Add("ce_feast_lady", 7);
            foreach (KeyValuePair<CharacterObject, int> guard in FindGuards())
                _guests.MemberRoster.AddToCounts(guard.Key, guard.Value);
            _guests.CurrentSettlement = _town;
        }

        private void Add(string id, int count)
        {
            CharacterObject person = MBObjectManager.Instance.GetObject<CharacterObject>(id);
            if (person == null)
                SubModule.Log("feast guest not found: " + id);
            else
                _guests.MemberRoster.AddToCounts(person, count);
        }

        // Ten good soldiers of the town's own people.
        private IEnumerable<KeyValuePair<CharacterObject, int>> FindGuards()
        {
            const int Guards = 10;
            List<CharacterObject> soldiers = CharacterHelper.GetTroopTree(_town.Culture.BasicTroop, 4f, 5f).Where(t => !t.IsMounted).Distinct().OrderBy(t => t.IsRanged).Take(4).ToList();
            if (soldiers.Count == 0)
                soldiers.Add(MBObjectManager.Instance.GetObject<CharacterObject>("imperial_legionary"));
            for (int i = 0; i < soldiers.Count; i++)
                yield return new KeyValuePair<CharacterObject, int>(soldiers[i], Guards / soldiers.Count + (i < Guards % soldiers.Count ? 1 : 0));
        }

        public void SendHome()
        {
            QuestArmy.Disband(_guests);
            _guests = null;
        }

        public void Rest()
        {
            _nextTry = CampaignTime.HoursFromNow(RestHours);
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Bounty);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 10);
        }

        protected override void CleanUp()
        {
            SendHome();
        }
    }

    // The attack on the feast, from the town menu to the way out.
    internal static class FeastFight
    {
        private const string TownMenu = "town";
        private const string AfterMenu = "ce_feast_after";
        private const string TextGroup = "ce_bounty";
        private const int MostTroops = 10;

        // Enough to be locked up in a town that is not at war with the player.
        private const float CrimeWhenCaught = 40f;

        // The halls that have places for the guests to stand.
        private const string FallbackHall = "empire_castle_keep_a_l2_interior";
        private static readonly Regex GoodHall = new Regex("^(aserai|battania|empire|european|khuzait|sturgia)_castle_keep_a_l[123]_interior$");

        // True while the fight is being set up, so the timer joins the right scene.
        private static bool _isStarting;

        private static FeastQuest Running => CompanionQuest.Running<FeastQuest>();

        public static void AddMenus(CampaignGameStarter starter)
        {
            starter.AddGameMenuOption(TownMenu, "ce_feast_enter", "{=!}{CE_FEAST_ENTER}", CanEnter, PickTroops, false, 5);
            starter.AddGameMenu(AfterMenu, "{=!}{CE_FEAST_AFTER}", ShowResult);
            starter.AddGameMenuOption(AfterMenu, "ce_feast_go_on", "{=!}{CE_FEAST_GO_ON}", args =>
            {
                args.optionLeaveType = GameMenuOption.LeaveType.Continue;
                MBTextManager.SetTextVariable("CE_FEAST_GO_ON", QuestText.Find(TextGroup, "feast_go_on"));
                return true;
            }, _ => Leave());
        }

        private static bool CanEnter(MenuCallbackArgs args)
        {
            FeastQuest quest = Running;
            if (quest == null || !quest.IsOpen || Settlement.CurrentSettlement != quest.Place)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.HostileAction;
            MBTextManager.SetTextVariable("CE_FEAST_ENTER", QuestText.Find(TextGroup, "feast_enter"));
            if (!quest.CanTry)
                Disable(args, QuestText.Find(TextGroup, "feast_closed"));
            else if (Hero.MainHero.IsWounded)
                Disable(args, QuestText.Find("wounded"));
            else if (!quest.IsCompanionHere || quest.QuestGiver.IsWounded)
                Disable(args, QuestText.Find("missing").SetTextVariable("HERO", quest.QuestGiver.Name));
            return true;
        }

        private static void Disable(MenuCallbackArgs args, TextObject reason)
        {
            args.IsEnabled = false;
            args.Tooltip = reason;
        }

        // The player and Django always go. The strongest of the rest are suggested.
        private static void PickTroops(MenuCallbackArgs args)
        {
            List<CharacterObject> team = new List<CharacterObject> { CharacterObject.PlayerCharacter, Running.QuestGiver.CharacterObject };
            int most = MostTroops + 1;
            FlattenedTroopRoster others = MobileParty.MainParty.MemberRoster.ToFlattenedRoster();
            others.RemoveIf(t => t.IsWounded || team.Contains(t.Troop));
            TroopRoster picked = TroopRoster.CreateDummyTroopRoster();
            foreach (CharacterObject member in team)
                picked.AddToCounts(member, 1);
            picked.Add(MobilePartyHelper.GetStrongestAndPriorTroops(others, most - team.Count, false));
            args.MenuContext.OpenTroopSelection(MobileParty.MainParty.MemberRoster, picked, troop => !team.Contains(troop), Fight, most, team.Count);
        }

        private static void Fight(TroopRoster troops)
        {
            FeastQuest quest = Running;
            if (quest == null)
                return;
            quest.Gather();
            PlayerEncounter.RestartPlayerEncounter(quest.Guests.Party, PartyBase.MainParty, false, false);
            PlayerEncounter.StartBattle();
            GameMenu.ActivateGameMenu(AfterMenu);
            _isStarting = true;
            FeastHall.Open(() => CampaignMission.OpenSiegeLordsHallFightMission(FindHall(quest.Place), troops.ToFlattenedRoster()));
        }

        private static string FindHall(Settlement town)
        {
            string hall = town.LocationComplex?.GetLocationWithId("lordshall")?.GetSceneName(town.Town.GetWallLevel());
            return hall != null && GoodHall.IsMatch(hall) ? hall : FallbackHall;
        }

        // Adds the time limit to the fight in the hall.
        public static void AddTo(Mission mission)
        {
            if (!_isStarting)
                return;
            _isStarting = false;
            FeastHall.AddTo(mission);
            mission.AddMissionBehavior(new FeastTimer());
        }

        // Shown behind the fight, and again once it is over.
        private static void ShowResult(MenuCallbackArgs args)
        {
            FeastQuest quest = Running;
            int outcome = quest?.Outcome ?? FeastQuest.NotFought;
            args.MenuContext.SetBackgroundMeshName(Settlement.CurrentSettlement?.SettlementComponent.WaitMeshName ?? "encounter_win");
            string words = outcome == FeastQuest.Clean ? "feast_after_won" : outcome == FeastQuest.Caught ? "feast_after_caught" : "feast_after_fled";
            MBTextManager.SetTextVariable("CE_FEAST_AFTER", QuestText.Find(TextGroup, words));
            if (outcome != FeastQuest.NotFought && PlayerEncounter.Battle != null)
                PlayerEncounter.Current.FinalizeBattle();
        }

        // Puts the player back in the town, or in its dungeon.
        private static void Leave()
        {
            FeastQuest quest = Running;
            if (PlayerEncounter.Current != null)
            {
                if (PlayerEncounter.Battle != null)
                    PlayerEncounter.Current.FinalizeBattle();
                PlayerEncounter.Finish(false);
            }
            if (quest == null)
                return;
            quest.SendHome();
            Settlement town = quest.Place;
            EncounterManager.StartSettlementEncounter(MobileParty.MainParty, town);
            if (quest.Outcome == FeastQuest.Clean)
            {
                quest.Win();
                return;
            }
            quest.Rest();
            if (quest.Outcome != FeastQuest.Caught || town.OwnerClan == Clan.PlayerClan)
                return;
            PlayerEncounter.LeaveSettlement();
            PlayerEncounter.Finish();
            ChangeCrimeRatingAction.Apply(town.MapFaction, CrimeWhenCaught);
            TakePrisonerAction.Apply(town.Party, Hero.MainHero);
        }

        // Counts down until the town guard arrives, and remembers how the fight ended.
        private class FeastTimer : MissionLogic
        {
            private const float Limit = 150f;
            private static readonly int[] Warnings = { 60, 30, 10 };

            private float _started = -1f;
            private int _warned;
            private bool _isTimeUp;
            private bool _wasHere;

            public override void OnMissionTick(float dt)
            {
                if (_started < 0f)
                {
                    if (Agent.Main == null)
                        return;
                    _wasHere = true;
                    _started = Mission.CurrentTime;
                    // Nobody else follows the player in.
                    Mission.GetMissionBehavior<LordsHallFightMissionController>()?.StopSpawner(BattleSideEnum.Attacker);
                    Say(QuestText.Find(TextGroup, "feast_begins"));
                    return;
                }
                if (_isTimeUp || Mission.MissionResult != null)
                    return;

                float left = Limit - (Mission.CurrentTime - _started);
                if (_warned < Warnings.Length && left <= Warnings[_warned])
                    Say(QuestText.Find(TextGroup, "feast_time").SetTextVariable("COUNT", Warnings[_warned++]));
                if (left > 0f)
                    return;
                _isTimeUp = true;
                Mission.EndMission();
            }

            private static void Say(TextObject text)
            {
                MBInformationManager.AddQuickInformation(text, 0, Running?.QuestGiver?.CharacterObject);
            }

            protected override void OnEndMission()
            {
                FeastQuest quest = Running;
                if (quest == null)
                    return;
                bool isDown = _wasHere && (Agent.Main == null || !Agent.Main.IsActive());
                if (!_isTimeUp && Mission.MissionResult?.PlayerVictory == true)
                    quest.Outcome = FeastQuest.Clean;
                else if (_isTimeUp || isDown || Mission.MissionResult?.PlayerDefeated == true)
                    quest.Outcome = FeastQuest.Caught;
                else
                    quest.Outcome = FeastQuest.Fled;
            }
        }
    }
}
