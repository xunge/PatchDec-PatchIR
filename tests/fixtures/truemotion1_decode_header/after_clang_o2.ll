; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/30-bcc0pyhi/after.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/30-bcc0pyhi/after.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.TrueMotion1Context = type { ptr, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, ptr, ptr, ptr, ptr, i32, i32, ptr, i64 }
%struct.AVCodecContext = type { i32, i32, i32, i32, ptr, ptr, %struct.AVRational }
%struct.AVRational = type { i32, i32 }

@.str = private unnamed_addr constant [26 x i8] c"invalid header size (%d)\0A\00", align 1
@.str.1 = private unnamed_addr constant [25 x i8] c"Input packet too small.\0A\00", align 1
@.str.2 = private unnamed_addr constant [26 x i8] c"invalid header type (%d)\0A\00", align 1
@.str.3 = private unnamed_addr constant [18 x i8] c"Frame with sprite\00", align 1
@.str.4 = private unnamed_addr constant [19 x i8] c"Interpolated frame\00", align 1
@.str.5 = private unnamed_addr constant [31 x i8] c"invalid compression type (%d)\0A\00", align 1
@pc_tbl2 = internal constant [256 x i8] zeroinitializer, align 16
@.str.6 = private unnamed_addr constant [30 x i8] c"invalid vector table id (%d)\0A\00", align 1
@llvm.compiler.used = appending global [1 x ptr] [ptr @truemotion1_decode_header], section "llvm.metadata"

; Function Attrs: nounwind uwtable
define internal i32 @truemotion1_decode_header(ptr noundef %0) #0 {
  %2 = alloca [128 x i8], align 16
  call void @llvm.lifetime.start.p0(i64 128, ptr nonnull %2) #4
  call void @llvm.memset.p0.i64(ptr noundef nonnull align 16 dereferenceable(128) %2, i8 0, i64 128, i1 false)
  %3 = load ptr, ptr %0, align 8, !tbaa !5
  %4 = load i8, ptr %3, align 1, !tbaa !12
  %5 = zext i8 %4 to i32
  %6 = lshr i32 %5, 5
  %7 = shl nuw nsw i32 %5, 3
  %8 = and i32 %7, 120
  %9 = or disjoint i32 %8, %6
  %10 = icmp ult i8 %4, 16
  br i1 %10, label %11, label %14

11:                                               ; preds = %1
  %12 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %13 = load ptr, ptr %12, align 8, !tbaa !13
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %13, i32 noundef 0, ptr noundef nonnull @.str, i32 noundef %5) #4
  br label %262

14:                                               ; preds = %1
  %15 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 1
  %16 = load i32, ptr %15, align 8, !tbaa !14
  %17 = icmp slt i32 %9, %16
  br i1 %17, label %18, label %53

18:                                               ; preds = %14
  %19 = icmp ugt i32 %9, 1
  br i1 %19, label %20, label %97

20:                                               ; preds = %18
  %21 = or disjoint i32 %6, %8
  %22 = zext nneg i32 %21 to i64
  %23 = getelementptr inbounds i8, ptr %3, i64 1
  %24 = load i8, ptr %23, align 1, !tbaa !12
  %25 = add nsw i64 %22, -1
  %26 = icmp ult i64 %25, 32
  br i1 %26, label %50, label %27

27:                                               ; preds = %20
  %28 = and i64 %25, -32
  %29 = or disjoint i64 %28, 1
  %30 = insertelement <16 x i8> poison, i8 %24, i64 15
  br label %31

31:                                               ; preds = %31, %27
  %32 = phi i64 [ 0, %27 ], [ %45, %31 ]
  %33 = phi <16 x i8> [ %30, %27 ], [ %38, %31 ]
  %34 = or disjoint i64 %32, 2
  %35 = getelementptr inbounds i8, ptr %3, i64 %34
  %36 = getelementptr inbounds i8, ptr %35, i64 16
  %37 = load <16 x i8>, ptr %35, align 1, !tbaa !12
  %38 = load <16 x i8>, ptr %36, align 1, !tbaa !12
  %39 = shufflevector <16 x i8> %33, <16 x i8> %37, <16 x i32> <i32 15, i32 16, i32 17, i32 18, i32 19, i32 20, i32 21, i32 22, i32 23, i32 24, i32 25, i32 26, i32 27, i32 28, i32 29, i32 30>
  %40 = shufflevector <16 x i8> %37, <16 x i8> %38, <16 x i32> <i32 15, i32 16, i32 17, i32 18, i32 19, i32 20, i32 21, i32 22, i32 23, i32 24, i32 25, i32 26, i32 27, i32 28, i32 29, i32 30>
  %41 = xor <16 x i8> %37, %39
  %42 = xor <16 x i8> %38, %40
  %43 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 %32
  %44 = getelementptr inbounds i8, ptr %43, i64 16
  store <16 x i8> %41, ptr %43, align 16, !tbaa !12
  store <16 x i8> %42, ptr %44, align 16, !tbaa !12
  %45 = add nuw i64 %32, 32
  %46 = icmp eq i64 %45, %28
  br i1 %46, label %47, label %31, !llvm.loop !15

47:                                               ; preds = %31
  %48 = icmp eq i64 %25, %28
  %49 = extractelement <16 x i8> %38, i64 15
  br i1 %48, label %66, label %50

50:                                               ; preds = %20, %47
  %51 = phi i8 [ %49, %47 ], [ %24, %20 ]
  %52 = phi i64 [ %29, %47 ], [ 1, %20 ]
  br label %56

53:                                               ; preds = %14
  %54 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %55 = load ptr, ptr %54, align 8, !tbaa !13
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %55, i32 noundef 0, ptr noundef nonnull @.str.1) #4
  br label %262

56:                                               ; preds = %50, %56
  %57 = phi i8 [ %61, %56 ], [ %51, %50 ]
  %58 = phi i64 [ %59, %56 ], [ %52, %50 ]
  %59 = add nuw nsw i64 %58, 1
  %60 = getelementptr inbounds i8, ptr %3, i64 %59
  %61 = load i8, ptr %60, align 1, !tbaa !12
  %62 = xor i8 %61, %57
  %63 = add nsw i64 %58, -1
  %64 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 %63
  store i8 %62, ptr %64, align 1, !tbaa !12
  %65 = icmp eq i64 %59, %22
  br i1 %65, label %66, label %56, !llvm.loop !19

66:                                               ; preds = %56, %47
  %67 = load i8, ptr %2, align 16, !tbaa !12
  %68 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 1
  %69 = load i8, ptr %68, align 1, !tbaa !12
  %70 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 2
  %71 = load i8, ptr %70, align 2, !tbaa !12
  %72 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 3
  %73 = load i8, ptr %72, align 1, !tbaa !12
  %74 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 4
  %75 = load i8, ptr %74, align 4, !tbaa !12
  %76 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 5
  %77 = load i8, ptr %76, align 1, !tbaa !12
  %78 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 6
  %79 = load i8, ptr %78, align 2, !tbaa !12
  %80 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 9
  %81 = load i8, ptr %80, align 1, !tbaa !12
  %82 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 10
  %83 = load i8, ptr %82, align 2, !tbaa !12
  %84 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 11
  %85 = load i8, ptr %84, align 1, !tbaa !12
  %86 = zext i8 %69 to i32
  %87 = zext i8 %73 to i32
  %88 = zext i8 %75 to i32
  %89 = shl nuw nsw i32 %88, 8
  %90 = or disjoint i32 %89, %87
  %91 = zext i8 %77 to i32
  %92 = zext i8 %79 to i32
  %93 = shl nuw nsw i32 %92, 8
  %94 = or disjoint i32 %93, %91
  %95 = zext i8 %85 to i32
  %96 = icmp ugt i8 %81, 1
  br label %97

97:                                               ; preds = %66, %18
  %98 = phi i32 [ %95, %66 ], [ 0, %18 ]
  %99 = phi i8 [ %83, %66 ], [ 0, %18 ]
  %100 = phi i1 [ %96, %66 ], [ false, %18 ]
  %101 = phi i8 [ %71, %66 ], [ 0, %18 ]
  %102 = phi i32 [ %86, %66 ], [ 0, %18 ]
  %103 = phi i8 [ %67, %66 ], [ 0, %18 ]
  %104 = phi i32 [ %90, %66 ], [ 0, %18 ]
  %105 = phi i32 [ %94, %66 ], [ 0, %18 ]
  %106 = zext i8 %103 to i32
  %107 = zext i8 %101 to i32
  %108 = zext i8 %99 to i32
  br i1 %100, label %109, label %135

109:                                              ; preds = %97
  %110 = icmp ugt i8 %99, 3
  br i1 %110, label %111, label %114

111:                                              ; preds = %109
  %112 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %113 = load ptr, ptr %112, align 8, !tbaa !13
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %113, i32 noundef 0, ptr noundef nonnull @.str.2, i32 noundef %108) #4
  br label %262

114:                                              ; preds = %109
  %115 = icmp ult i8 %99, 2
  %116 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  br i1 %115, label %124, label %117

117:                                              ; preds = %114
  %118 = lshr i32 %98, 1
  %119 = and i32 %118, 1
  %120 = xor i32 %119, 1
  %121 = or i32 %98, %120
  store i32 %121, ptr %116, align 4, !tbaa !20
  %122 = and i32 %98, 4
  %123 = icmp eq i32 %122, 0
  br i1 %123, label %128, label %132

124:                                              ; preds = %114
  store i32 1, ptr %116, align 4, !tbaa !20
  %125 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %126 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %105, ptr %126, align 4, !tbaa !21
  %127 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %104, ptr %127, align 8, !tbaa !22
  br label %141

128:                                              ; preds = %117
  %129 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %130 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %105, ptr %130, align 4, !tbaa !21
  %131 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %104, ptr %131, align 8, !tbaa !22
  br label %151

132:                                              ; preds = %117
  %133 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %134 = load ptr, ptr %133, align 8, !tbaa !13
  tail call void @avpriv_request_sample(ptr noundef %134, ptr noundef nonnull @.str.3) #4
  br label %262

135:                                              ; preds = %97
  %136 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  store i32 1, ptr %136, align 4, !tbaa !20
  %137 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %138 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %105, ptr %138, align 4, !tbaa !21
  %139 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %104, ptr %139, align 8, !tbaa !22
  %140 = icmp ult i8 %99, 2
  br i1 %140, label %141, label %151

141:                                              ; preds = %124, %135
  %142 = phi ptr [ %127, %124 ], [ %139, %135 ]
  %143 = phi ptr [ %126, %124 ], [ %138, %135 ]
  %144 = phi ptr [ %125, %124 ], [ %137, %135 ]
  %145 = icmp ult i32 %105, 213
  %146 = icmp ugt i32 %104, 175
  %147 = select i1 %145, i1 %146, i1 false
  br i1 %147, label %148, label %151

148:                                              ; preds = %141
  store i32 9, ptr %144, align 4, !tbaa !20
  %149 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %150 = load ptr, ptr %149, align 8, !tbaa !13
  tail call void @avpriv_request_sample(ptr noundef %150, ptr noundef nonnull @.str.4) #4
  br label %151

151:                                              ; preds = %128, %135, %148, %141
  %152 = phi ptr [ %131, %128 ], [ %139, %135 ], [ %142, %148 ], [ %142, %141 ]
  %153 = phi ptr [ %130, %128 ], [ %138, %135 ], [ %143, %148 ], [ %143, %141 ]
  %154 = phi ptr [ %129, %128 ], [ %137, %135 ], [ %144, %148 ], [ %144, %141 ]
  %155 = icmp ugt i8 %103, 16
  br i1 %155, label %156, label %159

156:                                              ; preds = %151
  %157 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %158 = load ptr, ptr %157, align 8, !tbaa !13
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %158, i32 noundef 0, ptr noundef nonnull @.str.5, i32 noundef %106) #4
  br label %262

159:                                              ; preds = %151
  %160 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 5
  %161 = load i32, ptr %160, align 8, !tbaa !23
  %162 = icmp eq i32 %161, %102
  br i1 %162, label %163, label %167

163:                                              ; preds = %159
  %164 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  %165 = load i32, ptr %164, align 4, !tbaa !24
  %166 = icmp eq i32 %165, %107
  br i1 %166, label %168, label %167

167:                                              ; preds = %163, %159
  tail call void @select_delta_tables(ptr noundef nonnull %0, i32 noundef %102) #4
  br label %168

168:                                              ; preds = %167, %163
  %169 = and i32 %106, 1
  %170 = icmp ne i32 %169, 0
  %171 = icmp ne i8 %99, 0
  %172 = select i1 %170, i1 %171, i1 false
  br i1 %172, label %179, label %173

173:                                              ; preds = %168
  %174 = add i8 %101, -1
  %175 = icmp ult i8 %174, 3
  br i1 %175, label %179, label %176

176:                                              ; preds = %173
  %177 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %178 = load ptr, ptr %177, align 8, !tbaa !13
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %178, i32 noundef 0, ptr noundef nonnull @.str.6, i32 noundef %107) #4
  br label %262

179:                                              ; preds = %173, %168
  %180 = phi ptr [ @pc_tbl2, %168 ], [ null, %173 ]
  %181 = load i32, ptr %153, align 4, !tbaa !21
  %182 = ashr i32 %181, 1
  store i32 %182, ptr %153, align 4, !tbaa !21
  %183 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %184 = load ptr, ptr %183, align 8, !tbaa !13
  %185 = load i32, ptr %184, align 8, !tbaa !25
  %186 = icmp eq i32 %182, %185
  br i1 %186, label %187, label %196

187:                                              ; preds = %179
  %188 = load i32, ptr %152, align 8, !tbaa !22
  %189 = getelementptr inbounds %struct.AVCodecContext, ptr %184, i64 0, i32 1
  %190 = load i32, ptr %189, align 4, !tbaa !28
  %191 = icmp eq i32 %188, %190
  br i1 %191, label %192, label %196

192:                                              ; preds = %187
  %193 = getelementptr inbounds %struct.AVCodecContext, ptr %184, i64 0, i32 2
  %194 = load i32, ptr %193, align 8, !tbaa !29
  %195 = icmp eq i32 %194, 0
  br i1 %195, label %217, label %196

196:                                              ; preds = %192, %187, %179
  %197 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 12
  %198 = load ptr, ptr %197, align 8, !tbaa !30
  tail call void @av_frame_unref(ptr noundef %198) #4
  %199 = load ptr, ptr %183, align 8, !tbaa !13
  %200 = getelementptr inbounds %struct.AVCodecContext, ptr %199, i64 0, i32 6
  store i32 2, ptr %200, align 8, !tbaa.struct !31
  %201 = getelementptr inbounds %struct.AVCodecContext, ptr %199, i64 0, i32 6, i32 1
  store i32 1, ptr %201, align 4, !tbaa.struct !33
  %202 = load ptr, ptr %183, align 8, !tbaa !13
  %203 = getelementptr inbounds %struct.AVCodecContext, ptr %202, i64 0, i32 2
  store i32 0, ptr %203, align 8, !tbaa !29
  %204 = load i32, ptr %153, align 4, !tbaa !21
  %205 = load i32, ptr %152, align 8, !tbaa !22
  %206 = tail call i32 @ff_set_dimensions(ptr noundef %202, i32 noundef %204, i32 noundef %205) #4
  %207 = icmp slt i32 %206, 0
  br i1 %207, label %262, label %208

208:                                              ; preds = %196
  %209 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 17
  %210 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 18
  %211 = load ptr, ptr %183, align 8, !tbaa !13
  %212 = load i32, ptr %211, align 8, !tbaa !25
  %213 = sext i32 %212 to i64
  %214 = shl nsw i64 %213, 2
  tail call void @av_fast_malloc(ptr noundef nonnull %209, ptr noundef nonnull %210, i64 noundef %214) #4
  %215 = load ptr, ptr %183, align 8, !tbaa !13
  %216 = load i32, ptr %215, align 8, !tbaa !25
  br label %217

217:                                              ; preds = %208, %192
  %218 = phi i32 [ %216, %208 ], [ %182, %192 ]
  %219 = ashr i32 %218, 1
  %220 = add nsw i32 %219, 7
  %221 = ashr i32 %220, 3
  %222 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 16
  store i32 %221, ptr %222, align 4, !tbaa !34
  %223 = load i32, ptr %160, align 8, !tbaa !23
  %224 = icmp eq i32 %223, %102
  br i1 %224, label %225, label %229

225:                                              ; preds = %217
  %226 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  %227 = load i32, ptr %226, align 4, !tbaa !24
  %228 = icmp eq i32 %227, %107
  br i1 %228, label %230, label %229

229:                                              ; preds = %217, %225
  tail call void @gen_vector_table24(ptr noundef nonnull %0, ptr noundef %180) #4
  br label %230

230:                                              ; preds = %229, %225
  %231 = load ptr, ptr %0, align 8, !tbaa !5
  %232 = zext nneg i32 %9 to i64
  %233 = getelementptr inbounds i8, ptr %231, i64 %232
  %234 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 13
  store ptr %233, ptr %234, align 8, !tbaa !35
  %235 = load i32, ptr %154, align 4, !tbaa !20
  %236 = and i32 %235, 1
  %237 = icmp eq i32 %236, 0
  br i1 %237, label %238, label %247

238:                                              ; preds = %230
  %239 = load i32, ptr %222, align 4, !tbaa !34
  %240 = load ptr, ptr %183, align 8, !tbaa !13
  %241 = getelementptr inbounds %struct.AVCodecContext, ptr %240, i64 0, i32 1
  %242 = load i32, ptr %241, align 4, !tbaa !28
  %243 = ashr i32 %242, 2
  %244 = mul nsw i32 %243, %239
  %245 = sext i32 %244 to i64
  %246 = getelementptr inbounds i8, ptr %233, i64 %245
  br label %247

247:                                              ; preds = %230, %238
  %248 = phi ptr [ %246, %238 ], [ %233, %230 ]
  %249 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 14
  store ptr %248, ptr %249, align 8
  %250 = load i32, ptr %15, align 8, !tbaa !14
  %251 = ptrtoint ptr %248 to i64
  %252 = ptrtoint ptr %231 to i64
  %253 = sub i64 %252, %251
  %254 = trunc i64 %253 to i32
  %255 = add i32 %250, %254
  %256 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 15
  store i32 %255, ptr %256, align 8, !tbaa !36
  store i32 %102, ptr %160, align 8, !tbaa !23
  %257 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  store i32 %107, ptr %257, align 4, !tbaa !24
  %258 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 7
  store i32 %106, ptr %258, align 8, !tbaa !37
  %259 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 8
  store i32 0, ptr %259, align 4, !tbaa !38
  %260 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 9
  store i32 0, ptr %260, align 8, !tbaa !39
  %261 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 10
  store i32 0, ptr %261, align 4, !tbaa !40
  br label %262

262:                                              ; preds = %196, %247, %176, %156, %132, %111, %53, %11
  %263 = phi i32 [ 0, %11 ], [ 0, %53 ], [ 0, %111 ], [ 0, %132 ], [ 0, %156 ], [ %9, %247 ], [ 0, %176 ], [ %206, %196 ]
  call void @llvm.lifetime.end.p0(i64 128, ptr nonnull %2) #4
  ret i32 %263
}

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #1

; Function Attrs: mustprogress nocallback nofree nounwind willreturn memory(argmem: write)
declare void @llvm.memset.p0.i64(ptr nocapture writeonly, i8, i64, i1 immarg) #2

declare void @av_log(ptr noundef, i32 noundef, ptr noundef, ...) local_unnamed_addr #3

declare void @avpriv_request_sample(ptr noundef, ptr noundef) local_unnamed_addr #3

declare void @select_delta_tables(ptr noundef, i32 noundef) local_unnamed_addr #3

declare void @av_frame_unref(ptr noundef) local_unnamed_addr #3

declare i32 @ff_set_dimensions(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #3

declare void @av_fast_malloc(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

declare void @gen_vector_table24(ptr noundef, ptr noundef) local_unnamed_addr #3

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #1

attributes #0 = { nounwind uwtable "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { mustprogress nocallback nofree nounwind willreturn memory(argmem: write) }
attributes #3 = { "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #4 = { nounwind }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
!5 = !{!6, !7, i64 0}
!6 = !{!"", !7, i64 0, !10, i64 8, !10, i64 12, !10, i64 16, !10, i64 20, !10, i64 24, !10, i64 28, !10, i64 32, !10, i64 36, !10, i64 40, !10, i64 44, !7, i64 48, !7, i64 56, !7, i64 64, !7, i64 72, !10, i64 80, !10, i64 84, !7, i64 88, !11, i64 96}
!7 = !{!"any pointer", !8, i64 0}
!8 = !{!"omnipotent char", !9, i64 0}
!9 = !{!"Simple C/C++ TBAA"}
!10 = !{!"int", !8, i64 0}
!11 = !{!"long", !8, i64 0}
!12 = !{!8, !8, i64 0}
!13 = !{!6, !7, i64 48}
!14 = !{!6, !10, i64 8}
!15 = distinct !{!15, !16, !17, !18}
!16 = !{!"llvm.loop.mustprogress"}
!17 = !{!"llvm.loop.isvectorized", i32 1}
!18 = !{!"llvm.loop.unroll.runtime.disable"}
!19 = distinct !{!19, !16, !18, !17}
!20 = !{!6, !10, i64 20}
!21 = !{!6, !10, i64 12}
!22 = !{!6, !10, i64 16}
!23 = !{!6, !10, i64 24}
!24 = !{!6, !10, i64 28}
!25 = !{!26, !10, i64 0}
!26 = !{!"", !10, i64 0, !10, i64 4, !10, i64 8, !10, i64 12, !7, i64 16, !7, i64 24, !27, i64 32}
!27 = !{!"AVRational", !10, i64 0, !10, i64 4}
!28 = !{!26, !10, i64 4}
!29 = !{!26, !10, i64 8}
!30 = !{!6, !7, i64 56}
!31 = !{i64 0, i64 4, !32, i64 4, i64 4, !32}
!32 = !{!10, !10, i64 0}
!33 = !{i64 0, i64 4, !32}
!34 = !{!6, !10, i64 84}
!35 = !{!6, !7, i64 64}
!36 = !{!6, !10, i64 80}
!37 = !{!6, !10, i64 32}
!38 = !{!6, !10, i64 36}
!39 = !{!6, !10, i64 40}
!40 = !{!6, !10, i64 44}
