using ElectronicLoanSystem.Dto;
using ElectronicLoanSystem.Models;
using Riok.Mapperly.Abstractions;

namespace ElectronicLoanSystem.Mapping;

[Mapper]
public static partial class MaterialMapper
{
    [MapperIgnoreTarget(nameof(Material.Id))]
    [MapperIgnoreTarget(nameof(Material.BucketId))]
    [MapperIgnoreTarget(nameof(Material.Bucket))]
    public static partial Material ToEntity(this MaterialRequestDto dto);

    [MapProperty(new[] { nameof(Material.Bucket), nameof(Bucket.BucketNumber) }, new[] { nameof(MaterialResponseDto.BucketNumber) })]
    public static partial MaterialResponseDto ToResponseDto(this Material material);
}
