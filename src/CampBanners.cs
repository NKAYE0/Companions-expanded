using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.Library;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.View;
using TaleWorlds.MountAndBlade.View.Tableaus.Thumbnails;

namespace CompanionsExpanded
{
    // Raises a crew's own banner around their camp and beside their leader.
    internal class CampBanners : MissionLogic
    {
        private const string ClothTag = "banner_replacement_mesh";
        private const int MostPoles = 8;
        private const float PoleGap = 15f;

        private readonly Dictionary<Material, Material> _cloths = new Dictionary<Material, Material>();
        private readonly CampCrew _crew;
        private readonly Banner _banner;
        private bool _hasRaised;
        private Agent _leader;

        private CampBanners(CampCrew crew, Banner banner)
        {
            _crew = crew;
            _banner = banner;
        }

        public static void AddTo(Mission mission)
        {
            CampCrew crew = CampQuestBehavior.CurrentHunt?.Crew;
            Banner banner = crew?.Pole == null ? null : crew.Banner?.Invoke();
            if (banner != null)
                mission.AddMissionBehavior(new CampBanners(crew, banner));
        }

        public override void OnAgentBuild(Agent agent, Banner banner)
        {
            if (agent.Character?.StringId == _crew.LeaderId)
                _leader = agent;
        }

        public override void OnMissionTick(float dt)
        {
            try
            {
                if (!_hasRaised && Mission.PlayerEnemyTeam?.ActiveAgents.Count > 0)
                {
                    _hasRaised = true;
                    RaiseAroundCamp();
                }
                if (_leader == null)
                    return;
                Agent leader = _leader;
                _leader = null;
                Raise(leader, new[] { new Vec2(-3f, -2f) });
                Raise(leader, new[] { new Vec2(3f, -2f) });
            }
            catch (Exception e)
            {
                _hasRaised = true;
                _leader = null;
                SubModule.Log("the camp's banners could not be raised: " + e);
            }
        }

        // One banner for each group of guards.
        private void RaiseAroundCamp()
        {
            List<Vec3> raised = new List<Vec3>();
            foreach (Agent guard in Mission.PlayerEnemyTeam.ActiveAgents.Where(a => a.IsHuman).ToList())
            {
                if (raised.Count >= MostPoles)
                    break;
                if (raised.Any(p => p.DistanceSquared(guard.Position) < PoleGap * PoleGap))
                    continue;
                if (Raise(guard, new[] { new Vec2(0f, -1.5f), new Vec2(1.5f, 0f), new Vec2(-1.5f, 0f) }))
                    raised.Add(guard.Position);
            }
        }

        // Plants a banner at the first free spot beside somebody. Each spot is so far to the side and so far ahead.
        private bool Raise(Agent near, Vec2[] spots)
        {
            Vec3 ahead = near.LookDirection;
            ahead.z = 0f;
            ahead = ahead.Length > 0.01f ? ahead.NormalizedCopy() : Vec3.Forward;
            Vec3 side = new Vec3(ahead.y, -ahead.x);
            foreach (Vec2 spot in spots)
            {
                Vec3 place = near.Position + side * spot.x + ahead * spot.y;
                UIntPtr floor = Mission.Scene.GetNavigationMeshForPosition(place);
                if (floor == UIntPtr.Zero)
                    continue;
                MetaMesh model = MetaMesh.GetCopy(_crew.Pole, false, true);
                if (model == null)
                    return false;
                Paint(model);
                GameEntity pole = GameEntity.CreateEmpty(Mission.Scene);
                pole.AddMultiMesh(model);
                MatrixFrame frame = new MatrixFrame(Mat3.CreateMat3WithForward(ahead), place);
                pole.SetGlobalFrame(frame);
                return true;
            }
            return false;
        }

        private void Paint(MetaMesh model)
        {
            List<Mesh> meshes = Enumerable.Range(0, model.MeshCount).Select(model.GetMeshAtIndex).ToList();
            // Most banners mark which part is the cloth.
            bool isMarked = meshes.Any(m => m.HasTag(ClothTag));
            foreach (Mesh mesh in meshes)
            {
                Material plain = mesh.GetMaterial();
                if (plain == null || (isMarked ? !mesh.HasTag(ClothTag) : mesh.HasTag("dont_use_tableau")))
                    continue;
                if (!_cloths.TryGetValue(plain, out Material cloth))
                {
                    cloth = plain.CreateCopy();
                    _cloths[plain] = cloth;
                    Material painted = cloth;
                    new Banner(_banner).GetTableauTextureLarge(BannerDebugInfo.CreateManual(nameof(CampBanners)), texture => Print(painted, texture));
                }
                mesh.SetMaterial(cloth);
            }
        }

        private static void Print(Material cloth, Texture banner)
        {
            ulong mask = cloth.GetShader().GetMaterialShaderFlagMask("use_tableau_blending");
            cloth.SetShaderFlags(cloth.GetShaderFlags() | mask);
            cloth.SetTexture(Material.MBTextureType.DiffuseMap2, banner);
        }
    }
}
