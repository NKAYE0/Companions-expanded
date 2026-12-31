using System.Collections.Generic;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.CharacterDevelopment;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Edric Wexley's quest: buy the books he needs in a town of learning.
    public class StudyQuest : CompanionQuest
    {
        public const int Cost = 30000;

        // What the books teach him.
        private const int LevelsGained = 5;

        [SaveableField(1)]
        private Settlement _town;

        public StudyQuest(Hero edric, Settlement town) : base("ce_edric_studies_" + (int)CampaignTime.Now.ToHours, edric, 0)
        {
            _town = town;
        }

        public override string TextGroup => "ce_study";

        public Settlement Town => _town;

        private static Dictionary<SkillObject, int> Lessons => new Dictionary<SkillObject, int>
        {
            { DefaultSkills.Medicine, 60 },
            { DefaultSkills.Steward, 60 },
            { DefaultSkills.Engineering, 60 }
        };

        public void Begin()
        {
            StartQuest();
            AddTrackedObject(_town);
            AddLog(Text("log_start").SetTextVariable("TOWN", _town.EncyclopediaLinkWithName).SetTextVariable("COST", Cost.ToString("N0")));
        }

        // Pays for the books and teaches Edric what is in them.
        public void Buy()
        {
            Hero edric = QuestGiver;
            GiveGoldAction.ApplyBetweenCharacters(Hero.MainHero, null, Cost);
            AddLog(Text("log_done"));
            CompleteQuestWithSuccess();

            foreach (KeyValuePair<SkillObject, int> lesson in Lessons)
                edric.HeroDeveloper.ChangeSkillLevel(lesson.Key, lesson.Value, true);
            // The small amount of experience makes the game notice the new level.
            edric.HeroDeveloper.SetInitialLevel(edric.Level + LevelsGained);
            edric.HeroDeveloper.AddSkillXp(DefaultSkills.Medicine, 1f, true, true);
            ChangeRelationAction.ApplyPlayerRelation(edric, 15);
        }

        // Closes the quest without failing it. He asks again if he is hired back.
        public void LoseCompanion()
        {
            CompleteQuestWithCancel(Text("log_lost"));
        }
    }
}
