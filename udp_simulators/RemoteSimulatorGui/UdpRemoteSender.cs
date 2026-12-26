using System.Net.Sockets;

namespace RemoteSimulatorGui;

public static class UdpRemoteSender
{
    public const int RemoteEventType = 2;

    public const int ButtonA = 1;
    public const int ButtonB = 2;
    public const int ButtonC = 4;
    public const int ButtonD = 8;

    public static byte[] BuildPacket(int remoteId, int buttonMask)
    {
        int payload = (remoteId << 4) | buttonMask;
        var packet = new byte[8];
        BitConverter.TryWriteBytes(packet.AsSpan(0, 4), RemoteEventType);
        BitConverter.TryWriteBytes(packet.AsSpan(4, 4), payload);
        return packet;
    }

    public static bool TrySend(string host, int port, byte[] packet, out string error)
    {
        try
        {
            using var client = new UdpClient();
            client.Send(packet, packet.Length, host, port);
            error = "";
            return true;
        }
        catch (SocketException ex)
        {
            error = ex.Message;
            return false;
        }
        catch (ObjectDisposedException ex)
        {
            error = ex.Message;
            return false;
        }
        catch (ArgumentException ex)
        {
            error = ex.Message;
            return false;
        }
        catch (InvalidOperationException ex)
        {
            error = ex.Message;
            return false;
        }
    }

    public static int ButtonMaskFromLabel(string button) => button switch
    {
        "A" => ButtonA,
        "B" => ButtonB,
        "C" => ButtonC,
        "D" => ButtonD,
        _ => throw new ArgumentOutOfRangeException(nameof(button), button, "Button must be A, B, C, or D."),
    };
}
