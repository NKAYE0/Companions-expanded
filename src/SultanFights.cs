using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    // Finds places in a scene where people can stand.
    internal static class Footing
    {
        private const int Directions = 16;
        private const float Step = 0.8f;

        // The walkable ground at a point, or -1 if nobody can stand there.
        public static int FaceAt(Scene scene, Vec3 position)
        {
            PathFaceRecord face = PathFaceRecord.NullFaceRecord;
            scene.GetNavMeshFaceIndex(ref face, position, true);
            return face.FaceIndex;
        }

        // Every place within range that can be walked to from the closest one, closest first, each with room to stand.
        public static List<Vec3> Around(Scene scene, Vec3 middle, float range, float gap, int most)
        {
            List<Vec3> found = new List<Vec3>();
            int first = -1;
            for (float distance = 0f; distance <= range && found.Count < most; distance += Step)
            {
                for (int i = 0; i < Directions && found.Count < most; i++)
                {
                    Vec3 place = middle + Vec2.FromRotation(MathF.TwoPI * i / Directions).ToVec3() * distance;
                    int face = FaceAt(scene, place);
                    if (face < 0 || found.Any(f => f.Distance(place) < gap) || first >= 0 && !scene.DoesPathExistBetweenFaces(first, face, false))
                        continue;
                    if (first < 0)
                        first = face;
                    found.Add(place);
                }
            }
            return found;
        }

        // Somebody standing at a place and looking at another.
        public static MatrixFrame Facing(Vec3 place, Vec3 target)
        {
            MatrixFrame frame = MatrixFrame.Identity;
            frame.origin = place;
            Vec2 way = (target - place).AsVec2;
            frame.rotation.f = (way.LengthSquared > 0.01f ? way.Normalized() : Vec2.Forward).ToVec3();
            frame.rotation.OrthonormalizeAccordingToForwardAndKeepUpAsZAxis();
            return frame;
        }
    }

    // The break-in: the player, Bastian and a few companions against the guards of the storehouse.
    internal class StorehouseFight : ArenaFight
    {
        private const int MostFriends = 8;
        private const int GuardsPerFriend = 3;
        private const int MostGuards = 21;

        // How close somebody has to come before a guard notices, and how far his shout carries.
        private const float Sight = 11f;
        private const float Shout = 7f;
        private const float FloorHeight = 3f;

        // How long it may be quiet before every guard comes looking, and before the last of them have run away, in seconds.
        private const float QuietTime = 60f;
        private const float EmptyTime = 150f;

        private static readonly string[] EssosiGuards = { "qartheen_elite_hoplite", "martell_houseguard", "ghiscari_unsullied_unbent", "martell_veteran_archer" };
        private static readonly string[] DesertGuards = { "mamluke_palace_guard", "aserai_veteran_infantry", "mamluke_palace_guard", "aserai_master_archer" };

        private readonly List<Agent> _calm = new List<Agent>();
        private List<Vec3> _entrance = new List<Vec3>();
        private List<MatrixFrame> _posts = new List<MatrixFrame>();
        private float _lastBlood;

        public StorehouseFight(StorehouseQuest quest) : base(quest)
        {
            CharacterObject bastian = quest.QuestGiver.CharacterObject;
            Team = new[] { CharacterObject.PlayerCharacter, bastian }.Concat(MobileParty.MainParty.MemberRoster.GetTroopRoster()
                .Where(t => t.Character.IsHero && !t.Character.IsPlayerCharacter && t.Character != bastian && !t.Character.HeroObject.IsWounded)
                .Select(t => t.Character).OrderByDescending(c => c.Level)).Take(MostFriends).ToArray();
            string[] guards = CompanionLoadouts.IsRotActive ? EssosiGuards : DesertGuards;
            Waves = new[] { Enumerable.Range(0, Math.Min(Team.Length * GuardsPerFriend, MostGuards)).Select(i => Find(guards[i % guards.Length])).Where(g => g != null).ToArray() };
        }

        // Vaults on three floors under the town.
        protected override string Field => "aserai_dungeon_b";

        protected override float FirstPause => 0f;

        protected override CharacterObject[] Team { get; }

        protected override CharacterObject[][] Waves { get; }

        protected override Banner EnemyBanner => new Banner(SultanQuest.Banner);

        protected override uint EnemyColor => SultanQuest.Color;

        protected override uint EnemyColor2 => SultanQuest.Color2;

        // The player's side starts at the door. Guards stand where the vault's own people would.
        protected override List<MatrixFrame> FindGates()
        {
            Scene scene = Mission.Scene;
            GameEntity door = scene.FindEntityWithTag("npc_passage");
            if (door == null)
                return new List<MatrixFrame>();
            _entrance = Footing.Around(scene, door.GlobalPosition, 12f, 1.1f, Team.Length);
            if (_entrance.Count == 0)
                return new List<MatrixFrame>();
            int start = Footing.FaceAt(scene, _entrance[0]);
            List<Vec3> posts = new List<Vec3>();
            foreach (GameEntity spot in scene.FindEntitiesWithTag("npc_wait").Concat(scene.FindEntitiesWithTag("sp_guard")))
            {
                foreach (Vec3 place in Footing.Around(scene, spot.GlobalPosition, 2.5f, 1.2f, 2))
                {
                    if (!posts.Any(p => p.Distance(place) < 1f) && place.Distance(_entrance[0]) > 6f && scene.DoesPathExistBetweenFaces(start, Footing.FaceAt(scene, place), false))
                        posts.Add(place);
                }
            }
            SubModule.Log("storehouse posts: " + posts.Count);
            // Spreads the guards over the whole vault.
            posts = posts.OrderBy(p => p.Distance(_entrance[0])).ToList();
            int guards = Waves[0].Length;
            if (posts.Count > guards)
                posts = Enumerable.Range(0, guards).Select(i => posts[i * posts.Count / guards]).ToList();
            _posts = posts.Select(p => Footing.Facing(p, _entrance[0])).ToList();
            return _posts;
        }

        protected override MatrixFrame FriendPlace(int index, int count)
        {
            return Footing.Facing(_entrance[index % _entrance.Count], _posts[0].origin);
        }

        protected override MatrixFrame EnemyPlace(int index, int count)
        {
            return _posts[index % _posts.Count];
        }

        protected override void OnWave(int wave)
        {
            _lastBlood = Mission.CurrentTime;
            foreach (Agent guard in Enemies)
            {
                guard.SetIsAIPaused(true);
                _calm.Add(guard);
            }
            Say("begins", Team[1]);
        }

        public override void OnAgentRemoved(Agent affectedAgent, Agent affectorAgent, AgentState agentState, KillingBlow blow)
        {
            base.OnAgentRemoved(affectedAgent, affectorAgent, agentState, blow);
            _calm.Remove(affectedAgent);
            _lastBlood = Mission.CurrentTime;
        }

        protected override void OnFight()
        {
            float quiet = Mission.CurrentTime - _lastBlood;
            if (quiet > EmptyTime)
            {
                End(true);
                return;
            }
            foreach (Agent guard in _calm.Where(g => quiet > QuietTime || g.Health < g.HealthLimit || Friends.Any(f => IsNear(f, g, Sight))).ToList())
                Wake(guard);
        }

        private static bool IsNear(Agent a, Agent b, float range)
        {
            return MathF.Abs(a.Position.z - b.Position.z) < FloorHeight && a.Position.Distance(b.Position) < range;
        }

        // A guard who wakes up warns those next to him.
        private void Wake(Agent guard)
        {
            foreach (Agent other in _calm.Where(g => g == guard || IsNear(g, guard, Shout)).ToList())
            {
                _calm.Remove(other);
                other.SetIsAIPaused(false);
                other.SetWatchState(Agent.WatchState.Alarmed);
            }
        }

        protected override void OnEnd(bool isWon)
        {
            if (isWon)
                Say("win", Team[1]);
        }

        // The guards are paid to die for the sultan's gold. Nobody on the player's side does.
        protected override bool IsSpared(BasicCharacterObject fighter)
        {
            return fighter != null && fighter.IsHero;
        }
    }

    // The way from the map into the duel with the sultan and back.
    internal static class SultanDuel
    {
        private const string Menu = "ce_sultan_duel";
        private const string TextGroup = "ce_riches";

        public static void AddMenu(CampaignGameStarter starter)
        {
            starter.AddGameMenu(Menu, "{=!}{CE_SULTAN_DUEL}", ShowResult);
            starter.AddGameMenuOption(Menu, "ce_sultan_duel_go_on", "{=!}{CE_SULTAN_GO_ON}", args =>
            {
                args.optionLeaveType = GameMenuOption.LeaveType.Continue;
                MBTextManager.SetTextVariable("CE_SULTAN_GO_ON", QuestText.Find("go_on"));
                return true;
            }, _ => Leave());
        }

        public static void Start(SultanQuest quest)
        {
            quest.Outcome = ArenaFight.NotFought;
            GameMenu.ActivateGameMenu(Menu);
            new SultanFight(quest).Open();
        }

        // Shown behind the duel, and again once it is over.
        private static void ShowResult(MenuCallbackArgs args)
        {
            int outcome = CompanionQuest.Running<SultanQuest>()?.Outcome ?? ArenaFight.NotFought;
            args.MenuContext.SetBackgroundMeshName(outcome == ArenaFight.Victory ? "encounter_win" : "wait_prisoner_male");
            string words = outcome == ArenaFight.Victory ? "sultan_after_won" : outcome == ArenaFight.NotFought ? "sultan_after_none" : "sultan_after_lost";
            MBTextManager.SetTextVariable("CE_SULTAN_DUEL", QuestText.Find(TextGroup, words));
        }

        private static void Leave()
        {
            GameMenu.ExitToLast();
            CompanionQuest.Running<SultanQuest>()?.OnDuelEnded();
        }
    }

    // The player alone against the sultan, on the ground where he caught up with them.
    internal class SultanFight : ArenaFight
    {
        private const int Paths = 6;
        private const float HalfGap = 8f;
        private const float Flat = 1.2f;

        public SultanFight(SultanQuest quest) : base(quest)
        {
            Waves = new[] { new[] { quest.Plan.Leader } };
            Field = FindField();
        }

        protected override string Field { get; }

        protected override float FirstPause => 0f;

        protected override CharacterObject[] Team => new[] { CharacterObject.PlayerCharacter };

        protected override CharacterObject[][] Waves { get; }

        protected override Banner EnemyBanner => new Banner(SultanQuest.Banner);

        protected override uint EnemyColor => SultanQuest.Color;

        protected override uint EnemyColor2 => SultanQuest.Color2;

        private static string FindField()
        {
            CampaignVec2 here = MobileParty.MainParty.Position;
            return Campaign.Current.Models.SceneModel.GetBattleSceneForMapPatch(Campaign.Current.MapSceneWrapper.GetMapPatchAtPosition(in here), false);
        }

        // Picks flat and open ground, first along the roads armies take and then anywhere near the middle.
        protected override List<MatrixFrame> FindGates()
        {
            Scene scene = Mission.Scene;
            List<Vec3> middles = new List<Vec3>();
            for (int i = 1; i <= Paths; i++)
            {
                Path path = scene.GetPathWithName("spawn_path_0" + i);
                if (path == null)
                    continue;
                foreach (float part in new[] { 0.5f, 0.45f, 0.55f, 0.4f, 0.6f, 0.35f, 0.65f })
                    middles.Add(path.GetFrameForDistance(path.TotalDistance * part).origin);
            }
            scene.GetBoundingBox(out Vec3 low, out Vec3 high);
            Vec3 center = (low + high) * 0.5f;
            for (float distance = 0f; distance < 300f; distance += 20f)
                for (int i = 0; i < 12; i++)
                    middles.Add(center + Vec2.FromRotation(MathF.TwoPI * i / 12f).ToVec3() * distance);

            foreach (Vec3 middle in middles)
            {
                for (int i = 0; i < 8; i++)
                {
                    Vec3 way = Vec2.FromRotation(MathF.PI * i / 8f).ToVec3() * HalfGap;
                    Vec3 first = OnGround(scene, middle - way);
                    Vec3 second = OnGround(scene, middle + way);
                    int face = Footing.FaceAt(scene, first);
                    if (face >= 0 && Footing.FaceAt(scene, second) >= 0 && MathF.Abs(first.z - second.z) < Flat
                        && scene.IsLineToPointClear(face, first.AsVec2, second.AsVec2, 1f))
                        return new List<MatrixFrame> { Footing.Facing(first, second), Footing.Facing(second, first) };
                }
            }
            return new List<MatrixFrame>();
        }

        private static Vec3 OnGround(Scene scene, Vec3 place)
        {
            place.z = scene.GetGroundHeightAtPosition(new Vec3(place.x, place.y, 1000f));
            return place;
        }

        protected override void OnWave(int wave)
        {
            Say("begins", Waves[0][0]);
        }

        protected override bool IsSpared(BasicCharacterObject fighter)
        {
            return fighter?.StringId != SultanQuest.Sultan;
        }
    }

    // Makes the sultan a little tougher than other fighters, in the duel and in battle.
    internal class SultanHealth : MissionLogic
    {
        private const float Health = 150f;

        public static void AddTo(Mission mission)
        {
            if (CompanionQuest.Running<SultanQuest>() != null)
                mission.AddMissionBehavior(new SultanHealth());
        }

        public override void OnAgentBuild(Agent agent, Banner banner)
        {
            if (agent.Character?.StringId != SultanQuest.Sultan)
                return;
            agent.BaseHealthLimit = Health;
            agent.HealthLimit = Health;
            agent.Health = Health;
        }
    }
}
