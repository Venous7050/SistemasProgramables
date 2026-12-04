using ElectronicLoanSystem.Services;
using Microsoft.AspNetCore.Mvc;

namespace ElectronicLoanSystem.Controllers;

[ApiController]
[Route("api/esp/actions")]
public class EspActionsController: ControllerBase
{

    private readonly IEspActionsService _service;

    public EspActionsController(IEspActionsService service) => _service = service; 
    
    [HttpPost("qr")]
    public async Task<ActionResult<string>> ReadRq(
        IFormFile file
    )
    {
        var qrResult = await _service.ReadQr(file);

        return Ok(new
        {
            Result = qrResult
        });
    }

    [HttpPost("qr/esp")]
    public async Task<ActionResult> ReadQrEsp(
        [FromQuery] int width = 320,
        [FromQuery] int height = 240
    )
    {
        using var ms = new MemoryStream();
        await Request.Body.CopyToAsync(ms);
        var qrResult = await _service.ReadQrRaw(ms.ToArray(), width, height);

        return Ok(new
        {
            Result = qrResult
        });
    }
}