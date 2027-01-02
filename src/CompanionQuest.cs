using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // The parts every companion quest shares.
    public abstract class CompanionQuest : QuestBase
    {
        protected CompanionQuest(string id, Hero companion, int gold) : base(id, companion, CampaignTime.Never, gold)
        {
        }

        // Counts the quests given since the game was started.
        private static int _given;

        // Makes an id that is never used twice, so a quest that is played again gets its own journal entry.
        protected static string Dated(string id)
        {
            return id + "_" + (int)CampaignTime.Now.ToHours + "_" + ++_given;
        }

        // Where this quest's words are kept in ce_strings.xml.
        public abstract string TextGroup { get; }

        public override TextObject Title => Text("title");

        public override bool IsRemainingTimeHidden => true;

        // Without this the game cancels the quest when a save is loaded.
        public override string SpecialQuestType => "CompanionsExpanded";

        // True while the companion is alive and in the player's clan.
        public bool HasCompanion => QuestGiver != null && QuestGiver.IsAlive && QuestGiver.CompanionOf == Clan.PlayerClan;

        // True while the companion is riding with the player.
        public bool IsCompanionHere => HasCompanion && QuestGiver.PartyBelongedTo == MobileParty.MainParty;

        // The quest of this kind that is running now, or null.
        public static T Running<T>() where T : CompanionQuest
        {
            return Campaign.Current?.QuestManager?.Quests.OfType<T>().FirstOrDefault(q => q.IsOngoing);
        }

        protected TextObject Text(string id)
        {
            return QuestText.Find(TextGroup, id);
        }

        // Writes in the journal without a notice. Used when the game or the companion already tells the player.
        protected void AddQuietLog(TextObject text)
        {
            AddLog(text, true);
        }

        // Starts a count in the journal, also without a notice.
        protected JournalLog AddQuietCount(TextObject text, TextObject task, int count, int needed)
        {
            return AddDiscreteLog(text, task, count, needed, null, true);
        }

        protected static void LevelUp(Hero hero, int levels)
        {
            hero.HeroDeveloper.SetInitialLevel(hero.Level + levels);
            // The small amount of experience makes the game notice the new level.
            hero.HeroDeveloper.AddSkillXp(DefaultSkills.Medicine, 1f, true, true);
        }

        // Counts each of the goods in the journal.
        internal void TrackMaterials(QuestMaterials materials, string logId)
        {
            for (int i = 0; i < materials.Count; i++)
                AddQuietCount(Text(logId).SetTextVariable("ITEM", materials.Name(i)), materials.Name(i), materials.Shown(i), materials.Needed(i));
        }

        internal void ShowMaterials(QuestMaterials materials)
        {
            List<JournalLog> counts = JournalEntries.Where(e => e.Range > 0).ToList();
            for (int i = 0; i < counts.Count && i < materials.Count; i++)
            {
                if (counts[i].CurrentProgress != materials.Shown(i))
                    UpdateQuestTaskStage(counts[i], materials.Shown(i));
            }
        }

        protected override void SetDialogs()
        {
        }

        protected override void InitializeQuestOnGameLoad()
        {
        }

        protected override void HourlyTick()
        {
        }
    }

    // Lets the game save the quests. The numbers must never change.
    public class CompanionQuestTypes : SaveableTypeDefiner
    {
        public CompanionQuestTypes() : base(731450200)
        {
        }

        protected override void DefineClassTypes()
        {
            AddClassDefinition(typeof(UrcaGoldQuest), 1);
            AddClassDefinition(typeof(CompanionQuest), 2);
            AddClassDefinition(typeof(CampQuest), 3);
            AddClassDefinition(typeof(BladesQuest), 4);
            AddClassDefinition(typeof(OrbQuest), 5);
            AddClassDefinition(typeof(LordBattleQuest), 6);
            AddClassDefinition(typeof(StudyQuest), 7);
            AddClassDefinition(typeof(ManOWarQuest), 8);
            AddClassDefinition(typeof(StarOrbsQuest), 9);
            AddClassDefinition(typeof(TrainingQuest), 10);
            AddClassDefinition(typeof(ShogunQuest), 11);
            AddClassDefinition(typeof(StagedQuest), 12);
            AddClassDefinition(typeof(ArmyQuest), 13);
            AddClassDefinition(typeof(TournamentQuest), 14);
            AddClassDefinition(typeof(HordeQuest), 15);
            AddClassDefinition(typeof(BoatQuest), 16);
            AddClassDefinition(typeof(VoyageQuest), 17);
            AddClassDefinition(typeof(RuinsQuest), 18);
            AddClassDefinition(typeof(DoomQuest), 19);
            AddClassDefinition(typeof(HideoutBountyQuest), 20);
            AddClassDefinition(typeof(VultureQuest), 21);
            AddClassDefinition(typeof(FeastQuest), 22);
            AddClassDefinition(typeof(InviteQuest), 23);
            AddClassDefinition(typeof(StrengthQuest), 24);
            AddClassDefinition(typeof(ThunderQuest), 25);
            AddClassDefinition(typeof(RiderQuest), 26);
            AddClassDefinition(typeof(KhalasarQuest), 27);
            AddClassDefinition(typeof(AmbushQuest), 28);
            AddClassDefinition(typeof(SwordsmanQuest), 29);
            AddClassDefinition(typeof(TourneyQuest), 30);
            AddClassDefinition(typeof(MoonHostQuest), 31);
            AddClassDefinition(typeof(StormQuest), 33);
            AddClassDefinition(typeof(StormSiegeQuest), 34);
            AddClassDefinition(typeof(CrownQuest), 35);
            AddClassDefinition(typeof(SultanCaravanQuest), 36);
            AddClassDefinition(typeof(TreasureShipQuest), 37);
            AddClassDefinition(typeof(StorehouseQuest), 38);
            AddClassDefinition(typeof(SultanQuest), 39);
        }
    }

    // Finds the quests' text and describes places in words.
    internal static class QuestText
    {
        // Words used by more than one quest.
        private const string Shared = "ce_quest";

        private static readonly string[] Directions = { "north", "north_east", "east", "south_east", "south", "south_west", "west", "north_west" };

        public static TextObject Find(string group, string id)
        {
            return GameTexts.FindText(group, id).CopyTextObject();
        }

        public static TextObject Find(string id)
        {
            return Find(Shared, id);
        }

        // For example "along the coast south-east of Starfall".
        public static TextObject Region(string group, Settlement camp)
        {
            TextObject region = Find(group, "region");
            DescribePlace(region, camp);
            return region;
        }

        // Names the nearest town and the nearest place of any kind, and the way from each one to the camp.
        public static void DescribePlace(TextObject text, Settlement camp)
        {
            Settlement town = Nearest(camp, s => s.IsTown);
            Settlement landmark = Nearest(camp, s => s.IsVillage || s.IsCastle || s.IsTown);
            text.SetTextVariable("TOWN", town.Name).SetTextVariable("DIRECTION", Direction(town, camp));
            text.SetTextVariable("LANDMARK", landmark.Name).SetTextVariable("LANDMARK_DIRECTION", Direction(landmark, camp));
        }

        private static TextObject Direction(Settlement from, Settlement to)
        {
            Vec2 offset = to.GetPosition2D - from.GetPosition2D;
            double turn = System.Math.Atan2(offset.x, offset.y) / (System.Math.PI / 4);
            return Find(Directions[((int)System.Math.Round(turn) + 8) % 8]);
        }

        private static Settlement Nearest(Settlement camp, System.Func<Settlement, bool> fits)
        {
            return Settlement.All.Where(fits).OrderBy(s => s.GetPosition2D.DistanceSquared(camp.GetPosition2D)).First();
        }
    }
}
