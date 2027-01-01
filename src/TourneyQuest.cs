using System;
using System.Collections.Generic;
using System.Linq;
using SandBox;
using SandBox.Missions.MissionLogics;
using SandBox.Tournaments.MissionLogics;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.AgentOrigins;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.Source.Missions;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The Black Swordsman's last quest: beat his old captain in front of a crowd, and take the Dragon Slayer back.
    public class TourneyQuest : StagedQuest
    {
        internal const string Tourney = "tourney";

        public const int NotFought = 0;
        public const int Victory = 1;
        public const int Beaten = 2;
        public const int Left = 3;

        private const string Sword = "ce_dragon_slayer";

        // How long the captain refuses to fight again, in hours.
        private const int RestHours = 24;

        [SaveableField(1)]
        private readonly Settlement _town;

        [SaveableField(2)]
        private int _outcome;

        [SaveableField(3)]
        private CampaignTime _nextTry;

        public TourneyQuest(Hero swordsman, Settlement town) : base("swordsman_" + Tourney, swordsman, 0)
        {
            _town = town;
            _nextTry = CampaignTime.Now;
        }

        public override string Key => Tourney;

        public override string TextGroup => "ce_slayer";

        public override string Prefix => "tourney_";

        internal override Settlement Place => _town;

        // How the last attempt ended.
        public int Outcome
        {
            get => _outcome;
            set => _outcome = value;
        }

        public bool CanTry => !_nextTry.IsFuture;

        // The map's own town for the tourney, or any town if this map has none.
        internal static Settlement FindTown()
        {
            return QuestCamps.FindTown(Tourney) ?? Settlement.All.FirstOrDefault(s => s.IsTown);
        }

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(_town);
        }

        public void Rest()
        {
            _nextTry = CampaignTime.HoursFromNow(RestHours);
        }

        protected override void GiveReward()
        {
            GiveItem(CompanionLoadouts.IsRotActive ? Sword + "_rot" : Sword);
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 20);
        }
    }

    // The way onto the tourney field and back.
    internal static class TourneyGate
    {
        private const string AfterMenu = "ce_tourney_after";
        private const string TextGroup = "ce_slayer";

        // The field is open to everybody, even to people the town's gates are closed to.
        private static readonly string[] Menus = { "town", "town_outside" };

        private static string _cameFrom = Menus[0];

        private static TourneyQuest Running => CompanionQuest.Running<TourneyQuest>();

        public static void AddMenus(CampaignGameStarter starter)
        {
            foreach (string menu in Menus)
                starter.AddGameMenuOption(menu, "ce_tourney_enter", "{=!}{CE_TOURNEY_ENTER}", CanEnter, args => Enter(menu), false, 5);
            starter.AddGameMenu(AfterMenu, "{=!}{CE_TOURNEY_AFTER}", ShowResult);
            starter.AddGameMenuOption(AfterMenu, "ce_tourney_go_on", "{=!}{CE_TOURNEY_GO_ON}", args =>
            {
                args.optionLeaveType = GameMenuOption.LeaveType.Continue;
                MBTextManager.SetTextVariable("CE_TOURNEY_GO_ON", QuestText.Find(TextGroup, "tourney_go_on"));
                return true;
            }, _ => Leave());
        }

        private static bool CanEnter(MenuCallbackArgs args)
        {
            TourneyQuest quest = Running;
            if (quest == null || !quest.IsOpen || Settlement.CurrentSettlement != quest.Place)
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.HostileAction;
            MBTextManager.SetTextVariable("CE_TOURNEY_ENTER", QuestText.Find(TextGroup, "tourney_enter"));
            if (!quest.CanTry)
                Disable(args, QuestText.Find(TextGroup, "tourney_closed"));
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

        private static void Enter(string menu)
        {
            TourneyQuest quest = Running;
            if (quest == null)
                return;
            _cameFrom = menu;
            quest.Outcome = TourneyQuest.NotFought;
            GameMenu.SwitchToMenu(AfterMenu);
            TourneyFight.Open(quest);
        }

        // Shown behind the fight, and again once it is over.
        private static void ShowResult(MenuCallbackArgs args)
        {
            int outcome = Running?.Outcome ?? TourneyQuest.NotFought;
            args.MenuContext.SetBackgroundMeshName(Settlement.CurrentSettlement?.SettlementComponent.WaitMeshName ?? "encounter_win");
            MBTextManager.SetTextVariable("CE_TOURNEY_AFTER", QuestText.Find(TextGroup, ResultText(outcome)));
        }

        internal static string ResultText(int outcome)
        {
            return outcome == TourneyQuest.Victory ? "tourney_after_won" : outcome == TourneyQuest.Beaten ? "tourney_after_lost" : "tourney_after_left";
        }

        private static void Leave()
        {
            TourneyQuest quest = Running;
            if (quest?.Outcome == TourneyQuest.Victory)
                quest.Win();
            else
                quest?.Rest();
            GameMenu.SwitchToMenu(_cameFrom);
        }
    }

    // The captain and his men.
    internal static class WhiteHawks
    {
        public const string Captain = "ce_hawk_captain";
        public const string Veteran = "ce_hawk_veteran";
        public const string Champion = "ce_hawk_champion";

        // A white hawk on dark blue.
        public const string Banner = "11.159.159.1528.1528.764.764.1.0.0.104.172.149.1000.1000.764.764.1.0.0";
        public const uint Color = 0xFFF3F3F3;
        public const uint Color2 = 0xFF26406D;

        // Everybody the player has to beat, in order. The captain waits until his men are down.
        public static readonly string[][] Waves =
        {
            new[] { Veteran, Veteran, Veteran },
            new[] { Veteran, Veteran, Champion },
            new[] { Champion, Champion, Champion },
            new[] { Captain }
        };
    }

    // The fight on the tourney field: the player and the Black Swordsman against one wave after the other.
    internal class TourneyFight : MissionLogic, IAgentStateDecider
    {
        // The same field is used on every map.
        internal const string Field = "arena_vlandia_a";

        // This name gives the fight the crowd and the screens of an arena duel.
        private const string MissionName = "ArenaDuelMission";

        private const float FirstPause = 3f;
        private const float WavePause = 5f;
        private const float EndPause = 6f;
        private const float Gap = 1.6f;

        private readonly TourneyQuest _quest;
        // Everybody who is still on their feet.
        private readonly List<Agent> _friends = new List<Agent>();
        private readonly List<Agent> _enemies = new List<Agent>();
        private List<MatrixFrame> _gates = new List<MatrixFrame>();
        private int _wave;
        private float _nextWave = -1f;
        private float _end = -1f;
        private bool _hasBegun;

        private TourneyFight(TourneyQuest quest)
        {
            _quest = quest;
        }

        public static void Open(TourneyQuest quest)
        {
            MissionInitializerRecord field = SandBoxMissions.CreateSandBoxMissionInitializerRecord(Field, "", false, DecalAtlasGroup.Town);
            MissionState.OpenNew(MissionName, field, mission => new MissionBehavior[]
            {
                new MissionOptionsComponent(),
                new TourneyFight(quest),
                new CampaignMissionComponent(),
                new EquipmentControllerLeaveLogic(),
                new MissionAgentPanicHandler(),
                new AgentHumanAILogic(),
                new MissionHardBorderPlacer(),
                new MissionBoundaryPlacer()
            });
        }

        public override void AfterStart()
        {
            base.AfterStart();
            // Clears away the archery targets and the practice ring.
            TournamentBehavior.DeleteTournamentSetsExcept(Mission.Scene.FindEntityWithTag("tournament_fight"));
            _gates = Mission.Scene.FindEntitiesWithTag("sp_arena").Select(e => e.GetGlobalFrame()).ToList();
            if (_gates.Count == 0)
            {
                SubModule.Log("the tourney field has no gates");
                Mission.EndMission();
                return;
            }

            IFaction side = Hero.MainHero.MapFaction;
            Mission.Teams.Add(BattleSideEnum.Defender, side.Color, side.Color2, Clan.PlayerClan.Banner, true, false, true);
            Mission.Teams.Add(BattleSideEnum.Attacker, WhiteHawks.Color, WhiteHawks.Color2, new Banner(WhiteHawks.Banner), true, false, true);
            Mission.PlayerTeam = Mission.Teams.Defender;
            Mission.SetMissionMode(MissionMode.Battle, true);

            CharacterObject[] pair = { CharacterObject.PlayerCharacter, _quest.QuestGiver.CharacterObject };
            for (int i = 0; i < pair.Length; i++)
            {
                Agent friend = Spawn(pair[i], pair[i].FirstBattleEquipment, Mission.Teams.Defender, Place(_gates[0], i, pair.Length));
                friend.Health = MathF.Min(friend.HealthLimit, (float)pair[i].HeroObject.HitPoints);
                _friends.Add(friend);
            }
            _nextWave = Mission.CurrentTime + FirstPause;
            _hasBegun = true;
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            _enemies.Remove(affectedAgent);
            if (_friends.Remove(affectedAgent) && _friends.Count > 0 && _end < 0f)
                Say(affectedAgent.Character == CharacterObject.PlayerCharacter ? "tourney_watch" : "tourney_alone", _quest.QuestGiver.CharacterObject);
        }

        public override void OnMissionTick(float dt)
        {
            if (!_hasBegun)
                return;
            float now = Mission.CurrentTime;
            if (_end >= 0f)
            {
                if (now >= _end)
                {
                    _end = float.MaxValue;
                    Mission.EndMission();
                }
                return;
            }

            if (_friends.Count == 0)
                End(TourneyQuest.Beaten);
            else if (_nextWave >= 0f)
            {
                if (now >= _nextWave)
                    SendWave();
            }
            else if (_enemies.Count == 0)
            {
                if (_wave >= WhiteHawks.Waves.Length)
                    End(TourneyQuest.Victory);
                else
                    _nextWave = now + WavePause;
            }
        }

        // The next men come in through the gate furthest from the player's side.
        private void SendWave()
        {
            _nextWave = -1f;
            string[] wave = WhiteHawks.Waves[_wave++];
            Vec3 middle = _friends[0].Position;
            MatrixFrame gate = _gates.OrderByDescending(g => g.origin.DistanceSquared(middle)).First();
            for (int i = 0; i < wave.Length; i++)
            {
                CharacterObject fighter = MBObjectManager.Instance.GetObject<CharacterObject>(wave[i]);
                List<Equipment> gear = fighter.BattleEquipments.ToList();
                _enemies.Add(Spawn(fighter, gear[i % gear.Count], Mission.Teams.Attacker, Place(gate, i, wave.Length)));
            }
            Say("tourney_wave_" + _wave, MBObjectManager.Instance.GetObject<CharacterObject>(WhiteHawks.Captain));
        }

        // Puts people side by side, facing the field.
        private static MatrixFrame Place(MatrixFrame gate, int index, int count)
        {
            gate.rotation.OrthonormalizeAccordingToForwardAndKeepUpAsZAxis();
            gate.Strafe((index - (count - 1) / 2f) * Gap);
            return gate;
        }

        // Everybody fights on foot, in the gear they wear to war.
        private Agent Spawn(CharacterObject fighter, Equipment gear, Team team, MatrixFrame place)
        {
            bool isPlayer = fighter == CharacterObject.PlayerCharacter;
            Vec2 facing = place.rotation.f.AsVec2.Normalized();
            AgentBuildData data = new AgentBuildData(new SimpleAgentOrigin(fighter, -1, team.Banner, default(UniqueTroopDescriptor)))
                .Team(team)
                .InitialPosition(in place.origin)
                .InitialDirection(in facing)
                .NoHorses(true)
                .Equipment(gear)
                .ClothingColor1(team.Color)
                .ClothingColor2(team.Color2)
                .Banner(team.Banner)
                .Controller(isPlayer ? AgentControllerType.Player : AgentControllerType.AI);
            Agent agent = Mission.SpawnAgent(data);
            agent.FadeIn();
            if (!isPlayer)
                agent.SetWatchState(Agent.WatchState.Alarmed);
            agent.WieldInitialWeapons();
            return agent;
        }

        private void End(int outcome)
        {
            _quest.Outcome = outcome;
            _end = Mission.CurrentTime + EndPause;
            if (outcome == TourneyQuest.Victory)
                Say("tourney_win", _quest.QuestGiver.CharacterObject);
            else
                Say("tourney_lose", MBObjectManager.Instance.GetObject<CharacterObject>(WhiteHawks.Captain));
        }

        private void Say(string id, CharacterObject speaker)
        {
            MBInformationManager.AddQuickInformation(QuestText.Find(_quest.TextGroup, id), 0, speaker);
        }

        // Walking away in the middle of the fight counts as giving up.
        protected override void OnEndMission()
        {
            if (_quest.Outcome == TourneyQuest.NotFought)
                _quest.Outcome = TourneyQuest.Left;
        }

        // The player and the Black Swordsman are only knocked out. The Hawks fight to the death.
        public AgentState GetAgentState(Agent affectedAgent, float deathProbability, out bool usedSurgery)
        {
            usedSurgery = false;
            return IsSafe(affectedAgent?.Character) ? AgentState.Unconscious : AgentState.Killed;
        }

        internal static bool IsSafe(BasicCharacterObject fighter)
        {
            return fighter == null || fighter.IsHero;
        }
    }
}
