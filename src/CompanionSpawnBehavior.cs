using System;
using System.Collections.Generic;
using System.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.ModuleManager;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // Places the companions in taverns and keeps pairs together.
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
            CampaignEvents.NewCompanionAdded.AddNonSerializedListener(this, OnNewCompanionAdded);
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
            KeepPairsTogether();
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
                if (spawned.Contains(loadout.Id) || ShouldSkip(loadout))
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

        private static bool ShouldSkip(CompanionLoadout loadout)
        {
            return !string.IsNullOrEmpty(loadout.SkipWithModule) && ModuleHelper.IsModuleActive(loadout.SkipWithModule);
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

            CultureObject culture = null;
            if (CompanionLoadouts.IsRotActive && !string.IsNullOrEmpty(loadout.RotCulture))
                culture = MBObjectManager.Instance.GetObject<CultureObject>(loadout.RotCulture);
            culture = culture ?? template.Culture;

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

        // Moves an unhired partner back to the other's town if they were separated.
        private static void KeepPairsTogether()
        {
            foreach (CompanionLoadout loadout in CompanionLoadouts.All)
            {
                // Each pair is listed twice, so only one side is handled.
                if (string.IsNullOrEmpty(loadout.PartnerId) || string.CompareOrdinal(loadout.Id, loadout.PartnerId) > 0)
                    continue;

                Hero first = CompanionLoadouts.FindHero(loadout.Id);
                if (first == null || !CompanionLoadouts.IsHireable(first) || first.CurrentSettlement == null)
                    continue;

                Hero second = CompanionLoadouts.FindHireablePartner(first);
                if (second == null || second.CurrentSettlement == first.CurrentSettlement)
                    continue;

                if (second.CurrentSettlement != null)
                    LeaveSettlementAction.ApplyForCharacterOnly(second);
                EnterSettlementAction.ApplyForCharacterOnly(second, first.CurrentSettlement);
            }
        }

        // Brings the partner along when one of a pair is hired.
        private static void OnNewCompanionAdded(Hero hero)
        {
            if (hero.CompanionOf != Clan.PlayerClan)
                return;

            Hero partner = CompanionLoadouts.FindHireablePartner(hero);
            if (partner == null)
                return;

            AddCompanionAction.Apply(Clan.PlayerClan, partner);
            AddHeroToPartyAction.Apply(partner, MobileParty.MainParty);
        }
    }
}
