using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.Core;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // A list of goods a companion asks the player to bring.
    internal class QuestMaterials
    {
        private readonly KeyValuePair<string, int>[] _needed;

        public QuestMaterials(params KeyValuePair<string, int>[] needed)
        {
            _needed = needed;
        }

        public static KeyValuePair<string, int> Of(string id, int count)
        {
            return new KeyValuePair<string, int>(id, count);
        }

        public bool HasEverything => _needed.All(m => Held(m.Key) >= m.Value);

        // For example "50 Hardwood, 30 Steel".
        public string FullList => List(_needed);

        public string MissingList => List(_needed.Select(m => Of(m.Key, m.Value - Held(m.Key))));

        public int Count => _needed.Length;

        public TextObject Name(int index)
        {
            return Item(_needed[index].Key)?.Name ?? new TextObject("{=!}" + _needed[index].Key);
        }

        public int Needed(int index)
        {
            return _needed[index].Value;
        }

        // How much of it the player has, up to what is needed.
        public int Shown(int index)
        {
            return Math.Min(Held(_needed[index].Key), _needed[index].Value);
        }

        public void Take()
        {
            foreach (KeyValuePair<string, int> material in _needed)
                PartyBase.MainParty.ItemRoster.AddToCounts(Item(material.Key), -material.Value);
        }

        // Puts what is missing in the player's bags. Used by the cheat menu.
        public void GiveMissing()
        {
            foreach (KeyValuePair<string, int> material in _needed.Where(m => Item(m.Key) != null && Held(m.Key) < m.Value))
                PartyBase.MainParty.ItemRoster.AddToCounts(Item(material.Key), material.Value - Held(material.Key));
        }

        private static ItemObject Item(string id)
        {
            return MBObjectManager.Instance.GetObject<ItemObject>(id);
        }

        private static int Held(string id)
        {
            ItemObject item = Item(id);
            return item == null ? 0 : PartyBase.MainParty.ItemRoster.GetItemNumber(item);
        }

        private static string List(IEnumerable<KeyValuePair<string, int>> materials)
        {
            return string.Join(", ", materials.Where(m => m.Value > 0).Select(m => m.Value + " " + (Item(m.Key)?.Name.ToString() ?? m.Key)));
        }
    }
}
