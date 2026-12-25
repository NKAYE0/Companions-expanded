using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Places the companions in taverns.
    internal class CompanionSpawnBehavior : CampaignBehaviorBase
    {
        private string _spawnedIds = "";
        private bool _checkedThisSession;

        public override void RegisterEvents()
        {
            CampaignEvents.OnSessionLaunchedEvent.AddNonSerializedListener(this, OnSessionLaunched);
            CampaignEvents.OnCharacterCreationIsOverEvent.AddNonSerializedListener(this, _ => SpawnMissingCompanions());
            CampaignEvents.OnGameLoadFinishedEvent.AddNonSerializedListener(this, SpawnMissingCompanions);
            CampaignEvents.DailyTickEvent.AddNonSerializedListener(this, OnDailyTick);
        }

        // Remembers who has already appeared so nobody returns after death or dismissal.
        public override void SyncData(IDataStore dataStore)
        {
            dataStore.SyncData("ce_spawned_companions", ref _spawnedIds);
            _spawnedIds = _spawnedIds ?? "";
        }

        private void OnSessionLaunched(CampaignGameStarter starter)
        {
            CompanionLoadouts.PrepareEquipment();
        }

        private void OnDailyTick()
        {
            if (!_checkedThisSession)
                SpawnMissingCompanions();
            RemoveDisabledCompanions();
        }

        // Takes switched-off companions out of the taverns. Anyone already hired stays.
        private void RemoveDisabledCompanions()
        {
            foreach (CompanionLoadout loadout in CompanionLoadouts.All.Where(l => !l.IsEnabled))
            {
                Hero hero = CompanionLoadouts.FindHero(loadout.Id);
                if (hero == null || !CompanionLoadouts.IsHireable(hero) || hero.CurrentSettlement == null || hero.CurrentSettlement == Hero.MainHero.CurrentSettlement)
                    continue;
                try
                {
                    KillCharacterAction.ApplyByRemove(hero, false, true);
                    // Forgetting them lets them appear again if they are switched back on.
                    _spawnedIds = string.Join(";", _spawnedIds.Split(';').Where(id => id != loadout.Id));
                }
                catch (Exception e)
                {
                    SubModule.Log("could not remove " + loadout.Id + ": " + e);
                }
            }
        }

        // Creates every companion who has not appeared in this campaign yet.
        private void SpawnMissingCompanions()
        {
            if (_checkedThisSession)
                return;
            _checkedThisSession = true;

            HashSet<string> spawned = new HashSet<string>(_spawnedIds.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries));
            int added = 0;
            foreach (CompanionLoadout loadout in CompanionLoadouts.All)
            {
                if (!loadout.IsEnabled || spawned.Contains(loadout.Id))
                    continue;
                try
                {
                    if (!Spawn(loadout))
                        continue;
                    spawned.Add(loadout.Id);
                    added++;
                }
                catch (Exception e)
                {
                    SubModule.Log("could not create " + loadout.Id + ": " + e);
                }
            }
            _spawnedIds = string.Join(";", spawned);

            if (added > 0)
            {
                TextObject message = new TextObject("{=ce_arrived}Companions Expanded: {COUNT} new companions are waiting in taverns across the realm.");
                message.SetTextVariable("COUNT", added);
                InformationManager.DisplayMessage(new InformationMessage(message.ToString(), Colors.Yellow));
            }
        }

        // Creates one companion in a fitting town.
        private static bool Spawn(CompanionLoadout loadout)
        {
            CharacterObject template = loadout.Template;
            if (template == null)
            {
                SubModule.Log("missing character " + loadout.Id);
                return false;
            }

            CultureObject culture = CompanionLoadouts.GetCulture(loadout);

            Settlement home = CompanionLoadouts.FindHero(loadout.PartnerId)?.CurrentSettlement ?? ChooseTown(culture);
            if (home == null)
                return false;

            Hero hero = HeroCreator.CreateSpecialHero(template, home, null, null, (int)template.Age);
            hero.Culture = culture;
            hero.SetName(template.Name, template.Name);

            BodyProperties body = template.GetBodyPropertiesMin();
            hero.StaticBodyProperties = body.StaticProperties;
            hero.Weight = body.Weight;
            hero.Build = body.Build;
            if (GameTexts.TryGetText("ce_bio", out TextObject bio, loadout.Id))
                hero.EncyclopediaText = bio;

            hero.ChangeState(Hero.CharacterStates.Active);
            EnterSettlementAction.ApplyForCharacterOnly(hero, home);
            return true;
        }

        // Prefers a town of the right culture with the fewest of this mod's companions.
        private static Settlement ChooseTown(CultureObject culture)
        {
            List<Town> towns = Town.AllTowns.Where(t => t.Settlement.Culture == culture).ToList();
            if (towns.Count == 0)
                towns = Town.AllTowns.ToList();
            if (towns.Count == 0)
                return null;

            int fewest = towns.Min(CountOwnCompanions);
            return towns.Where(t => CountOwnCompanions(t) == fewest).ToList().GetRandomElement().Settlement;
        }

        private static int CountOwnCompanions(Town town)
        {
            return town.Settlement.HeroesWithoutParty.Count(h => CompanionLoadouts.Find(h) != null);
        }
    }
}
