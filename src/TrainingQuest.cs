using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;
using TaleWorlds.SaveSystem;

namespace CompanionsExpanded
{
    // Bulma's second quest: bring her materials for a training area, then raise one skill.
    public class TrainingQuest : CompanionQuest
    {
        public const int Boost = 25;

        // Hardwood, steel, iron and Thamaskene steel.
        private static readonly KeyValuePair<string, int>[] Materials =
        {
            new KeyValuePair<string, int>("hardwood", 50),
            new KeyValuePair<string, int>("ironIngot4", 30),
            new KeyValuePair<string, int>("ironIngot3", 30),
            new KeyValuePair<string, int>("ironIngot6", 20)
        };

        [SaveableField(1)]
        private bool _isBuilt;

        public TrainingQuest(Hero bulma) : base("ce_training_area_" + (int)CampaignTime.Now.ToHours, bulma, 0)
        {
        }

        public override string TextGroup => "ce_orb";

        public override TextObject Title => Text("train_title");

        // True once the area is ready and only the skill is left to choose.
        public bool IsBuilt => _isBuilt;

        public bool HasEverything => Materials.All(m => Held(m.Key) >= m.Value);

        private static ItemObject Material(string id)
        {
            return MBObjectManager.Instance.GetObject<ItemObject>(id);
        }

        private static int Held(string id)
        {
            ItemObject item = Material(id);
            return item == null ? 0 : PartyBase.MainParty.ItemRoster.GetItemNumber(item);
        }

        private static string List(IEnumerable<KeyValuePair<string, int>> materials)
        {
            return string.Join(", ", materials.Where(m => m.Value > 0).Select(m => m.Value + " " + Material(m.Key)?.Name));
        }

        // For example "50 Hardwood, 30 Steel".
        public static string FullList => List(Materials);

        public static string MissingList => List(Materials.Select(m => new KeyValuePair<string, int>(m.Key, m.Value - Held(m.Key))));

        public void Begin()
        {
            StartQuest();
            AddLog(Text("train_log_start").SetTextVariable("MATERIALS", FullList));
            foreach (KeyValuePair<string, int> material in Materials)
            {
                TextObject name = Material(material.Key)?.Name ?? new TextObject("{=!}" + material.Key);
                AddDiscreteLog(Text("train_log_item").SetTextVariable("ITEM", name), name, Shown(material), material.Value);
            }
        }

        private static int Shown(KeyValuePair<string, int> material)
        {
            return System.Math.Min(Held(material.Key), material.Value);
        }

        // Keeps the counts in the journal up to date.
        public void ShowProgress()
        {
            if (_isBuilt)
                return;
            List<JournalLog> counts = JournalEntries.Where(e => e.Range > 0).ToList();
            for (int i = 0; i < counts.Count && i < Materials.Length; i++)
            {
                if (counts[i].CurrentProgress != Shown(Materials[i]))
                    UpdateQuestTaskStage(counts[i], Shown(Materials[i]));
            }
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
            foreach (KeyValuePair<string, int> material in Materials)
                PartyBase.MainParty.ItemRoster.AddToCounts(Material(material.Key), -material.Value);
            AddLog(Text("train_log_built"));
        }

        // Puts what is missing in the player's bags. Used by the cheat menu.
        public void GiveMaterials()
        {
            foreach (KeyValuePair<string, int> material in Materials.Where(m => Material(m.Key) != null && Held(m.Key) < m.Value))
                PartyBase.MainParty.ItemRoster.AddToCounts(Material(material.Key), material.Value - Held(material.Key));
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
