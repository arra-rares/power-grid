# Power Grid — Card Scanner Simulator GUI

Standalone WPF tool that shows the card catalog from `cards.json` and sends RFID scan UDP packets on double-click.

## Requirements

- Windows
- .NET 8 SDK

## Build and run

```powershell
dotnet run --project udp_simulators/CardScannerSimulatorGui/CardScannerSimulatorGui.csproj
```

Or open `udp_simulators/CardScannerSimulatorGui/CardScannerSimulatorGui.sln`.

## Usage

1. Start the Power Grid game so it listens on UDP (default port `8081`).
2. Set **Host** / **Port** (defaults `127.0.0.1:8081`).
3. Click **Browse JSON…** and select the game's `cards.json` (usually next to the game exe, e.g. `gui/bin/Debug/net8.0-windows/cards.json`).
4. Cards are shown sorted by **rank**, then **ID**. Image paths resolve relative to the JSON file's directory.
5. **Double-click** a card image to send one scan. Single-click does nothing.

Settings are stored in `%LocalAppData%\PowerGridCardScannerSimulator\settings.json`.

**Reload** re-reads the JSON and images. Missing individual images show a rank/ID placeholder.

## Protocol

Each double-click sends one 8-byte UDP datagram: two little-endian signed `Int32` values — message type `1`, then the card `Id`. There is no acknowledgement.

### Python simulator discrepancy

`CardScannerSimulator.py` accepts card IDs in `0..0xFFFFFFFF`, but packs them with signed `struct.pack('ii')`, and the game reads the payload as a signed `Int32`. This GUI only accepts IDs that fit in a signed 32-bit integer (`0..Int32.MaxValue`).
