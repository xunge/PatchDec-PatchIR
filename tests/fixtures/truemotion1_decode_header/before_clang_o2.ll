; ModuleID = '/home/jiang/dataset/vulnerability_objects/.staging/30-bcc0pyhi/before.c'
source_filename = "/home/jiang/dataset/vulnerability_objects/.staging/30-bcc0pyhi/before.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.TrueMotion1Context = type { ptr, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, ptr, ptr, ptr, ptr, i32, i32, ptr, i64 }
%struct.AVCodecContext = type { i32, i32, i32, i32, ptr, ptr, %struct.AVRational }
%struct.AVRational = type { i32, i32 }

@.str = private unnamed_addr constant [26 x i8] c"invalid header size (%d)\0A\00", align 1
@.str.1 = private unnamed_addr constant [26 x i8] c"invalid header type (%d)\0A\00", align 1
@.str.2 = private unnamed_addr constant [18 x i8] c"Frame with sprite\00", align 1
@.str.3 = private unnamed_addr constant [19 x i8] c"Interpolated frame\00", align 1
@.str.4 = private unnamed_addr constant [31 x i8] c"invalid compression type (%d)\0A\00", align 1
@pc_tbl2 = internal constant [256 x i8] zeroinitializer, align 16
@.str.5 = private unnamed_addr constant [30 x i8] c"invalid vector table id (%d)\0A\00", align 1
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
  br i1 %10, label %46, label %11

11:                                               ; preds = %1
  %12 = icmp ugt i32 %9, 1
  br i1 %12, label %13, label %90

13:                                               ; preds = %11
  %14 = or disjoint i32 %6, %8
  %15 = zext nneg i32 %14 to i64
  %16 = getelementptr inbounds i8, ptr %3, i64 1
  %17 = load i8, ptr %16, align 1, !tbaa !12
  %18 = add nsw i64 %15, -1
  %19 = icmp ult i64 %18, 32
  br i1 %19, label %43, label %20

20:                                               ; preds = %13
  %21 = and i64 %18, -32
  %22 = or disjoint i64 %21, 1
  %23 = insertelement <16 x i8> poison, i8 %17, i64 15
  br label %24

24:                                               ; preds = %24, %20
  %25 = phi i64 [ 0, %20 ], [ %38, %24 ]
  %26 = phi <16 x i8> [ %23, %20 ], [ %31, %24 ]
  %27 = or disjoint i64 %25, 2
  %28 = getelementptr inbounds i8, ptr %3, i64 %27
  %29 = getelementptr inbounds i8, ptr %28, i64 16
  %30 = load <16 x i8>, ptr %28, align 1, !tbaa !12
  %31 = load <16 x i8>, ptr %29, align 1, !tbaa !12
  %32 = shufflevector <16 x i8> %26, <16 x i8> %30, <16 x i32> <i32 15, i32 16, i32 17, i32 18, i32 19, i32 20, i32 21, i32 22, i32 23, i32 24, i32 25, i32 26, i32 27, i32 28, i32 29, i32 30>
  %33 = shufflevector <16 x i8> %30, <16 x i8> %31, <16 x i32> <i32 15, i32 16, i32 17, i32 18, i32 19, i32 20, i32 21, i32 22, i32 23, i32 24, i32 25, i32 26, i32 27, i32 28, i32 29, i32 30>
  %34 = xor <16 x i8> %30, %32
  %35 = xor <16 x i8> %31, %33
  %36 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 %25
  %37 = getelementptr inbounds i8, ptr %36, i64 16
  store <16 x i8> %34, ptr %36, align 16, !tbaa !12
  store <16 x i8> %35, ptr %37, align 16, !tbaa !12
  %38 = add nuw i64 %25, 32
  %39 = icmp eq i64 %38, %21
  br i1 %39, label %40, label %24, !llvm.loop !13

40:                                               ; preds = %24
  %41 = icmp eq i64 %18, %21
  %42 = extractelement <16 x i8> %31, i64 15
  br i1 %41, label %59, label %43

43:                                               ; preds = %13, %40
  %44 = phi i8 [ %42, %40 ], [ %17, %13 ]
  %45 = phi i64 [ %22, %40 ], [ 1, %13 ]
  br label %49

46:                                               ; preds = %1
  %47 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %48 = load ptr, ptr %47, align 8, !tbaa !17
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %48, i32 noundef 0, ptr noundef nonnull @.str, i32 noundef %5) #4
  br label %256

49:                                               ; preds = %43, %49
  %50 = phi i8 [ %54, %49 ], [ %44, %43 ]
  %51 = phi i64 [ %52, %49 ], [ %45, %43 ]
  %52 = add nuw nsw i64 %51, 1
  %53 = getelementptr inbounds i8, ptr %3, i64 %52
  %54 = load i8, ptr %53, align 1, !tbaa !12
  %55 = xor i8 %54, %50
  %56 = add nsw i64 %51, -1
  %57 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 %56
  store i8 %55, ptr %57, align 1, !tbaa !12
  %58 = icmp eq i64 %52, %15
  br i1 %58, label %59, label %49, !llvm.loop !18

59:                                               ; preds = %49, %40
  %60 = load i8, ptr %2, align 16, !tbaa !12
  %61 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 1
  %62 = load i8, ptr %61, align 1, !tbaa !12
  %63 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 2
  %64 = load i8, ptr %63, align 2, !tbaa !12
  %65 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 3
  %66 = load i8, ptr %65, align 1, !tbaa !12
  %67 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 4
  %68 = load i8, ptr %67, align 4, !tbaa !12
  %69 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 5
  %70 = load i8, ptr %69, align 1, !tbaa !12
  %71 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 6
  %72 = load i8, ptr %71, align 2, !tbaa !12
  %73 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 9
  %74 = load i8, ptr %73, align 1, !tbaa !12
  %75 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 10
  %76 = load i8, ptr %75, align 2, !tbaa !12
  %77 = getelementptr inbounds [128 x i8], ptr %2, i64 0, i64 11
  %78 = load i8, ptr %77, align 1, !tbaa !12
  %79 = zext i8 %62 to i32
  %80 = zext i8 %66 to i32
  %81 = zext i8 %68 to i32
  %82 = shl nuw nsw i32 %81, 8
  %83 = or disjoint i32 %82, %80
  %84 = zext i8 %70 to i32
  %85 = zext i8 %72 to i32
  %86 = shl nuw nsw i32 %85, 8
  %87 = or disjoint i32 %86, %84
  %88 = zext i8 %78 to i32
  %89 = icmp ugt i8 %74, 1
  br label %90

90:                                               ; preds = %59, %11
  %91 = phi i32 [ %88, %59 ], [ 0, %11 ]
  %92 = phi i8 [ %76, %59 ], [ 0, %11 ]
  %93 = phi i1 [ %89, %59 ], [ false, %11 ]
  %94 = phi i8 [ %64, %59 ], [ 0, %11 ]
  %95 = phi i32 [ %79, %59 ], [ 0, %11 ]
  %96 = phi i8 [ %60, %59 ], [ 0, %11 ]
  %97 = phi i32 [ %83, %59 ], [ 0, %11 ]
  %98 = phi i32 [ %87, %59 ], [ 0, %11 ]
  %99 = zext i8 %96 to i32
  %100 = zext i8 %94 to i32
  %101 = zext i8 %92 to i32
  br i1 %93, label %102, label %128

102:                                              ; preds = %90
  %103 = icmp ugt i8 %92, 3
  br i1 %103, label %104, label %107

104:                                              ; preds = %102
  %105 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %106 = load ptr, ptr %105, align 8, !tbaa !17
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %106, i32 noundef 0, ptr noundef nonnull @.str.1, i32 noundef %101) #4
  br label %256

107:                                              ; preds = %102
  %108 = icmp ult i8 %92, 2
  %109 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  br i1 %108, label %117, label %110

110:                                              ; preds = %107
  %111 = lshr i32 %91, 1
  %112 = and i32 %111, 1
  %113 = xor i32 %112, 1
  %114 = or i32 %91, %113
  store i32 %114, ptr %109, align 4, !tbaa !19
  %115 = and i32 %91, 4
  %116 = icmp eq i32 %115, 0
  br i1 %116, label %121, label %125

117:                                              ; preds = %107
  store i32 1, ptr %109, align 4, !tbaa !19
  %118 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %119 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %98, ptr %119, align 4, !tbaa !20
  %120 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %97, ptr %120, align 8, !tbaa !21
  br label %134

121:                                              ; preds = %110
  %122 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %123 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %98, ptr %123, align 4, !tbaa !20
  %124 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %97, ptr %124, align 8, !tbaa !21
  br label %144

125:                                              ; preds = %110
  %126 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %127 = load ptr, ptr %126, align 8, !tbaa !17
  tail call void @avpriv_request_sample(ptr noundef %127, ptr noundef nonnull @.str.2) #4
  br label %256

128:                                              ; preds = %90
  %129 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  store i32 1, ptr %129, align 4, !tbaa !19
  %130 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 4
  %131 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 2
  store i32 %98, ptr %131, align 4, !tbaa !20
  %132 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 3
  store i32 %97, ptr %132, align 8, !tbaa !21
  %133 = icmp ult i8 %92, 2
  br i1 %133, label %134, label %144

134:                                              ; preds = %117, %128
  %135 = phi ptr [ %120, %117 ], [ %132, %128 ]
  %136 = phi ptr [ %119, %117 ], [ %131, %128 ]
  %137 = phi ptr [ %118, %117 ], [ %130, %128 ]
  %138 = icmp ult i32 %98, 213
  %139 = icmp ugt i32 %97, 175
  %140 = select i1 %138, i1 %139, i1 false
  br i1 %140, label %141, label %144

141:                                              ; preds = %134
  store i32 9, ptr %137, align 4, !tbaa !19
  %142 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %143 = load ptr, ptr %142, align 8, !tbaa !17
  tail call void @avpriv_request_sample(ptr noundef %143, ptr noundef nonnull @.str.3) #4
  br label %144

144:                                              ; preds = %121, %128, %141, %134
  %145 = phi ptr [ %124, %121 ], [ %132, %128 ], [ %135, %141 ], [ %135, %134 ]
  %146 = phi ptr [ %123, %121 ], [ %131, %128 ], [ %136, %141 ], [ %136, %134 ]
  %147 = phi ptr [ %122, %121 ], [ %130, %128 ], [ %137, %141 ], [ %137, %134 ]
  %148 = icmp ugt i8 %96, 16
  br i1 %148, label %149, label %152

149:                                              ; preds = %144
  %150 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %151 = load ptr, ptr %150, align 8, !tbaa !17
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %151, i32 noundef 0, ptr noundef nonnull @.str.4, i32 noundef %99) #4
  br label %256

152:                                              ; preds = %144
  %153 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 5
  %154 = load i32, ptr %153, align 8, !tbaa !22
  %155 = icmp eq i32 %154, %95
  br i1 %155, label %156, label %160

156:                                              ; preds = %152
  %157 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  %158 = load i32, ptr %157, align 4, !tbaa !23
  %159 = icmp eq i32 %158, %100
  br i1 %159, label %161, label %160

160:                                              ; preds = %156, %152
  tail call void @select_delta_tables(ptr noundef nonnull %0, i32 noundef %95) #4
  br label %161

161:                                              ; preds = %160, %156
  %162 = and i32 %99, 1
  %163 = icmp ne i32 %162, 0
  %164 = icmp ne i8 %92, 0
  %165 = select i1 %163, i1 %164, i1 false
  br i1 %165, label %172, label %166

166:                                              ; preds = %161
  %167 = add i8 %94, -1
  %168 = icmp ult i8 %167, 3
  br i1 %168, label %172, label %169

169:                                              ; preds = %166
  %170 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %171 = load ptr, ptr %170, align 8, !tbaa !17
  tail call void (ptr, i32, ptr, ...) @av_log(ptr noundef %171, i32 noundef 0, ptr noundef nonnull @.str.5, i32 noundef %100) #4
  br label %256

172:                                              ; preds = %166, %161
  %173 = phi ptr [ @pc_tbl2, %161 ], [ null, %166 ]
  %174 = load i32, ptr %146, align 4, !tbaa !20
  %175 = ashr i32 %174, 1
  store i32 %175, ptr %146, align 4, !tbaa !20
  %176 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 11
  %177 = load ptr, ptr %176, align 8, !tbaa !17
  %178 = load i32, ptr %177, align 8, !tbaa !24
  %179 = icmp eq i32 %175, %178
  br i1 %179, label %180, label %189

180:                                              ; preds = %172
  %181 = load i32, ptr %145, align 8, !tbaa !21
  %182 = getelementptr inbounds %struct.AVCodecContext, ptr %177, i64 0, i32 1
  %183 = load i32, ptr %182, align 4, !tbaa !27
  %184 = icmp eq i32 %181, %183
  br i1 %184, label %185, label %189

185:                                              ; preds = %180
  %186 = getelementptr inbounds %struct.AVCodecContext, ptr %177, i64 0, i32 2
  %187 = load i32, ptr %186, align 8, !tbaa !28
  %188 = icmp eq i32 %187, 0
  br i1 %188, label %210, label %189

189:                                              ; preds = %185, %180, %172
  %190 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 12
  %191 = load ptr, ptr %190, align 8, !tbaa !29
  tail call void @av_frame_unref(ptr noundef %191) #4
  %192 = load ptr, ptr %176, align 8, !tbaa !17
  %193 = getelementptr inbounds %struct.AVCodecContext, ptr %192, i64 0, i32 6
  store i32 2, ptr %193, align 8, !tbaa.struct !30
  %194 = getelementptr inbounds %struct.AVCodecContext, ptr %192, i64 0, i32 6, i32 1
  store i32 1, ptr %194, align 4, !tbaa.struct !32
  %195 = load ptr, ptr %176, align 8, !tbaa !17
  %196 = getelementptr inbounds %struct.AVCodecContext, ptr %195, i64 0, i32 2
  store i32 0, ptr %196, align 8, !tbaa !28
  %197 = load i32, ptr %146, align 4, !tbaa !20
  %198 = load i32, ptr %145, align 8, !tbaa !21
  %199 = tail call i32 @ff_set_dimensions(ptr noundef %195, i32 noundef %197, i32 noundef %198) #4
  %200 = icmp slt i32 %199, 0
  br i1 %200, label %256, label %201

201:                                              ; preds = %189
  %202 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 17
  %203 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 18
  %204 = load ptr, ptr %176, align 8, !tbaa !17
  %205 = load i32, ptr %204, align 8, !tbaa !24
  %206 = sext i32 %205 to i64
  %207 = shl nsw i64 %206, 2
  tail call void @av_fast_malloc(ptr noundef nonnull %202, ptr noundef nonnull %203, i64 noundef %207) #4
  %208 = load ptr, ptr %176, align 8, !tbaa !17
  %209 = load i32, ptr %208, align 8, !tbaa !24
  br label %210

210:                                              ; preds = %201, %185
  %211 = phi i32 [ %209, %201 ], [ %175, %185 ]
  %212 = ashr i32 %211, 1
  %213 = add nsw i32 %212, 7
  %214 = ashr i32 %213, 3
  %215 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 16
  store i32 %214, ptr %215, align 4, !tbaa !33
  %216 = load i32, ptr %153, align 8, !tbaa !22
  %217 = icmp eq i32 %216, %95
  br i1 %217, label %218, label %222

218:                                              ; preds = %210
  %219 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  %220 = load i32, ptr %219, align 4, !tbaa !23
  %221 = icmp eq i32 %220, %100
  br i1 %221, label %223, label %222

222:                                              ; preds = %210, %218
  tail call void @gen_vector_table24(ptr noundef nonnull %0, ptr noundef %173) #4
  br label %223

223:                                              ; preds = %222, %218
  %224 = load ptr, ptr %0, align 8, !tbaa !5
  %225 = zext nneg i32 %9 to i64
  %226 = getelementptr inbounds i8, ptr %224, i64 %225
  %227 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 13
  store ptr %226, ptr %227, align 8, !tbaa !34
  %228 = load i32, ptr %147, align 4, !tbaa !19
  %229 = and i32 %228, 1
  %230 = icmp eq i32 %229, 0
  br i1 %230, label %231, label %240

231:                                              ; preds = %223
  %232 = load i32, ptr %215, align 4, !tbaa !33
  %233 = load ptr, ptr %176, align 8, !tbaa !17
  %234 = getelementptr inbounds %struct.AVCodecContext, ptr %233, i64 0, i32 1
  %235 = load i32, ptr %234, align 4, !tbaa !27
  %236 = ashr i32 %235, 2
  %237 = mul nsw i32 %236, %232
  %238 = sext i32 %237 to i64
  %239 = getelementptr inbounds i8, ptr %226, i64 %238
  br label %240

240:                                              ; preds = %223, %231
  %241 = phi ptr [ %239, %231 ], [ %226, %223 ]
  %242 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 14
  store ptr %241, ptr %242, align 8
  %243 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 1
  %244 = load i32, ptr %243, align 8, !tbaa !35
  %245 = ptrtoint ptr %241 to i64
  %246 = ptrtoint ptr %224 to i64
  %247 = sub i64 %246, %245
  %248 = trunc i64 %247 to i32
  %249 = add i32 %244, %248
  %250 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 15
  store i32 %249, ptr %250, align 8, !tbaa !36
  store i32 %95, ptr %153, align 8, !tbaa !22
  %251 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 6
  store i32 %100, ptr %251, align 4, !tbaa !23
  %252 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 7
  store i32 %99, ptr %252, align 8, !tbaa !37
  %253 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 8
  store i32 0, ptr %253, align 4, !tbaa !38
  %254 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 9
  store i32 0, ptr %254, align 8, !tbaa !39
  %255 = getelementptr inbounds %struct.TrueMotion1Context, ptr %0, i64 0, i32 10
  store i32 0, ptr %255, align 4, !tbaa !40
  br label %256

256:                                              ; preds = %189, %240, %169, %149, %125, %104, %46
  %257 = phi i32 [ 0, %46 ], [ 0, %104 ], [ 0, %125 ], [ 0, %149 ], [ %9, %240 ], [ 0, %169 ], [ %199, %189 ]
  call void @llvm.lifetime.end.p0(i64 128, ptr nonnull %2) #4
  ret i32 %257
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
!13 = distinct !{!13, !14, !15, !16}
!14 = !{!"llvm.loop.mustprogress"}
!15 = !{!"llvm.loop.isvectorized", i32 1}
!16 = !{!"llvm.loop.unroll.runtime.disable"}
!17 = !{!6, !7, i64 48}
!18 = distinct !{!18, !14, !16, !15}
!19 = !{!6, !10, i64 20}
!20 = !{!6, !10, i64 12}
!21 = !{!6, !10, i64 16}
!22 = !{!6, !10, i64 24}
!23 = !{!6, !10, i64 28}
!24 = !{!25, !10, i64 0}
!25 = !{!"", !10, i64 0, !10, i64 4, !10, i64 8, !10, i64 12, !7, i64 16, !7, i64 24, !26, i64 32}
!26 = !{!"AVRational", !10, i64 0, !10, i64 4}
!27 = !{!25, !10, i64 4}
!28 = !{!25, !10, i64 8}
!29 = !{!6, !7, i64 56}
!30 = !{i64 0, i64 4, !31, i64 4, i64 4, !31}
!31 = !{!10, !10, i64 0}
!32 = !{i64 0, i64 4, !31}
!33 = !{!6, !10, i64 84}
!34 = !{!6, !7, i64 64}
!35 = !{!6, !10, i64 8}
!36 = !{!6, !10, i64 80}
!37 = !{!6, !10, i64 32}
!38 = !{!6, !10, i64 36}
!39 = !{!6, !10, i64 40}
!40 = !{!6, !10, i64 44}
