using System;
using System.Collections.Generic;
using System.Linq;
using System.Xml.Linq;
using TaleWorlds.CampaignSystem;
using TaleWorlds.Core;
using TaleWorlds.Library;
using TaleWorlds.MountAndBlade;
using TaleWorlds.ObjectSystem;

namespace CompanionsExpanded
{
    // The faces of the people the quests send the player to.
    internal static class QuestPeople
    {
        public const string Aemon = "ce_aemon";

        private const string File = "companions_expanded_people.xml";

        // A narrow, sunken face with a long chin. Each feature runs from 0 to 1, like the sliders in the face editor.
        private static readonly Dictionary<string, float> OldMan = new Dictionary<string, float>
        {
            { "face_width", 0.2f }, { "cheeks", 0.05f }, { "temple_width", 0.3f }, { "jaw_line", 0.3f }, { "chin_length", 0.7f },
            { "nose_size", 0.7f }, { "lip_thickness", 0.1f }, { "ear_size", 0.8f }, { "eyebrow_depth", 0.7f }
        };

        private static PlatformFilePath FilePath => new PlatformFilePath(TaleWorlds.Engine.EngineFilePaths.ConfigsPath, File);

        // Uses the face made in the game's editor, if there is one.
        public static void ShapeFaces()
        {
            try
            {
                MBBodyProperty look = Find(Aemon)?.BodyPropertyRange;
                if (look == null)
                    SubModule.Log("quest character not found: " + Aemon);
                else if (Load(Aemon) is BodyProperties chosen)
                    look.Init(chosen, chosen);
                else
                    Shape(look, OldMan);
            }
            catch (Exception e)
            {
                SubModule.Log("could not shape the face of " + Aemon + ": " + e);
            }
        }

        // Changes the face now and keeps it for every campaign.
        public static bool Save(CharacterObject person, BodyProperties body)
        {
            person.BodyPropertyRange.Init(body, body);
            XElement root = new XElement("People", new XElement("Person", new XAttribute("id", person.StringId), XElement.Parse(body.ToString())));
            return FileHelper.SaveFileString(FilePath, root.ToString()) == SaveResult.Success;
        }

        public static CharacterObject Find(string id)
        {
            return MBObjectManager.Instance.GetObject<CharacterObject>(id);
        }

        private static BodyProperties? Load(string id)
        {
            if (!FileHelper.FileExists(FilePath))
                return null;
            XElement person = XDocument.Parse(FileHelper.GetFileContentString(FilePath)).Root?.Elements("Person").FirstOrDefault(p => (string)p.Attribute("id") == id);
            string face = person?.Elements().FirstOrDefault()?.ToString(SaveOptions.DisableFormatting);
            return face != null && BodyProperties.FromString(face, out BodyProperties body) ? body : (BodyProperties?)null;
        }

        private static void Shape(MBBodyProperty look, Dictionary<string, float> features)
        {
            BodyProperties body = look.BodyPropertyMin;
            FaceGenerationParams face = FaceGenerationParams.Create();
            face.CurrentAge = body.Age;
            MBBodyProperties.GetParamsFromKey(ref face, body, false, false);
            int count = Math.Min(face.KeyWeights.Length, MBBodyProperties.GetFaceGenInstancesLength(face.CurrentRace, face.CurrentGender, (int)face.CurrentAge));
            for (int i = 0; i < count; i++)
            {
                string feature = MBBodyProperties.GetDeformKeyData(i, face.CurrentRace, face.CurrentGender, (int)face.CurrentAge).Id;
                if (feature != null && features.TryGetValue(feature, out float value))
                    face.KeyWeights[i] = value;
            }
            MBBodyProperties.ProduceNumericKeyWithParams(face, false, false, ref body);
            look.Init(body, body);
        }
    }
}
