using System;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.ModuleManager;
using TaleWorlds.MountAndBlade;

namespace CompanionsExpanded
{
    public class SubModule : MBSubModuleBase
    {
        private static readonly Harmony GameHarmony = new Harmony("companionsexpanded");
        private static bool _hairPatched;
        private static bool _hasMenu;

        // Applies the game patches once when the game starts.
        protected override void OnSubModuleLoad()
        {
            base.OnSubModuleLoad();
            TryPatch("wanderer", () => WandererPatch.Apply(GameHarmony));
            TryPatch("pair hire", () => PairHirePatch.Apply(GameHarmony));
            TryPatch("hideout reserve", () => HideoutReservePatch.Apply(GameHarmony));
        }

        // Adds the settings page when Mod Configuration Menu is installed.
        protected override void OnBeforeInitialModuleScreenSetAsRoot()
        {
            base.OnBeforeInitialModuleScreenSetAsRoot();
            if (!_hasMenu && ModuleHelper.IsModuleActive("Bannerlord.MBOptionScreen"))
            {
                _hasMenu = true;
                TryPatch("settings page", SettingsMenu.Register);
            }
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
                TryPatch("silent boss", () => SilentBossPatch.Apply(GameHarmony));
                TryPatch("tournament place", () => TournamentPlacePatch.Apply(GameHarmony));
                TryPatch("dragon battle", () => DragonBattlePatch.Apply(GameHarmony));
                TryPatch("wish border", () => WishBorder.Apply(GameHarmony));
                TryPatch("crew banner", () => CrewBannerPatch.Apply(GameHarmony));
                TryPatch("camp tooltip", () => CampTooltipPatch.Apply(GameHarmony));
                TryPatch("invite notice", () => InviteNoticePatch.Apply(GameHarmony));
                TryPatch("party tooltip", () => PartyTooltipPatch.Apply(GameHarmony));
                TryPatch("leader prisoner", () => LeaderPrisonerPatch.Apply(GameHarmony));
                TryPatch("snowy talk", () => SnowyTalkPatch.Apply(GameHarmony));
                TryPatch("pack mule", () => PackMulePatch.Apply(GameHarmony));
                TryPatch("feast hall", () => FeastHall.Apply(GameHarmony));
                TryPatch("storm clan", () => StormClanPatch.Apply(GameHarmony));
            }

            CompanionLoadouts.Load();
            QuestCamps.Load();
            TestingLimits.Load();
            HairColorPatch.Reset();
            Later.Clear();
            InviteBehavior.Clear();
            starter.AddBehavior(new CompanionSpawnBehavior());
            starter.AddBehavior(new CompanionPairBehavior());
            starter.AddBehavior(new CompanionStoryBehavior());
            starter.AddBehavior(new CampQuestBehavior());
            starter.AddBehavior(new LordBattleBehavior());
            starter.AddBehavior(new StudyBehavior());
            starter.AddBehavior(new BulmaQuestBehavior());
            starter.AddBehavior(new TournamentQuestBehavior());
            starter.AddBehavior(new HordeQuestBehavior());
            starter.AddBehavior(new FlokmarQuestBehavior());
            starter.AddBehavior(new DameonQuestBehavior());
            starter.AddBehavior(new DjangoQuestBehavior());
            starter.AddBehavior(new KozharoQuestBehavior());
            starter.AddBehavior(new RobinQuestBehavior());
            starter.AddBehavior(new SwordsmanQuestBehavior());
            starter.AddBehavior(new JinQuestBehavior());
            starter.AddBehavior(new HitQuestBehavior());
            starter.AddBehavior(new StormQuestBehavior());
            starter.AddBehavior(new BastianQuestBehavior());
            starter.AddBehavior(new InviteBehavior());
            starter.AddModel<CompanionHiringPriceCalculationModel>(new CompanionPriceModel());
            starter.AddModel<BanditDensityModel>(new CampCrewModel());
            starter.AddModel<EncounterGameMenuModel>(new CampMenuModel());
            starter.AddModel<SceneModel>(new AmbushSceneModel());
            starter.AddModel<ClanTierModel>(new TestingClanModel());
            starter.AddModel<PartySizeLimitModel>(new TestingPartyModel());
        }

        // Runs when a battle or any other scene starts.
        public override void OnMissionBehaviorInitialize(Mission mission)
        {
            base.OnMissionBehaviorInitialize(mission);
            if (Campaign.Current != null)
            {
                MeleeKillCounter.AddTo(mission);
                RoyalKillCounter.AddTo(mission);
                RiderKillCounter.AddTo(mission);
                SwordsmanKillCounter.AddTo(mission);
                SharedBattleCounter.AddTo(mission);
                ThunderCamp.AddTo(mission);
                CampBanners.AddTo(mission);
                NoRetreat.AddTo(mission);
                FeastFight.AddTo(mission);
                SultanHealth.AddTo(mission);
            }
        }

        // Runs every frame.
        protected override void OnApplicationTick(float dt)
        {
            base.OnApplicationTick(dt);
            Later.Tick();
            CompanionTool.Tick();
        }

        // Writes a line to the game's log file.
        internal static void Log(string message)
        {
            Debug.Print("[Companions Expanded] " + message);
        }
    }
}
