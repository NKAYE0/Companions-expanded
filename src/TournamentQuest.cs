using System.Reflection;
using HarmonyLib;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.CampaignSystem.TournamentGames;
using TaleWorlds.Library;

namespace CompanionsExpanded
{
    // Willim Thatcher's quest: he has to win a tournament himself.
    public class TournamentQuest : StagedQuest
    {
        private const int Winnings = 10000;

        public TournamentQuest(Hero willim) : base("willim_tournament", willim, Winnings)
        {
        }

        public override string Key => "tournament";

        public override string TextGroup => "ce_stars";

        internal override bool HasShortcut => IsOpen;

        internal override void TakeShortcut()
        {
            Win();
        }

        protected override void GiveReward()
        {
            GiveGoldAction.ApplyBetweenCharacters(null, Hero.MainHero, Winnings);
        }

        protected override void Thank(Hero companion)
        {
            LevelUp(companion, 3);
            ChangeRelationAction.ApplyPlayerRelation(companion, 30);
        }
    }

    // Runs Willim's quest.
    internal class TournamentQuestBehavior : StagedQuestBehavior
    {
        public TournamentQuestBehavior() : base("ce_willim", "ce_stars")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            return new[] { new QuestStep("tournament", "", hero => new TournamentQuest(hero)) { IsVolunteered = true } };
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.TournamentFinished.AddNonSerializedListener(this, (winner, fighters, town, prize) => Try(() =>
            {
                if (Quest is TournamentQuest quest && winner != null && winner == quest.QuestGiver?.CharacterObject)
                    quest.Win();
            }));
        }
    }

    // The game only lets good swordsmen into a tournament, so Willim is given a place while his quest is running.
    internal static class TournamentPlacePatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo target = AccessTools.Method(typeof(FightTournamentGame), nameof(FightTournamentGame.GetParticipantCharacters));
            if (target == null)
                SubModule.Log("tournament patch target not found");
            else
                harmony.Patch(target, postfix: new HarmonyMethod(typeof(TournamentPlacePatch), nameof(AddWillim)));
        }

        private static void AddWillim(FightTournamentGame __instance, Settlement settlement, MBList<CharacterObject> __result)
        {
            Hero willim = CompanionQuest.Running<TournamentQuest>()?.QuestGiver;
            if (__result == null || willim == null || willim.IsWounded || willim.PartyBelongedTo != MobileParty.MainParty
                || settlement != MobileParty.MainParty.CurrentSettlement || __result.Contains(willim.CharacterObject))
                return;
            if (__result.Count < __instance.MaximumParticipantCount)
            {
                __result.Add(willim.CharacterObject);
                return;
            }
            // Takes the place of an ordinary soldier if there is one.
            int place = __result.FindLastIndex(c => !c.IsHero);
            if (place < 0)
                place = __result.FindLastIndex(c => !c.IsPlayerCharacter);
            if (place >= 0)
                __result[place] = willim.CharacterObject;
        }
    }
}
