using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Text;
using ElectronicLoanSystem.Data;
using ElectronicLoanSystem.Dto;
using ElectronicLoanSystem.Exceptions;
using ElectronicLoanSystem.Mapping;
using ElectronicLoanSystem.Models;
using FaceAiSharp;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using Pgvector;
using Pgvector.EntityFrameworkCore;
using SixLabors.ImageSharp;
using SixLabors.ImageSharp.PixelFormats;

namespace ElectronicLoanSystem.Services;

public class AuthService : IAuthService
{

    private readonly AppDbContext _context;
    private readonly UserManager<User> _userManager;
    private readonly IConfiguration _config;
    private readonly IFaceDetector _faceDetector;
    private readonly IFaceEmbeddingsGenerator _embeddingsGenerator;

    public AuthService(
        UserManager<User> userManager,
        AppDbContext context, 
        IConfiguration configuration,
        IFaceDetector faceDetector,
        IFaceEmbeddingsGenerator embeddingsGenerator
        )
    {
        _context = context;
        _userManager = userManager;
        _config = configuration;
        _faceDetector = faceDetector;
        _embeddingsGenerator = embeddingsGenerator;
    }

    public async Task<LoginResponseDto> Login(string email, string password)
    {
        var user = await FindUserByEmail(email);

        if(!await _userManager.CheckPasswordAsync(user,password))
        {
            throw new ApiNotFoundException("Las credenciales ingresadas son incorrectas");   
        }
        
        var roles = await _userManager.GetRolesAsync(user);
        
        if(roles.Count() <= 0)
            throw new ApiNotFoundException("La cuenta no cuenta con roles");

        var token = GenerateToken(user, roles.First());

        return new LoginResponseDto
        {
            User = user.ToResponseDto(),
            Token = token,
            Role = roles.First()
        };
    }

    public async Task<LoginResponseDto> LoginEsp(string controlNumber, string nip)
    {
        var user = await FindByControlNumber(controlNumber);
        var hasher = new PasswordHasher<User>();
        var verifyPin = hasher.VerifyHashedPassword(user, user.PinHash, nip);

        if (verifyPin == PasswordVerificationResult.Failed)
        {
            throw new ApiNotFoundException("Las credenciales ingresadas son incorrectas");   
        }

        var roles = await _userManager.GetRolesAsync(user);
        if (roles.Count() <= 0)
            throw new ApiNotFoundException("La cuenta no cuenta con roles");

        var token = GenerateToken(user, roles.First());

        return new LoginResponseDto
        {
            User = user.ToResponseDto(),
            Token = token,
            Role = roles.First()
        };
    }

    public async Task<LoginResponseDto> LoginFaceId(IFormFile file)
    {
        var embedding = await ExtractFaceEmbeddingAsync(file, "Rostro no detectado");
        return await AuthenticateFaceEmbeddingAsync(embedding);
    }

    public async Task<LoginResponseDto> LoginFaceIdRaw(byte[] rawPixels, int width, int height)
    {
        if (width <= 0 || height <= 0 || rawPixels.Length != width * height)
        {
            throw new ApiBadRequestException("Tamaño de imagen raw inválido");
        }

        using var grayImage = Image.LoadPixelData<L8>(rawPixels, width, height);
        using var image = grayImage.CloneAs<Rgb24>();
        var embedding = ExtractFaceEmbeddingFromImage(image, "Rostro no detectado");
        return await AuthenticateFaceEmbeddingAsync(embedding);
    }

    private async Task<LoginResponseDto> AuthenticateFaceEmbeddingAsync(float[] embedding)
    {
        var match = await FindMatchingUserAsync(embedding, 0.45f);

        var roles = await _userManager.GetRolesAsync(match);

        if (!roles.Any())
        {
            throw new ApiNotFoundException("La cuenta no tiene roles");
        }

        var token = GenerateToken(match, roles.First());

        return new LoginResponseDto
        {
            User = match.ToResponseDto(),
            Token = token,
            Role = roles.First()
        };
    }

    public Task Logout()
    {
        throw new NotImplementedException();
    }

    public async Task CreateEmbedding(IFormFile file, ClaimsPrincipal user)
    {
        if (file is null || file.Length == 0)
        {
            throw new ApiBadRequestException("Debes enviar una imagen válida");
        }

        var foundUser = await GetAuthenticatedUserAsync(user);
        var embedding = await ExtractFaceEmbeddingAsync(file, "No se detectó un rostro en la imagen");
        foundUser.FaceEmbedding = new Vector(embedding);

        await _context.SaveChangesAsync();
    }

    public async Task<bool> HasFaceEmbedding(ClaimsPrincipal user)
    {
        var foundUser = await GetAuthenticatedUserAsync(user);
        return foundUser.FaceEmbedding != null;
    }

    public async Task DeleteEmbedding(ClaimsPrincipal user)
    {
        var foundUser = await GetAuthenticatedUserAsync(user);
        foundUser.FaceEmbedding = null;
        await _context.SaveChangesAsync();
    }

    private async Task<float[]> ExtractFaceEmbeddingAsync(IFormFile file, string notDetectedMessage)
    {
        try
        {
            using var image = await Image.LoadAsync<Rgb24>(file.OpenReadStream());
            return ExtractFaceEmbeddingFromImage(image, notDetectedMessage);
        }
        catch (UnknownImageFormatException)
        {
            throw new ApiBadRequestException("El formato de la imagen no es compatible");
        }
        catch (InvalidImageContentException)
        {
            throw new ApiBadRequestException("La imagen enviada está dañada o es inválida");
        }
    }

    private float[] ExtractFaceEmbeddingFromImage(Image<Rgb24> image, string notDetectedMessage)
    {
        var faces = _faceDetector.DetectFaces(image);

        if (!faces.Any())
        {
            throw new ApiNotFoundException(notDetectedMessage);
        }

        var face = faces.OrderByDescending(f => f.Confidence).First();
        if (face.Landmarks is null)
        {
            throw new ApiNotFoundException(notDetectedMessage);
        }

        _embeddingsGenerator.AlignFaceUsingLandmarks(image, face.Landmarks);
        return _embeddingsGenerator.GenerateEmbedding(image);
    }

    public async Task<VerifyResponseDto> Verify(ClaimsPrincipal user)
    {
        var foundUser = await GetAuthenticatedUserAsync(user);

        var role = user.FindFirstValue(ClaimTypes.Role) ?? user.FindFirstValue("role");
        if (string.IsNullOrEmpty(role))
        {
            var roles = await _userManager.GetRolesAsync(foundUser);
            role = roles.FirstOrDefault() ?? string.Empty;
        }

        return new VerifyResponseDto
        {
            User = foundUser.ToResponseDto(),
            Role = role
        };
    }

    private async Task<User> GetAuthenticatedUserAsync(ClaimsPrincipal user)
    {
        var userId = user.FindFirstValue(ClaimTypes.NameIdentifier) ?? user.FindFirstValue("sub");

        if (string.IsNullOrEmpty(userId))
        {
            throw new UnauthorizedAccessException("");
        }

        return await FindUserById(userId);
    }

    private async Task<User> FindMatchingUserAsync(float[] embedding, float threshold)
    {
        var maxDistance = 1f - threshold;
        var vector = new Vector(embedding);
        
        var user = await _context.Users
            .Where(u => u.FaceEmbedding != null)
            .Select(u => new
            {
                User = u,
                Distance = u.FaceEmbedding!.CosineDistance(vector)
            })
            .Where(u => u.Distance <= maxDistance)
            .OrderBy(u => u.Distance)
            .Select(u => u.User)
            .FirstOrDefaultAsync();

        if (user is null)
        {
            throw new ApiNotFoundException($"Ningún rostro coincide con similitud ≥ {threshold:P0}");
        }

        return user;
    }

    private string GenerateToken(User user, string role)
    {
        var claims = new[]
        {
            new Claim(JwtRegisteredClaimNames.Sub, user.Id.ToString()),
            new Claim(JwtRegisteredClaimNames.Email, user.Email!),
            new Claim(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString()),
            new Claim(ClaimTypes.Role, role),
        };

        var key = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(_config["Jwt:Key"]!));
        var creds = new SigningCredentials(key, SecurityAlgorithms.HmacSha256);

        var token = new JwtSecurityToken(
            issuer: _config["Jwt:Issuer"],
            audience: _config["Jwt:Audience"],
            claims: claims,
            expires: DateTime.UtcNow.AddMinutes(double.Parse(_config["Jwt:ExpireMinutes"]!)),
            signingCredentials: creds
        );

        return new JwtSecurityTokenHandler().WriteToken(token);
    }

    private async Task<User> FindUserByEmail(string email)
    {
        var user = await _context.Users.FirstOrDefaultAsync(u => u.Email == email);

        if(user is null)
        {
            throw new ApiNotFoundException($"No existe usuario registrado con ese email {email}");
        }

        return user;
    }

    private async Task<User> FindUserById(string id){
        var user = await _context.Users
            .FirstOrDefaultAsync(u => u.Id == id);
    
        if (user is null)
        {
            throw new ApiNotFoundException($"No existe usuario registrado");
        }

        return user;
    }

    private async Task<User> FindByControlNumber(string controlNumber)
    {
        var student = await _context.Students
            .Include(e => e.User)
            .FirstOrDefaultAsync(e => e.ControlNumber == controlNumber);

        if (student is null || student.User is null)
        {
            throw new ApiNotFoundException($"No existe un registro con {controlNumber}");
        }

        return student.User;
    }
}
