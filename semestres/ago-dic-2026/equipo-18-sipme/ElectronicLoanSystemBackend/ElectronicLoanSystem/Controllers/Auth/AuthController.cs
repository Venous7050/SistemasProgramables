using ElectronicLoanSystem.Dto;
using ElectronicLoanSystem.Mapping;
using ElectronicLoanSystem.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace ElectronicLoanSystem.Controllers.Auth;

[ApiController]
[Route("api/auth")]
public class AuthController: ControllerBase
{

    private readonly IAuthService _service;

    public AuthController(IAuthService service) => _service = service;

    [HttpPost("login")]
    public async Task<ActionResult<LoginResponseDto>> Login(
        LoginRequestDto loginRequestDto
    )
    {
        var auth = await _service.Login(loginRequestDto.Email, loginRequestDto.Password);

        return Ok(auth);
    }

    [HttpPost("login/esp")]
    public async Task<ActionResult<LoginResponseDto>> LoginEsp(
        LoginEspRequestDto loginEspRequestDto
    )
    {
        var auth = await _service.LoginEsp(loginEspRequestDto.ControlNumber, loginEspRequestDto.Nip);
        return Ok(auth);
    }

    [HttpPost("login/face")]
    public async Task<ActionResult<LoginResponseDto>> LoginFaceId(
            IFormFile file
        )
    {
        return await _service.LoginFaceId(file);
    }

    [HttpPost("login/face/esp")]
    public async Task<ActionResult<LoginResponseDto>> LoginFaceIdEsp(
        [FromQuery] int width = 320,
        [FromQuery] int height = 240
    )
    {
        using var ms = new MemoryStream();
        await Request.Body.CopyToAsync(ms);
        return Ok(await _service.LoginFaceIdRaw(ms.ToArray(), width, height));
    }

    [Authorize]
    [HttpGet("embedding")]
    public async Task<ActionResult> GetEmbeddingStatus()
    {
        var registered = await _service.HasFaceEmbedding(User);
        return Ok(new { registered });
    }

    [Authorize]
    [HttpPost("embedding")]
    public async Task<ActionResult> CreateEmbedding(
        IFormFile file
    )
    {
        await _service.CreateEmbedding(file, User);

        return NoContent();
    }

    [Authorize]
    [HttpDelete("embedding")]
    public async Task<ActionResult> DeleteEmbedding()
    {
        await _service.DeleteEmbedding(User);
        return NoContent();
    }

    [Authorize]
    [HttpGet("verify")]
    public async Task<ActionResult<VerifyResponseDto>> Verify()
    {
        var verifyResponse = await _service.Verify(User);

        return Ok(verifyResponse);
    }
}
