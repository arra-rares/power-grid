using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Microsoft.Win32;

namespace CardScannerSimulatorGui;

public partial class MainWindow : Window
{
    private const double CardTileWidth = 180;
    private const double CardImageHeight = 220;

    private AppSettings _settings = new();
    private IReadOnlyList<CardEntry> _cards = [];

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
        JsonPathText.Text = string.IsNullOrWhiteSpace(_settings.CardsJsonPath)
            ? "No cards.json selected"
            : _settings.CardsJsonPath;

        if (!string.IsNullOrWhiteSpace(_settings.CardsJsonPath))
            ReloadCatalog();
        else
            SetStatus("Select cards.json to begin.");
    }

    private void BrowseJson_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Select cards.json",
            Filter = "JSON files (*.json)|*.json|All files (*.*)|*.*",
            FileName = "cards.json",
        };

        if (!string.IsNullOrWhiteSpace(_settings.CardsJsonPath))
        {
            dialog.InitialDirectory = Path.GetDirectoryName(_settings.CardsJsonPath) ?? string.Empty;
        }

        if (dialog.ShowDialog(this) != true)
            return;

        _settings.CardsJsonPath = dialog.FileName;
        JsonPathText.Text = dialog.FileName;
        SaveSettings();
        ReloadCatalog();
    }

    private void Reload_Click(object sender, RoutedEventArgs e) => ReloadCatalog();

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

    private void ReloadCatalog()
    {
        if (!PersistDestinationFromUi())
            return;

        var result = CardsJsonLoader.Load(_settings.CardsJsonPath);
        CardsPanel.Children.Clear();
        _cards = [];

        foreach (var warning in result.Warnings)
            SetStatus(warning);

        if (!result.Success)
        {
            SetStatus(result.Error!);
            LastScanText.Text = $"Catalog load failed: {result.Error}";
            return;
        }

        _cards = result.Cards;
        foreach (var card in _cards)
            CardsPanel.Children.Add(CreateCardTile(card));

        SetStatus(_cards.Count == 0
            ? "cards.json contains no cards."
            : $"Loaded {_cards.Count} card(s), ordered by rank then ID.");
    }

    private UIElement CreateCardTile(CardEntry card)
    {
        var border = new Border
        {
            Width = CardTileWidth,
            Margin = new Thickness(6),
            Background = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(0xDD, 0xDD, 0xDD)),
            BorderThickness = new Thickness(1),
            Padding = new Thickness(8),
            Cursor = Cursors.Hand,
            Tag = card,
            ToolTip = $"ID {card.Id}",
        };

        var stack = new StackPanel();

        var imageHost = new Border
        {
            Height = CardImageHeight,
            Background = new SolidColorBrush(Color.FromRgb(0xEE, 0xEE, 0xEE)),
            SnapsToDevicePixels = true,
        };

        var bitmap = TryLoadBitmap(card.ResolvedImagePath);
        if (bitmap is not null)
        {
            imageHost.Child = new Image
            {
                Source = bitmap,
                Stretch = Stretch.Uniform,
                HorizontalAlignment = HorizontalAlignment.Center,
                VerticalAlignment = VerticalAlignment.Center,
            };
        }
        else
        {
            imageHost.Child = new TextBlock
            {
                Text = $"Rank {card.Rank}\nID {card.Id}\n(no image)",
                TextAlignment = TextAlignment.Center,
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Center,
                Foreground = new SolidColorBrush(Color.FromRgb(0x66, 0x66, 0x66)),
                FontSize = 14,
            };
        }

        stack.Children.Add(imageHost);
        stack.Children.Add(new TextBlock
        {
            Text = $"Rank {card.Rank}",
            FontSize = 16,
            FontWeight = FontWeights.SemiBold,
            Margin = new Thickness(0, 8, 0, 0),
            HorizontalAlignment = HorizontalAlignment.Center,
        });
        stack.Children.Add(new TextBlock
        {
            Text = $"ID {card.Id}",
            FontSize = 11,
            Foreground = new SolidColorBrush(Color.FromRgb(0x77, 0x77, 0x77)),
            HorizontalAlignment = HorizontalAlignment.Center,
            Margin = new Thickness(0, 2, 0, 0),
        });

        border.Child = stack;
        border.MouseLeftButtonDown += CardTile_MouseLeftButtonDown;
        return border;
    }

    private void CardTile_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        if (e.ClickCount != 2)
            return;

        if (sender is not FrameworkElement { Tag: CardEntry card })
            return;

        SendScan(card);
        e.Handled = true;
    }

    private void SendScan(CardEntry card)
    {
        if (!PersistDestinationFromUi())
            return;

        string destination = $"{_settings.Host}:{_settings.Port}";
        byte[] packet = UdpCardSender.BuildPacket(card.Id);

        if (UdpCardSender.TrySend(_settings.Host, _settings.Port, packet, out var error))
        {
            LastScanText.Text =
                $"{DateTime.Now:HH:mm:ss}  ID {card.Id}  Rank {card.Rank}  → {destination}  Sent";
            SetStatus("");
        }
        else
        {
            LastScanText.Text =
                $"{DateTime.Now:HH:mm:ss}  ID {card.Id}  Rank {card.Rank}  → {destination}  Failed: {error}";
            SetStatus($"UDP send failed: {error}");
        }
    }

    private static BitmapImage? TryLoadBitmap(string path)
    {
        if (string.IsNullOrWhiteSpace(path) || !File.Exists(path))
            return null;

        try
        {
            var bitmap = new BitmapImage();
            bitmap.BeginInit();
            bitmap.CacheOption = BitmapCacheOption.OnLoad;
            bitmap.UriSource = new Uri(path, UriKind.Absolute);
            bitmap.EndInit();
            bitmap.Freeze();
            return bitmap;
        }
        catch
        {
            return null;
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
            SetStatus($"Could not save settings: {ex.Message}");
        }
    }

    private void SetStatus(string message)
    {
        StatusText.Text = message;
        StatusText.Foreground = string.IsNullOrEmpty(message)
            ? Brushes.Transparent
            : new SolidColorBrush(Color.FromRgb(0xB0, 0x00, 0x20));
    }
}
