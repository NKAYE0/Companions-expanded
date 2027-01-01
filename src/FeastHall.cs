using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using SandBox.Objects.Usables;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.Objects;

namespace CompanionsExpanded
{
    // Holds the feast in the everyday hall instead of the burning one from a siege.
    internal class FeastHall : MissionLogic
    {
        // Places for every guest and guard, and a few to spare.
        private const int Places = 32;
        private const float GuestGap = 1f;
        private const float EntranceGap = 4f;
        private const float TalkingDistance = 1.3f;
        private const float GuestWidth = .4f;
        private const float WholeHall = 500f;

        // True from opening the hall until its scene is chosen.
        private static bool _isOpening;
        private static bool _isEveryday;

        private readonly List<Vec3> _taken = new List<Vec3>();

        public static void Apply(Harmony harmony)
        {
            MethodInfo open = AccessTools.Method(typeof(MissionState), nameof(MissionState.OpenNew));
            if (open == null)
            {
                SubModule.Log("feast hall patch target not found");
                return;
            }
            harmony.Patch(open, new HarmonyMethod(typeof(FeastHall), nameof(ChooseHall)));
        }

        // Opens the fight with the hall as it looks on a normal visit.
        public static void Open(Action fight)
        {
            _isOpening = true;
            _isEveryday = false;
            try
            {
                fight();
            }
            finally
            {
                _isOpening = false;
            }
        }

        public static void AddTo(Mission mission)
        {
            if (_isEveryday)
                mission.AddMissionBehavior(new FeastHall());
            _isEveryday = false;
        }

        private static void ChooseHall(ref MissionInitializerRecord rec)
        {
            if (!_isOpening)
                return;
            _isOpening = false;
            int level = Settlement.CurrentSettlement?.Town?.GetWallLevel() ?? 1;
            rec.SceneLevels = Campaign.Current.Models.LocationModel.GetCivilianUpgradeLevelTag(level);
            _isEveryday = true;
        }

        public override void AfterStart()
        {
            base.AfterStart();
            MarkHall();
            try
            {
                SeatGuests();
            }
            catch (Exception e)
            {
                SubModule.Log("feast places failed: " + e);
            }
        }

        // The fight needs one area that holds all the places.
        private void MarkHall()
        {
            GameEntity hall = GameEntity.CreateEmpty(Mission.Scene);
            hall.CreateAndAddScriptComponent(nameof(FightAreaMarker), true);
            FightAreaMarker area = hall.GetFirstScriptOfType<FightAreaMarker>();
            area.AreaIndex = 1;
            area.SubAreaIndex = 1;
            area.AreaRadius = WholeHall;
        }

        // Guests stand in talking pairs where the hall's own people would, closest to the throne first.
        private void SeatGuests()
        {
            Scene scene = Mission.Scene;
            List<Vec3> doors = scene.FindEntitiesWithTag("attacker_infantry").Select(e => e.GlobalPosition).ToList();
            List<MatrixFrame> spots = scene.FindEntitiesWithTag("npc_wait").Where(e => !IsChair(e)).Select(e => e.GetGlobalFrame()).ToList();
            GameEntity throne = scene.FindEntityWithTag("sp_throne") ?? scene.FindEntityWithTag("sp_king");
            Vec3 middle = throne?.GlobalPosition ?? (doors.Count > 0 ? doors[0] : Vec3.Zero);
            int start = doors.Count > 0 ? FaceAt(doors[0]) : -1;

            foreach (MatrixFrame spot in spots.OrderBy(s => Distance(s.origin, middle)))
            {
                if (_taken.Count >= Places)
                    break;
                Vec2 facing = spot.rotation.f.AsVec2.Normalized();
                int face = FaceAt(spot.origin);
                if (face < 0 || start >= 0 && !scene.DoesPathExistBetweenFaces(start, face, false))
                    continue;
                TryPlace(spot.origin, facing, doors);
                Vec3 partner = spot.origin + facing.ToVec3() * TalkingDistance;
                if (FaceAt(partner) >= 0 && scene.IsLineToPointClear(face, spot.origin.AsVec2, partner.AsVec2, GuestWidth))
                    TryPlace(partner, -facing, doors);
            }
            SubModule.Log("feast places: " + _taken.Count);
        }

        private void TryPlace(Vec3 position, Vec2 facing, List<Vec3> doors)
        {
            if (_taken.Any(t => t.Distance(position) < GuestGap) || doors.Any(d => d.Distance(position) < EntranceGap))
                return;
            MatrixFrame frame = MatrixFrame.Identity;
            frame.origin = position;
            frame.rotation.f = facing.ToVec3();
            frame.rotation.OrthonormalizeAccordingToForwardAndKeepUpAsZAxis();
            GameEntity place = GameEntity.CreateEmpty(Mission.Scene);
            place.SetGlobalFrame(frame);
            place.AddTag("defender_infantry");
            _taken.Add(position);
        }

        // Other floors count as further away.
        private static float Distance(Vec3 a, Vec3 b)
        {
            return a.AsVec2.Distance(b.AsVec2) + 3f * Math.Abs(a.z - b.z);
        }

        // The walkable ground at a point, or -1 if nobody can stand there.
        private int FaceAt(Vec3 position)
        {
            PathFaceRecord face = PathFaceRecord.NullFaceRecord;
            Mission.Scene.GetNavMeshFaceIndex(ref face, position, true);
            return face.FaceIndex;
        }

        private static bool IsChair(GameEntity entity)
        {
            for (GameEntity part = entity; part != null; part = part.Parent)
                if (part.HasScriptOfType<Chair>())
                    return true;
            return false;
        }
    }
}
