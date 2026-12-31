using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Library;
using TaleWorlds.ModuleManager;

namespace CompanionsExpanded
{
    // Knows which place each quest uses on the current map.
    internal static class QuestCamps
    {
        private const string ChosenFile = "companions_expanded_camps.xml";

        private static readonly Dictionary<string, string> Hideouts = new Dictionary<string, string>();
        private static readonly Dictionary<string, string> Towns = new Dictionary<string, string>();
        private static readonly Dictionary<string, string> Scenes = new Dictionary<string, string>();

        private static string Map => CompanionLoadouts.IsRotActive ? "rot" : CompanionLoadouts.IsWarSailsActive ? "war_sails" : "vanilla";

        private static PlatformFilePath ChosenPath => new PlatformFilePath(EngineConfigs, ChosenFile);

        private static PlatformDirectoryPath EngineConfigs => TaleWorlds.Engine.EngineFilePaths.ConfigsPath;

        // Reads the mod's own spots, then any the player picked themselves.
        public static void Load()
        {
            Hideouts.Clear();
            Scenes.Clear();
            Towns.Clear();
            try
            {
                Read(XDocument.Load(Path.Combine(ModuleHelper.GetModuleFullPath("CompanionsExpanded"), "ModuleData", "quest_camps.xml")));
                if (FileHelper.FileExists(ChosenPath))
                    Read(XDocument.Parse(FileHelper.GetFileContentString(ChosenPath)));
            }
            catch (Exception e)
            {
                SubModule.Log("could not read the quest camps: " + e);
            }
        }

        private static void Read(XDocument document)
        {
            foreach (XElement camp in document.Root.Elements("Camp").Where(c => (string)c.Attribute("map") == Map))
            {
                string quest = (string)camp.Attribute("quest");
                Hideouts[quest] = (string)camp.Attribute("hideout");
                if (camp.Attribute("scene") != null)
                    Scenes[quest] = (string)camp.Attribute("scene");
            }
            foreach (XElement town in document.Root.Elements("Town").Where(t => (string)t.Attribute("map") == Map))
                Towns[(string)town.Attribute("quest")] = (string)town.Attribute("town");
        }

        // Gives the hideout kept for a quest, or null if this map has none.
        public static Settlement Find(CampHunt hunt)
        {
            if (Hideouts.TryGetValue(hunt.Key, out string id))
            {
                Settlement chosen = Settlement.Find(id);
                if (chosen != null && chosen.IsHideout)
                    return chosen;
            }
            return Fitting(hunt).OrderBy(s => s.StringId, StringComparer.Ordinal).FirstOrDefault();
        }

        // Gives the battlefield for a quest.
        public static string FindScene(CampHunt hunt, Settlement camp)
        {
            return Scenes.TryGetValue(hunt.Key, out string scene) ? scene : camp.LocationComplex.GetLocationWithId("hideout_center").GetSceneName(0);
        }

        public static Settlement FindNearest(CampHunt hunt, Vec2 position)
        {
            return Fitting(hunt).OrderBy(s => s.GetPosition2D.DistanceSquared(position)).FirstOrDefault();
        }

        // Gives the town a quest uses, or null if this map has none.
        public static Settlement FindTown(string quest)
        {
            Settlement town = FindPlace(quest);
            return town != null && town.IsTown ? town : null;
        }

        // Gives the town, castle or village a quest uses, or null if this map has none.
        public static Settlement FindPlace(string quest)
        {
            return Towns.TryGetValue(quest, out string id) ? Settlement.Find(id) : null;
        }

        private static IEnumerable<Settlement> Fitting(CampHunt hunt)
        {
            return Hideout.All.Select(h => h.Settlement).Where(s => s.Culture?.StringId == hunt.Culture && !IsTaken(hunt, s));
        }

        // No two quests share a hideout.
        private static bool IsTaken(CampHunt hunt, Settlement camp)
        {
            return CampHunt.All.Any(h => h != hunt && (h.Quest?.Camp == camp || Hideouts.TryGetValue(h.Key, out string id) && id == camp.StringId));
        }

        // Saves a picked spot. Spots picked on other maps are kept.
        public static bool Choose(string quest, Settlement camp)
        {
            XElement root = new XElement("QuestCamps");
            try
            {
                if (FileHelper.FileExists(ChosenPath))
                    root = XDocument.Parse(FileHelper.GetFileContentString(ChosenPath)).Root;
            }
            catch (Exception e)
            {
                SubModule.Log("the old quest camp file could not be read: " + e);
            }

            root.Elements("Camp").Where(c => (string)c.Attribute("quest") == quest && (string)c.Attribute("map") == Map).Remove();
            root.Add(new XElement("Camp", new XAttribute("quest", quest), new XAttribute("map", Map), new XAttribute("hideout", camp.StringId)));
            if (FileHelper.SaveFileString(ChosenPath, root.ToString()) != SaveResult.Success)
                return false;

            Hideouts[quest] = camp.StringId;
            return true;
        }
    }
}
