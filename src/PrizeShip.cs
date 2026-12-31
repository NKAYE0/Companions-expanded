using System;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using Helpers;
using TaleWorlds.CampaignSystem;
using TaleWorlds.CampaignSystem.Actions;
using TaleWorlds.CampaignSystem.ComponentInterfaces;
using TaleWorlds.CampaignSystem.GameState;
using TaleWorlds.CampaignSystem.Naval;
using TaleWorlds.CampaignSystem.Party;
using TaleWorlds.CampaignSystem.Settlements;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.Localization;
using TaleWorlds.ModuleManager;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // The ships won in quests.
    internal static class PrizeShip
    {
        // The files that describe the warship from John Silver's quest and the one Flokmar builds.
        public const string Warship = "quest_ship.xml";
        public const string Longship = "quest_boat.xml";

        private const string ChosenFile = "companions_expanded_ship.xml";

        // How far from the player to look for open water, in map units.
        private const int SearchRange = 30;
        private const int SearchDirections = 24;

        private static PlatformFilePath ChosenPath => new PlatformFilePath(TaleWorlds.Engine.EngineFilePaths.ConfigsPath, ChosenFile);

        // Gives the ship to the player, who sails off in it or finds it in the nearest harbour.
        public static void Give(string file, TextObject name, bool setSail)
        {
            Ship ship = Build(file);
            if (ship == null)
                return;
            ship.SetName(name);
            ChangeShipOwnerAction.ApplyByLooting(PartyBase.MainParty, ship);

            MobileParty party = MobileParty.MainParty;
            if (party.IsCurrentlyAtSea)
                return;
            Settlement harbour = Settlement.All.Where(s => s.HasPort).OrderBy(s => s.GetPosition2D.DistanceSquared(party.GetPosition2D)).FirstOrDefault();
            if (harbour == null)
            {
                SubModule.Log("no harbour found for the prize ship");
            }
            else if (setSail)
            {
                party.SetSailAtPosition(FindOpenWater(party.GetPosition2D, harbour) ?? harbour.PortPosition);
                party.SetMoveModeHold();
                (Game.Current.GameStateManager.ActiveState as MapState)?.Handler?.TeleportCameraToMainParty();
            }
            else if (!party.Anchor.IsValid)
            {
                party.Anchor.Settlement = harbour;
            }
        }

        // Finds the closest water that ships can sail to from the harbour.
        private static CampaignVec2? FindOpenWater(Vec2 center, Settlement harbour)
        {
            const MobileParty.NavigationType Naval = MobileParty.NavigationType.Naval;
            GameModels models = Campaign.Current.Models;
            MapDistanceModel distances = models.MapDistanceModel;
            int[] blocked = models.PartyNavigationModel.GetInvalidTerrainTypesForNavigationType(Naval);
            CampaignVec2 port = harbour.PortPosition;

            for (int range = 1; range <= SearchRange; range++)
            {
                for (int i = 0; i < SearchDirections; i++)
                {
                    CampaignVec2 place = new CampaignVec2(center + Vec2.FromRotation(MathF.TwoPI * i / SearchDirections) * range, false);
                    if (NavigationHelper.IsPositionValidForNavigationType(place, Naval)
                        && Campaign.Current.MapSceneWrapper.GetPathDistanceBetweenAIFaces(port.Face, place.Face, port.ToVec2(), place.ToVec2(), 0.3f, float.MaxValue, out _, blocked,
                            distances.RegionSwitchCostFromLandToSea, distances.RegionSwitchCostFromSeaToLand))
                        return place;
                }
            }
            return null;
        }

        // Uses the mod's own ship, unless the player picked another warship.
        private static Ship Build(string file)
        {
            try
            {
                if (file == Warship && FileHelper.FileExists(ChosenPath))
                {
                    Ship chosen = Build(XDocument.Parse(FileHelper.GetFileContentString(ChosenPath)).Root);
                    if (chosen != null)
                        return chosen;
                }
            }
            catch (Exception e)
            {
                SubModule.Log("could not read the chosen ship: " + e);
            }
            return Build(XDocument.Load(Path.Combine(ModuleHelper.GetModuleFullPath("CompanionsExpanded"), "ModuleData", file)).Root);
        }

        private static Ship Build(XElement plan)
        {
            string hullId = (string)plan.Attribute("hull");
            ShipHull hull = MBObjectManager.Instance.GetObject<ShipHull>(hullId);
            if (hull == null)
            {
                SubModule.Log("prize ship not found: " + hullId);
                return null;
            }

            Ship ship = new Ship(hull);
            bool useBest = (string)plan.Attribute("upgrades") == "best";
            foreach (string slot in hull.AvailableSlots.Keys.ToList())
            {
                string pieceId = (string)plan.Elements("Piece").FirstOrDefault(p => (string)p.Attribute("slot") == slot)?.Attribute("id");
                ShipUpgradePiece piece = useBest
                    ? hull.AvailableSlots[slot].MatchingPieces.Where(p => !p.NotMerchandise).OrderByDescending(p => p.HeavyValue).ThenBy(p => p.StringId, StringComparer.Ordinal).FirstOrDefault()
                    : pieceId == null ? null : MBObjectManager.Instance.GetObject<ShipUpgradePiece>(pieceId);
                if (piece != null)
                    ship.EquipUpgradePiece(slot, piece);
            }

            string figurehead = (string)plan.Attribute("figurehead");
            if (figurehead != null)
                ship.ChangeFigurehead(MBObjectManager.Instance.GetObject<Figurehead>(figurehead));
            ship.CustomSailPatternId = (string)plan.Attribute("sail") ?? "";
            return ship;
        }

        // Remembers one of the player's ships, with its upgrades, as the prize.
        public static bool Choose(Ship ship)
        {
            XElement plan = new XElement("PrizeShip", new XAttribute("hull", ship.ShipHull.StringId));
            if (ship.Figurehead != null)
                plan.Add(new XAttribute("figurehead", ship.Figurehead.StringId));
            if (!string.IsNullOrEmpty(ship.CustomSailPatternId))
                plan.Add(new XAttribute("sail", ship.CustomSailPatternId));
            foreach (string slot in ship.ShipHull.AvailableSlots.Keys)
            {
                ShipUpgradePiece piece = ship.GetPieceAtSlot(slot);
                if (piece != null)
                    plan.Add(new XElement("Piece", new XAttribute("slot", slot), new XAttribute("id", piece.StringId)));
            }
            return FileHelper.SaveFileString(ChosenPath, plan.ToString()) == SaveResult.Success;
        }
    }
}
