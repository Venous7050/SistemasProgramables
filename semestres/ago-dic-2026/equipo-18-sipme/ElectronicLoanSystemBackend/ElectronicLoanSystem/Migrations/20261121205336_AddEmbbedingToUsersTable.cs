using Microsoft.EntityFrameworkCore.Migrations;
using Pgvector;

#nullable disable

namespace ElectronicLoanSystem.Migrations;

/// <inheritdoc />
public partial class _20261121205336_AddEmbbedingToUsersTable : Migration
{
    /// <inheritdoc />
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AlterDatabase()
            .Annotation("Npgsql:PostgresExtension:vector", ",,");

        migrationBuilder.AddColumn<Vector>(
            name: "FaceEmbedding",
            table: "AspNetUsers",
            type: "vector(512)",
            nullable: true);
    }

    /// <inheritdoc />
    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropColumn(
            name: "FaceEmbedding",
            table: "AspNetUsers");

        migrationBuilder.AlterDatabase()
            .OldAnnotation("Npgsql:PostgresExtension:vector", ",,");
    }
}
