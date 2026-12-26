using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using TaleWorlds.Core;
using TaleWorlds.MountAndBlade;
using TaleWorlds.MountAndBlade.View;

namespace CompanionsExpanded
{
    // Some short haircuts have no version for wearing under a hat, so the game removes them completely.
    // This keeps them on for the hats in this mod.
    internal static class HatHairPatch
    {
        private static readonly HashSet<string> Hats = new HashSet<string> { "ce_anne_hat", "ce_jack_hat" };

        // The men's haircuts without a hat version, and the one to show under the hat. The two tallest are swapped for a close match that fits.
        private static readonly Dictionary<int, int> ShortHair = new Dictionary<int, int> { { 12, 12 }, { 13, 15 }, { 14, 15 }, { 15, 15 } };

        private static AccessTools.FieldRef<AgentVisuals, AgentVisualsData> _data;

        // True while the game is dressing someone who wears one of the hats.
        private static bool _wearsHat;

        public static void Apply(Harmony harmony)
        {
            MethodInfo inScene = AccessTools.Method(typeof(Agent), "AddSkinMeshes");
            MethodInfo inPortrait = AccessTools.Method(typeof(AgentVisuals), "AddSkinMeshesToEntity");
            MethodInfo hair = AccessTools.Method(typeof(MBAgentVisuals), nameof(MBAgentVisuals.AddSkinMeshes));
            if (inScene == null || inPortrait == null || hair == null)
            {
                SubModule.Log("hat hair patch target not found");
                return;
            }
            _data = AccessTools.FieldRefAccess<AgentVisuals, AgentVisualsData>("_data");

            HarmonyMethod end = new HarmonyMethod(typeof(HatHairPatch), nameof(End));
            harmony.Patch(hair, prefix: new HarmonyMethod(typeof(HatHairPatch), nameof(KeepHair)));
            harmony.Patch(inScene, prefix: new HarmonyMethod(typeof(HatHairPatch), nameof(BeginScene)), finalizer: end);
            harmony.Patch(inPortrait, prefix: new HarmonyMethod(typeof(HatHairPatch), nameof(BeginPortrait)), finalizer: end);
        }

        private static void BeginScene(Agent __instance)
        {
            _wearsHat = HasHat(__instance.SpawnEquipment);
        }

        private static void BeginPortrait(AgentVisuals __instance)
        {
            _wearsHat = HasHat(_data(__instance)?.EquipmentData);
        }

        private static void End()
        {
            _wearsHat = false;
        }

        private static bool HasHat(Equipment equipment)
        {
            ItemObject item = equipment?[EquipmentIndex.Head].Item;
            return item != null && Hats.Contains(item.StringId);
        }

        // Leaves the hair whole when it is one of the short haircuts. Shared faces of ordinary troops are left alone.
        private static void KeepHair(ref SkinGenerationParams skinParams, ref BodyProperties bodyProperties, bool useFaceCache)
        {
            if (!_wearsHat || useFaceCache || skinParams._gender != 0 || skinParams._race != 0)
                return;

            FaceGenerationParams face = FaceGenerationParams.Create();
            MBBodyProperties.GetParamsFromKey(ref face, bodyProperties, false, false);
            if (!ShortHair.TryGetValue(face.CurrentHair, out int shown))
                return;

            skinParams._hairCoverType = (int)ArmorComponent.HairCoverTypes.None;
            if (shown != face.CurrentHair)
                MBBodyProperties.SetHair(ref bodyProperties, shown, -1, -1);
        }
    }
}
