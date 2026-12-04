namespace ElectronicLoanSystem.Services;

public interface IEspActionsService
{
    Task<string> ReadQr(IFormFile file);
    Task<string> ReadQrRaw(byte[] rawPixels, int width, int height);
}