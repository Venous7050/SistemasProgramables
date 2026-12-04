using System;
using System.Security.Claims;
using ElectronicLoanSystem.Dto;
using ElectronicLoanSystem.Models;

namespace ElectronicLoanSystem.Services;

public interface IAuthService
{
    Task<LoginResponseDto> Login(string email, string password);
    Task<LoginResponseDto> LoginEsp(string controlNumber, string nip);
    Task<LoginResponseDto> LoginFaceId(IFormFile file);
    Task<LoginResponseDto> LoginFaceIdRaw(byte[] rawPixels, int width, int height);
    Task CreateEmbedding(IFormFile file, ClaimsPrincipal user);
    Task<bool> HasFaceEmbedding(ClaimsPrincipal user);
    Task DeleteEmbedding(ClaimsPrincipal user);
    Task Logout();
    Task<VerifyResponseDto> Verify(ClaimsPrincipal user);
}
