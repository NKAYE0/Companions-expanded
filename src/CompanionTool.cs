using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Xml.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.GameState;
using TaleWorlds.CampaignSystem.Naval;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Core.ImageIdentifiers;
using TaleWorlds.Engine;
using TaleWorlds.InputSystem;
using TaleWorlds.Library;
using TaleWorlds.Localization;

namespace CompanionsExpanded
{
    // A cheat mode menu for setting up the companions. Opens with Ctrl+O on the campaign map.
    internal static class CompanionTool
    {
        private const string ExportFile = "companions_expanded_export.xml";

        private static readonly Dictionary<EquipmentIndex, string> SlotNames = new Dictionary<EquipmentIndex, string>
        {
            { EquipmentIndex.Weapon0, "Item0" }, { EquipmentIndex.Weapon1, "Item1" }, { EquipmentIndex.Weapon2, "Item2" }, { EquipmentIndex.Weapon3, "Item3" },
            { EquipmentIndex.Head, "Head" }, { EquipmentIndex.Body, "Body" }, { EquipmentIndex.Cape, "Cape" }, { EquipmentIndex.Gloves, "Gloves" },
            { EquipmentIndex.Leg, "Leg" }, { EquipmentIndex.Horse, "Horse" }, { EquipmentIndex.HorseHarness, "HorseHarness" }
        };

        // Runs on the next frame, once the last pop-up has closed.
        private static Action _next;

        // Watches for the shortcut key.
        public static void Tick()
        {
            if (Campaign.Current == null || Game.Current == null || !Game.Current.CheatMode || !(Game.Current.GameStateManager?.ActiveState is MapState))
            {
                _next = null;
                return;
            }

            try
            {
                if (_next != null)
                {
                    Action action = _next;
                    _next = null;
                    action();
                }
                else if (Input.IsKeyPressed(InputKey.O) && (Input.IsKeyDown(InputKey.LeftControl) || Input.IsKeyDown(InputKey.RightControl)) && CanOpen())
                {
                    ShowMenu();
                }
            }
            catch (Exception e)
            {
                SubModule.Log("companion tool failed: " + e);
                if (LoadingWindow.IsLoadingWindowActive)
                    LoadingWindow.DisableGlobalLoadingWindow();
                Say(new TextObject("{=ce_tool_failed}The companion tool hit a problem. The details are in the game's log file."), false);
            }
        }

        private static bool CanOpen()
        {
            return !InformationManager.IsAnyInquiryActive() && !Campaign.Current.ConversationManager.IsConversationInProgress
                && MobileParty.MainParty != null && MobileParty.MainParty.MapEvent == null && Hero.MainHero.IsActive;
        }

        private static void ShowMenu()
        {
            List<InquiryElement> options = new List<InquiryElement>
            {
                Option(HireEveryone, "{=ce_tool_hire}Bring every companion to my party, free"),
                TestingLimits.IsOn
                    ? Option(AskNormalLimit, "{=ce_tool_limit_off}Put my companion limit back to normal")
                    : Option(RaiseLimit, "{=ce_tool_limit_on}Raise my companion limit to 99 for testing"),
                Option(PickLooks, "{=ce_tool_looks}Change a companion's looks"),
                Option(Export, "{=ce_tool_export}Send gear and looks to the review page"),
                Option(PickReset, "{=ce_tool_reset}Put chosen companions back to their mod defaults"),
                Option(AskResetAll, "{=ce_tool_reset_all}Set all companions to default gear and appearance"),
                Option(PickCampToMove, "{=ce_tool_camp}Move a quest's camp to the nearest hideout"),
                Option(PickPlaceToVisit, "{=ce_tool_camp_go}Take me to a quest's location"),
                Option(PickTrustToEarn, "{=ce_tool_trust}Complete the first part of a running quest"),
                Option(PickQuestsToReset, "{=ce_tool_replay}Reset quests so they can be played again")
            };
            if (CompanionLoadouts.IsRotActive)
                options.Insert(3, Option(EditAemon, "{=ce_tool_aemon}Change Maester Aemon's looks"));
            if (CompanionLoadouts.IsWarSailsActive)
                options.Add(Option(PickPrizeShip, "{=ce_tool_ship}Choose the ship won in Man O' War"));
            Ask("{=ce_tool_title}Companion setup", "{=ce_tool_text}To change gear, close this and use your inventory screen. In cheat mode it lists every item in the game.",
                options, 1, picked => ((Action)picked[0].Identifier)());
        }

        // Adds everyone who has not been hired yet, wherever they are.
        private static void HireEveryone()
        {
            if (MobileParty.MainParty.CurrentSettlement != null)
            {
                Say(new TextObject("{=ce_tool_leave}Leave this settlement first, then try again."), false);
                return;
            }

            int before = Clan.PlayerClan.Companions.Count;
            foreach (CompanionLoadout loadout in CompanionLoadouts.All.ToList())
            {
                Hero hero = CompanionLoadouts.FindHero(loadout.Id);
                if (!loadout.IsEnabled || hero == null || !CompanionLoadouts.IsHireable(hero))
                    continue;
                if (hero.CurrentSettlement != null)
                    LeaveSettlementAction.ApplyForCharacterOnly(hero);
                AddCompanionAction.Apply(Clan.PlayerClan, hero);
                // A pair joins together, so the partner may already be in the party.
                if (hero.PartyBelongedTo == null)
                    AddHeroToPartyAction.Apply(hero, MobileParty.MainParty);
            }
            Say(new TextObject("{=ce_tool_hired}{COUNT} companions joined your party.").SetTextVariable("COUNT", Clan.PlayerClan.Companions.Count - before), true);
        }

        private static void RaiseLimit()
        {
            if (TestingLimits.Set(true))
                Say(new TextObject("{=ce_tool_limit_is_on}Your companion limit is now {LIMIT}, and your party has room for {ROOM} more. It lasts as long as cheat mode is on.")
                    .SetTextVariable("LIMIT", Clan.PlayerClan.CompanionLimit).SetTextVariable("ROOM", TestingLimits.ExtraTroops), true);
            else
                Say(new TextObject("{=ce_tool_not_saved}The file could not be saved."), false);
        }

        // Asks first, because the game sends companions away when there are too many.
        private static void AskNormalLimit()
        {
            InformationManager.ShowInquiry(new InquiryData(
                new TextObject("{=ce_tool_limit_title}Go back to the normal limit?").ToString(),
                new TextObject("{=ce_tool_limit_text}If you have more companions than the normal limit, the game warns you and then sends them away one by one after about six days.").ToString(),
                true, true, GameTexts.FindText("str_yes").ToString(), GameTexts.FindText("str_no").ToString(), () => _next = RestoreLimit, null), true);
        }

        private static void RestoreLimit()
        {
            if (TestingLimits.Set(false))
                Say(new TextObject("{=ce_tool_limit_is_off}Your companion limit is back to {LIMIT}.").SetTextVariable("LIMIT", Clan.PlayerClan.CompanionLimit), true);
            else
                Say(new TextObject("{=ce_tool_not_saved}The file could not be saved."), false);
        }

        private static void PickLooks()
        {
            AskForCompanions("{=ce_tool_looks_title}Whose looks do you want to change?", "{=ce_tool_looks_text}The face editor opens next.", 1, heroes =>
            {
                Game.Current.GameStateManager.PushState(Game.Current.GameStateManager.CreateState<CompanionLooksState>(heroes[0]));
            });
        }

        private static void EditAemon()
        {
            Game.Current.GameStateManager.PushState(Game.Current.GameStateManager.CreateState<CompanionLooksState>(QuestPeople.Find(QuestPeople.Aemon)));
        }

        private static void PickReset()
        {
            AskForCompanions("{=ce_tool_reset_title}Who should go back to their defaults?", "{=ce_tool_reset_text}The gear they are wearing now is replaced and lost.", 0, heroes =>
            {
                foreach (Hero hero in heroes)
                    ResetToDefaults(hero);
                Say(new TextObject("{=ce_tool_was_reset}{COUNT} companions are back to their mod defaults.").SetTextVariable("COUNT", heroes.Count), true);
            });
        }

        // Asks first, because the gear they wear now is lost.
        private static void AskResetAll()
        {
            InformationManager.ShowInquiry(new InquiryData(
                new TextObject("{=ce_tool_reset_all_title}Set all companions to default?").ToString(),
                new TextObject("{=ce_tool_reset_all_text}Every companion from this mod, hired or not, gets their default gear and appearance back. The gear they are wearing now is replaced and lost.").ToString(),
                true, true, GameTexts.FindText("str_yes").ToString(), GameTexts.FindText("str_no").ToString(), () => _next = ResetAll, null), true);
        }

        private static void ResetAll()
        {
            int done = 0, failed = 0;
            foreach (CompanionLoadout loadout in CompanionLoadouts.All.Where(l => l.IsEnabled).ToList())
            {
                Hero hero = CompanionLoadouts.FindHero(loadout.Id);
                // Anyone who leads or serves another clan as a lord is left alone.
                if (hero == null || (hero.IsLord && hero.Clan != Clan.PlayerClan))
                    continue;
                try
                {
                    ResetToDefaults(hero);
                    done++;
                }
                catch (Exception e)
                {
                    failed++;
                    SubModule.Log("could not reset " + loadout.Id + ": " + e);
                }
            }
            if (done > 0 || failed == 0)
                Say(new TextObject("{=ce_tool_was_reset}{COUNT} companions are back to their mod defaults.").SetTextVariable("COUNT", done), true);
            if (failed > 0)
                Say(new TextObject("{=ce_tool_reset_failed}{COUNT} companions could not be reset. The details are in the game's log file.").SetTextVariable("COUNT", failed), false);
        }

        private static void ResetToDefaults(Hero hero)
        {
            CompanionLoadout loadout = CompanionLoadouts.Find(hero);
            CharacterObject template = loadout.Template;
            EquipmentHelper.AssignHeroEquipmentFromEquipment(hero, template.FirstBattleEquipment);
            EquipmentHelper.AssignHeroEquipmentFromEquipment(hero, template.FirstCivilianEquipment);

            BodyProperties body = template.GetBodyPropertiesMin();
            hero.StaticBodyProperties = body.StaticProperties;
            hero.Weight = body.Weight;
            hero.Build = body.Build;
            if ((int)template.Age != (int)hero.Age)
                hero.SetBirthDay(CampaignTime.YearsFromNow(-((int)template.Age + 0.1f)));
            hero.Culture = CompanionLoadouts.GetCulture(loadout);
        }

        // Writes the gear and looks of every hired companion to a file the review page reads.
        private static void Export()
        {
            List<Hero> heroes = HiredCompanions();
            XElement root = new XElement("CompanionExport", new XAttribute("rot", CompanionLoadouts.IsRotActive));
            foreach (Hero hero in heroes)
            {
                root.Add(new XElement("Companion",
                    new XAttribute("id", CompanionLoadouts.Find(hero).Id),
                    new XAttribute("age", (int)hero.Age),
                    new XAttribute("weight", hero.Weight.ToString("0.####", CultureInfo.InvariantCulture)),
                    new XAttribute("build", hero.Build.ToString("0.####", CultureInfo.InvariantCulture)),
                    new XElement("Face", hero.BodyProperties.ToString()),
                    DescribeGear("Battle", hero.BattleEquipment),
                    DescribeGear("Civilian", hero.CivilianEquipment)));
            }

            PlatformFilePath path = new PlatformFilePath(EngineFilePaths.ConfigsPath, ExportFile);
            if (heroes.Count == 0)
                Say(new TextObject("{=ce_tool_nobody}None of this mod's companions are in your clan yet."), false);
            else if (FileHelper.SaveFileString(path, root.ToString()) == SaveResult.Success)
                Say(new TextObject("{=ce_tool_exported}Saved {COUNT} companions. Open the review page and choose \"Bring in from game\".").SetTextVariable("COUNT", heroes.Count), true);
            else
                Say(new TextObject("{=ce_tool_not_saved}The file could not be saved."), false);
        }

        private static void PickCampToMove()
        {
            List<InquiryElement> options = CampHunt.All.Where(h => h.Camp != null).Select(h => new InquiryElement(h, QuestText.Find(h.TextGroup, "title").ToString(), null)).ToList();
            Ask("{=ce_tool_camp_title}Which quest's camp should move?", "{=ce_tool_camp_text}It moves to the nearest hideout of the right kind: coastal for Jack Rackham and John Silver, beyond the Wall for the Ashen Ghost.",
                options, 1, picked => MoveCamp((CampHunt)picked[0].Identifier));
        }

        // Keeps the hideout nearest to the player for the quest.
        private static void MoveCamp(CampHunt hunt)
        {
            Settlement camp = QuestCamps.FindNearest(hunt, MobileParty.MainParty.GetPosition2D);
            if (hunt.Quest?.IsProving == false)
                Say(new TextObject("{=ce_tool_camp_busy3}You have already been told where that camp is. Reset that quest first, then move it."), false);
            else if (camp == null)
                Say(new TextObject("{=ce_tool_camp_none}There is no place for that quest on this map."), false);
            else if (QuestCamps.Choose(hunt.Key, camp))
            {
                hunt.Quest?.MoveTo(camp);
                SayPlace("{=ce_tool_camp_set}The camp is now the one {REGION} ({ID}).", hunt, camp);
            }
            else
                Say(new TextObject("{=ce_tool_not_saved}The file could not be saved."), false);
        }

        // Skips the battles, friendship, goods or waiting a companion asks for first.
        private static void PickTrustToEarn()
        {
            List<InquiryElement> options = CampHunt.All.Where(h => h.Quest?.IsProving == true).Select(h => VisitOption(h.TextGroup, () => h.Quest?.EarnTrust())).ToList();
            if (CompanionQuest.Running<StarOrbsQuest>() is StarOrbsQuest orbs && !orbs.HasAll)
                options.Add(VisitOption("ce_orb", orbs.FindTheRest));
            if (CompanionQuest.Running<TrainingQuest>() is TrainingQuest training && !training.IsBuilt)
                options.Add(new InquiryElement((Action)training.GiveMaterials, training.Title.ToString(), null));
            foreach (StagedQuest quest in StagedQuestBehavior.All.Where(q => q.HasShortcut).ToList())
                options.Add(new InquiryElement((Action)quest.TakeShortcut, quest.Title.ToString(), null));
            foreach (StagedQuestBehavior line in Campaign.Current.CampaignBehaviorManager.GetBehaviors<StagedQuestBehavior>().Where(b => b.Waiting != null).ToList())
                options.Add(new InquiryElement((Action)line.SkipWait, new TextObject("{=ce_tool_no_wait}{QUEST} (skip the wait before it is offered)").SetTextVariable("QUEST", line.Waiting).ToString(), null));
            if (options.Count == 0)
                Say(new TextObject("{=ce_tool_trust_none4}No quest has a first part left to skip. Start a quest first, or hire a companion who has one."), false);
            else
                Ask("{=ce_tool_visit_title}Which quest?", "{=ce_tool_trust_text10}Jack, Takeshi, Willim and Hit speak to you as soon as you are back on the map. John Silver, the Ashen Ghost and Daryl wait for you to talk to them. For Bulma's training area and Flokmar's boat you get the materials, Flokmar's battles count as won, and so do Kozharo's and the Black Swordsman's enemies. For the starred orbs you get the first six, and the last one if you pick it again. Rodrick's old friends answer at once.", options, 1, picked => ((Action)picked[0].Identifier)());
        }

        // Picks whose quests start over. Companions who have died cannot give theirs again.
        private static void PickQuestsToReset()
        {
            if (!QuestMap.IsFree())
            {
                Say(new TextObject("{=ce_tool_leave}Leave this settlement first, then try again."), false);
                return;
            }
            List<IGrouping<string, QuestReplay>> lines = QuestReplay.FindAll();
            List<InquiryElement> options = new List<InquiryElement>
            {
                Option(() => ResetAllQuests(lines), "{=ce_tool_replay_all}Every companion, from their first quest")
            };
            foreach (IGrouping<string, QuestReplay> line in lines)
            {
                Hero hero = CompanionLoadouts.FindHero(line.Key);
                options.Add(new InquiryElement((Action)(() => PickQuestToReplay(line)), QuestReplay.NameOf(line.Key).ToString(),
                    hero == null ? null : new CharacterImageIdentifier(CharacterCode.CreateFrom(hero.CharacterObject)), hero != null,
                    hero != null ? null : new TextObject("{=ce_tool_replay_dead}They have died or left for good. Load an earlier save to play their quests again.").ToString()));
            }
            Ask("{=ce_tool_replay_title}Whose quests should start over?", "{=ce_tool_replay_text}Progress in their running quest is lost. You keep every reward you already have, and you can earn them again.",
                options, 1, picked => ((Action)picked[0].Identifier)());
        }

        // Asks which quest to go back to when a companion has more than one.
        private static void PickQuestToReplay(IGrouping<string, QuestReplay> line)
        {
            List<InquiryElement> options = line.Select(r => new InquiryElement((Action)(() => ResetQuest(r)), r.Title.ToString(), null)).ToList();
            if (options.Count == 1)
                ResetQuest(line.First());
            else
                Ask("{=ce_tool_replay_from}Start again from which quest?", "{=ce_tool_replay_from_text}The quests before it count as done, and the ones after it can be played again too.",
                    options, 1, picked => ((Action)picked[0].Identifier)());
        }

        private static void ResetQuest(QuestReplay quest)
        {
            quest.Restart();
            bool isHere = CompanionLoadouts.FindHero(quest.CompanionId) is Hero hero && QuestDialogue.IsHere(hero, quest.CompanionId);
            Say(new TextObject(isHere ? "{=ce_tool_replayed}{QUEST} can be played again." : "{=ce_tool_replayed_away}{QUEST} can be played again once {NAME} is in your party.")
                .SetTextVariable("QUEST", quest.Title).SetTextVariable("NAME", QuestReplay.NameOf(quest.CompanionId)), true);
        }

        private static void ResetAllQuests(List<IGrouping<string, QuestReplay>> lines)
        {
            int done = 0, failed = 0;
            foreach (IGrouping<string, QuestReplay> line in lines.Where(l => CompanionLoadouts.FindHero(l.Key) != null))
            {
                try
                {
                    line.First().Restart();
                    done++;
                }
                catch (Exception e)
                {
                    failed++;
                    SubModule.Log("could not reset the quests of " + line.Key + ": " + e);
                }
            }
            Say(new TextObject("{=ce_tool_replayed_all}The quests of {COUNT} companions can be played again.").SetTextVariable("COUNT", done), true);
            if (failed > 0)
                Say(new TextObject("{=ce_tool_replay_failed}{COUNT} companions' quests could not be reset. The details are in the game's log file.").SetTextVariable("COUNT", failed), false);
        }

        // Copies one of the player's own ships, upgrades included.
        private static void PickPrizeShip()
        {
            List<InquiryElement> options = MobileParty.MainParty.Ships.Select(s => new InquiryElement(s, s.Name + " (" + s.ShipHull.Name + ")", null)).ToList();
            if (options.Count == 0)
            {
                Say(new TextObject("{=ce_tool_ship_none}You have no ships. Buy the one you want and fit its upgrades, then try again."), false);
                return;
            }
            Ask("{=ce_tool_ship_title}Which ship should be the prize?", "{=ce_tool_ship_text}The quest will give a new copy of it, with the same upgrades, figurehead and sails. You keep yours.", options, 1, picked =>
            {
                Ship ship = (Ship)picked[0].Identifier;
                if (PrizeShip.Choose(ship))
                    Say(new TextObject("{=ce_tool_ship_set}The prize for Man O' War is now a copy of {SHIP}.").SetTextVariable("SHIP", ship.Name), true);
                else
                    Say(new TextObject("{=ce_tool_not_saved}The file could not be saved."), false);
            });
        }

        private static void PickPlaceToVisit()
        {
            if (MobileParty.MainParty.CurrentSettlement != null || MobileParty.MainParty.IsCurrentlyAtSea)
            {
                Say(new TextObject("{=ce_tool_camp_leave}Leave this settlement or go ashore first, then try again."), false);
                return;
            }

            List<InquiryElement> options = CampHunt.All.Where(h => h.Camp != null).Select(h => VisitOption(h.TextGroup, () =>
            {
                MoveParty(h.Camp.GatePosition);
                SayPlace("{=ce_tool_camp_here}The camp is here, {REGION} ({ID}).", h, h.Camp);
            })).ToList();
            AddTown(options, "ce_lord", LordBattleBehavior.Quest);
            AddTown(options, "ce_study", StudyBehavior.Quest);
            foreach (StagedQuest quest in StagedQuestBehavior.All.Where(q => q.IsOpen && q.Place != null).ToList())
            {
                Settlement place = quest.Place;
                options.Add(new InquiryElement((Action)(() =>
                {
                    MoveParty(place.GatePosition);
                    Say(new TextObject("{=ce_tool_town_here}This quest takes place at {TOWN}.").SetTextVariable("TOWN", place.Name), true);
                }), quest.Title.ToString(), null));
            }
            Ask("{=ce_tool_visit_title}Which quest?", "{=ce_tool_visit_text}Your party is moved there straight away.", options, 1, picked => ((Action)picked[0].Identifier)());
        }

        private static void AddTown(List<InquiryElement> options, string textGroup, string quest)
        {
            Settlement town = QuestCamps.FindTown(quest);
            if (town != null)
                options.Add(VisitOption(textGroup, () =>
                {
                    MoveParty(town.GatePosition);
                    Say(new TextObject("{=ce_tool_town_here}This quest takes place at {TOWN}.").SetTextVariable("TOWN", town.Name), true);
                }));
        }

        private static InquiryElement VisitOption(string textGroup, Action visit)
        {
            return new InquiryElement(visit, QuestText.Find(textGroup, "title").ToString(), null);
        }

        private static void MoveParty(CampaignVec2 place)
        {
            MobileParty.MainParty.Position = place;
            MobileParty.MainParty.SetMoveModeHold();
            (Game.Current.GameStateManager.ActiveState as MapState)?.Handler?.TeleportCameraToMainParty();
        }

        private static void SayPlace(string text, CampHunt hunt, Settlement camp)
        {
            Say(new TextObject(text).SetTextVariable("REGION", QuestText.Region(hunt.TextGroup, camp)).SetTextVariable("ID", camp.StringId), true);
        }

        private static IEnumerable<XElement> DescribeGear(string name, Equipment equipment)
        {
            foreach (KeyValuePair<EquipmentIndex, string> slot in SlotNames)
            {
                ItemObject item = equipment[slot.Key].Item;
                if (item != null)
                    yield return new XElement(name, new XAttribute("slot", slot.Value), new XAttribute("item", item.StringId), new XAttribute("name", item.Name.ToString()));
            }
        }

        private static List<Hero> HiredCompanions()
        {
            return CompanionLoadouts.All.Where(l => l.IsEnabled).Select(l => CompanionLoadouts.FindHero(l.Id)).Where(h => h != null && h.CompanionOf == Clan.PlayerClan).ToList();
        }

        private static void AskForCompanions(string title, string text, int limit, Action<List<Hero>> done)
        {
            List<Hero> heroes = HiredCompanions();
            if (heroes.Count == 0)
            {
                Say(new TextObject("{=ce_tool_nobody}None of this mod's companions are in your clan yet."), false);
                return;
            }
            List<InquiryElement> options = heroes.Select(h => new InquiryElement(h, h.Name.ToString(), new CharacterImageIdentifier(CharacterCode.CreateFrom(h.CharacterObject)))).ToList();
            Ask(title, text, options, limit == 0 ? options.Count : limit, picked => done(picked.Select(p => (Hero)p.Identifier).ToList()));
        }

        private static InquiryElement Option(Action action, string text)
        {
            return new InquiryElement(action, new TextObject(text).ToString(), null);
        }

        private static void Ask(string title, string text, List<InquiryElement> options, int limit, Action<List<InquiryElement>> done)
        {
            MBInformationManager.ShowMultiSelectionInquiry(new MultiSelectionInquiryData(new TextObject(title).ToString(), new TextObject(text).ToString(), options, true, 1, limit,
                GameTexts.FindText("str_done").ToString(), GameTexts.FindText("str_cancel").ToString(),
                picked =>
                {
                    if (picked != null && picked.Count > 0)
                        _next = () => done(picked);
                }, null), true);
        }

        private static void Say(TextObject message, bool good)
        {
            InformationManager.DisplayMessage(new InformationMessage(message.ToString(), good ? Colors.Green : Colors.Red));
        }
    }
}
