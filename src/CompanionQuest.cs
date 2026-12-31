using System.Linq;
using TaleWorlds.CampaignSystem;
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

        // Where this quest's words are kept in ce_strings.xml.
        public abstract string TextGroup { get; }

        public override TextObject Title => Text("title");

        public override bool IsRemainingTimeHidden => true;

        // True while the companion is alive and in the player's clan.
        public bool HasCompanion => QuestGiver != null && QuestGiver.IsAlive && QuestGiver.CompanionOf == Clan.PlayerClan;

        // The quest of this kind that is running now, or null.
        public static T Running<T>() where T : CompanionQuest
        {
            return Campaign.Current?.QuestManager?.Quests.OfType<T>().FirstOrDefault(q => q.IsOngoing);
        }

        protected TextObject Text(string id)
        {
            return QuestText.Find(TextGroup, id);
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
