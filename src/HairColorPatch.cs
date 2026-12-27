using System;
using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.Engine;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    // Gives a companion a hair color the game does not offer.
    internal static class HairColorPatch
    {
        // How long to wait before looking again for a companion who was not found.
        private const int SearchDelay = 2000;

        private static readonly Dictionary<string, Hero> Heroes = new Dictionary<string, Hero>();
        private static readonly Dictionary<string, int> LastSearch = new Dictionary<string, int>();
        private static bool _failed;

        // The companion whose face is open in the editor. Their face changes while it is being edited.
        public static Hero Edited { get; set; }

        public static void Apply(Harmony harmony)
        {
            MethodInfo skin = AccessTools.Method(typeof(MBAgentVisuals), nameof(MBAgentVisuals.AddSkinMeshes));
            if (skin == null)
            {
                SubModule.Log("hair color patch target not found");
                return;
            }
            harmony.Patch(skin, postfix: new HarmonyMethod(typeof(HairColorPatch), nameof(ColorHair)));
        }

        // Forgets the companions of the previous campaign.
        public static void Reset()
        {
            Heroes.Clear();
            LastSearch.Clear();
            Edited = null;
        }

        // Colors the hair right after the game has added it to someone. Shared faces of ordinary troops are left alone.
        private static void ColorHair(MBAgentVisuals __instance, BodyProperties bodyProperties, bool useFaceCache)
        {
            if (_failed || useFaceCache || Campaign.Current == null)
                return;
            try
            {
                uint? color = FindColor(bodyProperties.StaticProperties);
                Skeleton skeleton = color == null ? null : __instance.GetSkeleton();
                if (skeleton == null)
                    return;

                foreach (Mesh mesh in skeleton.GetAllMeshes())
                    ColorMesh(mesh, color.Value);

                // Also covers the simpler models used when the character is far away.
                int count = skeleton.GetComponentCount(GameEntity.ComponentType.MetaMesh);
                for (int i = 0; i < count; i++)
                {
                    if (!(skeleton.GetComponentAtIndex(GameEntity.ComponentType.MetaMesh, i) is MetaMesh model))
                        continue;
                    for (int j = 0; j < model.MeshCount; j++)
                        ColorMesh(model.GetMeshAtIndex(j), color.Value);
                }
            }
            catch (Exception e)
            {
                _failed = true;
                SubModule.Log("hair color failed: " + e);
            }
        }

        // All hairstyles of the game share a few materials with "hair" in the name.
        private static void ColorMesh(Mesh mesh, uint color)
        {
            Material material = mesh?.GetMaterial();
            if (material != null && material.Name.IndexOf("hair", StringComparison.OrdinalIgnoreCase) >= 0)
                mesh.Color = color;
        }

        // Recognises the companion by their face, because portraits do not say who they show.
        private static uint? FindColor(StaticBodyProperties face)
        {
            if (Edited != null)
                return CompanionLoadouts.Find(Edited)?.HairColor;

            foreach (CompanionLoadout loadout in CompanionLoadouts.All)
            {
                if (loadout.HairColor != null && FindHero(loadout.Id)?.StaticBodyProperties == face)
                    return loadout.HairColor;
            }
            return null;
        }

        private static Hero FindHero(string id)
        {
            if (Heroes.TryGetValue(id, out Hero hero) && hero.IsAlive)
                return hero;
            if (LastSearch.TryGetValue(id, out int last) && Environment.TickCount - last < SearchDelay)
                return null;

            LastSearch[id] = Environment.TickCount;
            hero = CompanionLoadouts.FindHero(id);
            if (hero != null)
                Heroes[id] = hero;
            return hero;
        }
    }
}
