using System.ComponentModel.DataAnnotations.Schema;
using Microsoft.AspNetCore.Identity;
using Pgvector;

namespace ElectronicLoanSystem.Models;

public class User : IdentityUser
{
    public string Name { get; set; } = null!;
    public string LastName { get; set; } = null!;
    public string PinHash {get; set;} = null!;
    public Student? Student { get; set; }
    
    [Column(TypeName = "vector(512)")]
    public Vector? FaceEmbedding { get; set; }
}