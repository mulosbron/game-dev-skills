using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using PixelCreatures.Core;
using PixelCreatures.Core.Export;
using PixelCreatures.Core.Genetics;
using PixelCreatures.Core.Rendering;
using PixelCreatures.Core.Serialization;

namespace PixelCreatures.Harness
{
    public static class Program
    {
        public static CreatureRegistry CreateRegistry()
        {
            var registry = CreatureRegistry.CreateDefault();
            registry.DiscoverExtensions(typeof(Program).Assembly);
            return registry;
        }

        public static int Main(string[] args)
        {
            if (args.Length == 0 || args[0] == "help" || args[0] == "-h" || args[0] == "--help")
            {
                PrintHelp();
                return 0;
            }

            string command = args[0].ToLowerInvariant();
            try
            {
                return command switch
                {
                    "list-families" => ListFamilies(),
                    "generate" => HandleGenerate(args),
                    "mutate" => HandleMutate(args),
                    "breed" => HandleBreed(args),
                    "test" => RunTest(args),
                    "goldens" => RunGoldens(),
                    _ => UnknownCommand(command)
                };
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[Error] {ex.Message}");
                if (Environment.GetEnvironmentVariable("DEBUG") == "1")
                {
                    Console.Error.WriteLine(ex.StackTrace);
                }
                return 1;
            }
        }

        private static int UnknownCommand(string command)
        {
            Console.Error.WriteLine($"Unknown command: {command}");
            PrintHelp();
            return 1;
        }

        private static void PrintHelp()
        {
            Console.WriteLine("Procedural Pixel Creatures - Core Harness CLI");
            Console.WriteLine("Usage: CoreHarness <command> [options]");
            Console.WriteLine();
            Console.WriteLine("Commands:");
            Console.WriteLine("  list-families                       List all 9 available creature families");
            Console.WriteLine("  generate [options]                  Generate creature sprites, strips & presets");
            Console.WriteLine("  mutate [options]                    Mutate a creature genome preset");
            Console.WriteLine("  breed [options]                     Crossbreed two creature genome presets");
            Console.WriteLine("  test <outdir> [filter] [seeds]      Run core framework test suite");
            Console.WriteLine("  goldens                             Print deterministic golden hash baselines");
            Console.WriteLine();
            Console.WriteLine("Options for 'generate':");
            Console.WriteLine("  --family <id>          Family ID (default: quadruped)");
            Console.WriteLine("  --seed <ulong>         RNG seed (default: randomized)");
            Console.WriteLine("  --out <dir>            Output directory (default: ./output)");
            Console.WriteLine("  --name <string>        Custom sprite base name");
            Console.WriteLine("  --clips <list>         Comma-separated: idle,walk,run,action,hit,sleep,all (default: idle,walk)");
            Console.WriteLine("  --dirs <list>          Directions: S, N, E, W or 0-7, or 'cardinal', 'all' (default: S)");
            Console.WriteLine("  --fps <int>            FPS (6, 10, 12, 15, 20, 30; default: 12)");
            Console.WriteLine("  --shadow <bool>        Render ground drop shadow (default: true)");
            Console.WriteLine("  --strips               Export GameMaker horizontal strips (default: true)");
            Console.WriteLine("  --sheet                Export full atlas sprite sheet & metadata json");
            Console.WriteLine("  --still                Export single front still PNG (default: true)");
            Console.WriteLine("  --preset               Export genome preset JSON (default: true)");
            Console.WriteLine("  --json                 Output execution result as JSON");
            Console.WriteLine();
            Console.WriteLine("Options for 'mutate':");
            Console.WriteLine("  --parent <file.json>   Source creature preset JSON (required)");
            Console.WriteLine("  --out <dir>            Output directory");
            Console.WriteLine("  --count <int>          Number of offspring to generate (default: 4)");
            Console.WriteLine("  --strength <float>     Mutation strength 0.0 - 1.0 (default: 0.35)");
            Console.WriteLine("  --seed <ulong>         RNG seed");
            Console.WriteLine();
            Console.WriteLine("Options for 'breed':");
            Console.WriteLine("  --parent-a <file.json> First parent creature preset JSON (required)");
            Console.WriteLine("  --parent-b <file.json> Second parent creature preset JSON (required)");
            Console.WriteLine("  --out <dir>            Output directory");
            Console.WriteLine("  --count <int>          Number of offspring to generate (default: 4)");
            Console.WriteLine("  --strength <float>     Mutation drift strength (default: 0.25)");
            Console.WriteLine("  --seed <ulong>         RNG seed");
        }

        private static int ListFamilies()
        {
            var reg = CreateRegistry();
            Console.WriteLine("Registered Creature Families (9 Built-in & Extensions):");
            Console.WriteLine("-------------------------------------------------------");
            foreach (var f in reg.Families)
            {
                Console.WriteLine($"• ID: {f.Id,-12} | Display: {f.DisplayName,-18} | {f.Description}");
            }
            return 0;
        }

        private static int HandleGenerate(string[] args)
        {
            var dict = ParseArgs(args);
            string familyId = dict.GetValueOrDefault("--family", "quadruped");
            ulong seed = dict.ContainsKey("--seed") ? ulong.Parse(dict["--seed"], CultureInfo.InvariantCulture) : (ulong)Random.Shared.NextInt64();
            string outDir = Path.GetFullPath(dict.GetValueOrDefault("--out", "output"));
            string? customName = dict.TryGetValue("--name", out var cn) ? cn : null;
            string clipsRaw = dict.GetValueOrDefault("--clips", "idle,walk");
            string dirsRaw = dict.GetValueOrDefault("--dirs", "S");
            int fps = dict.ContainsKey("--fps") ? int.Parse(dict["--fps"], CultureInfo.InvariantCulture) : 12;
            bool shadow = !dict.ContainsKey("--shadow") || bool.Parse(dict["--shadow"]);
            bool jsonOutput = dict.ContainsKey("--json");

            bool exportStrips = !dict.ContainsKey("--strips") || bool.Parse(dict["--strips"]);
            bool exportSheet = dict.ContainsKey("--sheet") && (dict["--sheet"] == "" || bool.Parse(dict["--sheet"]));
            bool exportStill = !dict.ContainsKey("--still") || bool.Parse(dict["--still"]);
            bool exportPreset = !dict.ContainsKey("--preset") || bool.Parse(dict["--preset"]);

            var reg = CreateRegistry();
            if (!reg.TryGetFamily(familyId, out var family))
            {
                Console.Error.WriteLine($"[Error] Family '{familyId}' not found. Run 'list-families' to see valid families.");
                return 1;
            }

            var genome = GenomeFactory.Sample(family, seed);
            if (!string.IsNullOrEmpty(customName))
            {
                genome = genome.WithName(customName);
            }

            return ExportCreature(reg, genome, outDir, clipsRaw, dirsRaw, fps, shadow, exportStrips, exportSheet, exportStill, exportPreset, jsonOutput);
        }

        private static int HandleMutate(string[] args)
        {
            var dict = ParseArgs(args);
            if (!dict.TryGetValue("--parent", out var parentFile) || !File.Exists(parentFile))
            {
                Console.Error.WriteLine("[Error] Please specify an existing preset JSON with --parent <path>");
                return 1;
            }

            string outDir = Path.GetFullPath(dict.GetValueOrDefault("--out", "output"));
            int count = dict.ContainsKey("--count") ? int.Parse(dict["--count"], CultureInfo.InvariantCulture) : 4;
            double strength = dict.ContainsKey("--strength") ? double.Parse(dict["--strength"], CultureInfo.InvariantCulture) : 0.35;
            ulong baseSeed = dict.ContainsKey("--seed") ? ulong.Parse(dict["--seed"], CultureInfo.InvariantCulture) : (ulong)Random.Shared.NextInt64();
            bool jsonOutput = dict.ContainsKey("--json");

            var reg = CreateRegistry();
            var serializer = new GenomeSerializer(reg);
            var parentResult = serializer.Deserialize(File.ReadAllText(parentFile));
            if (!parentResult.Ok || parentResult.Genome == null)
            {
                Console.Error.WriteLine($"[Error] Failed to load parent genome: {parentResult.Describe()}");
                return 1;
            }

            var parentGenome = parentResult.Genome;
            var settings = new MutationSettings { Strength = strength };

            Console.WriteLine($"Mutating '{parentGenome.Name}' ({parentGenome.FamilyId}) into {count} offspring (Strength: {strength:0.00})...");
            for (int i = 0; i < count; i++)
            {
                ulong childSeed = StableHash.Combine(baseSeed, (ulong)(i * 1009 + 42));
                var childGenome = GenomeOps.Mutate(parentGenome, settings, childSeed);
                string childDir = Path.Combine(outDir, $"child_{i + 1}_{childGenome.Name.ToLowerInvariant()}");
                ExportCreature(reg, childGenome, childDir, "idle,walk", "S", 12, true, true, false, true, true, jsonOutput);
            }

            return 0;
        }

        private static int HandleBreed(string[] args)
        {
            var dict = ParseArgs(args);
            if (!dict.TryGetValue("--parent-a", out var parentAFile) || !File.Exists(parentAFile))
            {
                Console.Error.WriteLine("[Error] Missing or invalid --parent-a <path>");
                return 1;
            }
            if (!dict.TryGetValue("--parent-b", out var parentBFile) || !File.Exists(parentBFile))
            {
                Console.Error.WriteLine("[Error] Missing or invalid --parent-b <path>");
                return 1;
            }

            string outDir = Path.GetFullPath(dict.GetValueOrDefault("--out", "output"));
            int count = dict.ContainsKey("--count") ? int.Parse(dict["--count"], CultureInfo.InvariantCulture) : 4;
            double strength = dict.ContainsKey("--strength") ? double.Parse(dict["--strength"], CultureInfo.InvariantCulture) : 0.25;
            ulong baseSeed = dict.ContainsKey("--seed") ? ulong.Parse(dict["--seed"], CultureInfo.InvariantCulture) : (ulong)Random.Shared.NextInt64();
            bool jsonOutput = dict.ContainsKey("--json");

            var reg = CreateRegistry();
            var serializer = new GenomeSerializer(reg);
            var resA = serializer.Deserialize(File.ReadAllText(parentAFile));
            var resB = serializer.Deserialize(File.ReadAllText(parentBFile));

            if (!resA.Ok || resA.Genome == null || !resB.Ok || resB.Genome == null)
            {
                Console.Error.WriteLine("[Error] Failed to deserialize one or both parent presets.");
                return 1;
            }

            if (!GenomeOps.CanCross(resA.Genome, resB.Genome, out string reason))
            {
                Console.Error.WriteLine($"[Error] Cannot cross parents: {reason}");
                return 1;
            }

            var mutation = new MutationSettings { Strength = strength };
            Console.WriteLine($"Crossbreeding '{resA.Genome.Name}' with '{resB.Genome.Name}' into {count} offspring...");
            for (int i = 0; i < count; i++)
            {
                ulong childSeed = StableHash.Combine(baseSeed, (ulong)(i * 7919 + 17));
                var crossResult = GenomeOps.Cross(resA.Genome, resB.Genome, childSeed, mutation);
                var childGenome = crossResult.Child;
                string childDir = Path.Combine(outDir, $"offspring_{i + 1}_{childGenome.Name.ToLowerInvariant()}");
                ExportCreature(reg, childGenome, childDir, "idle,walk", "S", 12, true, true, false, true, true, jsonOutput);
            }

            return 0;
        }

        private static int ExportCreature(CreatureRegistry reg, CreatureGenome genome, string outDir,
            string clipsRaw, string dirsRaw, int fps, bool shadow,
            bool exportStrips, bool exportSheet, bool exportStill, bool exportPreset, bool jsonOutput)
        {
            Directory.CreateDirectory(outDir);
            var factory = new CreatureFactory(reg);
            var model = factory.Build(genome);

            var clips = ParseClips(clipsRaw);
            var dirs = ParseDirections(dirsRaw);

            var opt = new SpritesheetOptions
            {
                Clips = clips,
                Directions = dirs,
                Fps = fps,
                DrawShadow = shadow,
                Padding = 1,
                Quality = 2
            };

            string safeName = SanitizeFileName(genome.Name.ToLowerInvariant());
            var result = SpritesheetExporter.Export(model, reg, opt, safeName);

            var createdFiles = new List<string>();

            // 1. Export Preset JSON
            if (exportPreset)
            {
                var serializer = new GenomeSerializer(reg);
                string presetJson = serializer.Serialize(genome);
                string presetPath = Path.Combine(outDir, $"{safeName}_genome.json");
                File.WriteAllText(presetPath, presetJson);
                createdFiles.Add(presetPath);
            }

            // 2. Export Spritesheet Pages & JSON Metadata
            if (exportSheet)
            {
                for (int i = 0; i < result.Pages.Count; i++)
                {
                    var (rgba, w, h) = result.Pages[i];
                    string pageName = result.Pages.Count == 1 ? $"{safeName}_sheet.png" : $"{safeName}_sheet_{i}.png";
                    string pagePath = Path.Combine(outDir, pageName);
                    byte[] png = PngEncoder.Encode(rgba, w, h, ("Software", "Procedural Pixel Creatures"), ("Creature", genome.Name));
                    File.WriteAllBytes(pagePath, png);
                    createdFiles.Add(pagePath);
                }

                string metaPath = Path.Combine(outDir, $"{safeName}_sheet.json");
                File.WriteAllText(metaPath, result.MetadataJson);
                createdFiles.Add(metaPath);
            }

            // 3. Export GameMaker Horizontal Strips
            if (exportStrips)
            {
                foreach (var clip in result.Clips)
                {
                    if (clip.Frames.Count == 0) continue;
                    int n = clip.Frames.Count;
                    int sw = n * result.FrameWidth;
                    int sh = result.FrameHeight;
                    byte[] stripRgba = new byte[sw * sh * 4];

                    for (int i = 0; i < n; i++)
                    {
                        var f = clip.Frames[i];
                        var (pageRgba, pageW, _) = result.Pages[f.Page];
                        for (int y = 0; y < sh; y++)
                        {
                            int srcOffset = ((f.Y + y) * pageW + f.X) * 4;
                            int dstOffset = (y * sw + i * result.FrameWidth) * 4;
                            Array.Copy(pageRgba, srcOffset, stripRgba, dstOffset, result.FrameWidth * 4);
                        }
                    }

                    string stripFileName = $"spr_creature_{safeName}_{clip.Name}_strip{n}.png";
                    string stripPath = Path.Combine(outDir, stripFileName);
                    byte[] stripPng = PngEncoder.Encode(stripRgba, sw, sh,
                        ("Software", "Procedural Pixel Creatures"),
                        ("Creature", genome.Name),
                        ("Family", genome.FamilyId),
                        ("Clip", clip.Name),
                        ("Frames", n.ToString(CultureInfo.InvariantCulture)),
                        ("Fps", clip.Fps.ToString(CultureInfo.InvariantCulture)),
                        ("OriginX", result.OriginX.ToString(CultureInfo.InvariantCulture)),
                        ("OriginY", result.OriginY.ToString(CultureInfo.InvariantCulture))
                    );
                    File.WriteAllBytes(stripPath, stripPng);
                    createdFiles.Add(stripPath);
                }
            }

            // 4. Export Single Front Still PNG
            if (exportStill && result.Clips.Count > 0 && result.Clips[0].Frames.Count > 0)
            {
                var f0 = result.Clips[0].Frames[0];
                int fw = result.FrameWidth;
                int fh = result.FrameHeight;
                byte[] stillRgba = new byte[fw * fh * 4];
                var (pageRgba, pageW, _) = result.Pages[f0.Page];
                for (int y = 0; y < fh; y++)
                {
                    int srcOffset = ((f0.Y + y) * pageW + f0.X) * 4;
                    int dstOffset = (y * fw) * 4;
                    Array.Copy(pageRgba, srcOffset, stillRgba, dstOffset, fw * 4);
                }

                string stillFileName = $"spr_creature_{safeName}_still.png";
                string stillPath = Path.Combine(outDir, stillFileName);
                byte[] stillPng = PngEncoder.Encode(stillRgba, fw, fh,
                    ("Software", "Procedural Pixel Creatures"),
                    ("Creature", genome.Name),
                    ("Family", genome.FamilyId),
                    ("OriginX", result.OriginX.ToString(CultureInfo.InvariantCulture)),
                    ("OriginY", result.OriginY.ToString(CultureInfo.InvariantCulture))
                );
                File.WriteAllBytes(stillPath, stillPng);
                createdFiles.Add(stillPath);
            }

            if (jsonOutput)
            {
                var summary = new
                {
                    creature = genome.Name,
                    family = genome.FamilyId,
                    seed = genome.AnatomySeed,
                    frameWidth = result.FrameWidth,
                    frameHeight = result.FrameHeight,
                    originX = result.OriginX,
                    originY = result.OriginY,
                    totalClips = result.Clips.Count,
                    totalFrames = result.TotalFrames,
                    files = createdFiles
                };
                Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(summary, new System.Text.Json.JsonSerializerOptions { WriteIndented = true }));
            }
            else
            {
                Console.WriteLine($"[Success] Created '{genome.Name}' ({genome.FamilyId})");
                Console.WriteLine($"  Origin: ({result.OriginX}, {result.OriginY}), Frame Size: {result.FrameWidth}x{result.FrameHeight} px");
                Console.WriteLine($"  Exported {createdFiles.Count} files to: {outDir}");
                foreach (var f in createdFiles)
                {
                    Console.WriteLine($"  -> {Path.GetFileName(f)}");
                }
            }

            return 0;
        }

        private static List<ClipKind> ParseClips(string clipsRaw)
        {
            if (clipsRaw.Equals("all", StringComparison.OrdinalIgnoreCase))
            {
                return new List<ClipKind> { ClipKind.Idle, ClipKind.Walk, ClipKind.Run, ClipKind.Action, ClipKind.Hit, ClipKind.RestEnter, ClipKind.Sleep, ClipKind.RestExit };
            }

            var list = new List<ClipKind>();
            foreach (var part in clipsRaw.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                list.Add(part.ToLowerInvariant() switch
                {
                    "idle" => ClipKind.Idle,
                    "walk" => ClipKind.Walk,
                    "run" => ClipKind.Run,
                    "action" => ClipKind.Action,
                    "hit" => ClipKind.Hit,
                    "restenter" or "rest_enter" => ClipKind.RestEnter,
                    "sleep" => ClipKind.Sleep,
                    "restexit" or "rest_exit" => ClipKind.RestExit,
                    _ => throw new ArgumentException($"Unknown clip kind: '{part}'")
                });
            }
            return list.Count > 0 ? list : new List<ClipKind> { ClipKind.Idle, ClipKind.Walk };
        }

        private static List<int> ParseDirections(string dirsRaw)
        {
            if (dirsRaw.Equals("all", StringComparison.OrdinalIgnoreCase) || dirsRaw.Equals("8dir", StringComparison.OrdinalIgnoreCase))
            {
                return new List<int> { 0, 1, 2, 3, 4, 5, 6, 7 };
            }
            if (dirsRaw.Equals("cardinal", StringComparison.OrdinalIgnoreCase) || dirsRaw.Equals("4dir", StringComparison.OrdinalIgnoreCase))
            {
                return new List<int> { 0, 2, 4, 6 }; // E, N, W, S
            }

            var list = new List<int>();
            foreach (var part in dirsRaw.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                int dir = part.ToUpperInvariant() switch
                {
                    "E" or "EAST" => 0,
                    "NE" or "NORTHEAST" => 1,
                    "N" or "NORTH" => 2,
                    "NW" or "NORTHWEST" => 3,
                    "W" or "WEST" => 4,
                    "SW" or "SOUTHWEST" => 5,
                    "S" or "SOUTH" or "FRONT" => 6,
                    "SE" or "SOUTHEAST" => 7,
                    _ => int.Parse(part, CultureInfo.InvariantCulture)
                };
                if (dir >= 0 && dir < 8 && !list.Contains(dir)) list.Add(dir);
            }
            return list.Count > 0 ? list : new List<int> { 6 };
        }

        private static string SanitizeFileName(string name)
        {
            var invalid = Path.GetInvalidFileNameChars();
            return string.Concat(name.Select(c => invalid.Contains(c) ? '_' : c)).Trim();
        }

        private static Dictionary<string, string> ParseArgs(string[] args)
        {
            var dict = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            for (int i = 1; i < args.Length; i++)
            {
                string arg = args[i];
                if (arg.StartsWith("--") || arg.StartsWith("-"))
                {
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("-"))
                    {
                        dict[arg] = args[i + 1];
                        i++;
                    }
                    else
                    {
                        dict[arg] = "true";
                    }
                }
            }
            return dict;
        }

        private static int RunTest(string[] args)
        {
            string outDir = Path.GetFullPath(args.Length > 1 ? args[1] : "reports");
            Directory.CreateDirectory(outDir);
            string filter = args.Length > 2 && args[2] != "all" && args[2] != "*" ? args[2] : string.Empty;
            var runner = new PixelCreatures.Tests.TestRunner { Log = Console.WriteLine, Filter = filter };
            PixelCreatures.Tests.CoreTests.RunAll(runner, CreateRegistry(), args.Length > 3 ? int.Parse(args[3]) : 100);
            File.WriteAllText(Path.Combine(outDir, "core_test_report.json"), runner.ReportJson("console-harness " + Environment.OSVersion));
            Console.WriteLine(runner.Summary());
            return runner.Failed == 0 ? 0 : 1;
        }

        private static int RunGoldens()
        {
            var rng = new Rng(42);
            Console.WriteLine($"Pcg42 = {{ {rng.NextUInt()}u, {rng.NextUInt()}u, {rng.NextUInt()}u, {rng.NextUInt()}u }}");
            Console.WriteLine($"Fnv = {StableHash.Fnv1a64("Procedural Pixel Creatures")}UL");
            Console.WriteLine($"Derived = {StableHash.Derive(123456789UL, "stream.anatomy")}UL");
            Console.WriteLine($"exp1 bits = 0x{BitConverter.DoubleToInt64Bits(DMath.Exp(1.0)):X16}L");
            var reg = CreateRegistry();
            Console.WriteLine("Golden.Values:");
            foreach (var (key, value) in PixelCreatures.Tests.CoreTests.GoldenValues(reg, new CreatureFactory(reg)))
                Console.WriteLine($"            [\"{key}\"] = 0x{value:x16}UL,");
            return 0;
        }
    }
}
