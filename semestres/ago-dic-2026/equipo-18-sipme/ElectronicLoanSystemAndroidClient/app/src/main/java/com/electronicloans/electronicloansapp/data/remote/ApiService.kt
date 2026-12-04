package com.electronicloans.electronicloansapp.data.remote

import com.electronicloans.electronicloansapp.data.dto.*
import okhttp3.MultipartBody
import retrofit2.http.*

interface ApiService {
    @POST("api/auth/login") suspend fun login(@Body request: LoginRequest): AuthDto
    @POST("api/auth/login/esp") suspend fun loginEsp(@Body request: LoginEspRequest): AuthDto
    @GET("api/auth/verify") suspend fun verify(): AuthDto
    @GET("api/auth/embedding") suspend fun getFaceEmbeddingStatus(): FaceEmbeddingStatusDto
    @Multipart
    @POST("api/auth/embedding") suspend fun uploadFaceEmbedding(@Part file: MultipartBody.Part)
    @DELETE("api/auth/embedding") suspend fun deleteFaceEmbedding()
    @GET("api/material") suspend fun getMaterials(@Query("page") page: Int = 1, @Query("size") size: Int = 10, @Query("name") name: String? = null, @Query("withoutBucket") withoutBucket: Boolean = false): PagedResponse<MaterialResponseDto>
    @GET("api/material/{id}") suspend fun getMaterial(@Path("id") id: Int): MaterialResponseDto
    @POST("api/material") suspend fun createMaterial(@Body body: MaterialRequest): MaterialResponseDto
    @PUT("api/material/{id}") suspend fun updateMaterial(@Path("id") id: Int, @Body body: MaterialRequest): MaterialResponseDto
    @GET("api/group") suspend fun groups(@Query("page") page: Int = 1, @Query("size") size: Int = 10, @Query("name") name: String? = null): PagedResponse<GroupDto>
    @POST("api/group") suspend fun createGroup(@Body body: GroupRequest): GroupDto
    @PUT("api/group/{id}") suspend fun updateGroup(@Path("id") id: Int, @Body body: GroupRequest): GroupDto
    @GET("api/students") suspend fun students(@Query("page") page: Int = 1, @Query("size") size: Int = 10, @Query("name") name: String? = null): PagedResponse<StudentDto>
    @POST("api/students") suspend fun createStudent(@Body body: StudentRequest): StudentDto
    @PUT("api/students/{id}") suspend fun updateStudent(@Path("id") id: Int, @Body body: StudentRequest): StudentDto
    @GET("api/loans") suspend fun loans(@Query("page") page: Int = 1, @Query("size") size: Int = 10, @Query("status") status: String? = null): PagedResponse<LoanDto>
    @POST("api/loans") suspend fun createLoan(@Body body: LoanRequest): LoanDto
    @POST("api/loans/{id}") suspend fun returnLoan(@Path("id") id: Int): LoanDto
    @GET("api/bucket") suspend fun buckets(@Query("page") page: Int = 1, @Query("size") size: Int = 10): PagedResponse<BucketDto>
    @POST("api/bucket") suspend fun createBucket(@Body body: BucketRequest): BucketDto
    @PUT("api/bucket/{id}") suspend fun updateBucket(@Path("id") id: Int, @Body body: BucketRequest): BucketDto
    @DELETE("api/bucket/{id}") suspend fun deleteBucket(@Path("id") id: Int)
    @GET("api/bucket/{id}/materials") suspend fun bucketMaterials(@Path("id") id: Int, @Query("page") page: Int = 1, @Query("size") size: Int = 10): PagedResponse<MaterialResponseDto>
    @POST("api/bucket/{id}/materials/add") suspend fun addMaterials(@Path("id") id: Int, @Body body: MaterialsRequest)
    @POST("api/bucket/{id}/materials/remove") suspend fun removeMaterials(@Path("id") id: Int, @Body body: MaterialsRequest)
}
