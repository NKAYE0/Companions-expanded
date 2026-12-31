using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Bulma's second quest: bring her materials for a training area, then raise one skill.
    public class TrainingQuest : CompanionQuest
    {
        public const int Boost = 25;

        // Hardwood, steel, iron and Thamaskene steel.
        internal static readonly QuestMaterials Materials = new QuestMaterials(QuestMaterials.Of("hardwood", 50), QuestMaterials.Of("ironIngot4", 30),
            QuestMaterials.Of("ironIngot3", 30), QuestMaterials.Of("ironIngot6", 20));

        [SaveableField(1)]
        private bool _isBuilt;

        public TrainingQuest(Hero bulma) : base("ce_training_area_" + (int)CampaignTime.Now.ToHours, bulma, 0)
        {
        }

        public override string TextGroup => "ce_orb";

        public override TextObject Title => Text("train_title");

        // True once the area is ready and only the skill is left to choose.
        public bool IsBuilt => _isBuilt;

        public bool HasEverything => Materials.HasEverything;

        public void Begin()
        {
            StartQuest();
            AddLog(Text("train_log_start").SetTextVariable("MATERIALS", Materials.FullList));
            TrackMaterials(Materials, "train_log_item");
        }

        // Keeps the counts in the journal up to date.
        public void ShowProgress()
        {
            if (!_isBuilt)
                ShowMaterials(Materials);
        }

        protected override void HourlyTick()
        {
            ShowProgress();
        }

        // Takes the materials.
        public void Build()
        {
            if (_isBuilt || !HasEverything)
                return;
            ShowProgress();
            _isBuilt = true;
            Materials.Take();
            AddLog(Text("train_log_built"));
        }

        // Puts what is missing in the player's bags. Used by the cheat menu.
        public void GiveMaterials()
        {
            Materials.GiveMissing();
            ShowProgress();
        }

        // Ends the quest before the skill goes up, so it can only happen once.
        public void Train(SkillObject skill)
        {
            AddLog(Text("train_log_done").SetTextVariable("SKILL", skill.Name).SetTextVariable("BOOST", Boost));
            CompleteQuestWithSuccess();
            Hero.MainHero.HeroDeveloper.ChangeSkillLevel(skill, Boost, true);
            ChangeRelationAction.ApplyPlayerRelation(QuestGiver, 10);
        }

        public void LoseCompanion()
        {
            CompleteQuestWithFail(Text("train_log_lost"));
        }
    }
}
