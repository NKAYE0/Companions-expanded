using System;
using System.Collections.Generic;
using System.Linq;
using SandBox;
using SandBox.Missions.MissionLogics;
using SandBox.Tournaments.MissionLogics;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.AgentOrigins;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.Source.Missions;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // A quest with a fight in a scene of its own.
    internal interface IFightQuest
    {
        // How the last attempt ended.
        int Outcome { get; set; }
    }

    // A fight that is entered from a town and can be tried again.
    internal interface IArenaQuest : IFightQuest
    {
        // False while the player has to rest after a defeat.
        bool CanTry { get; }

        void Rest();

        bool IsHeldIn(Settlement town);

        // Gives the reason the companion cannot take part, or null.
        TextObject FindProblem();

        ArenaFight CreateFight();
    }

    // The way from a town into an arena fight and back.
    internal class ArenaGate
    {
        // The arena is open to everybody, even to people the town's gates are closed to.
        private static readonly string[] Menus = { "town", "town_outside" };

        private readonly string _name;
        private readonly Func<StagedQuest> _running;
        private string _cameFrom = Menus[0];

        // "running" gives the quest that is open now, or null.
        public ArenaGate(string name, Func<StagedQuest> running)
        {
            _name = name;
            _running = running;
        }

        private string AfterMenu => _name + "_after";

        public void AddMenus(CampaignGameStarter starter)
        {
            foreach (string menu in Menus)
                starter.AddGameMenuOption(menu, _name + "_enter", Shown("enter"), CanEnter, args => Enter(menu), false, 5);
            starter.AddGameMenu(AfterMenu, Shown("after"), ShowResult);
            starter.AddGameMenuOption(AfterMenu, _name + "_go_on", Shown("go_on"), args =>
            {
                args.optionLeaveType = GameMenuOption.LeaveType.Continue;
                MBTextManager.SetTextVariable(Variable("go_on"), QuestText.Find("go_on"));
                return true;
            }, _ => Leave());
        }

        private string Variable(string id)
        {
            return (_name + "_" + id).ToUpperInvariant();
        }

        private string Shown(string id)
        {
            return "{=!}{" + Variable(id) + "}";
        }

        private static TextObject Text(StagedQuest quest, string id)
        {
            return QuestText.Find(quest.TextGroup, quest.Prefix + id);
        }

        private bool CanEnter(MenuCallbackArgs args)
        {
            StagedQuest quest = _running();
            if (!(quest is IArenaQuest arena) || !quest.IsOpen || !arena.IsHeldIn(Settlement.CurrentSettlement))
                return false;
            args.optionLeaveType = GameMenuOption.LeaveType.HostileAction;
            MBTextManager.SetTextVariable(Variable("enter"), Text(quest, "enter"));
            TextObject problem = !arena.CanTry ? Text(quest, "closed") : Hero.MainHero.IsWounded ? QuestText.Find("wounded") : arena.FindProblem();
            if (problem != null)
            {
                args.IsEnabled = false;
                args.Tooltip = problem;
            }
            return true;
        }

        private void Enter(string menu)
        {
            if (!(_running() is IArenaQuest arena))
                return;
            _cameFrom = menu;
            arena.Outcome = ArenaFight.NotFought;
            GameMenu.SwitchToMenu(AfterMenu);
            arena.CreateFight().Open();
        }

        // Shown behind the fight, and again once it is over.
        private void ShowResult(MenuCallbackArgs args)
        {
            StagedQuest quest = _running();
            args.MenuContext.SetBackgroundMeshName(Settlement.CurrentSettlement?.SettlementComponent.WaitMeshName ?? "encounter_win");
            MBTextManager.SetTextVariable(Variable("after"), quest == null ? TextObject.GetEmpty() : Text(quest, ResultText(((IArenaQuest)quest).Outcome)));
        }

        internal static string ResultText(int outcome)
        {
            return outcome == ArenaFight.Victory ? "after_won" : outcome == ArenaFight.Beaten ? "after_lost" : "after_left";
        }

        private void Leave()
        {
            StagedQuest quest = _running();
            if (quest is IArenaQuest arena)
            {
                if (arena.Outcome == ArenaFight.Victory)
                    quest.Win();
                else
                    arena.Rest();
            }
            GameMenu.SwitchToMenu(_cameFrom);
        }
    }

    // A fight in an arena: the player's side against one wave after the other.
    internal abstract class ArenaFight : MissionLogic, IAgentStateDecider
    {
        public const int NotFought = 0;
        public const int Victory = 1;
        public const int Beaten = 2;
        public const int Left = 3;

        // This name gives the fight the crowd and the screens of an arena duel.
        private const string MissionName = "ArenaDuelMission";

        private const float WavePause = 5f;
        private const float EndPause = 6f;
        private const float Gap = 1.6f;

        protected readonly StagedQuest Quest;
        // Everybody who is still on their feet.
        protected readonly List<Agent> Friends = new List<Agent>();
        protected readonly List<Agent> Enemies = new List<Agent>();
        // The places people come in from. The player's side takes the first.
        private List<MatrixFrame> _gates = new List<MatrixFrame>();
        private int _wave;
        private float _nextWave = -1f;
        private float _end = -1f;
        private bool _hasBegun;

        protected ArenaFight(StagedQuest quest)
        {
            Quest = quest;
        }

        // The scene the fight is held in.
        protected abstract string Field { get; }

        // How long it takes until the first enemies arrive, in seconds.
        protected virtual float FirstPause => 3f;

        protected abstract CharacterObject[] Team { get; }

        // Everybody the player has to beat, in order.
        protected abstract CharacterObject[][] Waves { get; }

        protected abstract Banner EnemyBanner { get; }

        protected abstract uint EnemyColor { get; }

        protected abstract uint EnemyColor2 { get; }

        // Finds the gates, and clears away the archery targets and the practice ring.
        protected virtual List<MatrixFrame> FindGates()
        {
            TournamentBehavior.DeleteTournamentSetsExcept(Mission.Scene.FindEntityWithTag("tournament_fight"));
            return Mission.Scene.FindEntitiesWithTag("sp_arena").Select(e => e.GetGlobalFrame()).ToList();
        }

        protected virtual MatrixFrame FriendPlace(int index, int count)
        {
            return Place(_gates[0], index, count);
        }

        // Enemies come in through the gate furthest from the player's side.
        protected virtual MatrixFrame EnemyPlace(int index, int count)
        {
            Vec3 middle = Friends[0].Position;
            return Place(_gates.OrderByDescending(g => g.origin.DistanceSquared(middle)).First(), index, count);
        }

        // The health somebody on the player's side begins with.
        protected virtual float StartHealth(Agent friend)
        {
            return MathF.Min(friend.HealthLimit, (float)((CharacterObject)friend.Character).HeroObject.HitPoints);
        }

        // Waves are counted from one.
        protected virtual void OnWave(int wave)
        {
        }

        protected virtual void OnFriendDown(Agent friend)
        {
        }

        protected virtual void OnFight()
        {
        }

        protected virtual void OnEnd(bool isWon)
        {
        }

        // True for somebody who is only knocked out.
        protected abstract bool IsSpared(BasicCharacterObject fighter);

        public void Open()
        {
            MissionInitializerRecord field = SandBoxMissions.CreateSandBoxMissionInitializerRecord(Field, "", false, DecalAtlasGroup.Town);
            MissionState.OpenNew(MissionName, field, mission => new MissionBehavior[]
            {
                new MissionOptionsComponent(),
                this,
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
            _gates = FindGates();
            if (_gates.Count == 0)
            {
                SubModule.Log("nowhere to fight in " + Field);
                Mission.EndMission();
                return;
            }

            IFaction side = Hero.MainHero.MapFaction;
            Mission.Teams.Add(BattleSideEnum.Defender, side.Color, side.Color2, Clan.PlayerClan.Banner, true, false, true);
            Mission.Teams.Add(BattleSideEnum.Attacker, EnemyColor, EnemyColor2, EnemyBanner, true, false, true);
            Mission.PlayerTeam = Mission.Teams.Defender;
            Mission.SetMissionMode(MissionMode.Battle, true);

            CharacterObject[] team = Team;
            for (int i = 0; i < team.Length; i++)
            {
                Agent friend = Spawn(team[i], team[i].FirstBattleEquipment, Mission.Teams.Defender, FriendPlace(i, team.Length));
                friend.Health = StartHealth(friend);
                Friends.Add(friend);
            }
            _nextWave = Mission.CurrentTime + FirstPause;
            _hasBegun = true;
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            Enemies.Remove(affectedAgent);
            if (Friends.Remove(affectedAgent) && Friends.Count > 0 && _end < 0f)
                OnFriendDown(affectedAgent);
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

            if (Friends.Count == 0)
                End(false);
            else if (_nextWave >= 0f)
            {
                if (now >= _nextWave)
                    SendWave();
            }
            else if (Enemies.Count > 0)
                OnFight();
            else if (_wave >= Waves.Length)
                End(true);
            else
                _nextWave = now + WavePause;
        }

        private void SendWave()
        {
            _nextWave = -1f;
            CharacterObject[] wave = Waves[_wave++];
            for (int i = 0; i < wave.Length; i++)
            {
                List<Equipment> gear = wave[i].BattleEquipments.ToList();
                Enemies.Add(Spawn(wave[i], gear[i % gear.Count], Mission.Teams.Attacker, EnemyPlace(i, wave.Length)));
            }
            OnWave(_wave);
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

        protected void End(bool isWon)
        {
            ((IFightQuest)Quest).Outcome = isWon ? Victory : Beaten;
            _end = Mission.CurrentTime + EndPause;
            OnEnd(isWon);
        }

        protected void Say(string id, CharacterObject speaker)
        {
            MBInformationManager.AddQuickInformation(QuestText.Find(Quest.TextGroup, Quest.Prefix + id), 0, speaker);
        }

        protected static CharacterObject Find(string id)
        {
            return MBObjectManager.Instance.GetObject<CharacterObject>(id);
        }

        // Walking away in the middle of the fight counts as giving up.
        protected override void OnEndMission()
        {
            IFightQuest quest = (IFightQuest)Quest;
            if (_hasBegun && quest.Outcome == NotFought)
                quest.Outcome = Left;
        }

        public AgentState GetAgentState(Agent affectedAgent, float deathProbability, out bool usedSurgery)
        {
            usedSurgery = false;
            return IsSpared(affectedAgent?.Character) ? AgentState.Unconscious : AgentState.Killed;
        }
    }
}
