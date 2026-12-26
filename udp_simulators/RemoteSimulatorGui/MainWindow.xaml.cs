using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using Microsoft.Win32;

namespace RemoteSimulatorGui;

public partial class MainWindow : Window
{
    private const int MaxLogEntries = 50;

    private AppSettings _settings = new();
    private IReadOnlyList<PlayerRemote> _players = [];

    public MainWindow()
    {
        InitializeComponent();
        Loaded += OnLoaded;
    }

    private void OnLoaded(object sender, RoutedEventArgs e)
    {
        _settings = AppSettings.Load();
        HostBox.Text = _settings.Host;
        PortBox.Text = _settings.Port.ToString();
        CsvPathText.Text = string.IsNullOrWhiteSpace(_settings.PlayersCsvPath)
            ? "No Players.csv selected"
            : _settings.PlayersCsvPath;

        if (!string.IsNullOrWhiteSpace(_settings.PlayersCsvPath))
            ReloadPlayers();
        else
            SetStatus("Select Players.csv to begin.");
    }

    private void BrowseCsv_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Select Players.csv",
            Filter = "CSV files (*.csv)|*.csv|All files (*.*)|*.*",
            FileName = "Players.csv",
        };

        if (!string.IsNullOrWhiteSpace(_settings.PlayersCsvPath))
        {
            dialog.InitialDirectory = System.IO.Path.GetDirectoryName(_settings.PlayersCsvPath)
                                      ?? string.Empty;
        }

        if (dialog.ShowDialog(this) != true)
            return;

        _settings.PlayersCsvPath = dialog.FileName;
        CsvPathText.Text = dialog.FileName;
        SaveSettings();
        ReloadPlayers();
    }

    private void Reload_Click(object sender, RoutedEventArgs e) => ReloadPlayers();

    private void Destination_Changed(object sender, RoutedEventArgs e)
    {
        if (!TryReadDestination(out var host, out var port, out var error))
        {
            SetStatus(error);
            return;
        }

        _settings.Host = host;
        _settings.Port = port;
        SaveSettings();
        SetStatus("");
    }

    private void ReloadPlayers()
    {
        if (!PersistDestinationFromUi())
            return;

        var result = PlayersCsvLoader.Load(_settings.PlayersCsvPath);
        PlayersGrid.Children.Clear();
        _players = [];

        foreach (var warning in result.Warnings)
            AppendLog(warning);

        if (!result.Success)
        {
            SetStatus(result.Error!);
            AppendLog($"Error: {result.Error}");
            return;
        }

        _players = result.Players;
        foreach (var player in _players)
            PlayersGrid.Children.Add(CreatePlayerPanel(player));

        SetStatus(_players.Count == 0
            ? "No active players with valid remote IDs."
            : $"Loaded {_players.Count} active player(s).");
    }

    private UIElement CreatePlayerPanel(PlayerRemote player)
    {
        var border = new Border
        {
            Background = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(0xDD, 0xDD, 0xDD)),
            BorderThickness = new Thickness(1),
            Margin = new Thickness(4),
            Padding = new Thickness(10),
            MinWidth = 160,
            MinHeight = 180,
        };

        var stack = new StackPanel();
        stack.Children.Add(new TextBlock
        {
            Text = player.Name,
            FontSize = 16,
            FontWeight = FontWeights.SemiBold,
            TextTrimming = TextTrimming.CharacterEllipsis,
            ToolTip = player.Name,
        });
        stack.Children.Add(new TextBlock
        {
            Text = $"Remote ID: {player.RemoteId}",
            Margin = new Thickness(0, 2, 0, 10),
            Foreground = new SolidColorBrush(Color.FromRgb(0x55, 0x55, 0x55)),
        });

        var buttons = new UniformGrid { Columns = 2, Rows = 2 };
        foreach (var label in new[] { "A", "B", "C", "D" })
        {
            var button = new Button
            {
                Content = label,
                FontSize = 22,
                FontWeight = FontWeights.Bold,
                Margin = new Thickness(3),
                MinHeight = 48,
                Tag = (player, label),
            };
            button.Click += PlayerButton_Click;
            buttons.Children.Add(button);
        }

        stack.Children.Add(buttons);
        border.Child = stack;
        return border;
    }

    private void PlayerButton_Click(object sender, RoutedEventArgs e)
    {
        if (sender is not Button { Tag: (PlayerRemote player, string label) })
            return;

        if (!PersistDestinationFromUi())
            return;

        int mask = UdpRemoteSender.ButtonMaskFromLabel(label);
        byte[] packet = UdpRemoteSender.BuildPacket(player.RemoteId, mask);
        string destination = $"{_settings.Host}:{_settings.Port}";

        if (UdpRemoteSender.TrySend(_settings.Host, _settings.Port, packet, out var error))
        {
            AppendLog($"{DateTime.Now:HH:mm:ss}  {player.Name} (id {player.RemoteId})  {label}  → {destination}  Sent");
            SetStatus("");
        }
        else
        {
            AppendLog($"{DateTime.Now:HH:mm:ss}  {player.Name} (id {player.RemoteId})  {label}  → {destination}  Failed: {error}");
            SetStatus($"UDP send failed: {error}");
        }
    }

    private bool PersistDestinationFromUi()
    {
        if (!TryReadDestination(out var host, out var port, out var error))
        {
            SetStatus(error);
            return false;
        }

        _settings.Host = host;
        _settings.Port = port;
        SaveSettings();
        return true;
    }

    private bool TryReadDestination(out string host, out int port, out string error)
    {
        host = HostBox.Text.Trim();
        error = "";

        if (string.IsNullOrWhiteSpace(host))
        {
            port = 0;
            error = "Host cannot be empty.";
            return false;
        }

        if (!int.TryParse(PortBox.Text.Trim(), out port) || port is < 1 or > 65535)
        {
            error = "Port must be an integer from 1 to 65535.";
            return false;
        }

        return true;
    }

    private void SaveSettings()
    {
        try
        {
            _settings.Save();
        }
        catch (Exception ex)
        {
            AppendLog($"Could not save settings: {ex.Message}");
        }
    }

    private void SetStatus(string message)
    {
        StatusText.Text = message;
        StatusText.Foreground = string.IsNullOrEmpty(message)
            ? Brushes.Transparent
            : new SolidColorBrush(Color.FromRgb(0xB0, 0x00, 0x20));
    }

    private void AppendLog(string message)
    {
        ActivityLog.Items.Insert(0, message);
        while (ActivityLog.Items.Count > MaxLogEntries)
            ActivityLog.Items.RemoveAt(ActivityLog.Items.Count - 1);
    }
}
