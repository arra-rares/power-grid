# Power Grid — Remote Simulator GUI

Standalone WPF tool that simulates player remotes by sending the same UDP packets the physical RF path uses.

## Requirements

- Windows
- .NET 8 SDK

## Build and run

```powershell
dotnet run --project udp_simulators/RemoteSimulatorGui/RemoteSimulatorGui.csproj
```

Or open `udp_simulators/RemoteSimulatorGui/RemoteSimulatorGui.sln` in Visual Studio.

## Usage

1. Start the Power Grid game so it is listening on UDP (default port `8081`).
2. In the simulator, set **Host** / **Port** (defaults `127.0.0.1:8081`). For another PC, use that machine's LAN IP.
3. Click **Browse CSV…** and select the game's `Players.csv` (usually next to the game exe, e.g. `gui/bin/Debug/net8.0-windows/Players.csv`).
4. Click a player's **A / B / C / D** button to send one remote event.

Settings (host, port, CSV path) are stored in `%LocalAppData%\PowerGridRemoteSimulator\settings.json`.

**Reload** re-reads the selected CSV. The simulator never modifies `Players.csv`.

## Protocol

Each click sends one 8-byte UDP datagram: two little-endian `Int32` values — event type `2`, then `(remoteId << 4) | buttonMask` with A=1, B=2, C=4, D=8. There is no acknowledgement.
