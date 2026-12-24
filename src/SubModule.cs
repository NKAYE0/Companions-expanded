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
        // Applies the wanderer patch once when the game starts.
        protected override void OnSubModuleLoad()
        {
            base.OnSubModuleLoad();
            try
            {
                WandererPatch.Apply(new Harmony("companionsexpanded"));
            }
            catch (Exception e)
            {
                Log("wanderer patch failed: " + e);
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
            starter.AddModel<CompanionHiringPriceCalculationModel>(new CompanionPriceModel());
            starter.AddModel<ClanTierModel>(new CompanionLimitModel());
        }

        // Writes a line to the game's log file.
        internal static void Log(string message)
        {
            Debug.Print("[Companions Expanded] " + message);
        }
    }
}
