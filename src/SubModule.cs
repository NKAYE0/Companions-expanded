using System;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    public class SubModule : MBSubModuleBase
    {
        // Applies the game patches once when the game starts.
        protected override void OnSubModuleLoad()
        {
            base.OnSubModuleLoad();
            Harmony harmony = new Harmony("companionsexpanded");
            TryPatch("wanderer", () => WandererPatch.Apply(harmony));
            TryPatch("pair hire", () => PairHirePatch.Apply(harmony));
        }

        private static void TryPatch(string name, Action apply)
        {
            try
            {
                apply();
            }
            catch (Exception e)
            {
                Log(name + " patch failed: " + e);
            }
        }

        // Adds the companion systems to every campaign.
        protected override void OnGameStart(Game game, IGameStarter gameStarterObject)
        {
            base.OnGameStart(game, gameStarterObject);
            if (!(gameStarterObject is CampaignGameStarter starter))
                return;

            CompanionLoadouts.Load();
            starter.AddBehavior(new CompanionSpawnBehavior());
            starter.AddBehavior(new CompanionPairBehavior());
            starter.AddBehavior(new CompanionStoryBehavior());
            starter.AddModel<CompanionHiringPriceCalculationModel>(new CompanionPriceModel());
        }

        // Runs every frame.
        protected override void OnApplicationTick(float dt)
        {
            base.OnApplicationTick(dt);
            CompanionTool.Tick();
        }

        // Writes a line to the game's log file.
        internal static void Log(string message)
        {
            Debug.Print("[Companions Expanded] " + message);
        }
    }
}
