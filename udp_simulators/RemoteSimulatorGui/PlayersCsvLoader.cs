using System.IO;

namespace RemoteSimulatorGui;

public sealed record PlayerRemote(string Name, int RemoteId);

public sealed class PlayersCsvLoadResult
{
    public IReadOnlyList<PlayerRemote> Players { get; init; } = [];
    public string? Error { get; init; }
    public IReadOnlyList<string> Warnings { get; init; } = [];

    public bool Success => Error is null;
}

public static class PlayersCsvLoader
{
    public static readonly int MaxRemoteId = int.MaxValue >> 4;

    public static PlayersCsvLoadResult Load(string path)
    {
        if (string.IsNullOrWhiteSpace(path))
            return new PlayersCsvLoadResult { Error = "No Players.csv path selected." };

        if (!File.Exists(path))
            return new PlayersCsvLoadResult { Error = $"File not found: {path}" };

        string[] lines;
        try
        {
            lines = File.ReadAllLines(path);
        }
        catch (Exception ex)
        {
            return new PlayersCsvLoadResult { Error = $"Could not read file: {ex.Message}" };
        }

        if (lines.Length == 0)
            return new PlayersCsvLoadResult { Error = "Players.csv is empty." };

        var players = new List<PlayerRemote>();
        var warnings = new List<string>();
        var seenRemoteIds = new Dictionary<int, string>();

        foreach (var line in lines.Skip(1))
        {
            if (string.IsNullOrWhiteSpace(line))
                continue;

            var parts = line.Split(',');
            if (parts.Length < 3)
            {
                warnings.Add($"Skipped malformed line: {line}");
                continue;
            }

            string playerName = parts[0].Trim('"').Trim();
            bool isActive = parts[1].Trim('"').Trim() == "1";
            bool parsedRemoteId = int.TryParse(parts[2].Trim('"').Trim(), out int remoteId);

            if (!isActive)
                continue;

            if (!parsedRemoteId)
            {
                warnings.Add($"Skipped active player with invalid remote ID: {line}");
                continue;
            }

            if (remoteId < 0)
                return new PlayersCsvLoadResult
                {
                    Error = $"Negative remote ID for '{playerName}': {remoteId}",
                    Warnings = warnings,
                };

            if (remoteId > MaxRemoteId)
                return new PlayersCsvLoadResult
                {
                    Error = $"Unrepresentable remote ID for '{playerName}': {remoteId} (max {MaxRemoteId})",
                    Warnings = warnings,
                };

            if (seenRemoteIds.TryGetValue(remoteId, out var otherName))
                return new PlayersCsvLoadResult
                {
                    Error = $"Duplicate active remote ID {remoteId}: '{otherName}' and '{playerName}'",
                    Warnings = warnings,
                };

            seenRemoteIds[remoteId] = playerName;
            players.Add(new PlayerRemote(playerName, remoteId));
        }

        return new PlayersCsvLoadResult
        {
            Players = players,
            Warnings = warnings,
        };
    }
}
