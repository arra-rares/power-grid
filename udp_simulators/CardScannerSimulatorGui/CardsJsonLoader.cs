using System.IO;
using System.Text.Json;

namespace CardScannerSimulatorGui;

public sealed class CardEntry
{
    public int Id { get; init; }
    public int Rank { get; init; }
    public string ImagePath { get; init; } = "";
    public string ResolvedImagePath { get; init; } = "";
}

public sealed class CardsJsonLoadResult
{
    public IReadOnlyList<CardEntry> Cards { get; init; } = [];
    public string? Error { get; init; }
    public IReadOnlyList<string> Warnings { get; init; } = [];

    public bool Success => Error is null;
}

internal sealed class CardJsonDto
{
    public int Id { get; set; }
    public int Rank { get; set; }
    public string? ImagePath { get; set; }
}

public static class CardsJsonLoader
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
    };

    public static CardsJsonLoadResult Load(string path)
    {
        if (string.IsNullOrWhiteSpace(path))
            return new CardsJsonLoadResult { Error = "No cards.json path selected." };

        if (!File.Exists(path))
            return new CardsJsonLoadResult { Error = $"File not found: {path}" };

        string json;
        try
        {
            json = File.ReadAllText(path);
        }
        catch (Exception ex)
        {
            return new CardsJsonLoadResult { Error = $"Could not read file: {ex.Message}" };
        }

        List<CardJsonDto>? loaded;
        try
        {
            loaded = JsonSerializer.Deserialize<List<CardJsonDto>>(json, JsonOptions);
        }
        catch (Exception ex)
        {
            return new CardsJsonLoadResult { Error = $"Invalid JSON: {ex.Message}" };
        }

        if (loaded is null)
            return new CardsJsonLoadResult { Error = "cards.json deserialized to null." };

        var baseDir = Path.GetDirectoryName(path) ?? "";
        var warnings = new List<string>();
        var seenIds = new Dictionary<int, int>();
        var cards = new List<CardEntry>();

        foreach (var dto in loaded)
        {
            // Game InputManager reads the payload as a signed Int32. The Python
            // simulator accepts 0..0xFFFFFFFF, but JSON values outside Int32 range
            // fail deserialization here (see README). Reject negatives explicitly.
            if (dto.Id < 0)
                return new CardsJsonLoadResult
                {
                    Error = $"Invalid card ID {dto.Id}: negative IDs are not allowed.",
                    Warnings = warnings,
                };

            if (seenIds.TryGetValue(dto.Id, out var existingRank))
                return new CardsJsonLoadResult
                {
                    Error = $"Duplicate card ID {dto.Id} (ranks {existingRank} and {dto.Rank}).",
                    Warnings = warnings,
                };

            seenIds[dto.Id] = dto.Rank;

            string imagePath = dto.ImagePath?.Trim() ?? "";
            string resolved = string.IsNullOrEmpty(imagePath)
                ? ""
                : Path.GetFullPath(Path.Combine(baseDir, imagePath));

            cards.Add(new CardEntry
            {
                Id = dto.Id,
                Rank = dto.Rank,
                ImagePath = imagePath,
                ResolvedImagePath = resolved,
            });
        }

        var ordered = cards
            .OrderBy(c => c.Rank)
            .ThenBy(c => c.Id)
            .ToList();

        return new CardsJsonLoadResult
        {
            Cards = ordered,
            Warnings = warnings,
        };
    }
}
