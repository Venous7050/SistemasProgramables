namespace ElectronicLoanSystem.Dto;

public class MaterialResponseDto
{
    public int Id { get; set; }
    public string MaterialUid { get; set; } = null!;
    public string Name { get; set; } = null!;
    public int? BucketId { get; set; }
    public int? BucketNumber { get; set; }
}