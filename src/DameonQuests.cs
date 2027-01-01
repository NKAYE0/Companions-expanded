using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Encounters;
using TaleWorlds.CampaignSystem.GameMenus;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Roster;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // Dameon's first quest: take him to the ruins of old Valyria.
    public class RuinsQuest : StagedQuest
    {
        // How close the player has to come, in map units.
        private const float ArriveWithin = 10f;

        public RuinsQuest(Hero dameon) : base("dameon_ruins", dameon, 0)
        {
        }

        public override string Key => "ruins";

        public override string TextGroup => "ce_doom";

        internal static Settlement Ruins => QuestCamps.FindPlace("dameon");

        internal override Settlement Place => Ruins;

        public bool HasArrived => IsCompanionHere && !MobileParty.MainParty.IsCurrentlyAtSea
            && MobileParty.MainParty.GetPosition2D.DistanceSquared(Ruins.GatePosition.ToVec2()) < ArriveWithin * ArriveWithin;

        public override void Begin()
        {
            base.Begin();
            AddTrackedObject(Ruins);
        }
    }

    // Dameon's second quest: beat the dragon rider who haunts the ruins.
    public class DoomQuest : ArmyQuest
    {
        internal const string Despair = "assist_sword";
        internal const string Draeghar = "dragon_red";

        private const int Arrived = 0;
        private const int Hunted = 1;
        private const int Judging = 2;

        public DoomQuest(Hero dameon) : base("dameon_doom", dameon, 0)
        {
        }

        public override string Key => "doom";

        public override string TextGroup => "ce_doom";

        public override string Prefix => "doom_";

        internal override QuestArmy Plan => QuestArmy.Dragon;

        internal override Settlement Home => RuinsQuest.Ruins;

        internal override MobileParty FearlessParty => Army;

        // Dameon has not spoken about the ruins yet.
        public bool IsNew => Stage == Arrived;

        public override bool IsHunting => Stage == Hunted && Army != null;

        // The rider is beaten and waits to hear what happens to him.
        public bool IsJudging => Stage == Judging;

        public override string Reminder => IsHunting ? "reminded" : null;

        // He stays the player's prisoner.
        protected override bool KeepsLeader => true;

        // The rider appears close to the player.
        public void Appear()
        {
            if (!IsNew)
                return;
            Stage = Hunted;
            Muster(MobileParty.MainParty.Position);
            AddLog(Line("log_rider"));
        }

        public override void OnVictory()
        {
            RemoveTrackedObject(Army);
            Stage = Judging;
        }

        // He is always taken alive, whatever happened in the battle.
        public void Capture(bool takesSword)
        {
            if (!IsJudging)
                return;
            Plan.ReleaseLeader();
            PartyBase.MainParty.PrisonRoster.AddToCounts(Plan.Leader, 1);
            if (takesSword)
                GiveItem(Despair);
            AddQuietLog(Line(takesSword ? "log_sword" : "log_no_sword"));
            Win();
        }

        protected override void Thank(Hero companion)
        {
            ChangeRelationAction.ApplyPlayerRelation(companion, 100);
        }
    }

    // Runs Dameon's quests.
    internal class DameonQuestBehavior : StagedQuestBehavior
    {
        public DameonQuestBehavior() : base("ce_dameon", "ce_doom")
        {
        }

        protected override QuestStep[] CreateSteps()
        {
            if (RuinsQuest.Ruins == null)
                return new QuestStep[0];
            return new[]
            {
                new QuestStep("ruins", "", hero => new RuinsQuest(hero)) { EndsAtOnce = true },
                new QuestStep("doom", "doom_", hero => new DoomQuest(hero)) { FollowsOn = true }
            };
        }

        public override void RegisterEvents()
        {
            base.RegisterEvents();
            CampaignEvents.OnCollectLootsItemsEvent.AddNonSerializedListener(this, (winner, loot) => Try(() => KeepFromLoot(winner, loot)));
        }

        protected override void Fill(TextObject text)
        {
            text.SetTextVariable("TOWN", RuinsQuest.Ruins?.Name);
        }

        protected override void OnMap(StagedQuest quest)
        {
            if (quest is RuinsQuest ruins)
            {
                if (!ruins.HasArrived)
                    return;
                Hero dameon = ruins.QuestGiver;
                End(ruins);
                new DoomQuest(dameon).Begin();
            }
            else if (quest is DoomQuest doom && !HasTalked)
            {
                if (doom.IsNew && IsHere)
                    Speak(doom.QuestGiver.CharacterObject);
                else if (doom.IsJudging)
                    Speak(doom.Plan.Leader);
            }
        }

        protected override void AddLines(CampaignGameStarter starter, QuestDialogue lines)
        {
            Dress();
            lines.Npc("doom_arrived", QuestDialogue.Start, "ce_doom_sorry", () => lines.IsTalking && (Quest as DoomQuest)?.IsNew == true);
            lines.Player("doom_sorry", "ce_doom_sorry", "ce_doom_ash");
            lines.Npc("doom_ash", "ce_doom_ash", "ce_doom_quiet");
            lines.Player("doom_quiet", "ce_doom_quiet", "ce_doom_hear");
            lines.Npc("doom_hear", "ce_doom_hear", QuestDialogue.Close, null, () => Later.Run(() => (Quest as DoomQuest)?.Appear()));

            AddLeader(lines, "doom_");

            lines.Npc("doom_beaten", QuestDialogue.Start, "ce_doom_fate",
                () => Quest is DoomQuest quest && quest.IsJudging && CharacterObject.OneToOneConversationCharacter == quest.Plan.Leader);
            lines.Player("doom_steal", "ce_doom_fate", "ce_doom_stolen");
            lines.Player("doom_spare", "ce_doom_fate", "ce_doom_spared");
            lines.Npc("doom_stolen", "ce_doom_stolen", QuestDialogue.Close, null, () => Later.Run(() => Capture(true)));
            lines.Npc("doom_spared", "ce_doom_spared", QuestDialogue.Close, null, () => Later.Run(() => Capture(false)));
        }

        private void Capture(bool takesSword)
        {
            // Lets Dameon speak up next.
            HasTalked = false;
            (Quest as DoomQuest)?.Capture(takesSword);
        }

        // He wears the gear of the dragon rider in Realm of Thrones.
        private static void Dress()
        {
            QuestTroops.Equip(QuestArmy.Dragon.LeaderId, null, new Dictionary<EquipmentIndex, string>
            {
                { EquipmentIndex.Weapon0, DoomQuest.Despair },
                { EquipmentIndex.Body, "valyrian_surcoat_master" },
                { EquipmentIndex.Leg, "valyrian_plate_boots" },
                { EquipmentIndex.Cape, "valyrian_pauldrons_master" },
                { EquipmentIndex.Horse, DoomQuest.Draeghar }
            });
        }

        // The sword is only won by taking it from him, and his dragon is not loot.
        private void KeepFromLoot(PartyBase winner, ItemRoster loot)
        {
            if (winner != PartyBase.MainParty || !(Quest is DoomQuest quest) || quest.Army == null
                || MobileParty.MainParty.MapEvent?.InvolvedParties.Contains(quest.Army.Party) != true)
                return;
            foreach (ItemRosterElement item in loot.Where(i => i.EquipmentElement.Item?.StringId == DoomQuest.Despair || i.EquipmentElement.Item?.StringId == DoomQuest.Draeghar).ToList())
                loot.AddToCounts(item.EquipmentElement, -item.Amount);
        }

        // As a prisoner he can be sold or handed over, but he never agrees to join.
        protected override void OnHour()
        {
            base.OnHour();
            CharacterObject rider = QuestArmy.Dragon.Leader;
            int place = rider == null ? -1 : MobileParty.MainParty.PrisonRoster.FindIndexOfTroop(rider);
            if (place >= 0)
                MobileParty.MainParty.PrisonRoster.SetElementXp(place, 0);
        }
    }

    // The player has to fight the dragon in person. One rider would always lose a battle the game fights by itself.
    internal static class DragonBattlePatch
    {
        public static void Apply(Harmony harmony)
        {
            MethodInfo target = AccessTools.Method(typeof(MenuHelper), nameof(MenuHelper.EncounterOrderAttackCondition));
            if (target == null)
                SubModule.Log("dragon battle patch target not found");
            else
                harmony.Patch(target, postfix: new HarmonyMethod(typeof(DragonBattlePatch), nameof(Forbid)));
        }

        private static void Forbid(MenuCallbackArgs args, bool __result)
        {
            DoomQuest quest = __result ? CompanionQuest.Running<DoomQuest>() : null;
            if (quest?.Army == null || PlayerEncounter.EncounteredMobileParty != quest.Army)
                return;
            args.IsEnabled = false;
            args.Tooltip = QuestText.Find("ce_doom", "doom_send");
        }
    }
}
