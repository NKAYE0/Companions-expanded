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
        private static readonly Harmony GameHarmony = new Harmony("companionsexpanded");
        private static bool _hairPatched;

        // Applies the game patches once when the game starts.
        protected override void OnSubModuleLoad()
        {
            base.OnSubModuleLoad();
            TryPatch("wanderer", () => WandererPatch.Apply(GameHarmony));
            TryPatch("pair hire", () => PairHirePatch.Apply(GameHarmony));
            TryPatch("hideout reserve", () => HideoutReservePatch.Apply(GameHarmony));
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

            // These touch classes that are only safe to use once the game has finished loading.
            if (!_hairPatched)
            {
                _hairPatched = true;
                TryPatch("hat hair", () => HatHairPatch.Apply(GameHarmony));
                TryPatch("hair color", () => HairColorPatch.Apply(GameHarmony));
            }

            CompanionLoadouts.Load();
            QuestCamps.Load();
            HairColorPatch.Reset();
            starter.AddBehavior(new CompanionSpawnBehavior());
            starter.AddBehavior(new CompanionPairBehavior());
            starter.AddBehavior(new CompanionStoryBehavior());
            starter.AddBehavior(new CampQuestBehavior());
            starter.AddBehavior(new LordBattleBehavior());
            starter.AddBehavior(new StudyBehavior());
            starter.AddModel<CompanionHiringPriceCalculationModel>(new CompanionPriceModel());
            starter.AddModel<BanditDensityModel>(new CampCrewModel());
            starter.AddModel<EncounterGameMenuModel>(new CampMenuModel());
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
