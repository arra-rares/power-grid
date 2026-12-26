using System.Net.Sockets;

namespace CardScannerSimulatorGui;

public static class UdpCardSender
{
    public const int CardEventType = 1;

    public static byte[] BuildPacket(int cardId)
    {
        var packet = new byte[8];
        BitConverter.TryWriteBytes(packet.AsSpan(0, 4), CardEventType);
        BitConverter.TryWriteBytes(packet.AsSpan(4, 4), cardId);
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
}
