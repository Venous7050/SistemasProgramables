using ElectronicLoanSystem.Exceptions;
using SixLabors.ImageSharp;
using SixLabors.ImageSharp.PixelFormats;
using ZXing;
using ZXing.Common;

namespace ElectronicLoanSystem.Services;

public class EspActionsService : IEspActionsService
{
    public async Task<string> ReadQr(IFormFile file)
    {
        using var image = await Image.LoadAsync<L8>(file.OpenReadStream());

        var pixels = new byte[image.Width * image.Height];
        image.CopyPixelDataTo(pixels);

        return DecodeQrFromGrayPixels(pixels, image.Width, image.Height);
    }

    public Task<string> ReadQrRaw(byte[] rawPixels, int width, int height)
    {
        if (width <= 0 || height <= 0 || rawPixels.Length != width * height)
        {
            throw new ApiBadRequestException("Tamaño de imagen raw inválido");
        }

        return Task.FromResult(DecodeQrFromGrayPixels(rawPixels, width, height));
    }

    private static string DecodeQrFromGrayPixels(byte[] pixels, int width, int height)
    {
        var reader = new BarcodeReaderGeneric
        {
            AutoRotate = true,
            Options = new DecodingOptions
            {
                TryHarder = true
            }
        };

        var result = reader.Decode(pixels, width, height, RGBLuminanceSource.BitmapFormat.Gray8);

        if (result is null)
        {
            throw new ApiNotFoundException("Qr no detectado");
        }

        return result.Text;
    }
}